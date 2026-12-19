# CJK Typography Discipline / 中日韩排版纪律

## Slot system / 槽位制（底层机制）

OOXML carries three font slots per run: `<a:latin>` (western), `<a:ea>`
(east-asian), `<a:cs>` (complex). CJK glyphs resolve through `ea`; latin text
through `latin` — mixed-language lines split naturally. / 每个 run 三槽位，
中文走 ea、西文走 latin，中英混排天然分流。

**pptxgenjs writes only the latin slot** (verified against its source). The
`ea` slot on every run, the theme, AND chart XML must be injected post-build by
`patch_fonts.py` — missing chart XML is how Chinese chart labels fall back to
SimSun in Office/WPS. / patch_fonts 覆盖 slides/theme/charts 三处，漏图表 XML
是图表中文回退宋体的根因。

## Family-name trap / 字族名陷阱

The same font ships under different family names per OS / 同一字体跨系统名字不同:
`Source Han Sans SC` = `思源黑体` = `Noto Sans CJK SC`（Google 渠道名）。
Always use the family name **实测自本机** (detect.py), never a guessed one.
/ 一律用 detect.py 实测的 family name。

Variable fonts (VF) are rejected: LibreOffice and older Office render them
poorly — install the static OTF releases. / 可变字体拒绝使用，装静态版。

## Calibrated metrics / 校准数据

Line-height factors (real-font measurements, credited to the open-source
cjk-pptx-engine project's calibration): / 真字体实测行高系数（来自开源
cjk-pptx-engine 的校准数据）:

| font | natural line height / 自然行高 |
|---|---|
| Microsoft YaHei 微软雅黑 | ≈ 1.34 × font size |
| SimSun / 宋体系 | ≈ 1.16 × font size |
| Noto/Source Han CJK | 同源同度量，与雅黑差异 ≤5% |

Rules / 规则:
- Explicit fixed line spacing everywhere: `lineSpacing = fontSize × LINE_FACTOR (1.4)` —
  never multiple-of line spacing on mixed-script paragraphs (dual-font
  ascent/descent stacking drifts). / 显式磅值行距，混排段落禁倍率行距。
- Text boxes reserve 12–15% height slack beyond measured need. / 文本框预留余量。
- Minimum font 12pt (bento_lint enforces on explicit runs). / 最小字号 12pt。
- compat mode (ea=Microsoft YaHei, QA renders Noto): overflow verdicts are
  advisory only; decks get a manual-review note. / 兼容路 QA 结论降级为 advisory。

## Delivery risk notes / 交付风险明示（必须写进交付摘要）

- fidelity path: recipients without Source Han Sans see a fallback (usually
  SimSun) — include the manual embed guide: PowerPoint → Options → Save →
  "Embed fonts in the file". / 保真路：接收方缺字体会回退宋体，附手动嵌入指引。
- WPS: rule-level compatibility only (standard chart types, 15% padding, ea
  slots patched); rendering validated against Office/LibreOffice. / WPS 规则级兼容。
- Font embedding is NOT automated in v1. / v1 不做自动嵌入。
