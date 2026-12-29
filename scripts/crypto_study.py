"""Out-of-sample study of strategies across crypto timeframes.

Download data first, e.g.:
    for s in BTCUSDT ETHUSDT SOLUSDT; do
      python -m tradingbot download $s --interval 1h  --days 365
      python -m tradingbot download $s --interval 15m --days 180
      python -m tradingbot download $s --interval 1m  --days 30
      python -m tradingbot download-funding $s --days 120   # only needed for --short
    done
Then:  python scripts/crypto_study.py [--short] [--out docs/crypto-study-results.md]
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import dataclasses  # noqa: E402

from tradingbot.data import load_csv  # noqa: E402
from tradingbot.funding import FundingSchedule, load_funding_csv  # noqa: E402
from tradingbot.research import Costs, backtest, walk_forward  # noqa: E402

SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
FUTURES = Costs(fee_rate=0.0005, spread_bps=0.2, slippage_bps=0.5)
SPOT = Costs(fee_rate=0.001, spread_bps=0.2, slippage_bps=0.5)
ALL_IN = {"risk_per_trade": [1.0], "max_position_pct": [1.0]}

# (timeframe, strategy, strategy grid, risk grid)
STUDIES = [
    ("1h", "breakout",
     {"entry_period": [20, 50, 100], "exit_period": [10, 20, 50], "volume_mult": [0, 1.5], "trend_ema": [0, 200]},
     {**ALL_IN, "stop_loss_pct": [0.03, 0.06, 0.12], "take_profit_pct": [None, 0.06, 0.12]}),
    ("1h", "ema_rsi_scalp",
     {"ema_period": [50, 200], "rsi_period": [7, 14], "oversold": [25, 35], "exit_rsi": [60, 75]},
     {**ALL_IN, "stop_loss_pct": [0.02, 0.05], "take_profit_pct": [None, 0.03, 0.06], "max_hold_bars": [None, 24, 96]}),
    ("1h", "sma_crossover",
     {"fast": [10, 20, 50], "slow": [100, 200]},
     {**ALL_IN, "stop_loss_pct": [0.03, 0.06, 0.12]}),
    ("15m", "breakout",
     {"entry_period": [20, 50, 100], "exit_period": [10, 20, 50], "volume_mult": [0, 1.5], "trend_ema": [0, 200]},
     {**ALL_IN, "stop_loss_pct": [0.01, 0.02, 0.05], "take_profit_pct": [None, 0.03, 0.06]}),
    ("15m", "ema_rsi_scalp",
     {"ema_period": [50, 200], "rsi_period": [7, 14], "oversold": [25, 35], "exit_rsi": [60, 75]},
     {**ALL_IN, "stop_loss_pct": [0.01, 0.03], "take_profit_pct": [None, 0.015, 0.03], "max_hold_bars": [None, 16, 64]}),
    ("1m", "breakout",
     {"entry_period": [15, 30, 60], "exit_period": [5, 15, 30], "volume_mult": [0, 2], "trend_ema": [0, 200]},
     {**ALL_IN, "stop_loss_pct": [0.003, 0.006], "take_profit_pct": [0.006, 0.012], "max_hold_bars": [30, 120],
      "max_daily_loss_pct": [0.02]}),
    ("1m", "flow_imbalance",
     {"window": [3, 5, 10], "entry_ratio": [0.6, 0.7], "exit_ratio": [0.4, 0.5], "volume_mult": [1.0, 2.0],
      "trend_ema": [50, 200]},
     {**ALL_IN, "stop_loss_pct": [0.003, 0.006], "take_profit_pct": [0.006, 0.012], "max_hold_bars": [30, 120],
      "max_daily_loss_pct": [0.02]}),
]


def fmt_params(p: dict) -> str:
    skip = {"risk_per_trade", "max_position_pct", "max_daily_loss_pct", "allow_short"}
    return ", ".join(f"{k}={v}" for k, v in p.items() if k not in skip and v is not None)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", help="write a markdown table here too")
    ap.add_argument("--only", help="run only studies for this timeframe (e.g. 1h)")
    ap.add_argument("--short", action="store_true",
                    help="allow short positions (perpetual futures) with real OKX funding rates")
    args = ap.parse_args()

    second = "Test, shorts pay 0.01%/8h" if args.short else "Test @ spot fees"
    header = (f"| TF | Strategy | Coin | Combos | Train ret | **Test ret** | {second} | Top-5 test median "
              "| Test buy&hold | Test trades (L/S) | Win | PF | Best params (chosen on train only) |\n"
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    lines = [header]
    print(header, flush=True)
    for tf, strat, sgrid, rgrid in STUDIES:
        if args.only and tf != args.only:
            continue
        for sym in SYMBOLS:
            path = Path(args.data) / f"{sym}_{tf}.csv"
            if not path.exists():
                print(f"skip {path} (not downloaded)", file=sys.stderr)
                continue
            bars = load_csv(path)
            t = time.time()
            costs, stress_costs = FUTURES, SPOT
            if args.short:
                rgrid = {**rgrid, "allow_short": [True]}
                fpath = Path(args.data) / f"{sym}_funding.csv"
                # real rates where recorded; 0 elsewhere so training isn't biased by an assumed rate
                funding = load_funding_csv(fpath, 0.0) if fpath.exists() else FundingSchedule()
                costs = dataclasses.replace(FUTURES, funding=funding)
                stress_costs = dataclasses.replace(FUTURES, funding=FundingSchedule(fallback=-0.0001))
            r = walk_forward(bars, strat, sgrid, rgrid, costs)
            cut = int(len(bars) * 2 / 3)
            s, rk = {k: v for k, v in r.best_params.items() if k in sgrid}, \
                    {k: v for k, v in r.best_params.items() if k not in sgrid}
            spot = backtest(bars[cut:], strat, s, rk, stress_costs)
            row = (f"| {tf} | {strat} | {sym[:-4]} | {r.combos} | {r.train.total_return:+.1%} | "
                   f"**{r.test.total_return:+.1%}** | {spot.total_return:+.1%} | {r.top_k_test_median:+.1%} | "
                   f"{r.test_buy_hold:+.1%} | {r.test.num_trades} ({r.test.long_trades}/{r.test.short_trades}) | "
                   f"{r.test.win_rate:.0%} | "
                   f"{r.test.profit_factor:.2f} | {fmt_params(r.best_params)} |")
            lines.append(row)
            print(row, f"  ({time.time() - t:.0f}s)", flush=True)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
