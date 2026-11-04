import unittest
from datetime import datetime, timedelta
from pathlib import Path

from tradingbot.broker.paper import InsufficientFunds, PaperBroker
from tradingbot.config import load_config
from tradingbot.data import load_csv, synthetic_bars
from tradingbot.engine import Engine
from tradingbot.metrics import build_report, max_drawdown, round_trip_pnls
from tradingbot.models import Bar, Order, Side, Signal
from tradingbot.risk import RiskManager
from tradingbot.strategies import SMACrossover, build_strategy

ROOT = Path(__file__).resolve().parent.parent


def bars_from_closes(closes):
    t0 = datetime(2024, 1, 1)
    return [Bar(t0 + timedelta(days=i), c, c, c, c) for i, c in enumerate(closes)]


class TestStrategy(unittest.TestCase):
    def test_crossover_signals(self):
        s = SMACrossover(fast=2, slow=3)
        closes = [10, 9, 8, 7, 9, 12, 13, 10, 6, 5]
        signals = [s.on_bar(b) for b in bars_from_closes(closes)]
        self.assertIn(Signal.BUY, signals)
        self.assertIn(Signal.SELL, signals)
        self.assertLess(signals.index(Signal.BUY), signals.index(Signal.SELL))

    def test_invalid_params(self):
        with self.assertRaises(ValueError):
            SMACrossover(fast=30, slow=10)
        with self.assertRaises(ValueError):
            build_strategy("nope")


class TestPaperBroker(unittest.TestCase):
    def test_buy_sell_with_fees(self):
        b = PaperBroker(1000, fee_rate=0.01)
        b.submit(Order("X", Side.BUY, 5), 100, datetime(2024, 1, 1))
        self.assertAlmostEqual(b.cash(), 1000 - 500 - 5)
        self.assertAlmostEqual(b.position("X").avg_price, 100)
        b.submit(Order("X", Side.SELL, 5), 110, datetime(2024, 1, 2))
        self.assertAlmostEqual(b.cash(), 495 + 550 - 5.5)
        self.assertFalse(b.position("X").is_open)

    def test_rejects_overspend_and_shorting(self):
        b = PaperBroker(100)
        with self.assertRaises(InsufficientFunds):
            b.submit(Order("X", Side.BUY, 10), 100, datetime(2024, 1, 1))
        with self.assertRaises(ValueError):
            b.submit(Order("X", Side.SELL, 1), 100, datetime(2024, 1, 1))


class TestRisk(unittest.TestCase):
    def test_sizing_respects_caps(self):
        r = RiskManager(risk_per_trade=0.5, max_position_pct=0.2, stop_loss_pct=0.05)
        qty = r.size_entry(equity=1000, cash=1000, price=10, fee_rate=0.0)
        self.assertAlmostEqual(qty, 20)  # capped at 20% of equity

    def test_invalid(self):
        with self.assertRaises(ValueError):
            RiskManager(risk_per_trade=0)


class TestEngine(unittest.TestCase):
    def test_no_lookahead_executes_next_open(self):
        closes = [10, 9, 8, 7, 9, 12, 13, 14]
        bars = bars_from_closes(closes)
        broker = PaperBroker(1000, 0.0)
        eng = Engine("X", SMACrossover(2, 3), broker, RiskManager(1.0, 1.0, 0.5))
        res = eng.run(bars)
        first = res.fills[0]
        signal_idx = next(i for i, b in enumerate(bars) if b.timestamp < first.timestamp and
                          bars[i + 1].timestamp == first.timestamp)
        self.assertEqual(first.timestamp, bars[signal_idx + 1].timestamp)
        self.assertEqual(first.price, bars[signal_idx + 1].open)

    def test_stop_loss_triggers(self):
        t0 = datetime(2024, 1, 1)
        closes = [10, 9, 8, 7, 9, 12]
        bars = bars_from_closes(closes) + [Bar(t0 + timedelta(days=6), 12, 12, 5, 6)]
        broker = PaperBroker(1000, 0.0)
        res = Engine("X", SMACrossover(2, 3), broker, RiskManager(1.0, 1.0, 0.1)).run(bars)
        self.assertEqual(res.fills[-1].order.side, Side.SELL)
        self.assertFalse(broker.position("X").is_open)

    def test_full_backtest_runs(self):
        bars = synthetic_bars(300, seed=1)
        broker = PaperBroker(10_000, 0.001)
        res = Engine("X", SMACrossover(5, 20), broker, RiskManager(0.1, 0.5, 0.05), 0.001).run(bars)
        report = build_report(res.equity_curve, res.fills, 10_000)
        self.assertEqual(len(res.equity_curve), 300)
        self.assertGreater(report.num_trades, 0)
        self.assertGreater(report.end_equity, 0)


class TestMetricsAndIO(unittest.TestCase):
    def test_max_drawdown(self):
        self.assertAlmostEqual(max_drawdown([100, 120, 90, 130]), 0.25)

    def test_round_trip(self):
        b = PaperBroker(1000, 0.0)
        b.submit(Order("X", Side.BUY, 1), 100, datetime(2024, 1, 1))
        b.submit(Order("X", Side.SELL, 1), 90, datetime(2024, 1, 2))
        self.assertEqual(round_trip_pnls(b.fills), [-10])

    def test_sample_csv_and_config(self):
        bars = load_csv(ROOT / "data" / "sample.csv")
        self.assertGreater(len(bars), 30)
        cfg = load_config(ROOT / "config.example.toml")
        self.assertEqual(cfg.strategy_params, {"fast": 10, "slow": 30})


if __name__ == "__main__":
    unittest.main()
