# 择阈照临 · Zeyu Zhaolin — Public Edition

> A research method for reading markets as interacting actors under
> constraints — and a discipline for writing judgements down, freezing
> them, and settling them against reality on a stated date.

**择阈照临** is an original cognitive framework created by its author
for studying how price, capital, organisation and context interact in
the Chinese A-share market. This repository is its public edition:
the method, a small zero-dependency Python toolkit, the production
structure engine verbatim, synthetic fixtures, and one fully worked
fictional example. It is **not** the author's private research
operation: it contains **no** real market judgements, accounts, data
pools or credentials, and everything in `fixtures/` and `examples/`
is synthetic.

中文摘要：本仓库是「择阈照临」研究方法的公开版——方法本体（双链独立
观察、四层关系、耦合三关、判断冻结与到期结算）、一套零依赖的教学
工具、生产版四结构引擎原件、合成数据案例与一份虚构样例。仓库不含
任何真实个股判断、私人数据或账号信息；合成数据不代表真实行情。

---

## 一、这个项目是什么

择阈照临是作者在多年 A 股研究中逐步长出来的一套**认识市场的方法**，
以及把这套方法落成每日可执行、可核对流程的系统。它不是一个选股
策略包，也不是一套指标公式。它关心的核心问题只有一个：

> 面对一个正在演变的市场对象，怎样形成一个**能被现实裁决**的判断，
> 并且在现实给出答案之后，老老实实地结算它？

所以这个项目里有两样东西，一样是「怎么想」（方法本体，见 `docs/`），
一样是「怎么把想法变成不会赖账的记录」（判断账本、来源回执、四结构
检测引擎，见 `src/zeyu/` 与 `production/`）。前者是魂，后者是让魂
每天落地、并且事后可查的骨架。

## 二、它要解决的三个老毛病

这套方法是对三种常见研究失败的回应：

1. **事后改口。** 判断当时怎么想的没留痕，涨了跌了都能圆回来。
   对策：判断在结果出来之前**冻结落账**——时点、依据、权重、竞争
   路径、触发线、结算日一次写全；后来改主意可以，但必须**另记一笔
   修订**，不许覆盖原文。账本带哈希链，悄悄改字会被任何人验出来。
2. **拿热闹当机制。** 成交放量、资金流数字好看，就被当成「有资金
   在做这件事」的证据。对策：**量只是价的伴随读数，不是资的证据**；
   资层只认能指认行动者与约束的合格证据，指认不出就记「未知」，
   未知不许当反证用。
3. **判断从不结算。** 看法发出去就结束了，对错无人追问，经验于是
   无法积累。对策：每笔冻结判断自带**结算日与区分性预言**——到期
   按预先写好的条件判成立、失效或未定，失效要写明哪条依赖跟着
   撤回、哪些判断保留、哪条旧路径重开。

## 三、方法骨架

完整表述在 `docs/method-v3.1.md`，这里给一张能抓住全貌的地图：

- **双链独立观察。** 同一个对象走两条链：A 链看结构与趋势（价格
  形态走到了哪一步），B 链做择阈推理（谁在行动、阈值在哪、条件
  怎样变）。两条链**先各自冻结原始观察，再互相校验**——不许一条
  链改写另一条链的观察，否则校验就成了自说自话。
- **四层读关系。** 价、资、局、势四层不是四个格子，而是一张互相
  触发的关系网：价格出现异常，必须反查背后的资、局、势发生了
  什么；任何一层的读数想升级成判断，都要说清它与其它层的耦合。
- **耦合三关。** 声称「A 带动 B」之前过三关：传导机制说得通吗？
  成立条件现在满足吗？有没有**能区分竞争解释**的证据？过不了关
  的耦合只许低权重出生，并注明待证。
- **主体约束。** 先问是谁在行动、他受什么现实约束、还剩多少筹码
  和退路，再去解读价格的起伏。拆不出具体行动者，就老实记
  UNIDENTIFIABLE，不许用「主力」「资金」这类笼统词把看不清的
  地方糊过去。
- **来源纪律。** 每条外部信息进系统先领一张**回执**：来源、时点、
  口径、它能证明什么。回执只准入「观察」，不准入「机制」——看到
  一条消息，不等于知道了背后的因果。规格见 `docs/sources.md`。
- **判断冻结与结算。** 见上节。账本格式见 `docs/ledger.md`。

## 四、四个结构模型

四结构是 A 链的四个基本形态识别器，是共同维护的工作版本，
不是定论。生产版检测器与全部参数在 `production/`：

- **四渡赤水**：价格围绕同一主河岸区域反复试探、多次往返，
  争夺同一片地；只有在第三、第四次试探之后突破站稳或回踩再起，
  才算成型。旧战场只定背景，不参与计数。
- **二次长征**：一段完整上升之后长期休整消化，在高位附近再
  积蓄，然后二次启程——第二次行情不是第一次的余波，而是新的
  一程。
- **大三浪**：第一浪上升、第二浪回调但守住第一浪中点之上、
  第三浪越过第一浪高点——主升段的经典骨架，关键在回调的
  守位与第三浪的越顶。
- **二次平台突破**：两个依次抬高的平台，第二个平台被放量
  突破并经回踩确认——台阶式上行的确认形态。

教学版检测器在 `src/zeyu/structures.py`，十分钟能看懂形状；
生产版在 `production/`，带周线主判、日线确认、宽严双层分级
（raw_hit → observe → watch / assist / rejected）与逐项证据
核算，两者是同一套东西的两个精度。

## 五、系统每天怎么跑

把方法放进每日节奏，大致是一个闭环：

全市场日线入池 → 四结构扫描出候选 → 证据分层（宽层召回、
严层确认）→ 双链独立观察后互校 → 合格的判断冻结落账 →
到期逐笔结算 → 失效判断写依赖传播、修订另记 → 状态滚入
次日，成为新判断的参照。

公开版把这个闭环里可复用的部分都给了：数据层契约
（`docs/data-layer.md`）、账本、回执、四结构引擎、一个虚构的
完整周期样例（`examples/sample-output/`：冻结判断、来源回执、
到期结算与修订，四件齐全）。仍留在作者私人一侧的只有运营
材料：真实数据池、真实判断与结算状态、账号凭据与调度胶水。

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

```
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

If you cannot, the docs have failed, not you — `docs/method-v3.1.md` is the next read.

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
