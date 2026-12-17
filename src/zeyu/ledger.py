"""Hash-chained event ledger with replay verification.

Design idea (rewritten for this public edition): a judgement is only
"frozen" if a third party can verify it was not quietly rewritten.
Every event carries the hash of the previous event, so editing any
historical event breaks every later hash.  Replaying the ledger must
reproduce the materialised state exactly; if it does not, the state
file was changed outside the ledger.

Standard library only.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path


class LedgerConflict(Exception):
    """Same event id reused with a different payload."""


class LedgerTampered(Exception):
    """Hash chain or replay does not match the stored events."""


def _canonical(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass
class Event:
    event_id: str
    kind: str
    payload: dict
    prev_hash: str
    hash: str = ""

    def compute_hash(self) -> str:
        return _sha(_canonical({
            "event_id": self.event_id,
            "kind": self.kind,
            "payload": self.payload,
            "prev_hash": self.prev_hash,
        }))

    def to_dict(self) -> dict:
        return {
            "event_id": self.event_id,
            "kind": self.kind,
            "payload": self.payload,
            "prev_hash": self.prev_hash,
            "hash": self.hash,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Event":
        return cls(d["event_id"], d["kind"], d["payload"], d["prev_hash"], d["hash"])


@dataclass
class Ledger:
    events: list[Event] = field(default_factory=list)

    @property
    def head_hash(self) -> str:
        return self.events[-1].hash if self.events else "GENESIS"

    @property
    def revision(self) -> int:
        return len(self.events)

    def append(self, event_id: str, kind: str, payload: dict) -> tuple[Event, bool]:
        """Append an event.  Returns (event, created).

        Idempotent: re-appending the same event_id with the same payload
        returns the existing event with created=False and adds nothing.
        Reusing the id with a different payload is a conflict.
        """
        for ev in self.events:
            if ev.event_id == event_id:
                if ev.kind == kind and ev.payload == payload:
                    return ev, False
                raise LedgerConflict(
                    f"event_id {event_id!r} already exists with a different payload"
                )
        ev = Event(event_id=event_id, kind=kind, payload=payload,
                   prev_hash=self.head_hash)
        ev.hash = ev.compute_hash()
        self.events.append(ev)
        return ev, True

    def verify_chain(self) -> bool:
        prev = "GENESIS"
        for ev in self.events:
            if ev.prev_hash != prev:
                raise LedgerTampered(f"prev_hash mismatch at {ev.event_id}")
            if ev.hash != ev.compute_hash():
                raise LedgerTampered(f"hash mismatch at {ev.event_id}")
            prev = ev.hash
        return True

    def replay_counts(self) -> dict:
        """Replay the ledger into kind counts; the caller compares this
        with the materialised state's own counts."""
        self.verify_chain()
        counts: dict[str, int] = {}
        for ev in self.events:
            counts[ev.kind] = counts.get(ev.kind, 0) + 1
        return counts

    def to_dict(self) -> dict:
        return {"events": [e.to_dict() for e in self.events]}

    @classmethod
    def from_dict(cls, d: dict) -> "Ledger":
        led = cls([Event.from_dict(e) for e in d.get("events", [])])
        led.verify_chain()
        return led

    def save(self, path: str | Path) -> None:
        Path(path).write_text(
            json.dumps(self.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "Ledger":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
