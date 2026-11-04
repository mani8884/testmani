"""Position sizing and protective exits."""
from __future__ import annotations

from dataclasses import dataclass

from tradingbot.models import Position


@dataclass
class RiskManager:
    risk_per_trade: float = 0.02
    max_position_pct: float = 0.5
    stop_loss_pct: float = 0.05

    def __post_init__(self) -> None:
        for name in ("risk_per_trade", "max_position_pct", "stop_loss_pct"):
            v = getattr(self, name)
            if not 0 < v <= 1:
                raise ValueError(f"{name} must be in (0, 1], got {v}")

    def size_entry(self, equity: float, cash: float, price: float, fee_rate: float) -> float:
        """Quantity to buy for a new entry, capped by max position size and available cash."""
        if price <= 0:
            return 0.0
        budget = min(equity * self.risk_per_trade, equity * self.max_position_pct, cash)
        budget /= 1 + fee_rate
        return max(0.0, budget / price)

    def stop_hit(self, position: Position, low: float) -> bool:
        return position.is_open and low <= position.avg_price * (1 - self.stop_loss_pct)

    def stop_price(self, position: Position) -> float:
        return position.avg_price * (1 - self.stop_loss_pct)
