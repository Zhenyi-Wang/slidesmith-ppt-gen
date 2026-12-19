// ch02-bento.mjs — native Bento 页：卡片网格 + 原生元素（无图片依赖）
export function buildChapter(pres, ctx) {
  const { theme, coords } = ctx;
  const c = theme.colors;
  const slide = pres.addSlide({ masterName: 'SSPG_MAIN' });

  slide.addText('为什么是原生元素', {
    ...coords.box({ x: 64, y: 48, w: 640, h: 56 }),
    fontFace: theme.fonts.latin, fontSize: 32, bold: true, color: c.ink,
    lineSpacing: 32 * theme.LINE_FACTOR,
  });

  const card = (b, title, body, fill = c.card) => {
    slide.addText(title, {
      ...coords.box(b), shape: 'roundRect', rectRadius: coords.pxToIn(theme.card.radius),
      fill: { color: fill }, shadow: { ...theme.card.shadow, type: 'outer' },
      fontFace: theme.fonts.latin, fontSize: 18, bold: true, color: c.ink,
      align: 'left', valign: 'top', margin: 18, lineSpacing: 18 * theme.LINE_FACTOR,
    });
    // body as a separate box keeps title/body line metrics independent
    slide.addText(body, {
      ...coords.box({ x: b.x + 18, y: b.y + 54, w: b.w - 36, h: b.h - 72 }),
      fontFace: theme.fonts.latin, fontSize: 13, color: c.muted,
      valign: 'top', lineSpacing: 13 * theme.LINE_FACTOR,
    });
  };

  // 英雄式：顶部宽卡 + 下方三等宽卡（Bento 词汇表·heroes）
  card({ x: 64, y: 128, w: 1152, h: 180 }, '原生元素，随时可改',
    '文本框、形状、图表都是 PowerPoint 原生对象——拿到手就能改字换数，不需要回到生成器。');
  card({ x: 64, y: 328, w: 368, h: 280 }, '策划先行',
    '版面以策划稿为唯一真相源：每页的布局、卡片、素材先经人审，再进入生成。', c.accentSoft);
  card({ x: 456, y: 328, w: 368, h: 280 }, '三重质检',
    '结构校验 → 本地渲染出图 → 多模态逐页检查；修不掉的问题升级回策划稿，不静默改内容。');
  card({ x: 848, y: 328, w: 368, h: 280 }, '字体纪律',
    'latin/ea 槽位分工，思源黑体同源双端，QA 预览即真渲染；风险在交付时明示。');

  ctx.notes(slide, 'Bento 页：英雄式布局（顶部宽卡+三等宽卡）。卡片文字都是原生元素，改字不回生成器。');
}
