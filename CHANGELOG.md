# Changelog

All notable changes to this project are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/); versioning is semver.

## [Unreleased]

### Added
- Design doc v2 (pipeline, font discipline, triple QA, init mode) — docs/design-v2.md
- `validate_lite.py`: stdlib OOXML structural validator (9 checks, fix-hint errors)
- `patch_fonts.py`: latin/ea slot patcher across slides/theme/charts XML (minidom, prefix-safe, idempotent)
- `render.py`: QA render adapter — soffice channel + engine routing (office_com/osascript probes land in M3)
- `build.mjs`: single-instance deck orchestrator with static contract gate (chapter modules, frozen theme)
- Demo fixture: 3-page vertical slice (hero / Bento / native chart) passing the full local chain
- Bento layout vocabulary reference; bilingual docs pair; Apache-2.0 license
