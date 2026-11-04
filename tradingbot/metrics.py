"""Performance statistics for an equity curve."""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime

from tradingbot.models import Fill, Side


@dataclass
class Report:
    start_equity: float
    end_equity: float
    total_return: float
    max_drawdown: float
    sharpe: float
    num_trades: int
    win_rate: float

    def __str__(self) -> str:
        return (
            f"Start equity : {self.start_equity:,.2f}\n"
            f"End equity   : {self.end_equity:,.2f}\n"
            f"Total return : {self.total_return:+.2%}\n"
            f"Max drawdown : {self.max_drawdown:.2%}\n"
            f"Sharpe (ann.): {self.sharpe:.2f}\n"
            f"Round trips  : {self.num_trades}\n"
            f"Win rate     : {self.win_rate:.1%}"
        )


def max_drawdown(values: list[float]) -> float:
    peak, mdd = -math.inf, 0.0
    for v in values:
        peak = max(peak, v)
        if peak > 0:
            mdd = max(mdd, (peak - v) / peak)
    return mdd


def sharpe(values: list[float], periods_per_year: int = 252) -> float:
    rets = [b / a - 1 for a, b in zip(values, values[1:]) if a > 0]
    if len(rets) < 2:
        return 0.0
    mean = sum(rets) / len(rets)
    var = sum((r - mean) ** 2 for r in rets) / (len(rets) - 1)
    sd = math.sqrt(var)
    return 0.0 if sd == 0 else mean / sd * math.sqrt(periods_per_year)


def round_trip_pnls(fills: list[Fill]) -> list[float]:
    """PnL (incl. fees) of each buy->flat round trip."""
    pnls, cost, qty = [], 0.0, 0.0
    for f in fills:
        if f.order.side is Side.BUY:
            cost += f.order.quantity * f.price + f.fee
            qty += f.order.quantity
        else:
            proceeds = f.order.quantity * f.price - f.fee
            portion = cost * (f.order.quantity / qty) if qty else 0.0
            pnls.append(proceeds - portion)
            cost -= portion
            qty -= f.order.quantity
    return pnls


def build_report(equity_curve: list[tuple[datetime, float]], fills: list[Fill], starting_cash: float,
                 periods_per_year: int = 252) -> Report:
    values = [starting_cash] + [v for _, v in equity_curve]
    pnls = round_trip_pnls(fills)
    return Report(
        start_equity=starting_cash,
        end_equity=values[-1],
        total_return=values[-1] / starting_cash - 1,
        max_drawdown=max_drawdown(values),
        sharpe=sharpe(values, periods_per_year),
        num_trades=len(pnls),
        win_rate=(sum(p > 0 for p in pnls) / len(pnls)) if pnls else 0.0,
    )
