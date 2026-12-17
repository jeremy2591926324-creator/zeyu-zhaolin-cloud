"""End-to-end smoke test of the production structure engine.

Runs feature builder -> detector -> evidence engine on one synthetic
series from fixtures/pool-mini.  Requires pandas.

    pip install pandas
    python3 production/smoke_test.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import pandas as pd  # noqa: E402

from a1_feature_builder import A1FeatureBuilder  # noqa: E402
from a1_structural_pattern_detector import A1StructuralPatternDetector  # noqa: E402
from a1_structure_evidence_engine import enrich_structure_evidence_row  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
CSV = ROOT / "fixtures" / "pool-mini" / "SYN-001.csv"


def main() -> int:
    bars = pd.read_csv(CSV).rename(columns={"date": "trade_date"})
    as_of = str(bars["trade_date"].iloc[-1])
    feature = A1FeatureBuilder({}).build(
        bars, bars, code="SYN-001", name="synthetic-001",
        as_of_date=as_of, run_id="smoke", history_window=len(bars))
    print(f"features: {len(feature)} keys, missing={feature.get('missing_fields')}")
    out = A1StructuralPatternDetector({}).detect(
        qfq_bars=bars, raw_bars=bars, feature=feature,
        as_of_date=as_of, run_id="smoke")
    for row in out["detections"]:
        print(f"{row['model_id']}: {row.get('a1_status')} / {row.get('stage')}")
    print(f"raw_hits={len(out['raw_hits'])} "
          f"watch={len(out['strict_layer']['watch'])} "
          f"assist={len(out['strict_layer']['assist'])} "
          f"rejected={len(out['strict_layer']['rejected'])}")
    if out["detections"]:
        enriched = enrich_structure_evidence_row(dict(out["detections"][0]))
        print(f"evidence engine: {enriched.get('a1_engine_version')} "
              f"role={enriched.get('structure_role')}")
    print("SMOKE OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
