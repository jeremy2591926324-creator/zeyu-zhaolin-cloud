"""A local daily-bar pool: build once, scan offline forever.

Distilled from a production daily-package ingestion job.  The ideas
worth keeping are independent of any particular data vendor:

* Verify a package by the dates *inside* it, never by HTTP headers —
  caches lie, file contents do not.
* Parsing is a fixed binary record format (here: the widespread
  32-byte daily-bar record used by a common Chinese market-data
  package) or plain CSV; both land in the same SQLite table.
* Ingestion is an idempotent upsert keyed by (code, trade_date):
  running the same package twice changes nothing.
* Every ingestion emits an *anchor*: coverage, watermark (latest
  date actually in the pool) and the list of expected-but-absent
  codes, so "the pool is current" is a checkable claim, not a hope.

All paths and URLs are parameters.  There are no built-in accounts,
folders or credentials.  Standard library only.
"""
from __future__ import annotations

import csv
import io
import json
import sqlite3
import struct
import zipfile
from pathlib import Path

RECORD = struct.Struct("<IIIIIfII")  # date, o, h, l, c, amount, volume, reserved
RECORD_SIZE = 32


def parse_day_records(raw: bytes) -> list[dict]:
    """Parse 32-byte daily-bar records; prices are integers x100."""
    bars = []
    prev_close = None
    for off in range(0, len(raw) - RECORD_SIZE + 1, RECORD_SIZE):
        date, o, h, l, c, amount, volume, _ = RECORD.unpack_from(raw, off)
        if date < 19900101 or o <= 0 or c <= 0:
            continue
        bar = {
            "date": f"{date // 10000:04d}-{date // 100 % 100:02d}-{date % 100:02d}",
            "open": o / 100, "high": h / 100, "low": l / 100, "close": c / 100,
            "amount": float(amount), "volume": volume,
            "pre_close": prev_close,
        }
        bars.append(bar)
        prev_close = c / 100
    return bars


def verify_package_date(zip_path: str | Path, member_suffix: str = ".day") -> str | None:
    """Return the latest bar date found inside the package.

    This is the ground truth for "is today's package really today's":
    read the tail of the first data member and parse its last record.
    """
    latest = None
    with zipfile.ZipFile(zip_path) as zf:
        for name in zf.namelist():
            if name.endswith(member_suffix):
                raw = zf.read(name)
                bars = parse_day_records(raw[-RECORD_SIZE * 8:])
                if bars:
                    d = bars[-1]["date"]
                    latest = d if latest is None or d > latest else latest
    return latest


SCHEMA = """
CREATE TABLE IF NOT EXISTS bars (
    code TEXT NOT NULL,
    trade_date TEXT NOT NULL,
    open REAL, high REAL, low REAL, close REAL,
    pre_close REAL, volume REAL, amount REAL,
    source TEXT NOT NULL,
    PRIMARY KEY (code, trade_date, source)
);
"""


def open_pool(db_path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.execute(SCHEMA)
    return conn


def upsert_bars(conn, code: str, bars: list[dict], source: str) -> int:
    rows = [(code, b["date"], b["open"], b["high"], b["low"], b["close"],
             b.get("pre_close"), b.get("volume"), b.get("amount"), source)
            for b in bars]
    conn.executemany(
        "INSERT INTO bars VALUES (?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(code, trade_date, source) DO UPDATE SET "
        "open=excluded.open, high=excluded.high, low=excluded.low, "
        "close=excluded.close, pre_close=excluded.pre_close, "
        "volume=excluded.volume, amount=excluded.amount", rows)
    conn.commit()
    return len(rows)


def read_bars(conn, code: str) -> list[dict]:
    cur = conn.execute(
        "SELECT trade_date, open, high, low, close, volume, amount "
        "FROM bars WHERE code=? ORDER BY trade_date", (code,))
    return [{"date": d, "open": o, "high": h, "low": l, "close": c,
             "volume": v, "amount": a} for d, o, h, l, c, v, a in cur]


def load_csv_bars(path: str | Path) -> list[dict]:
    text = Path(path).read_text(encoding="utf-8")
    bars = []
    for row in csv.DictReader(io.StringIO(text)):
        bars.append({
            "date": row["date"], "open": float(row["open"]),
            "high": float(row["high"]), "low": float(row["low"]),
            "close": float(row["close"]),
            "volume": float(row.get("volume") or 0),
            "amount": float(row.get("amount") or 0),
        })
    return sorted(bars, key=lambda b: b["date"])


def anchor(conn, expected_codes: list[str], source: str) -> dict:
    """Coverage / watermark / absentees for one ingestion."""
    cur = conn.execute(
        "SELECT code, MAX(trade_date), COUNT(*) FROM bars "
        "WHERE source=? GROUP BY code", (source,))
    present = {code: (wm, n) for code, wm, n in cur}
    watermark = max((wm for wm, _ in present.values()), default=None)
    absent = [c for c in expected_codes if c not in present]
    return {
        "source": source,
        "watermark": watermark,
        "expected": len(expected_codes),
        "present": len(present),
        "coverage": round(len(present) / len(expected_codes), 6)
        if expected_codes else 0.0,
        "absent": absent,
        "bars_total": sum(n for _, n in present.values()),
    }


def write_anchor(anchor_dict: dict, path: str | Path) -> None:
    Path(path).write_text(json.dumps(anchor_dict, ensure_ascii=False, indent=2),
                          encoding="utf-8")
