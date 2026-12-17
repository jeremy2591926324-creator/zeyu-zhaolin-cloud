#!/usr/bin/env python3
"""Generate the synthetic mini pool: 24 fictional symbols, daily CSVs.

Deterministic (seeded) so the expected scan output is reproducible.
Every symbol is fictional (SYN-001 ... SYN-024); prices are generated,
not market data.  Run from the repository root:

    python3 scripts/generate_pool_mini.py
"""
import csv
import math
import random
from datetime import date, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "fixtures" / "pool-mini"
START = date(2024, 11, 4)
N = 300  # business days


def business_days(start, n):
    days, d = [], start
    while len(days) < n:
        if d.weekday() < 5:
            days.append(d)
        d += timedelta(days=1)
    return days


def series(kind, rng):
    if kind == "wave3":      # rise, shallow correction, stronger rise
        seg = []
        seg += [10 + 6 * i / 99 for i in range(100)]
        seg += [16 - 2 * i / 99 for i in range(100)]
        seg += [14 + 7 * i / 99 for i in range(100)]
    elif kind == "platform":  # two rising flat platforms, then a push up
        seg = [10.0] * 120 + [13.0] * 120 + [13.6 + 0.8 * i / 59 for i in range(60)]
    elif kind == "march":     # long base, advance, re-accumulation, advance
        seg = [10.0] * 100 + [10 + 3 * i / 49 for i in range(50)]
        seg += [13.0] * 100 + [13 + 2 * i / 49 for i in range(50)]
    elif kind == "flat":
        seg = [10.0] * N
    elif kind == "decline":
        seg = [20 - 8 * i / (N - 1) for i in range(N)]
    else:                     # seeded random walk
        price, seg = 12.0, []
        for _ in range(N):
            price = max(2.0, price * (1 + rng.gauss(0, 0.012)))
            seg.append(price)
    out = []
    for base in seg:
        close = base * (1 + rng.gauss(0, 0.003))
        out.append((close * 0.998, close * 1.006, close * 0.994, close))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    days = business_days(START, N)
    kinds = (["wave3"] * 4 + ["platform"] * 4 + ["march"] * 4
             + ["flat"] * 4 + ["decline"] * 4 + ["walk"] * 4)
    for idx, kind in enumerate(kinds, start=1):
        rng = random.Random(20260105 + idx)
        rows = series(kind, rng)
        path = OUT / f"SYN-{idx:03d}.csv"
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["date", "open", "high", "low", "close", "volume", "amount"])
            for d, (o, h, l, c) in zip(days, rows):
                vol = int(1_000_000 * (1 + abs(math.sin(d.toordinal()))))
                w.writerow([d.isoformat(), f"{o:.2f}", f"{h:.2f}", f"{l:.2f}",
                            f"{c:.2f}", vol, f"{vol * c:.0f}"])
    print(f"wrote {len(kinds)} synthetic series to {OUT}")


if __name__ == "__main__":
    main()
