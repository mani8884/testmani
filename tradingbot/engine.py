"""The trading loop: shared by backtests and (later) live/paper runs."""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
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


class Engine:
    """Feeds bars to a strategy and routes orders through risk checks to a broker.

    Signals computed on a bar's close are executed at the NEXT bar's open,
    so the strategy can never trade on information it could not have had.
    Stop-losses are checked intrabar against each bar's low.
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
        for bar in bars:
            self._execute_pending(pending, bar, result)
            self._check_stop(bar, result)
            pending = self.strategy.on_bar(bar)
            result.equity_curve.append((bar.timestamp, self.broker.equity({self.symbol: bar.close})))
        return result

    def _execute_pending(self, signal: Signal, bar: Bar, result: EngineResult) -> None:
        pos = self.broker.position(self.symbol)
        price = bar.open
        if signal is Signal.BUY and not pos.is_open:
            equity = self.broker.equity({self.symbol: price})
            qty = self.risk.size_entry(equity, self.broker.cash(), price, self.fee_rate)
            if qty > 0:
                self._fill(Order(self.symbol, Side.BUY, qty), price, bar.timestamp, result, "entry")
        elif signal is Signal.SELL and pos.is_open:
            self._fill(Order(self.symbol, Side.SELL, pos.quantity), price, bar.timestamp, result, "exit")

    def _check_stop(self, bar: Bar, result: EngineResult) -> None:
        pos = self.broker.position(self.symbol)
        if self.risk.stop_hit(pos, bar.low):
            # If the bar gapped below the stop, assume we got the (worse) open.
            price = min(self.risk.stop_price(pos), bar.open)
            self._fill(Order(self.symbol, Side.SELL, pos.quantity), price, bar.timestamp, result, "stop")

    def _fill(self, order: Order, price: float, ts: datetime, result: EngineResult, reason: str) -> None:
        fill = self.broker.submit(order, price, ts)
        result.fills.append(fill)
        log.info("%s %s %s %.6f @ %.4f (fee %.4f)", ts, reason, order.side.value, order.quantity, price, fill.fee)
