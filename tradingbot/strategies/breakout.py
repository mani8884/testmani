from __future__ import annotations

from collections import deque

from tradingbot.models import Bar, Signal
from tradingbot.strategies.base import Strategy


class Breakout(Strategy):
    """Channel (Donchian) breakout, usable on any timeframe.

    - Entry: close breaks above the highest high of the previous ``entry_period`` bars.
    - Optional filters: volume above ``volume_mult`` x its recent average, and close
      above a ``trend_ema``-period EMA. Set either to 0 to disable it.
    - Exit: close breaks below the lowest low of the previous ``exit_period`` bars.
    - With shorting enabled, the mirror image: SHORT on a break below the
      ``entry_period`` low (below the EMA if the trend filter is on), COVER on a
      break above the ``exit_period`` high.
    """

    def __init__(self, entry_period: int = 20, exit_period: int = 10,
                 volume_mult: float = 0.0, trend_ema: int = 0):
        if entry_period < 2 or exit_period < 1:
            raise ValueError("entry_period must be >= 2 and exit_period >= 1")
        if volume_mult < 0 or trend_ema < 0:
            raise ValueError("volume_mult and trend_ema must be >= 0")
        self.entry_period, self.exit_period = entry_period, exit_period
        self.volume_mult, self.trend_ema = volume_mult, trend_ema
        n = max(entry_period, exit_period)
        self._highs: deque[float] = deque(maxlen=n)
        self._lows: deque[float] = deque(maxlen=n)
        self._vols: deque[float] = deque(maxlen=entry_period)
        self._ema: float | None = None
        self._count = 0

    def on_bar(self, bar: Bar) -> Signal:
        self._count += 1
        if self.trend_ema:
            a = 2 / (self.trend_ema + 1)
            self._ema = bar.close if self._ema is None else self._ema + a * (bar.close - self._ema)

        signal = Signal.HOLD
        ready = len(self._highs) >= max(self.entry_period, self.exit_period) and self._count > self.trend_ema
        if ready:
            highs, lows = list(self._highs), list(self._lows)
            upper = max(highs[-self.entry_period:])
            lower = min(lows[-self.exit_period:])
            lower_entry = min(lows[-self.entry_period:])
            upper_exit = max(highs[-self.exit_period:])
            avg_vol = sum(self._vols) / len(self._vols)
            vol_ok = not self.volume_mult or bar.volume > self.volume_mult * avg_vol
            up_ok = not self.trend_ema or bar.close > self._ema
            down_ok = not self.trend_ema or bar.close < self._ema
            if bar.close > upper and vol_ok and up_ok:
                signal = Signal.BUY
            elif self.allow_short and bar.close < lower_entry and vol_ok and down_ok:
                signal = Signal.SHORT
            elif bar.close < lower:
                signal = Signal.SELL
            elif self.allow_short and bar.close > upper_exit:
                signal = Signal.COVER

        # update windows only after deciding, so the channel excludes the current bar
        self._highs.append(bar.high)
        self._lows.append(bar.low)
        self._vols.append(bar.volume)
        return signal
