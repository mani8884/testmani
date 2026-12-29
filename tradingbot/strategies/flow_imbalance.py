from __future__ import annotations

from collections import deque

from tradingbot.models import Bar, Signal
from tradingbot.strategies.base import Strategy


class FlowImbalance(Strategy):
    """Trade-flow imbalance scalper for 1-minute bars.

    Uses each bar's taker-buy volume (aggressive buyers lifting the ask), which
    Binance includes in its candles. This is the closest backtestable stand-in for
    order-book imbalance, which needs historical order-book data.

    - Entry: over the last ``window`` bars, aggressive buyers make up at least
      ``entry_ratio`` of volume, that volume is above ``volume_mult`` x the
      ``volume_lookback`` average, and close is above a ``trend_ema`` EMA.
    - Exit: the buy ratio falls to ``exit_ratio`` or below.
    - With shorting enabled, the mirror image: SHORT when aggressive sellers make up
      ``entry_ratio`` of heavy volume below the EMA; COVER when the buy ratio rises
      to ``1 - exit_ratio``.
    """

    def __init__(self, window: int = 5, entry_ratio: float = 0.6, exit_ratio: float = 0.5,
                 volume_mult: float = 1.0, volume_lookback: int = 60, trend_ema: int = 50):
        if window < 1 or volume_lookback < window:
            raise ValueError("require window >= 1 and volume_lookback >= window")
        if not 0 <= exit_ratio < entry_ratio <= 1:
            raise ValueError("require 0 <= exit_ratio < entry_ratio <= 1")
        self.window, self.entry_ratio, self.exit_ratio = window, entry_ratio, exit_ratio
        self.volume_mult, self.volume_lookback, self.trend_ema = volume_mult, volume_lookback, trend_ema
        self._vol: deque[float] = deque(maxlen=volume_lookback)
        self._buy: deque[float] = deque(maxlen=window)
        self._ema: float | None = None
        self._count = 0

    def on_bar(self, bar: Bar) -> Signal:
        self._count += 1
        self._vol.append(bar.volume)
        self._buy.append(bar.taker_buy_volume)
        if self.trend_ema:
            a = 2 / (self.trend_ema + 1)
            self._ema = bar.close if self._ema is None else self._ema + a * (bar.close - self._ema)
        if len(self._vol) < self.volume_lookback or self._count <= self.trend_ema:
            return Signal.HOLD

        vols = list(self._vol)
        recent = sum(vols[-self.window:])
        if recent <= 0:
            return Signal.HOLD
        ratio = sum(self._buy) / recent
        avg_window_vol = sum(vols) / len(vols) * self.window
        heavy = recent > self.volume_mult * avg_window_vol
        up_ok = not self.trend_ema or bar.close > self._ema
        down_ok = not self.trend_ema or bar.close < self._ema
        if ratio >= self.entry_ratio and heavy and up_ok:
            return Signal.BUY
        if self.allow_short and 1 - ratio >= self.entry_ratio and heavy and down_ok:
            return Signal.SHORT
        if ratio <= self.exit_ratio:
            return Signal.SELL
        if self.allow_short and ratio >= 1 - self.exit_ratio:
            return Signal.COVER
        return Signal.HOLD
