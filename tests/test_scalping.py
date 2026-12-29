import unittest
from datetime import datetime, timedelta
from pathlib import Path

from tradingbot.broker.paper import PaperBroker
from tradingbot.config import load_config
from tradingbot.data import bar_interval, synthetic_bars
from tradingbot.engine import Engine
from tradingbot.metrics import periods_per_year
from tradingbot.models import Bar, Order, Side, Signal
from tradingbot.risk import RiskManager
from tradingbot.strategies import EMARSIScalp, build_strategy
from tradingbot.strategies.base import Strategy

ROOT = Path(__file__).resolve().parent.parent
T0 = datetime(2024, 1, 1, 9, 30)


class Scripted(Strategy):
    """Emits a fixed sequence of signals, then HOLD."""

    def __init__(self, signals):
        self.signals = list(signals)

    def on_bar(self, bar):
        return self.signals.pop(0) if self.signals else Signal.HOLD


def minute_bars(ohlc, start=T0):
    return [Bar(start + timedelta(minutes=i), *row) for i, row in enumerate(ohlc)]


def flat(price, n):
    return [(price, price, price, price)] * n


class TestCosts(unittest.TestCase):
    def test_spread_and_slippage_worsen_both_sides(self):
        b = PaperBroker(10_000, fee_rate=0.0, spread_bps=10, slippage_bps=5)  # 10 bps per side
        buy = b.submit(Order("X", Side.BUY, 1), 100, T0)
        sell = b.submit(Order("X", Side.SELL, 1), 100, T0)
        self.assertAlmostEqual(buy.price, 100.10)
        self.assertAlmostEqual(sell.price, 99.90)
        self.assertAlmostEqual(b.cash(), 10_000 - 0.20)

    def test_entry_sizing_never_overspends_with_costs(self):
        broker = PaperBroker(1000, fee_rate=0.001, spread_bps=20, slippage_bps=10)
        risk = RiskManager(1.0, 1.0, 0.5)
        bars = minute_bars(flat(100, 3))
        res = Engine("X", Scripted([Signal.BUY]), broker, risk, 0.001).run(bars)
        self.assertEqual(len(res.fills), 1)
        self.assertGreaterEqual(broker.cash(), 0)


class TestScalpExits(unittest.TestCase):
    def run_engine(self, ohlc, risk, signals=(Signal.BUY,)):
        broker = PaperBroker(1000, 0.0)
        res = Engine("X", Scripted(signals), broker, risk).run(minute_bars(ohlc))
        return broker, res

    def test_take_profit(self):
        risk = RiskManager(1.0, 1.0, stop_loss_pct=0.01, take_profit_pct=0.005)
        broker, res = self.run_engine([(100,) * 4, (100, 100.6, 99.9, 100.4)], risk)
        self.assertEqual(res.exit_reasons, {"target": 1})
        self.assertAlmostEqual(res.fills[-1].price, 100.5)

    def test_stop_wins_when_both_touched(self):
        risk = RiskManager(1.0, 1.0, stop_loss_pct=0.005, take_profit_pct=0.005)
        _, res = self.run_engine([(100,) * 4, (100, 101, 99, 100)], risk)
        self.assertEqual(res.exit_reasons, {"stop": 1})

    def test_time_stop(self):
        risk = RiskManager(1.0, 1.0, 0.5, max_hold_bars=3)
        _, res = self.run_engine(flat(100, 10), risk)
        self.assertEqual(res.exit_reasons, {"time": 1})
        # entered on bar 1, held bars 1..3, exited at bar 3's close
        self.assertEqual(res.fills[-1].timestamp, T0 + timedelta(minutes=3))

    def test_max_trades_per_day(self):
        risk = RiskManager(1.0, 1.0, 0.5, max_hold_bars=1, max_trades_per_day=2)
        _, res = self.run_engine(flat(100, 10), risk, signals=[Signal.BUY] * 10)
        self.assertEqual(sum(f.order.side is Side.BUY for f in res.fills), 2)

    def test_trade_count_resets_next_day(self):
        risk = RiskManager(1.0, 1.0, 0.5, max_hold_bars=1, max_trades_per_day=1)
        bars = minute_bars(flat(100, 3)) + minute_bars(flat(100, 3), start=T0 + timedelta(days=1))
        broker = PaperBroker(1000, 0.0)
        res = Engine("X", Scripted([Signal.BUY] * 6), broker, risk).run(bars)
        self.assertEqual(sum(f.order.side is Side.BUY for f in res.fills), 2)

    def test_daily_loss_halts_trading(self):
        risk = RiskManager(1.0, 1.0, stop_loss_pct=0.5, max_daily_loss_pct=0.02)
        ohlc = [(100,) * 4, (100, 100, 96, 96)] + flat(96, 5)
        broker, res = self.run_engine(ohlc, risk, signals=[Signal.BUY, Signal.HOLD] + [Signal.BUY] * 5)
        self.assertEqual(res.exit_reasons, {"daily_loss": 1})
        self.assertEqual(len(res.halted_days), 1)
        self.assertEqual(sum(f.order.side is Side.BUY for f in res.fills), 1)

    def test_invalid_risk(self):
        with self.assertRaises(ValueError):
            RiskManager(take_profit_pct=0)
        with self.assertRaises(ValueError):
            RiskManager(max_hold_bars=0)


