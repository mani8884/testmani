from tradingbot.strategies.base import Strategy
from tradingbot.strategies.breakout import Breakout
from tradingbot.strategies.ema_rsi_scalp import EMARSIScalp
from tradingbot.strategies.flow_imbalance import FlowImbalance
from tradingbot.strategies.sma_crossover import SMACrossover

REGISTRY: dict[str, type[Strategy]] = {
    "sma_crossover": SMACrossover,
    "ema_rsi_scalp": EMARSIScalp,
    "breakout": Breakout,
    "flow_imbalance": FlowImbalance,
}


def build_strategy(name: str, **params) -> Strategy:
    try:
        cls = REGISTRY[name]
    except KeyError:
        raise ValueError(f"Unknown strategy {name!r}. Available: {sorted(REGISTRY)}") from None
    return cls(**params)


__all__ = ["Strategy", "SMACrossover", "EMARSIScalp", "Breakout", "FlowImbalance", "REGISTRY", "build_strategy"]
