import unittest
from datetime import datetime, timedelta

from tradingbot.data import synthetic_bars
from tradingbot.models import Bar, Signal
from tradingbot.research import Costs, expand_grid, walk_forward
from tradingbot.strategies import Breakout, FlowImbalance, build_strategy

T0 = datetime(2024, 1, 1)


def bar(i, close, high=None, low=None, volume=1.0, buy=0.5):
    return Bar(T0 + timedelta(minutes=i), close, high or close, low or close, close, volume, buy)


class TestBreakout(unittest.TestCase):
    def test_breaks_up_then_down(self):
        s = Breakout(entry_period=3, exit_period=2)
        closes = [10, 10, 10, 11, 11.5, 11.4, 9]
        sig = [s.on_bar(bar(i, c)) for i, c in enumerate(closes)]
        self.assertEqual(sig[3], Signal.BUY)   # 11 > max(10,10,10)
        self.assertEqual(sig[6], Signal.SELL)  # 9 < min(11.5, 11.4)

    def test_channel_excludes_current_bar(self):
        s = Breakout(entry_period=2, exit_period=1)
        sig = [s.on_bar(bar(i, 10, high=10 + i)) for i in range(5)]
        self.assertNotIn(Signal.BUY, sig)  # close never above the PREVIOUS highs

    def test_volume_filter(self):
        s = Breakout(entry_period=3, exit_period=2, volume_mult=2.0)
        for i in range(3):
            s.on_bar(bar(i, 10, volume=1.0))
        self.assertEqual(s.on_bar(bar(3, 11, volume=1.5)), Signal.HOLD)
        s2 = Breakout(entry_period=3, exit_period=2, volume_mult=2.0)
        for i in range(3):
            s2.on_bar(bar(i, 10, volume=1.0))
        self.assertEqual(s2.on_bar(bar(3, 11, volume=3.0)), Signal.BUY)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            Breakout(entry_period=1)


class TestFlowImbalance(unittest.TestCase):
    def make(self):
        return FlowImbalance(window=2, entry_ratio=0.7, exit_ratio=0.4, volume_mult=1.0,
                             volume_lookback=4, trend_ema=0)

    def test_buy_on_aggressive_buying_with_volume(self):
        s = self.make()
        for i in range(4):
            self.assertEqual(s.on_bar(bar(i, 10, volume=1.0, buy=0.5)), Signal.HOLD)
        self.assertEqual(s.on_bar(bar(4, 10, volume=3.0, buy=2.7)), Signal.BUY)

    def test_sell_when_sellers_dominate(self):
        s = self.make()
        for i in range(4):
            s.on_bar(bar(i, 10, volume=1.0, buy=0.5))
        self.assertEqual(s.on_bar(bar(4, 10, volume=1.0, buy=0.1)), Signal.SELL)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            FlowImbalance(entry_ratio=0.4, exit_ratio=0.5)


class TestResearch(unittest.TestCase):
    def test_expand_grid(self):
        self.assertEqual(len(expand_grid({"a": [1, 2], "b": [3, 4, 5]})), 6)

    def test_walk_forward_uses_unseen_test_slice(self):
        bars = synthetic_bars(600, seed=3)
        r = walk_forward(bars, "breakout", {"entry_period": [10, 20], "exit_period": [5]},
                         {"stop_loss_pct": [0.05]}, Costs(0.001, 0, 0), workers=1, min_trades=1)
        self.assertEqual(r.combos, 2)
        self.assertAlmostEqual(r.test_buy_hold, bars[-1].close / bars[400].open - 1)
        self.assertIn(r.best_params["entry_period"], (10, 20))
        self.assertIsNotNone(build_strategy("flow_imbalance"))


if __name__ == "__main__":
    unittest.main()
