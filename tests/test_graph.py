import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from zeyu.graph import Evidence, GraphError, Node, ResearchGraph

SHA = "a" * 64


def make_graph():
    g = ResearchGraph(as_of="2026-01-05")
    g.add_evidence(Evidence("ev1", "synthetic-feed", "2026-01-05", SHA))
    return g


class GraphTest(unittest.TestCase):
    def test_future_evidence_refused(self):
        g = ResearchGraph(as_of="2026-01-05")
        with self.assertRaises(GraphError):
            g.add_evidence(Evidence("evX", "feed", "2026-01-06", SHA))

    def test_fact_requires_admitted_evidence(self):
        g = ResearchGraph(as_of="2026-01-05")
        g.add_evidence(Evidence("evP", "feed", "2026-01-05", SHA,
                                admission="pending"))
        with self.assertRaises(GraphError):
            g.add_node(Node("n1", "fact", "shared", "x", ["evP"]))

    def test_lane_isolation(self):
        g = make_graph()
        g.add_node(Node("obs-b", "observation", "B", "raw", ["ev1"]))
        g.add_node(Node("int-b", "interpretation", "B", "reading",
                        [], ["obs-b"]))
        ctx_a = {n.node_id for n in g.context_for("A")}
        self.assertIn("obs-b", ctx_a)       # raw observations are shared
        self.assertNotIn("int-b", ctx_a)    # interpretations are not
        with self.assertRaises(GraphError):
            g.add_node(Node("int-a", "interpretation", "A", "poach",
                            [], ["int-b"]))

    def test_commitment_rules(self):
        g = make_graph()
        with self.assertRaises(GraphError):
            g.add_node(Node("c0", "commitment", "shared", "past",
                            [], [], deadline="2026-01-01"))
        g.add_node(Node("c1", "commitment", "shared", "future claim",
                        [], [], deadline="2026-01-20"))
        with self.assertRaises(GraphError):
            g.settle("c1", "hit", "2026-01-19")   # before deadline
        g.settle("c1", "unknown", "2026-01-21")
        with self.assertRaises(GraphError):
            g.settle("c1", "hit", "2026-01-22")   # already settled
        s = g.summary()
        self.assertEqual(s["commitments_unknown"], 1)

    def test_verify_detects_bypass(self):
        g = make_graph()
        g.add_node(Node("o1", "observation", "A", "raw", ["ev1"]))
        self.assertTrue(g.verify())
        g.nodes["ghost"] = Node("ghost", "interpretation", "A", "sneaked")
        with self.assertRaises(GraphError):
            g.verify()


if __name__ == "__main__":
    unittest.main()
