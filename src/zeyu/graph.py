"""A minimal research graph with enforced A/B lane isolation.

The method runs two independent chains before any synthesis:

* Lane A — structure/trend observations (price-side facts).
* Lane B — reasoning about actors, constraints and conditions
  (reality-side facts).

Each lane freezes its raw observations first.  Isolation here is not a
gentleman's agreement: a task working in lane A receives a context that
physically excludes lane B's interpretation nodes, and a node in one
lane may not depend on an interpretation from the other lane.

Evidence rules:

* A fact/observation node must cite evidence whose admission level is
  "admitted" (see sources.py).
* Evidence published after the research as-of date is rejected —
  no filling today's judgement with tomorrow's information.

Commitment rules (a commitment is a falsifiable, dated prediction):

* It can only be created "now", with a deadline in the future.
* It can only be settled at or after its deadline.
* Outcomes are "hit", "missed" or "unknown" — "unknown" is a real
  outcome, not a quiet deletion.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .ledger import Ledger


class GraphError(Exception):
    pass


@dataclass
class Evidence:
    evidence_id: str
    source: str
    published_at: str   # ISO date
    content_sha256: str
    admission: str = "admitted"


@dataclass
class Node:
    node_id: str
    kind: str           # observation | fact | interpretation | commitment
    lane: str           # A | B | shared
    text: str
    evidence_ids: list[str] = field(default_factory=list)
    depends_on: list[str] = field(default_factory=list)
    deadline: str | None = None        # commitments only
    settled: dict | None = None        # commitments only


@dataclass
class ResearchGraph:
    as_of: str
    evidence: dict[str, Evidence] = field(default_factory=dict)
    nodes: dict[str, Node] = field(default_factory=dict)
    ledger: Ledger = field(default_factory=Ledger)
    revision: int = 0

    # -- evidence -----------------------------------------------------
    def add_evidence(self, ev: Evidence) -> None:
        if ev.published_at > self.as_of:
            raise GraphError(
                f"evidence {ev.evidence_id} published {ev.published_at} "
                f"after research as-of {self.as_of}: future information refused")
        if ev.evidence_id in self.evidence:
            raise GraphError(f"duplicate evidence id {ev.evidence_id}")
        self.evidence[ev.evidence_id] = ev
        self._commit(f"ev:{ev.evidence_id}", "evidence", {
            "evidence_id": ev.evidence_id, "source": ev.source,
            "published_at": ev.published_at, "sha256": ev.content_sha256})

    # -- nodes --------------------------------------------------------
    def _visible_to(self, lane: str, node: Node) -> bool:
        """Lane isolation: shared nodes and a lane's own nodes are
        visible; the other lane's *interpretations* are not.  Raw
        observations are shared by design (both lanes look at the same
        market), interpretations are not."""
        if node.lane in ("shared", lane):
            return True
        return node.kind == "observation"

    def context_for(self, lane: str) -> list[Node]:
        if lane not in ("A", "B"):
            raise GraphError("lane must be 'A' or 'B'")
        return [n for n in self.nodes.values() if self._visible_to(lane, n)]

    def add_node(self, node: Node) -> None:
        if node.node_id in self.nodes:
            raise GraphError(f"duplicate node id {node.node_id}")
        if node.kind in ("observation", "fact"):
            if not node.evidence_ids:
                raise GraphError(
                    f"{node.kind} node {node.node_id} must cite evidence")
            for eid in node.evidence_ids:
                ev = self.evidence.get(eid)
                if ev is None:
                    raise GraphError(f"unknown evidence {eid}")
                if ev.admission != "admitted":
                    raise GraphError(
                        f"evidence {eid} is {ev.admission}, not admitted")
        for dep in node.depends_on:
            target = self.nodes.get(dep)
            if target is None:
                raise GraphError(f"unknown dependency {dep}")
            if node.lane in ("A", "B") and not self._visible_to(node.lane, target):
                raise GraphError(
                    f"lane {node.lane} node {node.node_id} may not depend on "
                    f"lane {target.lane} interpretation {dep} before synthesis")
        if node.kind == "commitment":
            if not node.deadline or node.deadline <= self.as_of:
                raise GraphError(
                    "a commitment needs a deadline in the future; "
                    "registering an already-known outcome is not a prediction")
        self.nodes[node.node_id] = node
        self._commit(f"node:{node.node_id}", "node", {
            "node_id": node.node_id, "kind": node.kind, "lane": node.lane,
            "deadline": node.deadline})

    def settle(self, node_id: str, outcome: str, on_date: str) -> None:
        node = self.nodes.get(node_id)
        if node is None or node.kind != "commitment":
            raise GraphError(f"{node_id} is not a commitment")
        if outcome not in ("hit", "missed", "unknown"):
            raise GraphError("outcome must be hit | missed | unknown")
        if node.settled:
            raise GraphError(f"{node_id} already settled; revisions are new nodes")
        if on_date < (node.deadline or ""):
            raise GraphError("cannot settle before the deadline")
        if on_date > self.as_of and False:  # settling may happen after as-of of creation
            pass
        node.settled = {"outcome": outcome, "settled_on": on_date}
        self._commit(f"settle:{node_id}", "settlement", {
            "node_id": node_id, "outcome": outcome, "settled_on": on_date})

    # -- bookkeeping --------------------------------------------------
    def _commit(self, event_id: str, kind: str, payload: dict) -> None:
        _, created = self.ledger.append(event_id, kind, payload)
        if created:
            self.revision += 1

    def summary(self) -> dict:
        commitments = [n for n in self.nodes.values() if n.kind == "commitment"]
        return {
            "as_of": self.as_of,
            "revision": self.revision,
            "evidence": len(self.evidence),
            "nodes": len(self.nodes),
            "commitments": len(commitments),
            "commitments_settled": sum(1 for n in commitments if n.settled),
            "commitments_unknown": sum(
                1 for n in commitments
                if n.settled and n.settled["outcome"] == "unknown"),
        }

    def verify(self) -> bool:
        self.ledger.verify_chain()
        counts = self.ledger.replay_counts()
        expect = {
            "evidence": len(self.evidence),
            "node": len(self.nodes),
            "settlement": sum(1 for n in self.nodes.values() if n.settled),
        }
        for kind, n in expect.items():
            if counts.get(kind, 0) != n:
                raise GraphError(
                    f"replay mismatch for {kind}: ledger {counts.get(kind, 0)} "
                    f"vs state {n} — state was changed outside the ledger")
        return True

    # -- persistence --------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "as_of": self.as_of,
            "revision": self.revision,
            "evidence": {k: vars(v) for k, v in self.evidence.items()},
            "nodes": {k: {
                "node_id": v.node_id, "kind": v.kind, "lane": v.lane,
                "text": v.text, "evidence_ids": v.evidence_ids,
                "depends_on": v.depends_on, "deadline": v.deadline,
                "settled": v.settled} for k, v in self.nodes.items()},
            "ledger": self.ledger.to_dict(),
        }

    @classmethod
    def from_dict(cls, d: dict) -> "ResearchGraph":
        g = cls(as_of=d["as_of"])
        g.evidence = {k: Evidence(**v) for k, v in d["evidence"].items()}
        g.nodes = {k: Node(**v) for k, v in d["nodes"].items()}
        g.ledger = Ledger.from_dict(d["ledger"])
        g.revision = d["revision"]
        g.verify()
        return g

    def save(self, directory: str | Path) -> Path:
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / "state.json"
        path.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2),
                        encoding="utf-8")
        return path

    @classmethod
    def load(cls, directory: str | Path) -> "ResearchGraph":
        path = Path(directory) / "state.json"
        return cls.from_dict(json.loads(path.read_text(encoding="utf-8")))
