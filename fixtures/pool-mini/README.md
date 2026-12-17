# pool-mini — synthetic data

All 24 series in this directory (SYN-001 … SYN-024) are **generated
by `scripts/generate_pool_mini.py` from seeded formulas**. They are
not real securities, not real prices, and must never be presented as
market data. Shapes are deliberately simple (trend / platform /
re-accumulation / flat / decline / random walk) so the four
detectors in `src/zeyu/structures.py` can be studied against known
ground truth.
