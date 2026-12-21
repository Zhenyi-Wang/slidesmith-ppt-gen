# slidesmith-ppt-gen

An agent skill that turns a topic into a **native, fully editable .pptx** —
plan-first, font-disciplined, and self-checking. Runs inside your CLI agent
(Claude Code and compatible runtimes), fully local, no browser, no cloud.

[中文](README-CN.md)

## Install with your agent

Paste this into your AI agent:

> Install the slidesmith-ppt-gen skill from
> https://github.com/Zhenyi-Wang/slidesmith-ppt-gen into my agent's skills
> directory, following AGENTS.md. Check the preconditions first; if anything
> is missing (Node 20+, Python 3, a skills directory), stop and ask me before
> continuing. Run its init afterward and report the detected QA renderer and
> font plan.

## What you get

- **Plan before pixels** — the agent interviews you, researches the topic,
  drafts a pyramid outline, then shows a per-page planning board (sticky-note
  wall) for your review. Nothing is generated until you sign off.
- **Native output** — text boxes, cards, charts are real PowerPoint objects.
  Edit any word afterward without regenerating. Hero pages use a textless SVG
  background with native text on top.
- **CJK font discipline** — latin/ea slot handling patched into every run,
  theme and chart XML, with calibrated line-height data. What the QA preview
  shows is what PowerPoint renders.
- **Triple QA gate** — structural validation → local rendering (Office COM /
  LibreOffice) → page-by-page multimodal visual inspection, plus deterministic
  geometry lint. Problems that survive two fix rounds come back to you as a
  one-question decision table instead of an infinite loop.
- **init mode** — one command detects your environment, offers font/renderer
  options with explicit risk labels, runs an end-to-end smoke test.

## Usage

Talk to your agent:

- "用 slidesmith 做一份 8 页的 Dify 产品介绍，受众是高校信息中心"
- "基于 .slidesmith/xxx/ 的策划稿把第 5 页的数字换成 Q3 实际值"
- "把这个 deck 的第 2 页重新设计"（edit 模式，保留你手改过的内容）

Options live in `EXTEND.md` (written by init): QA renderer, font plan,
research policy, output defaults — every machine its own, every choice yours.

## Requirements

| | required | optional |
|---|---|---|
| Node.js ≥ 20 (or Bun) | ✔ for deck build (pptxgenjs) | |
| Python 3 ≥ 3.10 | ✔ stdlib-only scripts | |
| LibreOffice + poppler | | visual QA on Linux (recommended) |
| Microsoft Office | | visual QA via COM on Windows/macOS |
| Noto Sans CJK / Source Han Sans | | CJK fidelity QA path |

## Limitations (honest list)

Font embedding not supported (manual embed guide included) · RTL not
supported · WPS compatibility is rule-level (validated against Office/
LibreOffice rendering) · no animations/transitions/SmartArt.

## Architecture

```
planning.md (人审真相源) ─┐
theme.json (冻结风格源)  ─┼─► build.mjs ─► patch_fonts.py ─► validate_lite.py
chapters/chNN.mjs ───────┘        │                                │
                                  ▼                                ▼
                          resvg (hero bg)                    render.py (PNG)
                                                                   │
                                              bento_lint.py + 多模态逐页检查 ◄┘
```

Design decisions and rationale: [docs/design-v2.md](docs/design-v2.md)

## Credits

### Direct inspiration

- [Sandun's PPT Agent thread on linux.do](https://linux.do/t/topic/1782304) — the
  consultant-style pipeline this skill inherits (requirement interview → retrieval →
  pyramid outline → planning draft → design execution), the sticky-note planning draft,
  and the Bento Grid card-layout vocabulary. Its whole-page-SVG route is deliberately
  replaced here with native pptxgenjs pages plus textless hero-SVG backgrounds
  (see [Limitations](#limitations-honest-list)).
- [anthropics/skills](https://github.com/anthropics/skills) — the pptx skill's
  engineering practices (Apache-2.0) shaped this project's font-slot and QA discipline;
  every distilled rule was re-verified and rewritten from our own experiments.

### Indirect reference

- [hugohe3/ppt-master](https://github.com/hugohe3/ppt-master) (MIT) — community-documented
  costs of SVG→DrawingML conversion; a key reason hero pages rasterize textless SVG to PNG
  instead of importing raw SVG.
- [openai/skills](https://github.com/openai/skills) — independent evidence that slide
  skills converge on pptxgenjs with render-based QA.
- [Poy-Coder/cjk-pptx-engine](https://github.com/Poy-Coder/cjk-pptx-engine) — source of the
  calibrated CJK line-height coefficients referenced in `references/typography-cjk.md`.

### Built on

- [PptxGenJS](https://github.com/gitbrent/PptxGenJS) — generation engine
- [@resvg/resvg-js](https://github.com/thx/resvg-js) — hero background rasterization
- [lucide](https://github.com/lucide-icons/lucide) — optional icon pack (`lucide-static`)
- [LibreOffice](https://www.libreoffice.org/) — headless render path for visual QA on Linux

All code in this repo is original.

## License

## License

Apache-2.0 — see [LICENSE](LICENSE).
