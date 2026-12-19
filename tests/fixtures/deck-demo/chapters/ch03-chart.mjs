// ch03-chart.mjs — native chart 页（数据标签纪律：[SRC] 标注落 speaker notes）
export function buildChapter(pres, ctx) {
  const { theme, coords } = ctx;
  const c = theme.colors;
  const slide = pres.addSlide({ masterName: 'SSPG_MAIN' });

  slide.addText('质量门与修复轮次', {
    ...coords.box({ x: 64, y: 48, w: 640, h: 56 }),
    fontFace: theme.fonts.latin, fontSize: 32, bold: true, color: c.ink,
    lineSpacing: 32 * theme.LINE_FACTOR,
  });

  // 基础图表类型（WPS 防线：只用 bar/line/pie 等标准类型）
  slide.addChart('bar', /* [CALC] 演示用示意数据 */ [
    { name: '首轮修复成功率', labels: ['溢出', '重叠', '越界', '残缺'], values: [82, 74, 91, 88] },
    { name: '两轮后累计', labels: ['溢出', '重叠', '越界', '残缺'], values: [96, 93, 98, 97] },
  ], {
    ...coords.box({ x: 64, y: 136, w: 760, h: 460 }),
    barDir: 'col', barGapWidthPct: 60,
    chartColors: [c.accent, c.good],
    showTitle: false, showLegend: true, legendPos: 'b', showValue: true,
    dataLabelPosition: 'outEnd',
    catAxisLabelColor: c.muted, valAxisLabelColor: c.muted,
    catAxisLabelFontFace: theme.fonts.latin, valAxisLabelFontFace: theme.fonts.latin,
    valGridLine: { color: c.line, size: 1 }, catGridLine: { style: 'none' },
    valAxisMaxVal: 100, valAxisMinVal: 0,
  });

  slide.addText('熔断即折返：\n修不掉的问题回策划稿，由人拍板', {
    ...coords.box({ x: 864, y: 160, w: 352, h: 200 }),
    shape: 'roundRect', rectRadius: coords.pxToIn(6), fill: { color: c.accentSoft },
    fontFace: theme.fonts.latin, fontSize: 16, color: c.ink,
    align: 'left', valign: 'middle', margin: 20, lineSpacing: 16 * theme.LINE_FACTOR,
  });

  ctx.notes(slide, 'QA 页。[CALC] 图示数据为演示占位，正式 deck 中图表数字必须 [SRC:research.id] 或 [CALC] 可溯。');
}
