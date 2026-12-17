import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from zeyu import pool
from zeyu.structures import big_wave_three, scan_series


class PoolTest(unittest.TestCase):
    def test_day_record_roundtrip(self):
        rec = struct.Struct("<IIIIIfII")
        raw = rec.pack(20260105, 1000, 1100, 950, 1050, 12345.0, 777, 0)
        raw += rec.pack(20260106, 1050, 1150, 1000, 1100, 9999.0, 888, 0)
        bars = pool.parse_day_records(raw)
        self.assertEqual(len(bars), 2)
        self.assertEqual(bars[0]["close"], 10.50)
        self.assertEqual(bars[1]["pre_close"], 10.50)

    def test_upsert_idempotent_and_anchor(self):
        with tempfile.TemporaryDirectory() as td:
            conn = pool.open_pool(Path(td) / "p.sqlite")
            bars = [{"date": "2026-01-05", "open": 1, "high": 1, "low": 1,
                     "close": 1, "pre_close": None, "volume": 1, "amount": 1}]
            pool.upsert_bars(conn, "SYN-001", bars, "test")
            pool.upsert_bars(conn, "SYN-001", bars, "test")
            a = pool.anchor(conn, ["SYN-001", "SYN-002"], "test")
            self.assertEqual(a["bars_total"], 1)
            self.assertEqual(a["absent"], ["SYN-002"])
            self.assertEqual(a["watermark"], "2026-01-05")


class StructuresTest(unittest.TestCase):
    def test_wave_three_shape(self):
        closes = ([10 + 6 * i / 99 for i in range(100)]
                  + [16 - 2 * i / 99 for i in range(100)]
                  + [14 + 7 * i / 99 for i in range(100)])
        bars = [{"date": f"2025-01-{(i % 28) + 1:02d}", "open": c, "high": c,
                 "low": c, "close": c, "volume": 1} for i, c in enumerate(closes)]
        hit = big_wave_three(bars)
        self.assertTrue(hit.matched)

    def test_scan_shape(self):
        bars = [{"date": "2025-01-01", "open": 1, "high": 1, "low": 1,
                 "close": 1, "volume": 1}]
        out = scan_series("SYN-X", bars)
        self.assertEqual(out["bars"], 1)
        self.assertEqual(len(out["hits"]), 4)


if __name__ == "__main__":
    unittest.main()
