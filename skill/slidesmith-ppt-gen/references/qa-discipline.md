# QA Discipline / 三重质检纪律

Order is fixed; a deck that fails an earlier gate never reaches the next one.
/ 三门顺序固定，前门不过不进后门。

## Gate a — structural (validate_lite.py)

Non-negotiable: zip/XML/rels/contentTypes integrity. Fix the generator code,
never hand-edit packed XML. / 只改生成代码，不手改打包 XML。

## Gate b — rendered preview (render.py)

| engine | preview fidelity / 预览可信度 | note |
|---|---|---|
| office_com | = final truth / 即真渲染 | Windows/macOS + MS Office |
| soffice | ≈ near-final（CJK fidelity 路即真渲染；compat 路为近似） | Linux |
| none | no preview — MUST tell the user "未过视觉预检" | explicit downgrade |

## Gate c — visual + geometry (multimodal + bento_lint.py)

Judge ONLY these / 只判这五项:
1. text overflow / 文字溢出（含贴边）
2. element overlap / 元素重叠
3. clipped or cut-off content / 裁切残缺
4. out-of-bounds / 越界出画布
5. cross-page style consistency / 跨页风格一致（配色/字体/卡片语言）

Explicitly EXEMPT / 明确豁免（引擎级渲染差异，不判）:
shadow/gradient/chart 视觉差异 · antialiasing · 字距微差 · LibreOffice 与 Office
的图表布局算法差异。

## Fix loop & circuit breaker / 修复循环与熔断

- Only the failing page's module is rewritten; only that page re-renders. / 只重生成问题页。
- Same page, same defect, 2 rounds without convergence → STOP. / 同页同错 2 轮 → 熔断。
- Circuit breaker produces a decision table, ONE interruption total: / 熔断汇总一张决策表，全程只打断用户一次:

```markdown
| page | defect | rounds | options |
|------|--------|--------|---------|
| 5 | body overflow 3 lines | 2 | A 拆两页 / B 删减 30% 文案 / C 换 two-asym 版式 / D 保留标 WAIVED |
```

- Human picks; post-approval fix gets 1 verification pass (not counted in the 2 rounds).
- `WAIVED_METRIC_DRIFT` pages are listed in the delivery summary for manual
  review in real Office. / WAIVED 页进交付清单，建议真 Office 复核。
- compat 字体模式下 <15% 贴边/尾字溢出为 WARN：记录、不触发重生成。/ WARN in compat mode: log, don't regenerate.

## What QA must NEVER do / QA 三不

不静默改内容 · 不绕过人审 gate 替用户拍板 · 不为过检而缩小字号到下限以下
