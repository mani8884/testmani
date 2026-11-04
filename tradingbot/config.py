from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Config:
    symbol: str = "BTC-USD"
    starting_cash: float = 10_000.0
    fee_rate: float = 0.001
    strategy_name: str = "sma_crossover"
    strategy_params: dict = field(default_factory=lambda: {"fast": 10, "slow": 30})
    risk_per_trade: float = 0.02
    max_position_pct: float = 0.5
    stop_loss_pct: float = 0.05


def load_config(path: str | Path | None) -> Config:
    if path is None:
        return Config()
    with open(path, "rb") as f:
        raw = tomllib.load(f)
    bot, strat, risk = raw.get("bot", {}), dict(raw.get("strategy", {})), raw.get("risk", {})
    defaults = Config()
    name = strat.pop("name", defaults.strategy_name)
    return Config(
        symbol=bot.get("symbol", defaults.symbol),
        starting_cash=float(bot.get("starting_cash", defaults.starting_cash)),
        fee_rate=float(bot.get("fee_rate", defaults.fee_rate)),
        strategy_name=name,
        strategy_params=strat or defaults.strategy_params,
        risk_per_trade=float(risk.get("risk_per_trade", defaults.risk_per_trade)),
        max_position_pct=float(risk.get("max_position_pct", defaults.max_position_pct)),
        stop_loss_pct=float(risk.get("stop_loss_pct", defaults.stop_loss_pct)),
    )
