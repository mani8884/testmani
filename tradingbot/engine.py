"""The trading loop: shared by backtests and (later) live/paper runs."""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Iterable

from tradingbot.broker.base import Broker
from tradingbot.funding import FundingSchedule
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
    long_entries: int = 0
    short_entries: int = 0
    funding_paid: float = 0.0


class Engine:
    """Feeds bars to a strategy and routes orders through risk checks to a broker.

    Order of events on each bar:
      0. Funding payments due since the previous bar are settled (futures only).
      1. A signal from the previous bar's close is executed at this bar's open,
         so the strategy never trades on information it could not have had.
         BUY covers a short then goes long; SHORT exits a long then goes short.
      2. Stop-loss / take-profit are checked against the bar's range. If both are
         touched in the same bar, the stop is assumed to hit first (conservative).
      3. Time stop: exit at the close once the position is ``max_hold_bars`` old.
      4. The strategy sees the bar and emits its next signal.
      5. Daily loss limit: if equity is down ``max_daily_loss_pct`` from the day's
         start, flatten at the close and take no new entries until the next day.
    """

    def __init__(self, symbol: str, strategy: Strategy, broker: Broker, risk: RiskManager,
                 fee_rate: float = 0.0, funding: FundingSchedule | None = None):
        if risk.allow_short and not getattr(broker, "allow_short", False):
            raise ValueError("risk.allow_short is set but the broker does not allow shorting")
        self.symbol = symbol
        self.strategy = strategy
        self.strategy.allow_short = risk.allow_short
        self.broker = broker
        self.risk = risk
        self.fee_rate = fee_rate
        self.funding = funding

    def run(self, bars: Iterable[Bar]) -> EngineResult:
        result = EngineResult()
        pending: Signal = Signal.HOLD
        day: date | None = None
        day_start_equity = 0.0
        trades_today = 0
        halted = False
        entry_index: int | None = None
        prev_ts: datetime | None = None
        sym = self.symbol

        for i, bar in enumerate(bars):
            # 0. funding
            if self.funding is not None and prev_ts is not None and self.broker.position(sym).is_open:
                for _, rate in self.funding.events_between(prev_ts, bar.timestamp):
                    result.funding_paid += self.broker.apply_funding(sym, bar.open, rate)
            prev_ts = bar.timestamp

            if bar.timestamp.date() != day:
                day = bar.timestamp.date()
                day_start_equity = self.broker.equity({sym: bar.open})
                trades_today, halted = 0, False

            # 1. execute the previous bar's signal at this bar's open
            pos = self.broker.position(sym)
            want = None
            if pending is Signal.BUY:
                if pos.is_short:
                    self._exit(bar.open, bar.timestamp, result, "signal")
                want = Side.BUY
            elif pending is Signal.SHORT:
                if pos.is_long:
                    self._exit(bar.open, bar.timestamp, result, "signal")
                want = Side.SELL if self.risk.allow_short else None
            elif pending is Signal.SELL and pos.is_long:
                self._exit(bar.open, bar.timestamp, result, "signal")
            elif pending is Signal.COVER and pos.is_short:
                self._exit(bar.open, bar.timestamp, result, "signal")
            if (want is not None and not self.broker.position(sym).is_open and not halted
                    and self._can_trade(trades_today) and self._enter(want, bar, result)):
                trades_today += 1
                entry_index = i

            # 2. intrabar stop-loss / take-profit
            pos = self.broker.position(sym)
            if pos.is_open:
                worse_open = min if pos.is_long else max   # a gap through the level fills at the open
                better_open = max if pos.is_long else min
                if self.risk.stop_hit(pos, bar.low, bar.high):
                    self._exit(worse_open(self.risk.stop_price(pos), bar.open), bar.timestamp, result, "stop")
                elif self.risk.target_hit(pos, bar.high, bar.low):
                    self._exit(better_open(self.risk.target_price(pos), bar.open), bar.timestamp, result, "target")

            # 3. time stop
            pos = self.broker.position(sym)
            if (pos.is_open and self.risk.max_hold_bars is not None and entry_index is not None
                    and i - entry_index + 1 >= self.risk.max_hold_bars):
                self._exit(bar.close, bar.timestamp, result, "time")

            # 4. strategy
            pending = self.strategy.on_bar(bar)

            # 5. daily loss limit
            equity = self.broker.equity({sym: bar.close})
            if (not halted and self.risk.max_daily_loss_pct is not None
                    and equity <= day_start_equity * (1 - self.risk.max_daily_loss_pct)):
                halted = True
                result.halted_days.append(day)
                if self.broker.position(sym).is_open:
                    self._exit(bar.close, bar.timestamp, result, "daily_loss")
                equity = self.broker.equity({sym: bar.close})
                log.warning("%s daily loss limit hit; no new entries until tomorrow", bar.timestamp)

            result.equity_curve.append((bar.timestamp, equity))
        return result

    def _can_trade(self, trades_today: int) -> bool:
        return self.risk.max_trades_per_day is None or trades_today < self.risk.max_trades_per_day

    def _enter(self, side: Side, bar: Bar, result: EngineResult) -> bool:
        price = bar.open
        exec_price = getattr(self.broker, "execution_price", lambda s, p: p)(side, price)
        equity = self.broker.equity({self.symbol: price})
        # a long is paid from cash; a short is collateralised by equity (1x, no leverage)
        available = self.broker.cash() if side is Side.BUY else equity
        qty = self.risk.size_entry(equity, available, exec_price, self.fee_rate)
        if qty <= 0:
            return False
        self._fill(Order(self.symbol, side, qty), price, bar.timestamp, result, "entry")
        if side is Side.BUY:
            result.long_entries += 1
        else:
            result.short_entries += 1
        return True

    def _exit(self, price: float, ts: datetime, result: EngineResult, reason: str) -> None:
        qty = self.broker.position(self.symbol).quantity
        side = Side.SELL if qty > 0 else Side.BUY
        self._fill(Order(self.symbol, side, abs(qty)), price, ts, result, reason)
        result.exit_reasons[reason] = result.exit_reasons.get(reason, 0) + 1

    def _fill(self, order: Order, price: float, ts: datetime, result: EngineResult, reason: str) -> None:
        fill = self.broker.submit(order, price, ts)
        result.fills.append(fill)
        log.info("%s %s %s %.6f @ %.4f (fee %.4f)", ts, reason, order.side.value, order.quantity, fill.price, fill.fee)
