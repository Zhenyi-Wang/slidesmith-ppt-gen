"""Unit tests for skill/slidesmith-ppt-gen/scripts/bento_lint.py.
bento_lint.py 单元测试（程序化构造 fixture，覆盖几何/字号/manifest/--json）。
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "skill" / "slidesmith-ppt-gen" / "scripts" / "bento_lint.py"

sys.path.insert(0, str(SCRIPT_PATH.parent))
import bento_lint  # noqa: E402

SLIDE_TEMPLATE = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"
       xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
  <p:cSld>
    <p:spTree>
      {shapes}
    </p:spTree>
  </p:cSld>
</p:sld>
"""


def make_shape(
    x: int = 0,
    y: int = 0,
    cx: int = 914400,
    cy: int = 914400,
    rpr_attrs: str = 'sz="1400"',
    end_para_attrs: str = 'sz="800"',
    tag: str = "p:sp",
) -> str:
    return f"""<{tag}>
  <p:spPr>
    <a:xfrm>
      <a:off x="{x}" y="{y}"/>
      <a:ext cx="{cx}" cy="{cy}"/>
    </a:xfrm>
  </p:spPr>
  <p:txBody>
    <a:p>
      <a:pPr><a:defRPr {rpr_attrs}/></a:pPr>
      <a:r><a:rPr {rpr_attrs}/><a:t>Hello</a:t></a:r>
      <a:endParaRPr {end_para_attrs}/>
    </a:p>
  </p:txBody>
</{tag}>"""


