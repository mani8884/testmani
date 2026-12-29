"""Position sizing, protective exits and daily guards (long and short)."""
from __future__ import annotations

from dataclasses import dataclass

from tradingbot.models import Position


@dataclass
class RiskManager:
    risk_per_trade: float = 0.02       # fraction of equity allocated per entry
    max_position_pct: float = 0.5      # cap on one position as a fraction of equity
    stop_loss_pct: float = 0.05        # exit if price moves this far against the entry
    take_profit_pct: float | None = None   # exit if price moves this far in our favour
    max_hold_bars: int | None = None       # time stop: exit after this many bars
    max_daily_loss_pct: float | None = None  # flatten and stop trading for the day
    max_trades_per_day: int | None = None    # cap on entries per calendar day
    allow_short: bool = False              # permit short positions (futures/margin)

    def __post_init__(self) -> None:
        for name in ("risk_per_trade", "max_position_pct", "stop_loss_pct",
                     "take_profit_pct", "max_daily_loss_pct"):
            v = getattr(self, name)
            if v is not None and not 0 < v <= 1:
                raise ValueError(f"{name} must be in (0, 1], got {v}")
        for name in ("max_hold_bars", "max_trades_per_day"):
            v = getattr(self, name)
            if v is not None and v < 1:
                raise ValueError(f"{name} must be >= 1, got {v}")

    def size_entry(self, equity: float, cash: float, price: float, fee_rate: float) -> float:
        """Quantity for a new entry, capped by max position size and available cash."""
        if price <= 0:
            return 0.0
        budget = min(equity * self.risk_per_trade, equity * self.max_position_pct, cash)
        budget /= 1 + fee_rate
        return max(0.0, budget / price)

    def stop_price(self, position: Position) -> float:
        sign = 1 if position.is_long else -1
        return position.avg_price * (1 - sign * self.stop_loss_pct)

    def stop_hit(self, position: Position, low: float, high: float | None = None) -> bool:
        if position.is_long:
            return low <= self.stop_price(position)
        if position.is_short:
            return (high if high is not None else low) >= self.stop_price(position)
        return False

    def target_price(self, position: Position) -> float | None:
        if self.take_profit_pct is None:
            return None
        sign = 1 if position.is_long else -1
        return position.avg_price * (1 + sign * self.take_profit_pct)

    def target_hit(self, position: Position, high: float, low: float | None = None) -> bool:
        target = self.target_price(position)
        if target is None:
            return False
        if position.is_long:
            return high >= target
        if position.is_short:
            return (low if low is not None else high) <= target
        return False
