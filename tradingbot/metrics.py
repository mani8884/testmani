"""Performance statistics for an equity curve."""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta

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
    avg_trade_pnl: float = 0.0
    profit_factor: float = 0.0
    total_fees: float = 0.0
    trades_per_day: float = 0.0
    long_trades: int = 0
    short_trades: int = 0

    def __str__(self) -> str:
        return (
            f"Start equity : {self.start_equity:,.2f}\n"
            f"End equity   : {self.end_equity:,.2f}\n"
            f"Total return : {self.total_return:+.2%}\n"
            f"Max drawdown : {self.max_drawdown:.2%}\n"
            f"Sharpe (ann.): {self.sharpe:.2f}\n"
            f"Round trips  : {self.num_trades}\n"
            f"Win rate     : {self.win_rate:.1%}\n"
            f"Avg trade PnL: {self.avg_trade_pnl:,.4f}\n"
            f"Profit factor: {self.profit_factor:.2f}\n"
            f"Fees paid    : {self.total_fees:,.2f}\n"
            f"Trades / day : {self.trades_per_day:.1f}"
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
    """PnL (incl. fees) of each flat -> position -> flat round trip, long or short."""
    pnls, cash_flow, qty = [], 0.0, 0.0
    for f in fills:
        signed = f.order.quantity if f.order.side is Side.BUY else -f.order.quantity
        cash_flow += -signed * f.price - f.fee
        qty += signed
        if abs(qty) <= 1e-9:
            pnls.append(cash_flow)
            cash_flow, qty = 0.0, 0.0
    return pnls


def trade_directions(fills: list[Fill]) -> tuple[int, int]:
    """(long, short) count of round trips, by the side of each opening fill."""
    longs = shorts = 0
    qty = 0.0
    for f in fills:
        if abs(qty) <= 1e-9:
            if f.order.side is Side.BUY:
                longs += 1
            else:
                shorts += 1
        qty += f.order.quantity if f.order.side is Side.BUY else -f.order.quantity
    return longs, shorts


def build_report(equity_curve: list[tuple[datetime, float]], fills: list[Fill], starting_cash: float,
                 periods_per_year: int = 252) -> Report:
    values = [starting_cash] + [v for _, v in equity_curve]
    pnls = round_trip_pnls(fills)
    gross_win = sum(p for p in pnls if p > 0)
    gross_loss = -sum(p for p in pnls if p < 0)
    days = len({ts.date() for ts, _ in equity_curve}) or 1
    return Report(
        start_equity=starting_cash,
        end_equity=values[-1],
        total_return=values[-1] / starting_cash - 1,
        max_drawdown=max_drawdown(values),
        sharpe=sharpe(values, periods_per_year),
        num_trades=len(pnls),
        win_rate=(sum(p > 0 for p in pnls) / len(pnls)) if pnls else 0.0,
        avg_trade_pnl=(sum(pnls) / len(pnls)) if pnls else 0.0,
        profit_factor=(gross_win / gross_loss) if gross_loss else (math.inf if gross_win else 0.0),
        total_fees=sum(f.fee for f in fills),
        trades_per_day=len(pnls) / days,
        long_trades=trade_directions(fills)[0],
        short_trades=trade_directions(fills)[1],
    )


def periods_per_year(interval: timedelta, trading_seconds_per_year: float = 365 * 24 * 3600) -> int:
    """Bars per year for a given bar spacing. Default assumes a 24/7 market (crypto)."""
    secs = interval.total_seconds()
    return max(1, round(trading_seconds_per_year / secs)) if secs > 0 else 252
