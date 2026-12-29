"""Perpetual-futures funding payments.

Every 8 hours (00:00, 08:00, 16:00 UTC) holders of a perpetual future pay or receive
``position notional x funding rate``. A positive rate means longs pay shorts; a
negative rate means shorts pay longs.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

INTERVAL = timedelta(hours=8)


@dataclass
class FundingSchedule:
    rates: dict[datetime, float] = field(default_factory=dict)  # funding time (UTC, naive) -> rate
    fallback: float = 0.0   # used for funding times with no recorded rate

    def events_between(self, start: datetime, end: datetime) -> list[tuple[datetime, float]]:
        """Funding events with start < time <= end."""
        t = start.replace(hour=(start.hour // 8) * 8, minute=0, second=0, microsecond=0)
        if t <= start:
            t += INTERVAL
        events = []
        while t <= end:
            events.append((t, self.rates.get(t, self.fallback)))
            t += INTERVAL
        return events


def load_funding_csv(path: str | Path, fallback: float = 0.0) -> FundingSchedule:
    """CSV with headers funding_time,rate (as written by ``tradingbot download-funding``)."""
    rates = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            rates[datetime.fromisoformat(row["funding_time"])] = float(row["rate"])
    return FundingSchedule(rates, fallback)
