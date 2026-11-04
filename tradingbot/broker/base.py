from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from tradingbot.models import Fill, Order, Position


class Broker(ABC):
    """Interface every broker adapter (paper, exchange, stock broker) implements.

    To go live, add e.g. ``broker/alpaca.py`` or ``broker/ccxt_exchange.py``
    implementing these methods. Keep the paper broker as the default.
    """

    @abstractmethod
    def submit(self, order: Order, price: float, timestamp: datetime) -> Fill: ...

    @abstractmethod
    def cash(self) -> float: ...

    @abstractmethod
    def position(self, symbol: str) -> Position: ...

    def equity(self, prices: dict[str, float]) -> float:
        total = self.cash()
        for symbol, price in prices.items():
            total += self.position(symbol).quantity * price
        return total
