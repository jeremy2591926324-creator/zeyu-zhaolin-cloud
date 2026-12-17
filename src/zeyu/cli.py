"""Offline command line: replay / structure / settle.

No network, no API keys, no accounts.  Examples:

    python -m zeyu replay --fixture fixtures/case.json --store-dir work/demo
    python -m zeyu replay --fixture fixtures/case.json --store-dir work/demo
        # second run: new_commits=0 (idempotent, nothing is rewritten)
    python -m zeyu structure --pool fixtures/pool-mini --as-of 2025-12-31
    python -m zeyu settle --store-dir work/demo --commitment <id> \
        --outcome hit --date 2026-02-01
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from .graph import Evidence, Node, ResearchGraph
from .pool import load_csv_bars
from .structures import scan_series


def _fingerprint(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cmd_replay(args) -> int:
    fixture_path = Path(args.fixture)
    case = json.loads(fixture_path.read_text(encoding="utf-8"))
    if not case.get("synthetic"):
        print("refusing to replay: fixture is not marked synthetic", file=sys.stderr)
        return 2
    store = Path(args.store_dir)
    meta_path = store / "meta.json"
    fp = _fingerprint(fixture_path)

    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if meta.get("fixture_sha256") == fp:
            graph = ResearchGraph.load(store)
            out = {"new_commits": 0, **graph.summary(), "verified": graph.verify()}
            print(json.dumps(out, ensure_ascii=False, indent=2))
            return 0

    graph = ResearchGraph(as_of=case["as_of"])
    for ev in case.get("evidence", []):
        graph.add_evidence(Evidence(**ev))
    for step in case.get("steps", []):
        op = step["op"]
        if op == "node":
            graph.add_node(Node(**step["node"]))
        elif op == "settle":
            graph.settle(step["node_id"], step["outcome"], step["on_date"])
        else:
            print(f"unknown step op {op!r}", file=sys.stderr)
            return 2
    graph.verify()
    graph.save(store)
    meta_path.write_text(json.dumps(
        {"fixture_sha256": fp, "fixture": str(fixture_path)},
        ensure_ascii=False, indent=2), encoding="utf-8")

    out = {"new_commits": graph.revision, **graph.summary(),
           "verified": graph.verify()}
    expected = case.get("expected")
    if expected:
        mismatches = {k: (out.get(k), v) for k, v in expected.items()
                      if out.get(k) != v}
        out["expected_match"] = not mismatches
        if mismatches:
            out["mismatches"] = mismatches
            print(json.dumps(out, ensure_ascii=False, indent=2))
            return 1
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


def cmd_structure(args) -> int:
    pool_dir = Path(args.pool)
    files = sorted(pool_dir.glob("*.csv"))
    if not files:
        print(f"no CSV files in {pool_dir}", file=sys.stderr)
        return 2
    results = []
    for f in files:
        bars = load_csv_bars(f)
        results.append(scan_series(f.stem, bars, as_of=args.as_of))
    report = {
        "as_of": args.as_of,
        "denominator": len(files),
        "scanned": len(results),
        "symbols_with_matches": sum(1 for r in results if r["matched"]),
        "results": results,
    }
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    print(text)
    return 0


def cmd_settle(args) -> int:
    store = Path(args.store_dir)
    graph = ResearchGraph.load(store)
    graph.settle(args.commitment, args.outcome, args.date)
    graph.verify()
    graph.save(store)
    print(json.dumps({"new_commits": 1, **graph.summary(),
                      "verified": graph.verify()},
                     ensure_ascii=False, indent=2))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="zeyu", description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("replay", help="replay a synthetic research case")
    p.add_argument("--fixture", required=True)
    p.add_argument("--store-dir", required=True)
    p.set_defaults(fn=cmd_replay)

    p = sub.add_parser("structure", help="scan a CSV pool with four detectors")
    p.add_argument("--pool", required=True)
    p.add_argument("--as-of", required=True)
    p.add_argument("--out")
    p.set_defaults(fn=cmd_structure)

    p = sub.add_parser("settle", help="settle a commitment in a saved state")
    p.add_argument("--store-dir", required=True)
    p.add_argument("--commitment", required=True)
    p.add_argument("--outcome", required=True,
                   choices=["hit", "missed", "unknown"])
    p.add_argument("--date", required=True)
    p.set_defaults(fn=cmd_settle)

    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
