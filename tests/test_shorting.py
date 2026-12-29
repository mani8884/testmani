import unittest
from datetime import datetime, timedelta

from tradingbot.broker.paper import PaperBroker
from tradingbot.engine import Engine
from tradingbot.funding import FundingSchedule
from tradingbot.metrics import round_trip_pnls
from tradingbot.models import Bar, Order, Position, Side, Signal
from tradingbot.risk import RiskManager
from tradingbot.strategies import Breakout, EMARSIScalp, FlowImbalance, SMACrossover
from tradingbot.strategies.base import Strategy

T0 = datetime(2024, 1, 1)


class Scripted(Strategy):
    def __init__(self, signals):
        self.signals = list(signals)

    def on_bar(self, bar):
        return self.signals.pop(0) if self.signals else Signal.HOLD


def bars(ohlc, step=timedelta(hours=1)):
    return [Bar(T0 + i * step, *row) for i, row in enumerate(ohlc)]


def flat(p, n):
    return [(p, p, p, p)] * n


def engine(signals, risk_kwargs=None, cash=1000, funding=None, fee=0.0):
    risk = RiskManager(**{"risk_per_trade": 1.0, "max_position_pct": 1.0, "stop_loss_pct": 0.5,
                          "allow_short": True, **(risk_kwargs or {})})
    broker = PaperBroker(cash, fee, allow_short=risk.allow_short)
    return Engine("X", Scripted(signals), broker, risk, fee, funding), broker


class TestShortBroker(unittest.TestCase):
    def test_short_profit_when_price_falls(self):
        b = PaperBroker(1000, 0.0, allow_short=True)
        b.submit(Order("X", Side.SELL, 5), 100, T0)
        self.assertTrue(b.position("X").is_short)
        self.assertAlmostEqual(b.equity({"X": 100}), 1000)
        self.assertAlmostEqual(b.equity({"X": 90}), 1050)
        b.submit(Order("X", Side.BUY, 5), 90, T0)
        self.assertFalse(b.position("X").is_open)
        self.assertAlmostEqual(b.cash(), 1050)

    def test_short_fees_and_spread(self):
        b = PaperBroker(1000, fee_rate=0.01, spread_bps=20, allow_short=True)  # 10 bps per side
        sell = b.submit(Order("X", Side.SELL, 1), 100, T0)
        self.assertAlmostEqual(sell.price, 99.9)
        cover = b.submit(Order("X", Side.BUY, 1), 100, T0)
        self.assertAlmostEqual(cover.price, 100.1)
        self.assertAlmostEqual(b.cash(), 1000 - 0.2 - 0.999 - 1.001)

    def test_shorting_disabled_by_default(self):
        with self.assertRaises(ValueError):
            PaperBroker(1000).submit(Order("X", Side.SELL, 1), 100, T0)

    def test_cannot_flip_in_one_order(self):
        b = PaperBroker(1000, 0.0, allow_short=True)
        b.submit(Order("X", Side.SELL, 1), 100, T0)
        with self.assertRaises(ValueError):
            b.submit(Order("X", Side.BUY, 2), 100, T0)

    def test_funding_direction(self):
        b = PaperBroker(1000, 0.0, allow_short=True)
        b.submit(Order("X", Side.SELL, 1), 100, T0)
        b.apply_funding("X", 100, 0.001)   # positive rate: shorts receive
        self.assertAlmostEqual(b.cash(), 1100.1)
        b.apply_funding("X", 100, -0.001)  # negative rate: shorts pay
        self.assertAlmostEqual(b.cash(), 1100.0)

    def test_round_trip_pnl_short(self):
        b = PaperBroker(1000, 0.0, allow_short=True)
        b.submit(Order("X", Side.SELL, 2), 100, T0)
        b.submit(Order("X", Side.BUY, 2), 95, T0)
        b.submit(Order("X", Side.BUY, 1), 95, T0)
        b.submit(Order("X", Side.SELL, 1), 97, T0)
        self.assertEqual([round(p, 9) for p in round_trip_pnls(b.fills)], [10, 2])


class TestShortRisk(unittest.TestCase):
    def test_mirrored_levels(self):
        r = RiskManager(stop_loss_pct=0.02, take_profit_pct=0.04)
        short = Position("X", -1, 100)
        self.assertAlmostEqual(r.stop_price(short), 102)
        self.assertAlmostEqual(r.target_price(short), 96)
        self.assertTrue(r.stop_hit(short, low=99, high=102.5))
        self.assertFalse(r.stop_hit(short, low=95, high=101))
        self.assertTrue(r.target_hit(short, high=101, low=95.5))