class TestScalpStrategy(unittest.TestCase):
    def test_buys_pullback_in_uptrend_then_exits(self):
        s = EMARSIScalp(ema_period=5, rsi_period=3, oversold=30, exit_rsi=60)
        closes = [100 + i for i in range(10)] + [108.8, 108.6, 108.4, 109.5, 110.5, 111.5]
        signals = [s.on_bar(Bar(T0 + timedelta(minutes=i), c, c, c, c)) for i, c in enumerate(closes)]
        self.assertIn(Signal.BUY, signals)
        self.assertIn(Signal.SELL, signals[signals.index(Signal.BUY) + 1:])

    def test_no_buy_in_downtrend(self):
        s = EMARSIScalp(ema_period=5, rsi_period=3)
        closes = [120 - i for i in range(30)]
        signals = [s.on_bar(Bar(T0 + timedelta(minutes=i), c, c, c, c)) for i, c in enumerate(closes)]
        self.assertNotIn(Signal.BUY, signals)

    def test_invalid_params(self):
        with self.assertRaises(ValueError):
            EMARSIScalp(oversold=70, exit_rsi=60)


class TestScalpSetup(unittest.TestCase):
    def test_config_and_intraday_backtest(self):
        cfg = load_config(ROOT / "config.scalp.example.toml")
        self.assertEqual(cfg.strategy_name, "ema_rsi_scalp")
        self.assertEqual(cfg.max_hold_bars, 15)
        bars = synthetic_bars(3000, volatility=0.001, drift=0.0, interval=timedelta(minutes=1))
        self.assertEqual(bar_interval(bars), timedelta(minutes=1))
        self.assertEqual(periods_per_year(bar_interval(bars)), 525_600)
        broker = PaperBroker(cfg.starting_cash, cfg.fee_rate, cfg.spread_bps, cfg.slippage_bps)
        risk = RiskManager(cfg.risk_per_trade, cfg.max_position_pct, cfg.stop_loss_pct, cfg.take_profit_pct,
                           cfg.max_hold_bars, cfg.max_daily_loss_pct, cfg.max_trades_per_day)
        res = Engine(cfg.symbol, build_strategy(cfg.strategy_name, **cfg.strategy_params),
                     broker, risk, cfg.fee_rate).run(bars)
        self.assertGreater(len(res.fills), 0)
        self.assertFalse(broker.position(cfg.symbol).is_open and broker.cash() < 0)


if __name__ == "__main__":
    unittest.main()
