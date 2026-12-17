# 样例期 · 来源回执卡（虚构来源）

```json
{
  "receipt": "zeyu.source-receipt/1",
  "provider": "synthetic-exchange",
  "operation": "daily_bars",
  "params": {"symbol": "SYN-001"},
  "raw_sha256": "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
  "captured_at": "2026-01-05T16:10:00+08:00",
  "source_observed_at": "2026-01-05",
  "coverage": {"denominator": 24, "returned": 24,
               "invalid_rows": 0, "future_rows": 0, "ratio": 1.0},
  "quality_issues": [],
  "admission": "admitted",
  "mechanism_claim_admitted": false
}
```

```json
{
  "receipt": "zeyu.source-receipt/1",
  "provider": "synthetic-filing-service",
  "operation": "capacity_disclosure",
  "params": {"symbol": "SYN-001", "document": "quarterly-note"},
  "raw_sha256": "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd",
  "captured_at": "2026-01-05T09:30:00+08:00",
  "source_observed_at": "2026-01-02",
  "coverage": {"denominator": 1, "returned": 1,
               "invalid_rows": 0, "future_rows": 0, "ratio": 1.0},
  "quality_issues": ["figures_are_management_estimates_unverified"],
  "admission": "eligible",
  "mechanism_claim_admitted": false
}
```

注意第二张卡只到 eligible：它支持「约束缓解」这条*观察*进入
研究，但披露数字是管理层估计、未核——观察准入与机制准入
的区别就在这里。
