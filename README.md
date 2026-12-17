# 择阈照临 · Zeyu Zhaolin — Public Edition

> A research method for reading markets as interacting actors under
> constraints — and a discipline for writing judgements down, freezing
> them, and settling them against reality on a stated date.

**择阈照临** is an original cognitive framework created by its author
for studying how price, capital, organisation and context interact in
the Chinese A-share market. This repository is its public teaching
edition: the method, a small zero-dependency Python toolkit, synthetic
fixtures, and one fully worked fictional example. It is **not** the
author's private research system, contains **no** real market
judgements, accounts, data pools or credentials, and everything in
`fixtures/` and `examples/` is synthetic.

中文摘要：本仓库是「择阈照临」研究方法的公开教学版——方法本体
（双链独立观察、四层关系、耦合三关、判断冻结与到期结算）、一套
零依赖的 Python 工具、合成数据案例与一份虚构样例。仓库不含任何
真实个股判断、私人数据或账号信息；合成数据不代表真实行情。

## What this is / is not

**It is**

- a *method*: how to form a judgement so that reality can grade it;
- a *ledger discipline*: frozen judgements carry a hash chain, so a
  quiet rewrite is detectable by anyone;
- a *source discipline*: every fetch gets a receipt, and a receipt
  admits an observation — never a mechanism claim;
- runnable offline in 30 minutes with nothing but Python 3.11+.

**It is not**

- investment advice, a stock-picking service, or a signal generator;
- the author's live operation: his real full-market data pool, his
  real frozen judgements and settlement state, and his accounts stay
  private. The production structure engine itself — code and full
  parameter file — **is** included, verbatim, under `production/`;
- a claim that the method is profitable. Its claim is narrower and
  testable: judgements written this way can be *checked*.

## The 30-minute path

You need Python 3.11+ and nothing else — no API key, no account.

```bash
git clone <this-repo> && cd zeyu-zhaolin-cloud
export PYTHONPATH=src

# 1) Replay a synthetic research case (about minute 5)
python3 -m zeyu replay --fixture fixtures/case.json --store-dir work/demo
#    Run it again — the second run must report "new_commits": 0.
#    Nothing was rewritten; the ledger proves it.

# 2) Scan a synthetic mini pool with the four structural detectors
#    (about minute 15)
python3 -m zeyu structure --pool fixtures/pool-mini --as-of 2025-12-31 \
    --out work/scan.json
#    Compare with fixtures/expected/structure_expected.json.

# 3) Read one complete worked period (about minute 25)
#    examples/sample-output/ — a fictional frozen judgement, its
#    source receipts, its settlement, and a later revision recorded
#    as a new entry rather than an edit.
```

By minute 30 you should be able to answer, in your own words:

1. Why are the two chains (structure / reasoning) frozen separately
   before they are allowed to meet?
2. Why must a judgement carry a deadline and a falsifying condition
   *before* the outcome is known?
3. Why does a data receipt distinguish "observation admitted" from
   "mechanism admitted"?

If you cannot, the docs have failed, not you — `docs/method-v3.1.md`
is the next read.

## Layout

```
docs/        the method (v3.1), the data layer, the ledger format,
             the source-receipt specification
src/zeyu/    ledger.py · graph.py · sources.py · structures.py ·
             pool.py · cli.py   (standard library only)
fixtures/    case.json (synthetic research case with expected end
             state) and pool-mini/ (24 fictional daily series)
examples/    one complete fictional worked period
tests/       offline unit tests:  python3 -m unittest discover -s tests

production/  the production structure engine, verbatim: feature
             builder, the four detectors with wide/strict layering,
             the evidence engine, and the full parameter file
             (config/a1_pattern_config.yaml). Needs pandas.
```

## Method provenance

「择阈照临」 and its core terms are the author's original concepts.
Quoted original-wording passages in `docs/` are marked as such and
remain the author's; see `LICENSE-DOCS`. Engineering interpretations
and this teaching implementation are marked as interpretations where
they appear. A summary is an entrance, not the thought itself.

## Disclaimer

This project is a research method and software for study. **It is not
investment advice.** Synthetic data does not represent real markets;
any historical settlement records illustrate a bookkeeping discipline
and do not predict future performance. You are solely responsible for
your own decisions and outcomes.

## License

Code: MIT (see `LICENSE`). Method documents in `docs/`: CC BY 4.0,
with quoted original-wording passages reserved (see `LICENSE-DOCS`).
