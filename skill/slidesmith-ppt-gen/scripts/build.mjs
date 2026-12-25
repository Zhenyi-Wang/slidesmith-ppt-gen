// build.mjs — single entry that assembles a deck from chapter modules.
// Usage: node build.mjs --deck <workdir> --out <deck.pptx>
//   <workdir>/theme.json      style instance (validated, then frozen)
//   <workdir>/chapters/chNN.mjs  export default buildChapter(pres, ctx) => void
//
// Contract (see docs/design-v2.md §3-5, §5 模块契约):
// - exactly ONE PptxGenJS instance, created HERE, never in chapters
// - theme is deep-frozen before injection; chapters get ctx.theme read-only
// - footers / page numbers are injected HERE, chapters never draw them
// - chapters are pure functions of (pres, ctx); colors only via ctx.theme,
//   geometry only via ctx.coords, images only via ctx.assets

import { createRequire } from 'module';
import { readdirSync, readFileSync, existsSync } from 'fs';
import { join, basename } from 'path';
import { pathToFileURL } from 'url';
import { deepFreeze } from './freeze.mjs';
import { slideLayout, DESIGN_W, DESIGN_H, pxToIn, pxToEmu, box, fullBleed, configureCanvas, aspectToCanvas } from './coords.mjs';

const require = createRequire(import.meta.url);
const PptxGenJS = require('pptxgenjs');

// ---------- static gate: chapter modules must respect the contract ----------
function gateChapterFile(path, src) {
  const fail = (msg) => { throw new Error(`[gate] ${basename(path)}: ${msg}`); };
  if (/new\s+PptxGenJS/.test(src)) fail('chapters must not create PptxGenJS instances (single-instance rule)');
  if (/defineSlideMaster|defineLayout/.test(src)) fail('masters/layouts are owned by build.mjs');
  if (/slideNumber\s*:/.test(src)) fail('page numbers are injected by build.mjs');
  if (/addSlide\(\s*\)/.test(src)) fail('addSlide() must specify { masterName: … }');
  // bare hex colors: only place hex may appear is inside ctx.theme / ctx import
  const hexLits = src.match(/['"][0-9A-Fa-f]{6}['"]/g) || [];
  if (hexLits.length) fail(`bare hex color literal(s) ${hexLits.join(', ')} — use ctx.theme.colors`);
  // hardcoded *paths* are forbidden; bare asset names via ctx.assets.file('name.ext') are the sanctioned form
  const imgPaths = src.match(/['"][^'"]*[\\/][^'"]*\.(png|jpe?g|svg)['"]/gi) || [];
  if (imgPaths.length) fail(`hardcoded image path(s) ${imgPaths.join(', ')} — use ctx.assets`);
}

// ---------- args ----------
function parseArgs() {
  const a = process.argv.slice(2);
  const get = (k) => { const i = a.indexOf(k); return i >= 0 ? a[i + 1] : undefined; };
  const deck = get('--deck');
  const out = get('--out') ?? 'deck.pptx';
  if (!deck || !existsSync(deck)) {
    console.error('Usage: node build.mjs --deck <workdir> [--out deck.pptx]');
    process.exit(2);
  }
  return { deck, out };
}

// ---------- theme loading ----------
function loadTheme(deckDir) {
  const p = join(deckDir, 'theme.json');
  if (!existsSync(p)) { console.error(`missing ${p} — run the planning stage first`); process.exit(2); }
  const t = JSON.parse(readFileSync(p, 'utf8'));
  if (t.meta?.deckContract !== 1) throw new Error('theme.json meta.deckContract must be 1 (see design §7)');
  // canvas: priority theme.canvas {w,h} > theme.aspect ("16:9" 等) > 默认 1280×720
  const cv = t.canvas?.w && t.canvas?.h ? t.canvas : (t.aspect ? aspectToCanvas(t.aspect) : { w: 1280, h: 720 });
  configureCanvas(cv.w, cv.h);
  return deepFreeze({ ...t, canvas: { w: Math.round(Number(cv.w)), h: Math.round(Number(cv.h)) } });
}

// ---------- main ----------
const { deck, out } = parseArgs();
const theme = loadTheme(deck);

const chDir = join(deck, 'chapters');
const files = existsSync(chDir)
  ? readdirSync(chDir).filter((f) => /^ch\d+.*\.mjs$/.test(f)).sort()
  : [];
if (!files.length) { console.error(`no chapters found in ${chDir}`); process.exit(2); }

const assets = {
  root: join(deck, 'assets'),
  file(name) {
    const p = join(this.root, name);
    if (!existsSync(p)) throw new Error(`[assets] undeclared asset: ${name} (register it in planning.md)`);
    return p;
  },
};

const pres = new PptxGenJS();
const layout = slideLayout();
pres.defineLayout(layout);
pres.layout = layout.name;
pres.theme = { headFontFace: theme.fonts.latin, bodyFontFace: theme.fonts.latin };

// masters are owned HERE (chapters pick one via addSlide({ masterName }))
pres.defineSlideMaster({
  title: 'SSPG_MAIN',
  background: { color: theme.colors.paper },
  slideNumber: {
    x: pxToIn(DESIGN_W - 64), y: pxToIn(DESIGN_H - 32), w: pxToIn(48), h: pxToIn(24),
    fontFace: theme.fonts.latin, fontSize: 10, color: theme.colors.muted,
  },
});

// author-time properties are escaped by pptxgenjs except company (see footguns)
pres.company = 'slidesmith-ppt-gen';

const ctx = deepFreeze({
  theme,
  fonts: { latin: theme.fonts.latin, ea: theme.fonts.ea },
  coords: { DESIGN_W, DESIGN_H, pxToIn, pxToEmu, box, fullBleed },
  assets,
  notes: (slide, text) => slide.addNotes(text),
});

for (const f of files) {
  const p = join(chDir, f);
  gateChapterFile(p, readFileSync(p, 'utf8'));
  const mod = await import(pathToFileURL(p).href); // relative paths would parse as package names
  if (typeof mod.buildChapter !== 'function') {
    console.error(`[gate] ${f}: must export buildChapter(pres, ctx)`); process.exit(1);
  }
  mod.buildChapter(pres, ctx);
  console.error(`ok ${f}`);
}

// page numbers: layout-owned, injected once here (see footguns: on master, not slides)
// chapters create slides via pres.addSlide({ masterName: 'SSPG_MAIN' });
await pres.writeFile({ fileName: out });
console.log(`built ${out}: ${files.length} chapter module(s)`);
