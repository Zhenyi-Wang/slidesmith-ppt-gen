# Changelog

All notable changes to this project are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/); versioning is semver.

## [Unreleased]

### Added
- Requirement interview asks one question at a time (brainstorming-style: read materials first, open questions before choices, playback), per 2026-12-25
- Optional background recon (light web scan) after audience/why are known and before content/style questions: 3–5 searches for breadth only, never cited on slides, saved to `.slidesmith/<slug>/recon.md`
- Post-research revision gate: if findings contradict the agreed sketch or suggest a better structure, stop with a change proposal; `EXTEND.workflow.research_revision` = `ask` (default) | `auto` | `off`
- Requirement interview ends with a rough layout sketch before research (blocks, pages per block, minutes per block, per-block data need & research depth) used to scope research and allocate depth per block
- Requirement interview always asks research depth (snapshot / standard / deep) with what each buys and a recommendation
- Interview questions prefer concrete options (2–4 choices with trade-offs and a recommendation): call `AskUserQuestion` when available; otherwise fall back to a numbered list `1. xx / 2. xx / 其他，直接回复我` in plain text
- Citation policy + optional References page: interview choices (none / plain / standard style; reference page yes/no), `EXTEND.workflow.citation_style` and `reference_page` (add-only), reference page flows through outline → planning board → chapter module (reads `research.json`) → QA → delivery
- Configurable canvas aspect ratio: `theme.json` `canvas: {w,h}` or `aspect` (16:9 → 1280×720, 16:10 → 1280×800, 4:3 → 1280×960, any landscape `W:H` with width 1280); `coords.mjs` gains `configureCanvas` / `aspectToCanvas`, `build.mjs` lays out page number from the canvas, `bento_lint.py` reads the real `<p:sldSz>` and `manifest.canvas`, `qa_raster.mjs` gains `--canvas WxH`
- Design doc v2 (pipeline, font discipline, triple QA, init mode) — docs/design-v2.md
- `validate_lite.py`: stdlib OOXML structural validator (9 checks, fix-hint errors)
- `patch_fonts.py`: latin/ea slot patcher across slides/theme/charts XML (minidom, prefix-safe, idempotent)
- `render.py`: QA render adapter — soffice channel + engine routing (office_com/osascript probes land in M3)
- `build.mjs`: single-instance deck orchestrator with static contract gate (chapter modules, frozen theme)
- Demo fixture: 3-page vertical slice (hero / Bento / native chart) passing the full local chain
- Bento layout vocabulary reference; bilingual docs pair; Apache-2.0 license
