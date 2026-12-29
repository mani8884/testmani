from __future__ import annotations

from collections import deque

from tradingbot.models import Bar, Signal
from tradingbot.strategies.base import Strategy


class EMARSIScalp(Strategy):
    """Short-term pullback scalper for intraday (e.g. 1-minute) bars.

    - Trend filter: only buy while price is above a slow EMA (trading with the trend).
    - Entry: RSI dips below ``oversold`` (a short pullback), then turns back up.
    - Exit: RSI recovers above ``exit_rsi``. Most exits are expected to come from the
      risk manager's tight take-profit / stop-loss / time stop instead.
    - With shorting enabled, the mirror image: below the EMA, SHORT when RSI pops
      above ``100 - oversold`` and turns back down; COVER when RSI falls to
      ``100 - exit_rsi``.
    """

    def __init__(self, ema_period: int = 50, rsi_period: int = 7,
                 oversold: float = 30.0, exit_rsi: float = 60.0):
        if ema_period < 2 or rsi_period < 2:
            raise ValueError("periods must be >= 2")
        if not 0 < oversold < exit_rsi < 100:
            raise ValueError("require 0 < oversold < exit_rsi < 100")
        self.ema_period, self.rsi_period = ema_period, rsi_period
        self.oversold, self.exit_rsi = oversold, exit_rsi
        self._alpha = 2 / (ema_period + 1)
        self._ema: float | None = None
        self._count = 0
        self._prev_close: float | None = None
        self._gains: deque[float] = deque(maxlen=rsi_period)
        self._losses: deque[float] = deque(maxlen=rsi_period)
        self._prev_rsi: float | None = None

    def _rsi(self) -> float | None:
        if len(self._gains) < self.rsi_period:
            return None
        avg_gain = sum(self._gains) / self.rsi_period
        avg_loss = sum(self._losses) / self.rsi_period
        if avg_loss == 0:
            return 100.0
        return 100 - 100 / (1 + avg_gain / avg_loss)

    def on_bar(self, bar: Bar) -> Signal:
        close = bar.close
        self._count += 1
        self._ema = close if self._ema is None else self._ema + self._alpha * (close - self._ema)
        if self._prev_close is not None:
            change = close - self._prev_close
            self._gains.append(max(change, 0.0))
            self._losses.append(max(-change, 0.0))
        self._prev_close = close

        rsi = self._rsi()
        prev_rsi, self._prev_rsi = self._prev_rsi, rsi
        if rsi is None or prev_rsi is None or self._count < self.ema_period:
            return Signal.HOLD
        overbought = 100 - self.oversold
        if close > self._ema and prev_rsi < self.oversold <= rsi:
            return Signal.BUY
        if self.allow_short and close < self._ema and prev_rsi > overbought >= rsi:
            return Signal.SHORT
        if rsi >= self.exit_rsi:
            return Signal.SELL
        if self.allow_short and rsi <= 100 - self.exit_rsi:
            return Signal.COVER
        return Signal.HOLD
