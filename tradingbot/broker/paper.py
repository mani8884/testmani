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
    proportional fee is charged on every fill.

    With ``allow_short=True`` it behaves like a 1x perpetual-futures account: selling
    with no long position opens a short (quantity goes negative). Sale proceeds stay
    in cash and the short is a liability, so equity = cash + quantity x price.
    """

    def __init__(self, starting_cash: float = 10_000.0, fee_rate: float = 0.001,
                 spread_bps: float = 0.0, slippage_bps: float = 0.0, allow_short: bool = False):
        self._cash = starting_cash
        self.fee_rate = fee_rate
        self.spread_bps = spread_bps
        self.slippage_bps = slippage_bps
        self.allow_short = allow_short
        self._positions: dict[str, Position] = {}
        self.fills: list[Fill] = []
        self.funding_paid = 0.0

    def cash(self) -> float:
        return self._cash

    def position(self, symbol: str) -> Position:
        return self._positions.setdefault(symbol, Position(symbol))

    def execution_price(self, side: Side, price: float) -> float:
        cost = (self.spread_bps / 2 + self.slippage_bps) / 10_000
        return price * (1 + cost) if side is Side.BUY else price * (1 - cost)

    def apply_funding(self, symbol: str, price: float, rate: float) -> float:
        """Pay (or receive) one funding payment. Positive rate: longs pay, shorts receive."""
        payment = self.position(symbol).quantity * price * rate
        self._cash -= payment
        self.funding_paid += payment
        return payment

    def submit(self, order: Order, price: float, timestamp: datetime) -> Fill:
        if order.quantity <= 0:
            raise ValueError("order quantity must be positive")
        price = self.execution_price(order.side, price)
        pos = self.position(order.symbol)
        qty = order.quantity
        notional = qty * price
        fee = notional * self.fee_rate

        if order.side is Side.BUY:
            if pos.is_short:  # buy to cover; must not flip to long in one order
                if qty > -pos.quantity + 1e-12:
                    raise ValueError("cover quantity exceeds short position")
                pos.quantity += qty
                self._cash -= notional + fee  # may go negative after a big loss: that is the loss
            else:
                cost = notional + fee
                if cost > self._cash + 1e-9:
                    raise InsufficientFunds(f"need {cost:.2f}, have {self._cash:.2f}")
                pos.avg_price = (pos.avg_price * pos.quantity + notional) / (pos.quantity + qty)
                pos.quantity += qty
                self._cash = max(0.0, self._cash - cost)  # clamp float dust
        else:
            if pos.is_long:
                if qty > pos.quantity + 1e-12:
                    raise ValueError("cannot sell more than held; close the long first")
                pos.quantity -= qty
            else:  # open or add to a short
                if not self.allow_short:
                    raise ValueError("cannot sell more than held (shorting not enabled)")
                held = -pos.quantity
                pos.avg_price = (pos.avg_price * held + notional) / (held + qty)
                pos.quantity -= qty
            self._cash += notional - fee

        if abs(pos.quantity) <= 1e-12:
            pos.quantity, pos.avg_price = 0.0, 0.0
        fill = Fill(order, price, fee, timestamp)
        self.fills.append(fill)
        return fill
