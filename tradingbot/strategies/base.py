from __future__ import annotations

from abc import ABC, abstractmethod

from tradingbot.models import Bar, Signal


class Strategy(ABC):
    """A strategy sees one bar at a time and emits a signal.

    It must only use data from bars it has already seen (no look-ahead).
    """

    @abstractmethod
    def on_bar(self, bar: Bar) -> Signal: ...
