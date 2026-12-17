# 判断账本：事件账格式与重放校验

## 为什么需要账本

"判断先冻结、到期再结算"如果只靠自觉，冻结件随时可以被
悄悄改好。账本的作用是让改写**可被发现**：

- 每条事件带 `prev_hash`（前一条事件的哈希）与自身 `hash`；
- 改动任何一条历史事件，它之后所有哈希全部对不上；
- 物化状态（当前研究图）必须能由事件账完整重放复现，
  对不上即说明状态被绕过账本修改过。

## 事件类型

| kind | 含义 |
|---|---|
| `evidence` | 一条证据登记（来源、发布时间、内容哈希） |
| `node` | 一个研究节点落盘（观察/事实/解释/判断承诺） |
| `settlement` | 一个判断承诺到期结算（hit / missed / unknown） |

事件 ID 幂等：同一 ID 同一载荷重复提交返回原事件、不新增；
同一 ID 异载荷直接报错——这是"修订另记、不覆盖"的机器表达。

## 判断承诺（commitment）的四条规则

1. 只能以未来为期限登记；事后追认已发生的结果不是预言。
2. 登记时必须同时写明区分性条件（什么算成立、什么算不成立）。
3. 只能在到期日或之后结算。
4. 结算结果三选一：`hit`、`missed`、`unknown`。已结算的承诺
   不可再改；认识变了，登记新的承诺并引用旧的。

## 与研究图的关系

`graph.py` 的每个动作（加证据、加节点、结算）都会在账本里
留一条事件。`ResearchGraph.verify()` 做三件事：验哈希链、
重放计数、与状态逐项比对。交付前的提交回执建议包含：产物
路径、内容哈希、前序哈希、时点——发布前回读校验一致，
才算交付完成。

## 本地命令

```bash
export PYTHONPATH=src
python3 -m zeyu replay --fixture fixtures/case.json --store-dir work/demo
python3 -m zeyu replay --fixture fixtures/case.json --store-dir work/demo
# 第二次：new_commits = 0
python3 -m zeyu settle --store-dir work/demo \
    --commitment <id> --outcome hit --date <YYYY-MM-DD>
```
