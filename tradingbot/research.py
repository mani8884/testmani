"""Out-of-sample parameter search: tune on the first part of the data, judge on the rest.

Picking the best of many parameter sets on the same data you report on makes almost
any strategy look good. ``walk_forward`` avoids that: it ranks every combination on
the training slice only, then reports how the chosen settings did on a later test
slice that played no part in choosing them.
"""
from __future__ import annotations

import itertools
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass

from tradingbot.broker.paper import PaperBroker
from tradingbot.data import bar_interval
from tradingbot.engine import Engine
from tradingbot.funding import FundingSchedule
from tradingbot.metrics import Report, build_report, periods_per_year
from tradingbot.models import Bar
from tradingbot.risk import RiskManager
from tradingbot.strategies import build_strategy


@dataclass(frozen=True)
class Costs:
    fee_rate: float = 0.0005     # per fill
    spread_bps: float = 0.2
    slippage_bps: float = 0.5
    funding: FundingSchedule | None = None   # perpetual funding; None = no funding payments


@dataclass
class WalkForwardResult:
    strategy: str
    best_params: dict
    train: Report
    test: Report
    test_buy_hold: float
    combos: int
    profitable_train_combos: int
    top_k_test_median: float     # median test return of the k best training combos


def expand_grid(grid: dict[str, list]) -> list[dict]:
    keys = list(grid)
    return [dict(zip(keys, values)) for values in itertools.product(*(grid[k] for k in keys))]


def backtest(bars: list[Bar], strategy: str, strategy_params: dict, risk_params: dict,
             costs: Costs, starting_cash: float = 10_000.0) -> Report:
    risk = RiskManager(**risk_params)
    broker = PaperBroker(starting_cash, costs.fee_rate, costs.spread_bps, costs.slippage_bps, risk.allow_short)
    engine = Engine("X", build_strategy(strategy, **strategy_params), broker, risk, costs.fee_rate, costs.funding)
    result = engine.run(bars)
    return build_report(result.equity_curve, result.fills, starting_cash, periods_per_year(bar_interval(bars)))


def _run(args) -> Report:
    return backtest(*args)


def walk_forward(bars: list[Bar], strategy: str, strategy_grid: dict[str, list], risk_grid: dict[str, list],
                 costs: Costs = Costs(), train_frac: float = 2 / 3, min_trades: int = 10,
                 top_k: int = 5, workers: int | None = None) -> WalkForwardResult:
    """Rank all parameter combinations on the training slice by return, then test the winner.

    Combinations with fewer than ``min_trades`` training trades are ranked last, since a
    handful of lucky trades says little.
    """
    cut = int(len(bars) * train_frac)
    train, test = bars[:cut], bars[cut:]
    combos = [(s, r) for s in expand_grid(strategy_grid) for r in expand_grid(risk_grid)]
    with ProcessPoolExecutor(workers) as pool:
        train_reports = list(pool.map(_run, [(train, strategy, s, r, costs) for s, r in combos], chunksize=4))
        ranked = sorted(range(len(combos)), key=lambda i: (train_reports[i].num_trades >= min_trades,
                                                           train_reports[i].total_return), reverse=True)
        top = ranked[:top_k]
        test_reports = list(pool.map(_run, [(test, strategy, *combos[i], costs) for i in top]))
    best = top[0]
    top_rets = sorted(r.total_return for r in test_reports)
    return WalkForwardResult(
        strategy=strategy,
        best_params={**combos[best][0], **combos[best][1]},
        train=train_reports[best],
        test=test_reports[0],
        test_buy_hold=test[-1].close / test[0].open - 1,
        combos=len(combos),
        profitable_train_combos=sum(r.total_return > 0 for r in train_reports),
        top_k_test_median=top_rets[len(top_rets) // 2],
    )
