import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from zeyu.ledger import Ledger, LedgerConflict, LedgerTampered


class LedgerTest(unittest.TestCase):
    def test_append_and_verify(self):
        led = Ledger()
        led.append("e1", "evidence", {"a": 1})
        led.append("e2", "node", {"b": 2})
        self.assertEqual(led.revision, 2)
        self.assertTrue(led.verify_chain())
        self.assertEqual(led.replay_counts(), {"evidence": 1, "node": 1})

    def test_idempotent_reappend(self):
        led = Ledger()
        _, created1 = led.append("e1", "node", {"x": 1})
        _, created2 = led.append("e1", "node", {"x": 1})
        self.assertTrue(created1)
        self.assertFalse(created2)
        self.assertEqual(led.revision, 1)

    def test_conflicting_reuse_rejected(self):
        led = Ledger()
        led.append("e1", "node", {"x": 1})
        with self.assertRaises(LedgerConflict):
            led.append("e1", "node", {"x": 2})

    def test_tamper_detected(self):
        led = Ledger()
        led.append("e1", "node", {"x": 1})
        led.events[0].payload["x"] = 999
        with self.assertRaises(LedgerTampered):
            led.verify_chain()

    def test_roundtrip(self):
        led = Ledger()
        led.append("e1", "settlement", {"outcome": "unknown"})
        clone = Ledger.from_dict(led.to_dict())
        self.assertEqual(clone.head_hash, led.head_hash)


if __name__ == "__main__":
    unittest.main()
