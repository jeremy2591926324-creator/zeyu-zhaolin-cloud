"""Four structural patterns — a minimal, readable teaching version.

This module distils the *shape* of the four patterns into transparent,
parameterised detectors so a reader can see what is being looked for.
The production engine — calibrated gates, weekly/daily multi-scale
confirmation, wide/strict evidence layering, and its full parameter
file — is published verbatim in the top-level ``production/``
directory; start here for the shapes, go there for the real gates.
Treat every hit as a candidate for human judgement, never as a signal.

The four patterns:

1. ``four_crossings`` — price crosses back and forth across a
   reference band several times (repeated contest over the same
   ground), then finally holds above it.
2. ``big_wave_three`` — a first advance, a shallower correction that
   holds above the advance's midpoint, then a second advance beyond
   the first high: the third, main wave.
3. ``second_platform_breakout`` — two successive consolidation
   platforms, each higher than the last; price breaks the second
   platform's high.
4. ``second_long_march`` — a long base, a first advance, a long
   re-accumulation near the highs, then a renewed advance: a second
   campaign after the first one has been digested.

Standard library only.  Input bars are daily dicts with keys
``date, open, high, low, close, volume`` sorted by date.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Hit:
    pattern: str
    matched: bool
    stage: str
    evidence: dict = field(default_factory=dict)
    invalidation: str = ""

    def to_dict(self) -> dict:
        return {"pattern": self.pattern, "matched": self.matched,
                "stage": self.stage, "evidence": self.evidence,
                "invalidation": self.invalidation}


def _closes(bars):
    return [b["close"] for b in bars]


def _sma(values, n):
    if len(values) < n:
        return []
    return [sum(values[i - n + 1:i + 1]) / n for i in range(n - 1, len(values))]


def _range_ratio(values) -> float:
    lo, hi = min(values), max(values)
    return (hi - lo) / lo if lo else 0.0


def four_crossings(bars, band_window: int = 60, min_crossings: int = 4) -> Hit:
    closes = _closes(bars)
    if len(closes) < band_window + 10:
        return Hit("four_crossings", False, "insufficient_data")
    band = _sma(closes, band_window)
    aligned = closes[band_window - 1:]
    crossings = 0
    prev = 0
    for price, ref in zip(aligned, band):
        side = 1 if price >= ref else -1
        if prev and side != prev:
            crossings += 1
        prev = side
    holds = aligned[-1] > band[-1] and min(aligned[-5:]) > band[-1] * 0.98
    matched = crossings >= min_crossings and holds
    return Hit("four_crossings", matched,
               "confirmed_hold" if matched else "contesting",
               {"crossings": crossings, "band_last": round(band[-1], 4)},
               "falls back below the band and stays there")


def big_wave_three(bars, min_bars: int = 90) -> Hit:
    closes = _closes(bars)
    if len(closes) < min_bars:
        return Hit("big_wave_three", False, "insufficient_data")
    third = len(closes) // 3
    w1, w2, w3 = closes[:third], closes[third:2 * third], closes[2 * third:]
    base, high1 = min(w1[:max(1, len(w1) // 2)]), max(w1)
    low2 = min(w2)
    midpoint = (base + high1) / 2
    holds_mid = low2 > midpoint
    exceeds = max(w3) > high1
    matched = holds_mid and exceeds and high1 > base * 1.1
    return Hit("big_wave_three", matched,
               "wave3_advancing" if matched else "forming",
               {"wave1_high": round(high1, 4), "correction_low": round(low2, 4),
                "midpoint": round(midpoint, 4), "holds_midpoint": holds_mid,
                "exceeds_wave1": exceeds},
               "correction breaks the wave-1 midpoint, or wave 3 stalls "
               "below the wave-1 high")


def second_platform_breakout(bars, platform: int = 30, flat: float = 0.12) -> Hit:
    closes = _closes(bars)
    if len(closes) < platform * 2 + 5:
        return Hit("second_platform_breakout", False, "insufficient_data")
    p2 = closes[-platform:]
    p1 = closes[-2 * platform:-platform]
    later = closes[-5:]
    flat1, flat2 = _range_ratio(p1) <= flat, _range_ratio(p2) <= flat
    higher = min(p2) > min(p1)
    breakout = max(later) > max(p2[:-5]) and later[-1] > max(p2) * 0.99
    matched = flat1 and flat2 and higher and breakout
    return Hit("second_platform_breakout", matched,
               "breakout" if matched else "platform_forming",
               {"platform1_range": round(_range_ratio(p1), 4),
                "platform2_range": round(_range_ratio(p2), 4),
                "platform2_high": round(max(p2), 4)},
               "falls back into the second platform and closes at its low")


def second_long_march(bars, base: int = 80, flat: float = 0.15) -> Hit:
    closes = _closes(bars)
    if len(closes) < base * 2:
        return Hit("second_long_march", False, "insufficient_data")
    first = closes[:base]
    second = closes[base:]
    base_flat = _range_ratio(first[:base // 2]) <= flat * 1.6
    advanced = max(first) > min(first) * 1.2
    reaccum = _range_ratio(second[:base // 2]) <= flat * 1.6
    renewed = closes[-1] >= max(second[:base // 2]) * 0.98
    matched = base_flat and advanced and reaccum and renewed
    return Hit("second_long_march", matched,
               "second_campaign" if matched else "digesting",
               {"base_range": round(_range_ratio(first[:base // 2]), 4),
                "first_advance_high": round(max(first), 4),
                "reaccumulation_range": round(_range_ratio(second[:base // 2]), 4)},
               "re-accumulation breaks down below the first advance's base")


DETECTORS = (four_crossings, big_wave_three,
             second_platform_breakout, second_long_march)


def scan_series(symbol: str, bars: list[dict], as_of: str | None = None) -> dict:
    """Run all four detectors over one series (bars up to as_of)."""
    if as_of:
        bars = [b for b in bars if b["date"] <= as_of]
    hits = [d(bars).to_dict() for d in DETECTORS]
    return {
        "symbol": symbol,
        "bars": len(bars),
        "first_date": bars[0]["date"] if bars else None,
        "last_date": bars[-1]["date"] if bars else None,
        "hits": hits,
        "matched": [h["pattern"] for h in hits if h["matched"]],
    }
