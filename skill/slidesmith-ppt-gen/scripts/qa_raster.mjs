// qa_raster.mjs — hero 页无字 SVG 底图栅格化器 / Rasterizer for text-free hero SVG backgrounds.
// Usage: node qa_raster.mjs --svg hero.svg --out hero-bg.png [--scale 2] [--canvas 1280x800]
//
// 契约 / Contract (see docs/design-v2.md §3 阶段 5 & tests/specs/05-qa_raster.md):
// - viewBox 必须等于画布尺寸（默认 0 0 1280 720，可用 --canvas WxH 指定，与 theme.json canvas 一致），否则退出码 2
//   viewBox must equal the canvas (default `0 0 1280 720`; pass --canvas WxH to match theme.json), else exit 2
// - 源码禁止 <text / <tspan（底图禁字，文字用原生文本框叠加），否则退出码 3
//   Source must not contain <text or <tspan (no baked text in hero bg), else exit 3
// - 成功输出 2x PNG + stdout JSON {"w":2560,"h":1440,"bytes":...}；bytes > 800000 时 stderr 打 WARN
//   On success, writes PNG + stdout JSON; warns on stderr if bytes > 800000

import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'fs';
import { dirname } from 'path';
import { DESIGN_W, DESIGN_H, configureCanvas } from './coords.mjs';

const EXIT_OK = 0;
const EXIT_ERR = 1;
const EXIT_VIEWBOX = 2;
const EXIT_TEXT = 3;
const WARN_BYTES = 800_000;

/** 解析命令行参数 / Parse CLI arguments */
function parseArgs(argv) {
  const get = (flag) => {
    const idx = argv.indexOf(flag);
    return idx >= 0 && idx + 1 < argv.length ? argv[idx + 1] : undefined;
  };
  const svg = get('--svg');
  const out = get('--out');
  const scaleRaw = get('--scale') ?? '2';
  const scale = Number(scaleRaw);
  const canvasRaw = get('--canvas');

  if (!svg || !out || !Number.isFinite(scale) || scale <= 0) {
    console.error('Usage: node qa_raster.mjs --svg <input.svg> --out <output.png> [--scale 2] [--canvas 1280x800]');
    process.exit(EXIT_ERR);
  }
  if (canvasRaw !== undefined) {
    const m = /^(\d+)x(\d+)$/.exec(canvasRaw);
    if (!m) {
      console.error(`Invalid --canvas "${canvasRaw}": expected WxH px, e.g. 1280x720`);
      process.exit(EXIT_ERR);
    }
    try {
      configureCanvas(Number(m[1]), Number(m[2]));
    } catch (err) {
      console.error(err.message);
      process.exit(EXIT_ERR);
    }
  }
  if (!existsSync(svg)) {
    console.error(`Input SVG not found: ${svg}`);
    process.exit(EXIT_ERR);
  }
  return { svg, out, scale };
}

/** 校验根 <svg> 的 viewBox 是否为 0 0 1280 720 / Validate root <svg> viewBox */
function validateViewBox(svgText) {
  const svgTagMatch = svgText.match(/<svg\b[^>]*>/i);
  if (!svgTagMatch) return false;
  const vbMatch = svgTagMatch[0].match(/\bviewBox\s*=\s*(?:"([^"]*)"|'([^']*)')/i);
  if (!vbMatch) return false;
  const raw = (vbMatch[1] ?? vbMatch[2] ?? '').trim();
  const parts = raw.split(/[\s,]+/).filter(Boolean).map(Number);
  return (
    parts.length === 4 &&
    parts[0] === 0 &&
    parts[1] === 0 &&
    parts[2] === DESIGN_W &&
    parts[3] === DESIGN_H
  );
}

/** 检测 SVG 是否包含 <text> 或 <tspan> / Detect forbidden <text> or <tspan> tags */
function hasTextElement(svgText) {
  return /<\s*(?:text|tspan)(?=[\s>/])/i.test(svgText);
}

async function main() {
  const { svg: svgPath, out: outPath, scale } = parseArgs(process.argv.slice(2));

  let svgText;
  try {
    svgText = readFileSync(svgPath, 'utf8');
  } catch (err) {
    console.error(`Failed to read SVG: ${err.message}`);
    process.exit(EXIT_ERR);
  }

  if (hasTextElement(svgText)) {
    console.error('底图禁字，文字用原生文本框叠加 (forbidden <text>/<tspan> found in hero SVG)');
    process.exit(EXIT_TEXT);
  }

  if (!validateViewBox(svgText)) {
    console.error(`Invalid viewBox: expected "0 0 ${DESIGN_W} ${DESIGN_H}"`);
    process.exit(EXIT_VIEWBOX);
  }

  let Resvg;
  try {
    ({ Resvg } = await import('@resvg/resvg-js'));
  } catch (err) {
    console.error(`Failed to load @resvg/resvg-js: ${err.message}`);
    process.exit(EXIT_ERR);
  }

  try {
    const targetWidth = Math.round(DESIGN_W * scale);
    const resvg = new Resvg(svgText, {
      fitTo: { mode: 'width', value: targetWidth },
      font: { loadSystemFonts: false },
    });
    const rendered = resvg.render();
    const pngBuffer = rendered.asPng();

    mkdirSync(dirname(outPath), { recursive: true });
    writeFileSync(outPath, pngBuffer);

    const bytes = pngBuffer.length;
    if (bytes > WARN_BYTES) {
      console.error(`WARN: rasterized PNG is ${bytes} bytes (> ${WARN_BYTES} bytes budget)`);
    }

    process.stdout.write(`${JSON.stringify({ w: rendered.width, h: rendered.height, bytes })}\n`);
    process.exit(EXIT_OK);
  } catch (err) {
    console.error(`Rasterization failed: ${err.message}`);
    process.exit(EXIT_ERR);
  }
}

main();
