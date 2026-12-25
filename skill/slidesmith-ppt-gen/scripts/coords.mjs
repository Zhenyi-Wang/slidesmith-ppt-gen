// coords.mjs — the ONLY place where pixel↔inch conversion exists.
// Canonical design space: configurable logical px, default 1280×720 (16:9). 1px = 1/96 in exactly.
// EMU per inch = 914400. Widescreen slide = 12192000 × 6858000 EMU.
// Rule (CLAUDE.md): never hardcode 13.33 — always use these constants.
// 画布尺寸由主题 canvas {w,h} 决定（build.mjs 在装配前调用 configureCanvas）。
// 常见映射：16:9 → 1280×720；16:10 → 1280×800；4:3 → 1280×960（宽固定 1280，高 = round(1280 * h/w)）。

export let DESIGN_W = 1280;
export let DESIGN_H = 720;
export const EMU_PER_IN = 914400;
export const PX_PER_IN = 96;

/** 设定本 deck 的设计画布（px）。build.mjs 读 theme.json 的 canvas 后调用；qa_raster 用 --canvas 调用 */
export function configureCanvas(w, h) {
  const W = Math.round(Number(w));
  const H = Math.round(Number(h));
  if (!Number.isFinite(W) || !Number.isFinite(H) || W < 320 || H < 180) {
    throw new Error(`[coords] invalid canvas ${w}x${h} (expected px integers, min 320x180)`);
  }
  DESIGN_W = W;
  DESIGN_H = H;
}

/** 比例字符串（"16:9" / "16:10" / "4:3"）→ 画布 px：宽固定 1280，高 = round(1280 * h / w) */
export function aspectToCanvas(aspect) {
  const m = /^\s*(\d+(?:\.\d+)?)\s*[:：]\s*(\d+(?:\.\d+)?)\s*$/.exec(String(aspect ?? ''));
  if (!m) throw new Error(`[coords] invalid aspect "${aspect}" (expected W:H such as 16:9)`);
  const w = Number(m[1]);
  const h = Number(m[2]);
  if (w <= 0 || h <= 0) throw new Error(`[coords] invalid aspect "${aspect}"`);
  return { w: 1280, h: Math.round((1280 * h) / w) };
}

/** px → inches (fractional, exact by construction) */
export const pxToIn = (px) => px / PX_PER_IN;

/** px → EMU (integer; pptx internal unit) */
export const pxToEmu = (px) => Math.round((px / PX_PER_IN) * EMU_PER_IN);

/** pptxgenjs custom layout definition (exact canvas; do NOT use LAYOUT_WIDE —
 *  its 13.3in width leaves a visible sliver vs the true 13.3333in canvas).
 *  每次调用按当前 DESIGN_W/DESIGN_H 生成，必须在 configureCanvas 之后调用。 */
export const slideLayout = () => ({
  name: 'SSPG_CUSTOM',
  width: pxToIn(DESIGN_W),
  height: pxToIn(DESIGN_H),
});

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
