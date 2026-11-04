from __future__ import annotations

import argparse
import logging

from tradingbot.broker.paper import PaperBroker
from tradingbot.config import load_config
from tradingbot.data import load_csv, synthetic_bars
from tradingbot.engine import Engine
from tradingbot.metrics import build_report
from tradingbot.risk import RiskManager
from tradingbot.strategies import build_strategy


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="tradingbot", description="Paper-trading-first trading bot")
    sub = p.add_subparsers(dest="command", required=True)
    bt = sub.add_parser("backtest", help="run a strategy over historical bars")
    bt.add_argument("--config", help="path to config.toml (defaults used if omitted)")
    bt.add_argument("--csv", help="OHLCV CSV file; synthetic data used if omitted")
    bt.add_argument("--bars", type=int, default=500, help="number of synthetic bars")
    bt.add_argument("--seed", type=int, default=42)
    bt.add_argument("-v", "--verbose", action="store_true", help="log every fill")
    args = p.parse_args(argv)

    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING, format="%(message)s")

    cfg = load_config(args.config)
    bars = load_csv(args.csv) if args.csv else synthetic_bars(args.bars, seed=args.seed)
    broker = PaperBroker(cfg.starting_cash, cfg.fee_rate)
    engine = Engine(
        cfg.symbol,
        build_strategy(cfg.strategy_name, **cfg.strategy_params),
        broker,
        RiskManager(cfg.risk_per_trade, cfg.max_position_pct, cfg.stop_loss_pct),
        cfg.fee_rate,
    )
    result = engine.run(bars)
    print(f"{cfg.symbol} | {cfg.strategy_name} {cfg.strategy_params} | {len(bars)} bars")
    print(build_report(result.equity_curve, result.fills, cfg.starting_cash))
    return 0
