import tempfile
import unittest
from pathlib import Path

from tradingbot.data import load_csv
from tradingbot.download import write_csv


class TestDownloadFormat(unittest.TestCase):
    def test_binance_rows_round_trip_to_bars(self):
        # Binance kline rows: [open_time_ms, open, high, low, close, volume, ...]
        rows = [[1735689600000, "100.0", "101.0", "99.5", "100.5", "12.3", 0],
                [1735689660000, "100.5", "100.9", "100.1", "100.2", "4.5", 0]]
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "x.csv"
            self.assertEqual(write_csv(rows, path), 2)
            bars = load_csv(path)
        self.assertEqual(bars[0].timestamp.isoformat(), "2025-01-01T00:00:00")
        self.assertEqual((bars[1].timestamp - bars[0].timestamp).total_seconds(), 60)
        self.assertEqual(bars[0].close, 100.5)


if __name__ == "__main__":
    unittest.main()
