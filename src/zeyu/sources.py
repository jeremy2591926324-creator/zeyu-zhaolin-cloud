"""Source receipts: fetch first, admit later.

Every data fetch produces a receipt *before* the data may support any
claim.  A receipt records two clocks (when the source observed the
data, and when we captured it), the coverage denominator, data-quality
issues, and an admission level.

Admission levels move in one direction only:

    pending  ->  eligible  ->  admitted

Crucially, admission admits a *source observation* only.  A receipt
never admits a mechanism claim: ``mechanism_claim_admitted`` is always
False.  "We fetched it" is not "it is true", and fetched volume is
never, by itself, evidence of any actor's commitment.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

LEVELS = ("pending", "eligible", "admitted")


class AdmissionError(Exception):
    pass


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


@dataclass
class Receipt:
    provider: str
    operation: str
    params: dict
    raw_sha256: str
    captured_at: str          # ISO date/datetime when we fetched it
    source_observed_at: str   # ISO date/datetime the data refers to
    denominator: int          # how many objects should exist
    returned: int             # how many came back
    invalid_rows: int = 0
    future_rows: int = 0      # rows dated after the research as-of; excluded
    quality_issues: list[str] = field(default_factory=list)
    admission: str = "pending"
    mechanism_claim_admitted: bool = False

    def __post_init__(self):
        if self.mechanism_claim_admitted:
            raise AdmissionError(
                "a receipt can never admit a mechanism claim")
        if self.admission not in LEVELS:
            raise AdmissionError(f"unknown admission level {self.admission!r}")
        if self.returned > self.denominator:
            raise AdmissionError("returned exceeds denominator")

    @property
    def coverage(self) -> float:
        return self.returned / self.denominator if self.denominator else 0.0

    @classmethod
    def from_raw(cls, provider, operation, params, raw: bytes, **kw) -> "Receipt":
        return cls(provider=provider, operation=operation, params=params,
                   raw_sha256=sha256_bytes(raw), **kw)

    def promote(self, target: str) -> "Receipt":
        """Move admission one step forward, with the gate for each step."""
        cur = LEVELS.index(self.admission)
        nxt = LEVELS.index(target)
        if nxt != cur + 1:
            raise AdmissionError(
                f"admission must move one step: {self.admission} -> {target} refused")
        if target == "eligible":
            if self.denominator <= 0:
                raise AdmissionError("eligible requires a known denominator")
            if self.future_rows and "future_rows_excluded" not in self.quality_issues:
                raise AdmissionError(
                    "future rows must be recorded as a quality issue before eligibility")
        if target == "admitted":
            if self.coverage <= 0:
                raise AdmissionError("admitted requires non-zero coverage")
        self.admission = target
        return self

    def to_dict(self) -> dict:
        return {
            "receipt": "zeyu.source-receipt/1",
            "provider": self.provider,
            "operation": self.operation,
            "params": self.params,
            "raw_sha256": self.raw_sha256,
            "captured_at": self.captured_at,
            "source_observed_at": self.source_observed_at,
            "coverage": {
                "denominator": self.denominator,
                "returned": self.returned,
                "invalid_rows": self.invalid_rows,
                "future_rows": self.future_rows,
                "ratio": round(self.coverage, 6),
            },
            "quality_issues": list(self.quality_issues),
            "admission": self.admission,
            "mechanism_claim_admitted": False,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)
