from __future__ import annotations

from datetime import datetime

from tradingbot.broker.base import Broker
from tradingbot.models import Fill, Order, Position, Side


class InsufficientFunds(Exception):
    pass


class PaperBroker(Broker):
    """Simulated broker.

    Fills instantly, but realistically: buys pay half the bid/ask spread plus
    slippage above the quoted price, sells receive the same amount below it, and a
    proportional fee is charged on every fill. These costs matter a lot for
    scalping, where they are often larger than the average profit per trade.
    """

    def __init__(self, starting_cash: float = 10_000.0, fee_rate: float = 0.001,
                 spread_bps: float = 0.0, slippage_bps: float = 0.0):
        self._cash = starting_cash
        self.fee_rate = fee_rate
        self.spread_bps = spread_bps
        self.slippage_bps = slippage_bps
        self._positions: dict[str, Position] = {}
        self.fills: list[Fill] = []

    def cash(self) -> float:
        return self._cash

    def position(self, symbol: str) -> Position:
        return self._positions.setdefault(symbol, Position(symbol))

    def execution_price(self, side: Side, price: float) -> float:
        cost = (self.spread_bps / 2 + self.slippage_bps) / 10_000
        return price * (1 + cost) if side is Side.BUY else price * (1 - cost)

    def submit(self, order: Order, price: float, timestamp: datetime) -> Fill:
        if order.quantity <= 0:
            raise ValueError("order quantity must be positive")
        price = self.execution_price(order.side, price)
        pos = self.position(order.symbol)
        notional = order.quantity * price
        fee = notional * self.fee_rate
        if order.side is Side.BUY:
            cost = notional + fee
            if cost > self._cash + 1e-9:
                raise InsufficientFunds(f"need {cost:.2f}, have {self._cash:.2f}")
            new_qty = pos.quantity + order.quantity
            pos.avg_price = (pos.avg_price * pos.quantity + notional) / new_qty
            pos.quantity = new_qty
            self._cash = max(0.0, self._cash - cost)  # clamp float dust
        else:
            if order.quantity > pos.quantity + 1e-12:
                raise ValueError("cannot sell more than held (shorting not supported)")
            pos.quantity -= order.quantity
            if pos.quantity <= 1e-12:
                pos.quantity, pos.avg_price = 0.0, 0.0
            self._cash += notional - fee
        fill = Fill(order, price, fee, timestamp)
        self.fills.append(fill)
        return fill
