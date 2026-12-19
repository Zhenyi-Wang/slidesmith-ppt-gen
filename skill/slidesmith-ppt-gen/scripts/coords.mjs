// coords.mjs — the ONLY place where pixel↔inch conversion exists.
// Canonical design space: 1280×720 logical px (16:9). 1px = 1/96 in exactly.
// EMU per inch = 914400. Widescreen slide = 12192000 × 6858000 EMU.
// Rule (CLAUDE.md): never hardcode 13.33 — always use these constants.

export const DESIGN_W = 1280;
export const DESIGN_H = 720;
export const EMU_PER_IN = 914400;
export const PX_PER_IN = 96;

/** px → inches (fractional, exact by construction) */
export const pxToIn = (px) => px / PX_PER_IN;

/** px → EMU (integer; pptx internal unit) */
export const pxToEmu = (px) => Math.round((px / PX_PER_IN) * EMU_PER_IN);

/** pptxgenjs custom layout definition (exact widescreen; do NOT use LAYOUT_WIDE —
 *  its 13.3in width leaves a visible sliver vs the true 13.3333in canvas) */
export const SLIDE_LAYOUT = {
  name: 'SSPG_16X9',
  width: pxToIn(DESIGN_W), // 13.333333333333334
  height: pxToIn(DESIGN_H), // 7.5
};

/** x/y/w/h in px → pptxgenjs option object in inches */
export const box = ({ x, y, w, h }) => ({
  x: pxToIn(x),
  y: pxToIn(y),
  w: pxToIn(w),
  h: pxToIn(h),
});

/** full-bleed box (hero background images) */
export const fullBleed = () => box({ x: 0, y: 0, w: DESIGN_W, h: DESIGN_H });

/** type scale (pt) and spacing tokens — single source for chapters */
export const TYPE = { h1: 40, h2: 28, h3: 20, body: 16, small: 12, stat: 60 };
export const SPACE = { page: 64, card: 24, gap: 20, radius: 12 };
