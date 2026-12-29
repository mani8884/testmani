from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class Side(str, Enum):
    BUY = "buy"
    SELL = "sell"


class Signal(str, Enum):
    BUY = "buy"      # bullish: go long (covers any short first)
    SELL = "sell"    # exit a long position
    SHORT = "short"  # bearish: go short (exits any long first); only emitted when shorting is enabled
    COVER = "cover"  # exit a short position
    HOLD = "hold"


@dataclass(frozen=True)
class Bar:
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0
    taker_buy_volume: float = 0.0  # volume from aggressive buyers (Binance provides it)


@dataclass(frozen=True)
class Order:
    symbol: str
    side: Side
    quantity: float


@dataclass(frozen=True)
class Fill:
    order: Order
    price: float
    fee: float
    timestamp: datetime


@dataclass
class Position:
    """Signed position: quantity > 0 is long, < 0 is short."""
    symbol: str
    quantity: float = 0.0
    avg_price: float = 0.0

    @property
    def is_open(self) -> bool:
        return self.quantity != 0

    @property
    def is_long(self) -> bool:
        return self.quantity > 0

    @property
    def is_short(self) -> bool:
        return self.quantity < 0