class TestShortEngine(unittest.TestCase):
    def test_short_entry_and_stop(self):
        eng, broker = engine([Signal.SHORT], {"stop_loss_pct": 0.02})
        res = eng.run(bars([(100,) * 4, (100, 103, 99, 101)]))
        self.assertEqual(res.short_entries, 1)
        self.assertEqual(res.exit_reasons, {"stop": 1})
        self.assertAlmostEqual(res.fills[-1].price, 102)
        self.assertAlmostEqual(broker.cash(), 1000 - 20)

    def test_short_gap_up_fills_at_open(self):
        eng, _ = engine([Signal.SHORT], {"stop_loss_pct": 0.02})
        res = eng.run(bars([(100,) * 4, (100,) * 4, (110, 111, 109, 110)]))
        self.assertAlmostEqual(res.fills[-1].price, 110)

    def test_short_target(self):
        eng, _ = engine([Signal.SHORT], {"take_profit_pct": 0.03})
        res = eng.run(bars([(100,) * 4, (100, 100.5, 96, 97)]))
        self.assertEqual(res.exit_reasons, {"target": 1})
        self.assertAlmostEqual(res.fills[-1].price, 97)

    def test_reversal_long_to_short_to_long(self):
        eng, broker = engine([Signal.BUY, Signal.SHORT, Signal.BUY])
        res = eng.run(bars(flat(100, 5)))
        sides = [f.order.side for f in res.fills]
        self.assertEqual(sides, [Side.BUY, Side.SELL, Side.SELL, Side.BUY, Side.BUY])
        self.assertEqual((res.long_entries, res.short_entries), (2, 1))
        self.assertTrue(broker.position("X").is_long)

    def test_cover_and_sell_only_close_matching_side(self):
        eng, broker = engine([Signal.SHORT, Signal.SELL, Signal.COVER])
        res = eng.run(bars(flat(100, 5)))
        self.assertEqual(len(res.fills), 2)  # SELL ignored while short; COVER closes it
        self.assertFalse(broker.position("X").is_open)

    def test_short_signal_only_exits_when_shorting_disabled(self):
        risk = RiskManager(1.0, 1.0, 0.5)
        broker = PaperBroker(1000, 0.0)
        res = Engine("X", Scripted([Signal.BUY, Signal.SHORT]), broker, risk).run(bars(flat(100, 4)))
        self.assertEqual([f.order.side for f in res.fills], [Side.BUY, Side.SELL])
        self.assertFalse(broker.position("X").is_open)

    def test_requires_broker_permission(self):
        with self.assertRaises(ValueError):
            Engine("X", Scripted([]), PaperBroker(1000), RiskManager(allow_short=True))

    def test_funding_charged_every_8h(self):
        funding = FundingSchedule(fallback=-0.001)  # shorts pay 0.1% per 8h
        eng, broker = engine([Signal.SHORT], funding=funding)
        res = eng.run(bars(flat(100, 26)))  # entry at 01:00, held until 01:00 next day
        self.assertAlmostEqual(res.funding_paid, 3 * 10 * 100 * 0.001)  # positive = paid
        self.assertAlmostEqual(broker.equity({"X": 100}), 1000 - 3.0)

    def test_funding_schedule_events(self):
        f = FundingSchedule({datetime(2024, 1, 1, 8): 0.5}, fallback=0.1)
        ev = f.events_between(datetime(2024, 1, 1, 0), datetime(2024, 1, 1, 16))
        self.assertEqual(ev, [(datetime(2024, 1, 1, 8), 0.5), (datetime(2024, 1, 1, 16), 0.1)])
        self.assertEqual(f.events_between(datetime(2024, 1, 1, 9), datetime(2024, 1, 1, 15)), [])


class TestShortStrategies(unittest.TestCase):
    def feed(self, strat, closes, **kw):
        strat.allow_short = True
        return [strat.on_bar(Bar(T0 + timedelta(minutes=i), c, c, c, c, **kw)) for i, c in enumerate(closes)]

    def test_breakout_short_and_cover(self):
        sig = self.feed(Breakout(entry_period=3, exit_period=2), [10, 10, 10, 9, 8.5, 8.6, 11])
        self.assertEqual(sig[3], Signal.SHORT)
        self.assertEqual(sig[6], Signal.BUY)  # breaks above the 3-bar high too: reverse to long

    def test_breakout_long_only_never_shorts(self):
        s = Breakout(entry_period=3, exit_period=2)
        sig = [s.on_bar(Bar(T0 + timedelta(minutes=i), c, c, c, c)) for i, c in enumerate([10, 10, 10, 9, 8])]
        self.assertNotIn(Signal.SHORT, sig)

    def test_sma_flips_to_short(self):
        sig = self.feed(SMACrossover(2, 3), [10, 11, 12, 13, 14, 10, 8, 6])
        self.assertIn(Signal.SHORT, sig)
        self.assertNotIn(Signal.SELL, sig)

    def test_rsi_short_in_downtrend(self):
        closes = [120 - i for i in range(10)] + [111.2, 111.4, 111.6, 110.5, 109.5, 108.5]
        sig = self.feed(EMARSIScalp(ema_period=5, rsi_period=3, oversold=30, exit_rsi=60), closes)
        self.assertIn(Signal.SHORT, sig)
        self.assertIn(Signal.COVER, sig[sig.index(Signal.SHORT) + 1:])

    def test_flow_short_on_aggressive_selling(self):
        s = FlowImbalance(window=2, entry_ratio=0.7, exit_ratio=0.4, volume_mult=1.0, volume_lookback=4, trend_ema=0)
        s.allow_short = True
        for i in range(4):
            s.on_bar(Bar(T0 + timedelta(minutes=i), 10, 10, 10, 10, 1.0, 0.5))
        self.assertEqual(s.on_bar(Bar(T0 + timedelta(minutes=4), 10, 10, 10, 10, 3.0, 0.3)), Signal.SHORT)



class TestFuturesConfig(unittest.TestCase):
    def test_loads(self):
        from pathlib import Path
        from tradingbot.config import load_config
        cfg = load_config(Path(__file__).resolve().parent.parent / "config.futures.example.toml")
        self.assertTrue(cfg.allow_short)
        self.assertEqual(cfg.funding_csv, "data/BTCUSDT_funding.csv")
        self.assertEqual(cfg.strategy_params["ema_period"], 200)


if __name__ == "__main__":
    unittest.main()
