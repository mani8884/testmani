"""Market data loading: CSV files or a synthetic random walk for testing."""
from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Iterator

from tradingbot.models import Bar


def load_csv(path: str | Path) -> list[Bar]:
    """Load OHLCV bars from a CSV with headers: timestamp,open,high,low,close[,volume].

    timestamp must be ISO-8601 (e.g. 2024-01-01 or 2024-01-01T09:30:00).
    """
    bars: list[Bar] = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            bars.append(
                Bar(
                    timestamp=datetime.fromisoformat(row["timestamp"]),
                    open=float(row["open"]),
                    high=float(row["high"]),
                    low=float(row["low"]),
                    close=float(row["close"]),
                    volume=float(row.get("volume") or 0.0),
                )
            )
    bars.sort(key=lambda b: b.timestamp)
    return bars


def synthetic_bars(
    n: int = 500,
    start_price: float = 100.0,
    drift: float = 0.0005,
    volatility: float = 0.02,
    seed: int | None = 42,
    start: datetime | None = None,
) -> list[Bar]:
    """Generate a geometric random walk of daily bars. Useful for smoke tests."""
    rng = random.Random(seed)
    ts = start or datetime(2024, 1, 1)
    price = start_price
    bars: list[Bar] = []
    for _ in range(n):
        open_ = price
        close = max(0.01, open_ * (1 + rng.gauss(drift, volatility)))
        high = max(open_, close) * (1 + abs(rng.gauss(0, volatility / 2)))
        low = min(open_, close) * (1 - abs(rng.gauss(0, volatility / 2)))
        bars.append(Bar(ts, open_, high, low, close, rng.uniform(1e3, 1e5)))
        price = close
        ts += timedelta(days=1)
    return bars


def stream(bars: list[Bar]) -> Iterator[Bar]:
    """Yield bars one at a time, mimicking a live feed."""
    yield from bars
