"""Download historical OHLCV candles from Binance's public market-data API (no API key)."""
from __future__ import annotations

import csv
import json
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE_URL = "https://data-api.binance.vision/api/v3/klines"
INTERVAL_MS = {"1m": 60_000, "3m": 180_000, "5m": 300_000, "15m": 900_000, "1h": 3_600_000, "1d": 86_400_000}
LIMIT = 1000  # max candles per request


def fetch_klines(symbol: str, interval: str, start: datetime, end: datetime,
                 base_url: str = BASE_URL, pause: float = 0.2) -> list[list]:
    """Return raw Binance klines between start and end (UTC), paging 1000 at a time."""
    if interval not in INTERVAL_MS:
        raise ValueError(f"interval must be one of {sorted(INTERVAL_MS)}")
    start_ms, end_ms = int(start.timestamp() * 1000), int(end.timestamp() * 1000)
    rows: list[list] = []
    while start_ms < end_ms:
        query = urllib.parse.urlencode({"symbol": symbol.upper(), "interval": interval,
                                        "startTime": start_ms, "endTime": end_ms - 1, "limit": LIMIT})
        req = urllib.request.Request(f"{base_url}?{query}", headers={"User-Agent": "tradingbot/0.1"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            batch = json.load(resp)
        if not batch:
            break
        rows.extend(batch)
        start_ms = batch[-1][0] + INTERVAL_MS[interval]
        time.sleep(pause)  # stay well under rate limits
    return rows


def write_csv(rows: list[list], path: str | Path) -> int:
    """Write klines in the bot's CSV format (timestamps in UTC, ISO-8601)."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["timestamp", "open", "high", "low", "close", "volume", "taker_buy_volume"])
        for r in rows:
            ts = datetime.fromtimestamp(r[0] / 1000, tz=timezone.utc).replace(tzinfo=None)
            w.writerow([ts.isoformat(), r[1], r[2], r[3], r[4], r[5], r[9] if len(r) > 9 else ""])
    return len(rows)


def download(symbol: str, interval: str = "1m", days: float = 30, out: str | Path | None = None) -> Path:
    end = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    start = end - timedelta(days=days)
    rows = fetch_klines(symbol, interval, start, end)
    path = Path(out or f"data/{symbol.upper()}_{interval}.csv")
    write_csv(rows, path)
    return path


OKX_FUNDING_URL = "https://www.okx.com/api/v5/public/funding-rate-history"


def okx_swap_id(symbol: str) -> str:
    """BTCUSDT -> BTC-USDT-SWAP."""
    s = symbol.upper()
    for quote in ("USDT", "USDC", "USD"):
        if s.endswith(quote) and len(s) > len(quote):
            return f"{s[:-len(quote)]}-{quote}-SWAP"
    raise ValueError(f"cannot map {symbol!r} to an OKX swap id")


def fetch_funding(symbol: str, days: float = 90, pause: float = 0.3) -> list[tuple[datetime, float]]:
    """Historical perpetual funding rates from OKX's public API (keeps roughly the last 3 months).

    Binance's futures API is geo-restricted in some regions; OKX rates track it closely.
    """
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    inst, after, out = okx_swap_id(symbol), None, []
    while True:
        params = {"instId": inst, "limit": 100, **({"after": after} if after else {})}
        req = urllib.request.Request(f"{OKX_FUNDING_URL}?{urllib.parse.urlencode(params)}",
                                     headers={"User-Agent": "tradingbot/0.1"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.load(resp).get("data", [])
        if not data:
            break
        for d in data:
            ts = datetime.fromtimestamp(int(d["fundingTime"]) / 1000, tz=timezone.utc)
            if ts < cutoff:
                return sorted(out)
            out.append((ts.replace(tzinfo=None), float(d.get("realizedRate") or d["fundingRate"])))
        after = data[-1]["fundingTime"]
        time.sleep(pause)
    return sorted(out)


def download_funding(symbol: str, days: float = 90, out: str | Path | None = None) -> Path:
    rows = fetch_funding(symbol, days)
    path = Path(out or f"data/{symbol.upper()}_funding.csv")
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["funding_time", "rate"])
        for ts, rate in rows:
            w.writerow([ts.isoformat(), rate])
    return path
