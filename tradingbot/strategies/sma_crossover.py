from __future__ import annotations

from collections import deque

from tradingbot.models import Bar, Signal
from tradingbot.strategies.base import Strategy


class SMACrossover(Strategy):
    """Buy when the fast SMA crosses above the slow SMA; sell on the reverse cross.

    With shorting enabled the bot is always in the market: the down-cross flips to short.
    """

    def __init__(self, fast: int = 10, slow: int = 30):
        if fast <= 0 or slow <= 0 or fast >= slow:
            raise ValueError("require 0 < fast < slow")
        self.fast = fast
        self.slow = slow
        self._closes: deque[float] = deque(maxlen=slow)
        self._prev_diff: float | None = None

    def on_bar(self, bar: Bar) -> Signal:
        self._closes.append(bar.close)
        if len(self._closes) < self.slow:
            return Signal.HOLD
        closes = list(self._closes)
        fast_sma = sum(closes[-self.fast:]) / self.fast
        slow_sma = sum(closes) / self.slow
        diff = fast_sma - slow_sma
        prev, self._prev_diff = self._prev_diff, diff
        if prev is None:
            return Signal.HOLD
        if prev <= 0 < diff:
            return Signal.BUY
        if prev >= 0 > diff:
            return Signal.SHORT if self.allow_short else Signal.SELL
        return Signal.HOLD
