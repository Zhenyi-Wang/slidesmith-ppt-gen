// chapters/ch01-hero.mjs — hero 页：无字 SVG 底图 + 原生文本框叠字
// 策划稿坐标契约：全部用 1280×720 设计像素（ctx.coords.pxToIn 统一换算）

export function buildChapter(pres, ctx) {
  const { theme, coords, assets } = ctx;
  const slide = pres.addSlide({ masterName: 'SSPG_MAIN' });
  slide.background = { color: theme.colors.ink };

  // 底图：策划稿 assets 里登记的 hero-bg.png（由 qa_raster 从无字 SVG 栅格化）
  slide.addImage({ path: assets.file('hero-bg.png'), ...coords.fullBleed() });

  // 叠字：原生文本框（可编辑），坐标与 SVG 设计稿同源
  slide.addText('Slidesmith', {
    ...coords.box({ x: 96, y: 236, w: 700, h: 96 }),
    fontFace: theme.fonts.latin, fontSize: 54, bold: true,
    color: theme.colors.card, charSpacing: 2,
  });
  slide.addText('生成原生可编辑的 PPT —— 策划先行，三重质检', {
    ...coords.box({ x: 96, y: 348, w: 860, h: 48 }),
    fontFace: theme.fonts.latin, fontSize: 20, color: theme.colors.accentSoft,
    lineSpacing: 20 * theme.LINE_FACTOR,
  });
  ctx.notes(slide, '开场页。SVG 底图负责视觉，文字永远是原生文本框（保真路字体：思源黑体 ea 槽，见 patch_fonts）。');
}
