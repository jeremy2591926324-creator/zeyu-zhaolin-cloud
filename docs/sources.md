# 来源回执卡：取数先回执，准入分两级

## 回执卡字段（zeyu.source-receipt/1）

每次取数先产出一张回执，再谈数据能支持什么：

| 字段 | 说明 |
|---|---|
| provider / operation | 来源与操作名 |
| params | 参数（白名单校验，不许任意 URL 抓取） |
| raw_sha256 | 原始字节哈希，原文可复核 |
| captured_at | *我们*取得它的时点 |
| source_observed_at | *数据本身*所指的时点 |
| coverage | 分母 / 返回数 / 无效行 / 未来行数 / 覆盖率 |
| quality_issues | 明写的问题（如单位未核、交易日历未核） |
| admission | pending → eligible → admitted，逐级前进 |
| mechanism_claim_admitted | **恒为 false** |

双时钟必须分开：数据所指时点、来源发布时点、我们取得时点
不是一回事。把取得时间当成数据新鲜度，是最常见的自欺。

## 准入的两级含义

- **观察准入**（admitted）：这条来源观察可以进入研究——
  它真实、时点清楚、覆盖可述。
- **机制准入**：回执永远不给。"取到了数据"只准入观察，
  不准入"机制为真"。某个主体的能力与承诺（资层）需要
  行为级证据，厂商估算的资金流、成交数量都不构成。

## 取数端的硬约束（适配器规范）

自己写适配器时照此办理：

1. 官方文档/原文只许固定白名单，不许任意 URL；
2. 不跟随重定向到未审核的主机；
3. 单次响应大小、请求数有界，超限留缺口回执而不是硬塞；
4. **未来行直接排除并计数**：数据时点晚于研究 as-of 的行
   不许进入判断（例如当日未收盘的 bar 在盘中不可用）；
5. 失败也是回执：未取到就逐项记未取到，不许用旧数据顶替
   还不标注。

## 示例

```json
{
  "receipt": "zeyu.source-receipt/1",
  "provider": "synthetic-exchange",
  "operation": "daily_bars",
  "params": {"symbol": "SYN-001"},
  "raw_sha256": "<sha256 of raw bytes>",
  "captured_at": "2026-01-05T16:10:00+08:00",
  "source_observed_at": "2026-01-05",
  "coverage": {"denominator": 1, "returned": 1,
               "invalid_rows": 0, "future_rows": 0, "ratio": 1.0},
  "quality_issues": [],
  "admission": "admitted",
  "mechanism_claim_admitted": false
}
```

`src/zeyu/sources.py` 是这张卡的可执行定义：准入只能逐级
前进，eligible 要求分母已知，未来行必须先记为质量问题，
机制准入字段一旦为 true 直接构造失败。
