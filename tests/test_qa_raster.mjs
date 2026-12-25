// test_qa_raster.mjs — qa_raster.mjs 单元测试 / Unit tests for qa_raster.mjs
// 覆盖：合法 SVG 2x 栅格化、含 <text> 硬拦截（退出码 3）、viewBox 错误（退出码 2）
// Covers: valid SVG 2x raster, <text> hard block (exit 3), invalid viewBox (exit 2)

import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, writeFileSync, readFileSync, rmSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname, resolve } from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const SCRIPT_PATH = resolve(__dirname, '../skill/slidesmith-ppt-gen/scripts/qa_raster.mjs');

let hasResvg = false;
try {
  const require = createRequire(SCRIPT_PATH);
  await import(pathToFileURL(require.resolve('@resvg/resvg-js')).href);
  hasResvg = true;
} catch {
  hasResvg = false;
}

function runQaRaster(svgContent, extraArgs = []) {
  const workDir = mkdtempSync(join(tmpdir(), 'qa-raster-test-'));
  const svgPath = join(workDir, 'hero.svg');
  const outPath = join(workDir, 'hero-bg.png');
  writeFileSync(svgPath, svgContent, 'utf8');

  try {
    const res = spawnSync(
      process.execPath,
      [SCRIPT_PATH, '--svg', svgPath, '--out', outPath, ...extraArgs],
      { encoding: 'utf8' },
    );
    const outExists = existsSync(outPath);
    const outHeader = outExists ? readFileSync(outPath).subarray(0, 4) : null;
    return { ...res, outExists, outHeader };
  } finally {
    rmSync(workDir, { recursive: true, force: true });
  }
}

test('valid SVG rasterizes to 2560x1440 PNG', { skip: !hasResvg && 'resvg-js not installed' }, () => {
  const validSvg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720">
  <rect width="1280" height="720" fill="#0F172A"/>
  <circle cx="640" cy="360" r="180" fill="#38BDF8" opacity="0.25"/>
</svg>`;

  const res = runQaRaster(validSvg);
  assert.equal(res.status, 0, `expected exit 0, stderr=${res.stderr}`);
  const meta = JSON.parse(res.stdout.trim());
  assert.equal(meta.w, 2560);
  assert.equal(meta.h, 1440);
  assert.ok(Number.isInteger(meta.bytes) && meta.bytes > 0);
  assert.equal(res.outExists, true);
  assert.deepEqual(res.outHeader, Buffer.from([0x89, 0x50, 0x4e, 0x47]));
});

test('SVG containing <text> is rejected with exit code 3', { skip: !hasResvg && 'resvg-js not installed' }, () => {
  const textSvg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720">
  <rect width="1280" height="720" fill="#0F172A"/>
  <text x="100" y="100" fill="#FFFFFF">Forbidden</text>
</svg>`;

  const res = runQaRaster(textSvg);
  assert.equal(res.status, 3, `expected exit 3, got ${res.status}, stderr=${res.stderr}`);
  assert.match(res.stderr, /底图禁字/);
  assert.equal(res.outExists, false);
});

test('SVG with wrong viewBox is rejected with exit code 2', { skip: !hasResvg && 'resvg-js not installed' }, () => {
  const badViewBoxSvg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 600">
  <rect width="800" height="600" fill="#0F172A"/>
</svg>`;

  const res = runQaRaster(badViewBoxSvg);
  assert.equal(res.status, 2, `expected exit 2, got ${res.status}, stderr=${res.stderr}`);
  assert.match(res.stderr, /viewBox/);
  assert.equal(res.outExists, false);
});

test('--canvas 1280x800 accepts a 16:10 viewBox and outputs 2560x1600 PNG', { skip: !hasResvg && 'resvg-js not installed' }, () => {
  const wideSvg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 800">
  <rect width="1280" height="800" fill="#0F172A"/>
</svg>`;

  const res = runQaRaster(wideSvg, ['--canvas', '1280x800']);
  assert.equal(res.status, 0, `expected exit 0, stderr=${res.stderr}`);
  const meta = JSON.parse(res.stdout.trim());
  assert.equal(meta.w, 2560);
  assert.equal(meta.h, 1600);
});

test('16:10 viewBox without --canvas is rejected under the default 16:9 canvas', { skip: !hasResvg && 'resvg-js not installed' }, () => {
  const wideSvg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 800">
  <rect width="1280" height="800" fill="#0F172A"/>
</svg>`;

  const res = runQaRaster(wideSvg);
  assert.equal(res.status, 2, `expected exit 2, got ${res.status}, stderr=${res.stderr}`);
  assert.match(res.stderr, /viewBox/);
});
