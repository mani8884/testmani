from __future__ import annotations

from abc import ABC, abstractmethod

from tradingbot.models import Bar, Signal


class Strategy(ABC):
    """A strategy sees one bar at a time and emits a signal.

    It must only use data from bars it has already seen (no look-ahead).

    ``allow_short`` is set by the engine from the risk settings. When it is False a
    strategy must not emit SHORT or COVER, so long-only behaviour is unchanged.
    """

    allow_short: bool = False

    @abstractmethod
    def on_bar(self, bar: Bar) -> Signal: ...
