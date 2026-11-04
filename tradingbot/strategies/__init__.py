from tradingbot.strategies.base import Strategy
from tradingbot.strategies.sma_crossover import SMACrossover

REGISTRY: dict[str, type[Strategy]] = {
    "sma_crossover": SMACrossover,
}


def build_strategy(name: str, **params) -> Strategy:
    try:
        cls = REGISTRY[name]
    except KeyError:
        raise ValueError(f"Unknown strategy {name!r}. Available: {sorted(REGISTRY)}") from None
    return cls(**params)


__all__ = ["Strategy", "SMACrossover", "REGISTRY", "build_strategy"]
