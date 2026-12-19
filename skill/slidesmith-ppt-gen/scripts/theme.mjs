// theme.mjs — the single frozen style truth. Chapters import THEME read-only.
// Slots: OOXML separates latin (western) and ea (east-asian) fonts per run.
// pptxgenjs only writes the latin slot; scripts/patch_fonts.py rewrites both
// slots post-build from the values below — so keep names in one place here.

import { deepFreeze } from './freeze.mjs';

const THEME = {
  meta: { name: 'slidesmith-default', version: 1 },

  colors: {
    ink: '1A2233', // primary text
    paper: 'F7F8FA', // slide background
    card: 'FFFFFF', // card fill
    accent: '2563EB', // dominant accent (60-70% visual weight family)
    accentSoft: 'DBEAFE',
    good: '16A34A',
    warn: 'D97706',
    bad: 'DC2626',
    muted: '6B7280',
    line: 'E5E7EB',
  },

  fonts: {
    // Resolved by detect.py at init; patch_fonts.py applies ea to every run.
    latin: 'Carlito', // metric-compatible with Calibri on Linux renders
    ea: 'Source Han Sans SC', // detect.py records the ACTUAL local family name
    eaJa: 'Noto Sans JP',
    eaKo: 'Noto Sans KR',
  },

  // fixed line spacing (pt) = fontSize * LINE_FACTOR — see design §5 行距纪律
  LINE_FACTOR: 1.4,

  card: { radius: 12, shadow: { type: 'outer', color: '0F172A', opacity: 0.18, blur: 8, offset: 3, angle: 90 } },

  bento: {
    // layout vocabulary ids → card box plans in 1280×720 design px (margins applied)
    // values are functions of page content count; see references/bento-layouts.md
  },
};

export default deepFreeze(THEME);
