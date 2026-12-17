# Production structure engine — 生产版四结构引擎

This directory is the **actual production** structural-pattern engine
used by the author's daily research pipeline, published verbatim from
the frozen engine kit of 2026-12-08 — the same code and the same
parameter file that produced the daily scans. It is not a rewrite and
not a teaching distillation. The readable teaching detectors in
`src/zeyu/structures.py` exist so a newcomer can grasp the shapes in
ten minutes; this directory is the real thing they point to.

这里是作者每日研究流水线**实际在用的生产版**四结构检测引擎，逐字取自
2026-12-08 冻结引擎包——与每日扫描跑的是同一份代码、同一份参数。
`src/zeyu/structures.py` 里的教学版检测器是为了让新读者十分钟看懂
形状；这里是它们指向的真件。

## Contents

| File | What it is |
|---|---|
| `config/a1_pattern_config.yaml` | The full production parameter file: per-model windows (weekly primary / daily confirm), platform & volume gates, the complete 四渡赤水 (sidu_chishui) main-river parameter set (~60 gates), second_long_march, third_wave, second_platform_breakout, evidence-tier output policy, and the usage policy (no buy/sell, no "confirmed" wording, no target prices). |
| `a1_feature_builder.py` | Builds the feature dict the detector consumes (156 fields on a 300-bar series): moving averages, volume/amount structure, RSI/MACD, pivots, platform and sidu feature families. |
| `a1_structural_pattern_detector.py` | The four production detectors with wide/strict layering: `raw_hit → observe → watch / assist / risk_elevated / rejected`, hard/soft/invalid evidence accounting, missing-requirement lists, next-validation tasks and failure conditions per hit. |
| `a1_structure_evidence_engine.py` | Post-processes detection rows: key level & distance, trigger age, price-basis sanity, structure role and follow-up pool assignment. |
| `smoke_test.py` | Runs the whole chain on the synthetic mini pool and prints the layered result. |

## Input contract

Bars are pandas DataFrames with columns
`trade_date, open, high, low, close, volume, amount` — note
`trade_date`, not `date`. Two series are passed in parallel:
forward-adjusted bars (`qfq_bars`, used for structure) and raw bars
(`raw_bars`, used for price behaviour), per the config's `bars`
section. The public fixtures use `date`; `smoke_test.py` shows the
one-line rename.

## Run it

```
pip install pandas pyyaml
python3 production/smoke_test.py
```

Expected on `fixtures/pool-mini/SYN-001.csv` (300 synthetic bars):
three models return `observe / forming`, one is rejected at the
strict layer (四渡赤水 requires ≥420 daily bars), and the evidence
engine enriches the rows. On real full-history data the same code
feeds the daily judgement ledger described in `docs/`.

## What is still not here

Only operational material stays private: the author's real data pool,
real frozen judgements and settlement state, accounts and credentials,
and the daily scheduling glue. The method, the production parameters
and the production detectors are all in this repository — there is no
stricter hidden version of the structure engine.

参数与检测器已全量公开；仍不公开的只有运营材料：作者的真实数据池、
真实冻结判断与结算状态、账号凭据与每日调度胶水。
