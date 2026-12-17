import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from zeyu.sources import AdmissionError, Receipt


def receipt(**kw):
    base = dict(provider="synthetic", operation="daily_bars", params={},
                raw_sha256="b" * 64, captured_at="2026-01-05T16:00:00+08:00",
                source_observed_at="2026-01-05", denominator=10, returned=9)
    base.update(kw)
    return Receipt(**base)


class SourcesTest(unittest.TestCase):
    def test_mechanism_claim_never_admitted(self):
        with self.assertRaises(AdmissionError):
            receipt(mechanism_claim_admitted=True)

    def test_promotion_is_stepwise(self):
        r = receipt()
        with self.assertRaises(AdmissionError):
            r.promote("admitted")  # cannot skip eligible
        r.promote("eligible")
        r.promote("admitted")
        self.assertEqual(r.admission, "admitted")
        self.assertFalse(r.to_dict()["mechanism_claim_admitted"])

    def test_future_rows_must_be_flagged(self):
        r = receipt(future_rows=2)
        with self.assertRaises(AdmissionError):
            r.promote("eligible")
        r.quality_issues.append("future_rows_excluded")
        r.promote("eligible")

    def test_from_raw_hashes(self):
        r = Receipt.from_raw("p", "op", {}, b"abc",
                             captured_at="2026-01-05",
                             source_observed_at="2026-01-05",
                             denominator=1, returned=1)
        self.assertEqual(
            r.raw_sha256,
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")


if __name__ == "__main__":
    unittest.main()
