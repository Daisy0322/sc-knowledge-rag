# Eval Iteration Log（面试口述稿）

每次改参/改策略后跑一次 `sc-rag-eval --label ... --note ...`，把结论补到这里。

## 模板

```text
### vX.Y · YYYY-MM-DD
- 改动：
- 原因：
- 命令：sc-rag-eval --label ... --note "..."
- 指标：recall@k=  citation=  refuse=
- 报告：eval/reports/run_...md
- 仍失败的典型题：
- 下一步：
```

## 三轮对照（开口先说这个）

| 版本 | 我改了什么 | recall@5 | citation_hit | answered_rate | 拒答（不该答 6 题） |
|---|---|---|---|---|---|
| v0.1 | 默认 hybrid + 用 RRF 去比 0.25 | 0.818 | 0.000（口径错） | ≈0（几乎全拒） | 6/6（碰巧全拒） |
| v0.1b | 修评估器分母；拆掉分数门控 | 0.818 | 0.818 | 1.000 | 0/6 |
| v0.1c | 口头「知识库未覆盖」→ `refused=true` | 0.818 | 0.946 | 0.841 | 6/6 |

一句话：检索这三轮没动（8 道 miss 题号相同）；动的是「怎么算 citation」和「什么叫拒答」。

---

### v0.1 · 2026-08-11 — baseline（指标被误读）

- 改动：默认 `.env`（hybrid / top_k=5 / SCORE_THRESHOLD=0.25），未改策略。
- 原因：先留一条可对比的基线。
- 命令：`sc-rag-eval --label v0.1-baseline --note "initial hybrid baseline"`
- 指标：recall@5=0.818  citation=0.000  refuse=6/6
- 报告：`eval/reports/run_20260811_172255_v0-1-baseline.md`
- 现象：检索其实到了（recall 0.818），但 citation 是 0；明细里大量 `refused=true`、`citation_sources=[]`。
- 根因：
  1. **评估器**：拒答时 citations 为空，却仍按「全部可答题」做分母，并标成 `cite_miss`（假阴性）。
  2. **门控量纲**：hybrid 把 **RRF≈0.01–0.03** 拿去和 `SCORE_THRESHOLD=0.25` 比 → 几乎全拒答。拒答 6/6 是「全拒」的副作用，不是真会识别无关问题。
- 仍失败的典型题：Q003 补货/采购、Q005–Q009 急单、Q028 准入、Q029/Q031 寄售、Q044 OTIF（这 8 道检索 miss 后面两轮都还在）。
- 下一步：先修评估口径和门控量纲，再谈 citation。

---

### v0.1b · 2026-08-14 — 修好口径，门控拆过了头

- 改动：
  1. 评估器拆开 `recall` / `answered_rate` / `citation_hit`（citation 分母改为「真正回答了的题」）。
  2. `ask()` 不再用 RRF 和 0.25 比较；hybrid 几乎只要有 hits 就进 `chat()`。
- 原因：v0.1 的 citation=0 是假阴性；RRF 和余弦阈值不在一个量纲。
- 命令：`sc-rag-eval --label v0.1b-fixed-metrics-gate --note "fix eval citation denom + remove RRF score gate for hybrid"`
- 指标：recall@5=0.818  citation=0.818  answered_rate=1.000  refuse=0/6
- 报告：`eval/reports/run_20260814_185148_v0-1b-fixed-metrics-gate.md`
- 读数：
  - citation 从 0 涨到 0.818，是因为现在真的在回答，且 citations = Top-5 来源，所以它几乎等于 recall，**不是引用组装变准了**。
  - 不该答 6 题变成 0/6：hybrid 总会捞到某段 SOP，代码层 `refused` 一直是 false。模型口头已经在说「知识库未覆盖」，评测不认。
  - 试过把 0.25 加回去：本轮所有 `gate_score` 都在 0.68–0.87，可答题和不该答题重叠，**0.25 分不开该不该答**。
- 仍失败的典型题：检索 miss 仍是那 8 道；外加 Q045–Q050 全部 refuse_miss（Q048 还拒完写了诗）。
- 下一步：只把门控和口头拒答对齐，先不动检索。

---

### v0.1c · 2026-08-15 — 口头拒答写成代码旗标

- 改动：`rag_service.ask()` 在 `chat()` 之后，若回答含「知识库未覆盖」，则 `refused=true`，回答裁成统一拒答文案，并清空 citations。（只改这一处；`.env` / 检索未动。）
- 原因：评测和 UI 看的是 `AskResult.refused`，不是回答原文。v0.1b 模型已经会口头拒，旗标却是 false。
- 命令：`sc-rag-eval --label v0.1c-verbal-refuse --note "map 知识库未覆盖 to refused=true"`
- 指标：recall@5=0.818  citation=0.946  answered_rate=0.841  refuse=6/6  answerable_refused=1
- 报告：`eval/reports/run_20260815_003155_v0-1c-verbal-refuse.md`
- 读数：
  - 不该答 6/6，Q048 不再附赠诗歌 → 这轮改动打中了目标。
  - citation 0.818→0.946：分母从 44 变成「真正回答了的 37 题」，找错文档后拒答的题不再拉低引用率，**检索没有变准**。
  - 代价：Q004「战略备料是否走默认阈值」金标文档已在 Top-5（SOP 写了不走默认），模型仍输出拒答标记 → `answerable_refused`。
- 仍失败的典型题：
  - 检索 miss 仍是 Q003 / Q005 / Q006 / Q009 / Q028 / Q029 / Q031 / Q044。
  - 其中多数改为拒答（比拿错 SOP 硬答安全）；**Q003、Q009 仍在错误资料上编答案**。
- 下一步：只动检索一类变量（急单 / 寄售↔VMI / OTIF+PDF）。不要和 Prompt、阈值混在一次 eval。

---

## 建议后续顺序（还没做的）

1. **检索**：针对那 8 道 miss（急单 SOP、寄售/VMI 同义词、OTIF 所在 PDF 是否入库成功）。
2. **误拒**：Q004 这类「资料里有、模型不敢用」——只改 Prompt 或证据拼接，不要和检索实验混跑。
3. ~~v0.2 只调 `SCORE_THRESHOLD=0.25`~~：已验证 dense 分与该不该答重叠，这条路径放弃。
4. **v0.4-vector-vs-hybrid**：专名/MOQ/EOL 上对比 `RETRIEVAL_MODE=vector`。

一次只改一类变量，面试才站得住。
