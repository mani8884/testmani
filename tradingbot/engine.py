"""The trading loop: shared by backtests and (later) live/paper runs."""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Iterable

from tradingbot.broker.base import Broker
from tradingbot.models import Bar, Fill, Order, Side, Signal
from tradingbot.risk import RiskManager
from tradingbot.strategies.base import Strategy

log = logging.getLogger(__name__)


@dataclass
class EngineResult:
    equity_curve: list[tuple[datetime, float]] = field(default_factory=list)
    fills: list[Fill] = field(default_factory=list)
    exit_reasons: dict[str, int] = field(default_factory=dict)
    halted_days: list[date] = field(default_factory=list)


class Engine:
    """Feeds bars to a strategy and routes orders through risk checks to a broker.

    Order of events on each bar:
      1. A signal from the previous bar's close is executed at this bar's open,
         so the strategy never trades on information it could not have had.
      2. Stop-loss / take-profit are checked against the bar's low / high. If both
         are touched in the same bar, the stop is assumed to hit first (conservative).
      3. Time stop: exit at the close once the position is ``max_hold_bars`` old.
      4. The strategy sees the bar and emits its next signal.
      5. Daily loss limit: if equity is down ``max_daily_loss_pct`` from the day's
         start, flatten at the close and take no new entries until the next day.
    """

    def __init__(self, symbol: str, strategy: Strategy, broker: Broker, risk: RiskManager, fee_rate: float = 0.0):
        self.symbol = symbol
        self.strategy = strategy
        self.broker = broker
        self.risk = risk
        self.fee_rate = fee_rate

    def run(self, bars: Iterable[Bar]) -> EngineResult:
        result = EngineResult()
        pending: Signal = Signal.HOLD
        day: date | None = None
        day_start_equity = 0.0
        trades_today = 0
        halted = False
        entry_index: int | None = None

        for i, bar in enumerate(bars):
            if bar.timestamp.date() != day:
                day = bar.timestamp.date()
                day_start_equity = self.broker.equity({self.symbol: bar.open})
                trades_today, halted = 0, False

            # 1. execute the previous bar's signal at this bar's open
            pos = self.broker.position(self.symbol)
            if pending is Signal.BUY and not pos.is_open and not halted and self._can_trade(trades_today):
                if self._enter(bar, result):
                    trades_today += 1
                    entry_index = i
            elif pending is Signal.SELL and pos.is_open:
                self._exit(bar.open, bar.timestamp, result, "signal")

            # 2. intrabar stop-loss / take-profit
            pos = self.broker.position(self.symbol)
            if self.risk.stop_hit(pos, bar.low):
                self._exit(min(self.risk.stop_price(pos), bar.open), bar.timestamp, result, "stop")
            elif self.risk.target_hit(pos, bar.high):
                self._exit(max(self.risk.target_price(pos), bar.open), bar.timestamp, result, "target")

            # 3. time stop
            pos = self.broker.position(self.symbol)
            if (pos.is_open and self.risk.max_hold_bars is not None and entry_index is not None
                    and i - entry_index + 1 >= self.risk.max_hold_bars):
                self._exit(bar.close, bar.timestamp, result, "time")

            # 4. strategy
            pending = self.strategy.on_bar(bar)

            # 5. daily loss limit
            equity = self.broker.equity({self.symbol: bar.close})
            if (not halted and self.risk.max_daily_loss_pct is not None
                    and equity <= day_start_equity * (1 - self.risk.max_daily_loss_pct)):
                halted = True
                result.halted_days.append(day)
                if self.broker.position(self.symbol).is_open:
                    self._exit(bar.close, bar.timestamp, result, "daily_loss")
                equity = self.broker.equity({self.symbol: bar.close})
                log.warning("%s daily loss limit hit; no new entries until tomorrow", bar.timestamp)

            result.equity_curve.append((bar.timestamp, equity))
        return result

    def _can_trade(self, trades_today: int) -> bool:
        return self.risk.max_trades_per_day is None or trades_today < self.risk.max_trades_per_day

    def _enter(self, bar: Bar, result: EngineResult) -> bool:
        price = bar.open
        exec_price = getattr(self.broker, "execution_price", lambda side, p: p)(Side.BUY, price)
        equity = self.broker.equity({self.symbol: price})
        qty = self.risk.size_entry(equity, self.broker.cash(), exec_price, self.fee_rate)
        if qty <= 0:
            return False
        self._fill(Order(self.symbol, Side.BUY, qty), price, bar.timestamp, result, "entry")
        return True

    def _exit(self, price: float, ts: datetime, result: EngineResult, reason: str) -> None:
        qty = self.broker.position(self.symbol).quantity
        self._fill(Order(self.symbol, Side.SELL, qty), price, ts, result, reason)
        result.exit_reasons[reason] = result.exit_reasons.get(reason, 0) + 1

    def _fill(self, order: Order, price: float, ts: datetime, result: EngineResult, reason: str) -> None:
        fill = self.broker.submit(order, price, ts)
        result.fills.append(fill)
        log.info("%s %s %s %.6f @ %.4f (fee %.4f)", ts, reason, order.side.value, order.quantity, fill.price, fill.fee)
