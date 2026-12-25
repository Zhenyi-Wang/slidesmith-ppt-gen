// test_coords.mjs — coords.mjs 画布配置 + build.mjs 画布生效测试 / canvas config & build canvas smoke tests
// 覆盖：aspectToCanvas 档位与非法输入、configureCanvas 直播到 slideLayout/fullBleed、
//        build.mjs 按 theme.canvas / theme.aspect 写出对应 <p:sldSz>。
// Covers: aspectToCanvas presets & invalid input, configureCanvas reflected in slideLayout/fullBleed,
//         build.mjs writing the matching <p:sldSz> from theme.canvas / theme.aspect.

import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { cpSync, mkdtempSync, readFileSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { createRequire } from 'node:module';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const SCRIPTS = resolve(__dirname, '../skill/slidesmith-ppt-gen/scripts');
const FIXTURE = resolve(__dirname, 'fixtures/deck-demo');
const BUILD = join(SCRIPTS, 'build.mjs');

const coords = await import(pathToFileURL(join(SCRIPTS, 'coords.mjs')).href);
const require = createRequire(join(SCRIPTS, 'package.json'));
const JSZip = require('jszip');

test('aspectToCanvas maps common ratios with width fixed at 1280', () => {
  assert.deepEqual(coords.aspectToCanvas('16:9'), { w: 1280, h: 720 });
  assert.deepEqual(coords.aspectToCanvas('16:10'), { w: 1280, h: 800 });
  assert.deepEqual(coords.aspectToCanvas('4:3'), { w: 1280, h: 960 });
  assert.deepEqual(coords.aspectToCanvas('21:9'), { w: 1280, h: 549 });
  assert.throws(() => coords.aspectToCanvas('wide'));
  assert.throws(() => coords.aspectToCanvas('0:9'));
});

test('configureCanvas updates slideLayout and fullBleed', () => {
  coords.configureCanvas(1280, 800);
  try {
    const layout = coords.slideLayout();
    assert.equal(layout.width, 1280 / 96);
    assert.equal(layout.height, 800 / 96);
    assert.equal(coords.fullBleed().h, 800 / 96);
    assert.throws(() => coords.configureCanvas(100, 50));
  } finally {
    coords.configureCanvas(1280, 720);
  }
});

async function buildWithTheme(themePatch) {
  const work = mkdtempSync(join(tmpdir(), 'sspg-canvas-'));
  cpSync(FIXTURE, work, { recursive: true });
  const themePath = join(work, 'theme.json');
  const theme = JSON.parse(readFileSync(themePath, 'utf8'));
  Object.assign(theme, themePatch);
  writeFileSync(themePath, JSON.stringify(theme), 'utf8');
  const out = join(work, 'out.pptx');

  const res = spawnSync(process.execPath, [BUILD, '--deck', work, '--out', out], { encoding: 'utf8' });
  let presentationXml = '';
  if (res.status === 0) {
    const zip = await JSZip.loadAsync(readFileSync(out));
    presentationXml = await zip.file('ppt/presentation.xml').async('string');
  }
  rmSync(work, { recursive: true, force: true });
  return { res, presentationXml };
}

test('build.mjs keeps the default 16:9 slide size when theme has no canvas/aspect', async () => {
  const { res, presentationXml } = await buildWithTheme({});
  assert.equal(res.status, 0, `build failed: ${res.stderr}`);
  assert.match(presentationXml, /<p:sldSz cx="12192000" cy="6858000"\/>/);
});

test('build.mjs applies theme.canvas {w:1280,h:800} (16:10)', async () => {
  const { res, presentationXml } = await buildWithTheme({ canvas: { w: 1280, h: 800 } });
  assert.equal(res.status, 0, `build failed: ${res.stderr}`);
  assert.match(presentationXml, /<p:sldSz cx="12192000" cy="7620000"\/>/);
});

test('build.mjs applies theme.aspect "4:3" (1280x960)', async () => {
  const { res, presentationXml } = await buildWithTheme({ aspect: '4:3' });
  assert.equal(res.status, 0, `build failed: ${res.stderr}`);
  assert.match(presentationXml, /<p:sldSz cx="12192000" cy="9144000"\/>/);
});