PRESENTATION_TEMPLATE = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:sldSz cx="{cx}" cy="{cy}"/>
</p:presentation>
"""


def write_pptx(path: Path, slides: list[str], slide_size: tuple[int, int] | None = None) -> Path:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for idx, xml_body in enumerate(slides, start=1):
            zf.writestr(f"ppt/slides/slide{idx}.xml", xml_body)
        if slide_size is not None:
            zf.writestr(
                "ppt/presentation.xml",
                PRESENTATION_TEMPLATE.format(cx=slide_size[0], cy=slide_size[1]),
            )
    return path


class TestBentoLint(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT_PATH), *args],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_valid_boundary_and_missing_sz_pass(self) -> None:
        # 刚好贴合 12192000x6858000 画布边界，且 rPr 缺失 sz、endParaRPr 为 800 均应跳过
        shape = make_shape(
            x=0,
            y=0,
            cx=12192000,
            cy=6858000,
            rpr_attrs='lang="en-US"',
            end_para_attrs='sz="800"',
        )
        pptx = write_pptx(self.tmp_dir / "valid.pptx", [SLIDE_TEMPLATE.format(shapes=shape)])
        self.assertEqual(bento_lint.lint_pptx(pptx), [])

        proc = self._run_cli(str(pptx))
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout.strip(), "PASS 2 checks")

    def test_s_bounds_negative_off(self) -> None:
        shape = make_shape(x=-1, y=0, cx=1000, cy=1000)
        pptx = write_pptx(self.tmp_dir / "neg_off.pptx", [SLIDE_TEMPLATE.format(shapes=shape)])
        issues = bento_lint.lint_pptx(pptx)
        self.assertEqual([i.code for i in issues], ["S_BOUNDS"])
        self.assertEqual(issues[0].page, 1)

    def test_s_bounds_exceeds_canvas(self) -> None:
        shape = make_shape(x=12000000, y=0, cx=192001, cy=1000, tag="p:pic")
        pptx = write_pptx(self.tmp_dir / "over_canvas.pptx", [SLIDE_TEMPLATE.format(shapes=shape)])
        issues = bento_lint.lint_pptx(pptx)
        self.assertEqual([i.code for i in issues], ["S_BOUNDS"])
        self.assertEqual(issues[0].page, 1)

    def test_f_minfont_below_1200(self) -> None:
        shape = make_shape(rpr_attrs='sz="900"')
        pptx = write_pptx(self.tmp_dir / "small_font.pptx", [SLIDE_TEMPLATE.format(shapes=shape)])
        issues = bento_lint.lint_pptx(pptx)
        self.assertEqual([i.code for i in issues], ["F_MINFONT", "F_MINFONT"])
        self.assertTrue(all(i.page == 1 for i in issues))

    def test_manifest_card_bounds_fail(self) -> None:
        pptx = write_pptx(self.tmp_dir / "m_bounds.pptx", [SLIDE_TEMPLATE.format(shapes=make_shape())])
        manifest = {
            "pages": 1,
            "cards": {
                "1": [{"id": "wide-card", "x": 100, "y": 100, "w": 1200, "h": 200}],
            },
        }
        issues = bento_lint.lint_pptx(pptx, manifest)
        self.assertEqual([i.code for i in issues], ["C_BOUNDS"])
        self.assertEqual(issues[0].page, 1)

    def test_manifest_card_overlap_fail(self) -> None:
        pptx = write_pptx(self.tmp_dir / "m_overlap.pptx", [SLIDE_TEMPLATE.format(shapes=make_shape())])
        manifest = {
            "pages": 1,
            "cards": {
                "1": [
                    {"id": "c1", "x": 64, "y": 128, "w": 500, "h": 200},
                    {"id": "c2", "x": 500, "y": 128, "w": 500, "h": 200},
                ],
            },
        }
        issues = bento_lint.lint_pptx(pptx, manifest)
        self.assertEqual([i.code for i in issues], ["C_OVERLAP"])
        self.assertEqual(issues[0].page, 1)

    def test_manifest_valid_passes_and_page_count_mismatch(self) -> None:
        pptx = write_pptx(
            self.tmp_dir / "m_ok.pptx",
            [SLIDE_TEMPLATE.format(shapes=make_shape()), SLIDE_TEMPLATE.format(shapes=make_shape())],
        )
        manifest_ok = {
            "pages": 2,
            "cards": {
                "1": [{"id": "hero", "x": 0, "y": 0, "w": 1280, "h": 720}],
                "2": [
                    {"id": "left", "x": 64, "y": 128, "w": 566, "h": 464},
                    {"id": "right", "x": 650, "y": 128, "w": 566, "h": 464},
                ],
            },
        }
        manifest_path = self.tmp_dir / "lint.json"
        manifest_path.write_text(json.dumps(manifest_ok), encoding="utf-8")

        proc_ok = self._run_cli(str(pptx), "--manifest", str(manifest_path))
        self.assertEqual(proc_ok.returncode, 0)
        self.assertEqual(proc_ok.stdout.strip(), "PASS 5 checks")

        manifest_bad_count = {"pages": 3, "cards": {}}
        self.assertEqual([i.code for i in bento_lint.lint_pptx(pptx, manifest_bad_count)], ["P_COUNT"])

    def test_s_bounds_uses_actual_slide_size(self) -> None:
        # 16:10 canvas (1280x800 px = 12192000x7620000 EMU): a shape reaching y=7620000 is in bounds
        shape = make_shape(x=0, y=0, cx=12192000, cy=7620000)
        pptx = write_pptx(
            self.tmp_dir / "size_1610_ok.pptx",
            [SLIDE_TEMPLATE.format(shapes=shape)],
            slide_size=(12192000, 7620000),
        )
        self.assertEqual(bento_lint.lint_pptx(pptx), [])

        over = make_shape(x=0, y=0, cx=12192000, cy=7620001)
        pptx_over = write_pptx(
            self.tmp_dir / "size_1610_over.pptx",
            [SLIDE_TEMPLATE.format(shapes=over)],
            slide_size=(12192000, 7620000),
        )
        issues = bento_lint.lint_pptx(pptx_over)
        self.assertEqual([i.code for i in issues], ["S_BOUNDS"])

    def test_manifest_canvas_override(self) -> None:
        pptx = write_pptx(self.tmp_dir / "m_canvas.pptx", [SLIDE_TEMPLATE.format(shapes=make_shape())])
        card = [{"id": "tall", "x": 64, "y": 700, "w": 300, "h": 80}]
        manifest_ok = {"pages": 1, "canvas": {"w": 1280, "h": 800}, "cards": {"1": card}}
        self.assertEqual(bento_lint.lint_pptx(pptx, manifest_ok), [])

        manifest_default = {"pages": 1, "cards": {"1": card}}
        issues = bento_lint.lint_pptx(pptx, manifest_default)
        self.assertEqual([i.code for i in issues], ["C_BOUNDS"])

    def test_json_output_structure_and_cli_flags(self) -> None:
        shape = make_shape(x=-10, rpr_attrs='sz="900"')
        pptx = write_pptx(self.tmp_dir / "json_fail.pptx", [SLIDE_TEMPLATE.format(shapes=shape)])
        proc = self._run_cli(str(pptx), "--json")
        self.assertEqual(proc.returncode, 1)

        payload = json.loads(proc.stdout)
        self.assertEqual(set(payload.keys()), {"issues", "passed"})
        self.assertFalse(payload["passed"])
        self.assertGreaterEqual(len(payload["issues"]), 2)
        for item in payload["issues"]:
            self.assertEqual(set(item.keys()), {"code", "page", "detail"})

        valid_pptx = write_pptx(self.tmp_dir / "quiet_ok.pptx", [SLIDE_TEMPLATE.format(shapes=make_shape())])
        proc_quiet = self._run_cli("--quiet", str(valid_pptx))
        self.assertEqual(proc_quiet.returncode, 0)
        self.assertEqual(proc_quiet.stdout, "")

        proc_usage = self._run_cli()
        self.assertEqual(proc_usage.returncode, 2)


if __name__ == "__main__":
    unittest.main()
