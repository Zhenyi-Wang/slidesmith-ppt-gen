# Planning Board Template / 策划稿模板

The planning board is the ONLY content & layout truth source (设计文档 §3-4).
Nothing generates until the human approves it. / 策划稿是内容与版式的唯一真相源，人审定稿前不生成。

## Top summary table / 顶部全盘摘要表（30 秒扫全局）

```markdown
| # | page title | type | layout | assets | data | risk | time |
|---|-----------|------|--------|--------|------|------|
| 1 | 封面 | hero | full-bleed | svg-bg | — | — | 1min |
| 2 | 为什么是原生元素 | native | hero-top | none | — | — |
| 5 | 市场规模 | native | single-focus | user@q3.png | 2×[PLACEHOLDER] | ⚠ 数据未定 | 3min |
```

## Per-page sticky note / 逐页便利贴（每页 ≤8 行正文）

```markdown
### P3 · 市场规模          ← 页标题（= slide 标题）
- type: native             ← native | hero
- layout: single-focus     ← 见 bento-layouts.md 词汇表
- cards:                   ← 卡片清单，坐标用 1280×720 设计 px
  - main(x=64,y=128,w=1152,h=464): 增长曲线 · 原生 line chart · [SRC:mkt-2026]
- notes: 引用口径与讲稿要点落 speaker notes
```

## Time budget / 时长预算（有时长需求的 deck 必做）

Stage 1 captures target minutes; stage 4 assigns per-page minutes (section
pages ~0.5min, content 2-4min, cover 1min) with section subtotals and a
grand total vs target including Q&A buffer. Off by >10% → fix page count or
depth at the planning layer, not while presenting. / 阶段 1 采集目标时长，
阶段 4 逐页配速+分部小计+总对照（含 Q&A 缓冲），偏差 >10% 在策划层调页数详略。

## Hard rules / 硬规则

- Every card rect goes into `lint.json` (bento_lint manifest) verbatim. / 卡片矩形逐字进 lint manifest。
- Every number carries a tag: `[SRC:id]` / `[CALC]` / `[PLACEHOLDER]`. / 数字必须带标签。
- Asset gaps are declared HERE, not discovered mid-build. / 素材缺口在这里暴露。
- Hero pages: background SVG must be textless; text lives in native boxes. / hero 底图禁字。
- >12 pages: review chapter by chapter, but the summary table always covers all. / 长 deck 分章审。
