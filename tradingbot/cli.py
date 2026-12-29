from __future__ import annotations

import argparse
import logging
from datetime import timedelta

from tradingbot.broker.paper import PaperBroker
from tradingbot.config import load_config
from tradingbot.data import bar_interval, load_csv, synthetic_bars
from tradingbot.engine import Engine
from tradingbot.funding import FundingSchedule, load_funding_csv
from tradingbot.metrics import build_report, periods_per_year
from tradingbot.risk import RiskManager
from tradingbot.strategies import build_strategy


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="tradingbot", description="Paper-trading-first trading bot")
    sub = p.add_subparsers(dest="command", required=True)
    bt = sub.add_parser("backtest", help="run a strategy over historical bars")
    bt.add_argument("--config", help="path to config.toml (defaults used if omitted)")
    bt.add_argument("--csv", help="OHLCV CSV file; synthetic data used if omitted")
    bt.add_argument("--bars", type=int, default=500, help="number of synthetic bars")
    bt.add_argument("--interval", type=float, default=1440,
                    help="synthetic bar size in minutes (1440 = daily, 1 = one-minute)")
    bt.add_argument("--seed", type=int, default=42)
    bt.add_argument("-v", "--verbose", action="store_true", help="log every fill")
    dl = sub.add_parser("download", help="download crypto candles from Binance public data (no key)")
    dl.add_argument("symbol", help="e.g. BTCUSDT, ETHUSDT, SOLUSDT")
    dl.add_argument("--interval", default="1m", help="1m, 3m, 5m, 15m, 1h, 1d")
    dl.add_argument("--days", type=float, default=30)
    dl.add_argument("--out", help="output CSV (default data/<SYMBOL>_<interval>.csv)")
    fd = sub.add_parser("download-funding", help="download perpetual funding rates from OKX (~3 months)")
    fd.add_argument("symbol", help="e.g. BTCUSDT")
    fd.add_argument("--days", type=float, default=90)
    fd.add_argument("--out")
    args = p.parse_args(argv)

    if args.command == "download-funding":
        from tradingbot.download import download_funding
        print(f"saved {download_funding(args.symbol, args.days, args.out)}")
        return 0

    if args.command == "download":
        from tradingbot.download import download
        path = download(args.symbol, args.interval, args.days, args.out)
        print(f"saved {path}")
        return 0

    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING, format="%(message)s")

    cfg = load_config(args.config)
    if args.csv:
        bars = load_csv(args.csv)
    else:
        interval = timedelta(minutes=args.interval)
        # scale volatility so intraday synthetic bars are not wildly noisy
        vol = 0.02 * (args.interval / 1440) ** 0.5
        bars = synthetic_bars(args.bars, volatility=vol, drift=0.0, seed=args.seed, interval=interval)
    broker = PaperBroker(cfg.starting_cash, cfg.fee_rate, cfg.spread_bps, cfg.slippage_bps, cfg.allow_short)
    risk = RiskManager(cfg.risk_per_trade, cfg.max_position_pct, cfg.stop_loss_pct,
                       cfg.take_profit_pct, cfg.max_hold_bars, cfg.max_daily_loss_pct, cfg.max_trades_per_day,
                       cfg.allow_short)
    funding = None
    if cfg.funding_csv:
        funding = load_funding_csv(cfg.funding_csv, cfg.funding_rate_8h)
    elif cfg.funding_rate_8h:
        funding = FundingSchedule(fallback=cfg.funding_rate_8h)
    engine = Engine(cfg.symbol, build_strategy(cfg.strategy_name, **cfg.strategy_params), broker, risk,
                    cfg.fee_rate, funding)
    result = engine.run(bars)
    ppy = cfg.periods_per_year or periods_per_year(bar_interval(bars))
    print(f"{cfg.symbol} | {cfg.strategy_name} {cfg.strategy_params} | {len(bars)} bars")
    print(build_report(result.equity_curve, result.fills, cfg.starting_cash, ppy))
    if result.exit_reasons:
        print("Exits        : " + ", ".join(f"{k}={v}" for k, v in sorted(result.exit_reasons.items())))
    if cfg.allow_short:
        print(f"Entries      : long={result.long_entries}, short={result.short_entries}")
    if funding is not None:
        print(f"Funding paid : {result.funding_paid:,.2f} (negative = received)")
    if result.halted_days:
        print(f"Halted days  : {len(result.halted_days)} (daily loss limit)")
    return 0
