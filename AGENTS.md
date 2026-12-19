# AGENTS.md — install guide for AI agents

You are installing the slidesmith-ppt-gen skill on behalf of a human. Follow
this guide in order; stop and ask the human whenever a precondition fails or a
choice below says to ask. [中文版](AGENTS-CN.md)

## Preconditions (check before touching anything)

1. Agent runtime with a skills directory (Claude Code: `~/.claude/skills/`;
   other runtimes: their equivalent). Ask the human which if ambiguous.
2. Node.js ≥ 20 or Bun — needed at deck-build time (`node --version`).
3. Python 3 ≥ 3.10 — scripts are stdlib-only (`python3 --version`).
4. Optional but recommended for visual QA: LibreOffice + poppler
   (`soffice`, `pdftoppm`), or Microsoft Office on Windows/macOS.
5. Optional for CJK fidelity QA: fonts Noto Sans CJK / Source Han Sans.

## Install

1. Obtain the repo (git clone or download the tarball).
2. Copy `skill/slidesmith-ppt-gen/` **as a whole directory** into the skills
   directory. The directory name must stay `slidesmith-ppt-gen`.
3. Do NOT edit anything inside the skill directory except `EXTEND.md`
   (created by init). Keep `EXTEND.md.example` untouched.

## Init (mandatory before first use)

Tell the human you are running init and what it will check. Then, from the
skill directory:

```bash
python3 scripts/detect.py          # environment probe (JSON report)
```

Walk the human through the choices with risks made explicit:

- **QA renderer**: office COM (real-PowerPoint preview) / LibreOffice
  (near-preview) / none (skip visual QA — say this out loud as a risk).
  Recommend what the probe actually found.
- **Font plan** (for CJK decks): fidelity path (Source Han Sans on both ends,
  trustworthy preview) vs compatibility path (Microsoft YaHei, preview becomes
  approximate). Present install commands if fonts are missing; let the human
  pick.
- Record the choices into `EXTEND.md` (start from `EXTEND.md.example`).

Smoke test before declaring success: build the demo deck, then run the chain —

```bash
cd scripts && npm install pptxgenjs --no-audit --no-fund
node build.mjs --deck ../../tests/fixtures/deck-demo --out /tmp/sspg-smoke.pptx
python3 patch_fonts.py /tmp/sspg-smoke.pptx --latin <latin> --ea "<ea family>"
python3 validate_lite.py /tmp/sspg-smoke.pptx
python3 render.py /tmp/sspg-smoke.pptx --outdir /tmp/sspg-smoke-thumbs   # if renderer != none
```

All steps must pass. Report: renderer, font plan, smoke result. Only then say
"installed".

## Update (human-initiated, diff first)

Never update on your own initiative. The human asks for an update; then:

1. Fetch the new version; show the human the CHANGELOG diff between their
   installed version and the target tag, plus a `git diff` summary of
   `skill/` changes.
2. Point out anything that touches `EXTEND.md` schema (fields are add-only by
   policy; flag if the release says otherwise).
3. Apply only after the human approves; re-run init's smoke test afterward.

## Uninstall

Remove the skill directory. Ask the human whether to keep `EXTEND.md` (their
machine config) before deleting anything.
