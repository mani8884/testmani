from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Config:
    symbol: str = "BTC-USD"
    starting_cash: float = 10_000.0
    fee_rate: float = 0.001
    spread_bps: float = 0.0
    slippage_bps: float = 0.0
    periods_per_year: int | None = None   # None = infer from bar spacing (24/7 market)
    funding_csv: str | None = None        # perpetual funding history (see download-funding)
    funding_rate_8h: float = 0.0          # used when no CSV, or for times the CSV lacks
    strategy_name: str = "sma_crossover"
    strategy_params: dict = field(default_factory=lambda: {"fast": 10, "slow": 30})
    risk_per_trade: float = 0.02
    max_position_pct: float = 0.5
    stop_loss_pct: float = 0.05
    take_profit_pct: float | None = None
    max_hold_bars: int | None = None
    max_daily_loss_pct: float | None = None
    max_trades_per_day: int | None = None
    allow_short: bool = False


def load_config(path: str | Path | None) -> Config:
    if path is None:
        return Config()
    with open(path, "rb") as f:
        raw = tomllib.load(f)
    bot, strat, risk = raw.get("bot", {}), dict(raw.get("strategy", {})), raw.get("risk", {})
    d = Config()
    name = strat.pop("name", d.strategy_name)
    return Config(
        symbol=bot.get("symbol", d.symbol),
        starting_cash=float(bot.get("starting_cash", d.starting_cash)),
        fee_rate=float(bot.get("fee_rate", d.fee_rate)),
        spread_bps=float(bot.get("spread_bps", d.spread_bps)),
        slippage_bps=float(bot.get("slippage_bps", d.slippage_bps)),
        periods_per_year=bot.get("periods_per_year", d.periods_per_year),
        funding_csv=bot.get("funding_csv", d.funding_csv),
        funding_rate_8h=float(bot.get("funding_rate_8h", d.funding_rate_8h)),
        strategy_name=name,
        strategy_params=strat if (strat or name != d.strategy_name) else d.strategy_params,
        risk_per_trade=float(risk.get("risk_per_trade", d.risk_per_trade)),
        max_position_pct=float(risk.get("max_position_pct", d.max_position_pct)),
        stop_loss_pct=float(risk.get("stop_loss_pct", d.stop_loss_pct)),
        take_profit_pct=risk.get("take_profit_pct", d.take_profit_pct),
        max_hold_bars=risk.get("max_hold_bars", d.max_hold_bars),
        max_daily_loss_pct=risk.get("max_daily_loss_pct", d.max_daily_loss_pct),
        max_trades_per_day=risk.get("max_trades_per_day", d.max_trades_per_day),
        allow_short=bool(risk.get("allow_short", d.allow_short)),
    )
