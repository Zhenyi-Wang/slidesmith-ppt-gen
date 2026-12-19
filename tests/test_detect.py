"""Unit and integration tests for skill/slidesmith-ppt-gen/scripts/detect.py."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "skill" / "slidesmith-ppt-gen" / "scripts" / "detect.py"

sys.path.insert(0, str(SCRIPT_PATH.parent))
import detect  # noqa: E402


class TestDetectStructureAndCLI(unittest.TestCase):
    """Verify JSON schema completeness via detect_all() and CLI execution."""

    def _assert_schema(self, data: dict) -> None:
        expected_top = {"platform", "node", "bun", "pptxgenjs", "resvg", "render", "fonts", "skills_dir"}
        self.assertEqual(set(data.keys()), expected_top)
        self.assertIn(data["platform"], {"linux", "darwin", "win32"})

        for rt in ("node", "bun"):
            self.assertEqual(set(data[rt].keys()), {"version", "ok"})
            self.assertIsInstance(data[rt]["ok"], bool)

        for pkg in ("pptxgenjs", "resvg"):
            self.assertIn("ok", data[pkg])
            self.assertIsInstance(data[pkg]["ok"], bool)
            if not data[pkg]["ok"]:
                self.assertIn("hint", data[pkg])

        render = data["render"]
        self.assertEqual(set(render.keys()), {"engine_suggested", "soffice", "office_com", "osascript"})
        self.assertIn(render["engine_suggested"], {"soffice", "office_com", "osascript", "none"})
        self.assertEqual(set(render["soffice"].keys()), {"bin", "pdftoppm", "probe_ok", "probe_seconds"})
        self.assertEqual(set(render["office_com"].keys()), {"available", "reason"})
        self.assertEqual(set(render["osascript"].keys()), {"available", "reason"})

        fonts = data["fonts"]
        self.assertEqual(set(fonts.keys()), {"tool", "found", "candidates", "ea_resolved", "warnings"})
        self.assertEqual(set(fonts["found"].keys()), {"latin", "ea"})
        self.assertEqual(set(fonts["candidates"].keys()), {"latin", "ea"})

        skills = data["skills_dir"]
        self.assertEqual(set(skills.keys()), {"path", "official_pptx"})

    def test_detect_all_schema_with_mocks(self) -> None:
        with (
            mock.patch.object(detect, "probe_cli_version", return_value={"version": "v22.24.0", "ok": True}),
            mock.patch.object(detect, "probe_node_package", return_value={"ok": False, "hint": "npm install"}),
            mock.patch.object(
                detect,
                "probe_render",
                return_value={
                    "engine_suggested": "none",
                    "soffice": {"bin": None, "pdftoppm": False, "probe_ok": False, "probe_seconds": None},
                    "office_com": {"available": False, "reason": "not windows"},
                    "osascript": {"available": False, "reason": "not darwin"},
                },
            ),
            mock.patch.object(detect, "probe_fonts", return_value=detect._build_font_result("fc-list", {}, {}, [])),
            mock.patch.object(detect, "probe_skills_dir", return_value={"path": "~/.claude/skills", "official_pptx": None}),
        ):
            report = detect.detect_all()
        self._assert_schema(report)

    def test_cli_outputs_valid_json(self) -> None:
        res = subprocess.run([sys.executable, str(SCRIPT_PATH), "--compact"], capture_output=True, text=True, timeout=30, check=False)
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        data = json.loads(res.stdout)
        self._assert_schema(data)


class TestFcListParsing(unittest.TestCase):
    """Verify fc-list parsing, ea_resolved priority, and variable font rejection."""

    def test_parse_static_and_aliases(self) -> None:
        sample = "\n".join([
            "/usr/share/fonts/Carlito-Regular.ttf: Carlito:variable=False",
            "/usr/share/fonts/msyh.ttc: 微软雅黑,Microsoft YaHei:variable=False",
            "/usr/share/fonts/SourceHanSansSC-Regular.otf: Source Han Sans SC:variable=False",
            "/usr/share/fonts/NotoSansCJK-Regular.ttc: Noto Sans CJK SC,Noto Sans CJK JP:variable=False",
        ])
        res = detect.parse_fc_list_output(sample)
        self.assertEqual(res["tool"], "fc-list")
        self.assertEqual(res["found"]["latin"], {"Carlito": ["/usr/share/fonts/Carlito-Regular.ttf"]})
        self.assertIn("Noto Sans CJK SC", res["found"]["ea"])
        self.assertIn("Source Han Sans SC", res["found"]["ea"])
        self.assertIn("Microsoft YaHei", res["found"]["ea"])
        self.assertEqual(res["ea_resolved"], "Noto Sans CJK SC")
        self.assertEqual(res["warnings"], [])

    def test_rejects_variable_font_and_warns(self) -> None:
        sample = "\n".join([
            "/usr/share/fonts/NotoSansCJK-VF.ttf: Noto Sans CJK SC:variable=True",
            "/usr/share/fonts/SourceHanSansSC-VF.ttf: Source Han Sans SC (variable)",
            "/usr/share/fonts/msyh.ttc: Microsoft YaHei:variable=False",
        ])
        res = detect.parse_fc_list_output(sample)
        self.assertNotIn("Noto Sans CJK SC", res["found"]["ea"])
        self.assertNotIn("Source Han Sans SC", res["found"]["ea"])
        self.assertEqual(res["ea_resolved"], "Microsoft YaHei")
        self.assertEqual(len(res["warnings"]), 2)
        self.assertTrue(any("Noto Sans CJK SC" in w for w in res["warnings"]))
        self.assertTrue(any("Source Han Sans SC" in w for w in res["warnings"]))

    def test_probe_fonts_linux_mock_subprocess(self) -> None:
        fake_proc = subprocess.CompletedProcess(
            args=["fc-list"],
            returncode=0,
            stdout="/usr/share/fonts/LiberationSans-Regular.ttf: Liberation Sans:variable=False\n",
            stderr="",
        )
        with (
            mock.patch("shutil.which", return_value="/usr/bin/fc-list"),
            mock.patch("subprocess.run", return_value=fake_proc),
        ):
            res = detect.probe_fonts("linux")
        self.assertEqual(res["tool"], "fc-list")
        self.assertIn("Liberation Sans", res["found"]["latin"])
        self.assertIsNone(res["ea_resolved"])


class TestPlatformBranches(unittest.TestCase):
    """Verify cross-platform probe branches and degradation behavior."""

    def test_non_matching_platforms_unavailable_without_subprocess(self) -> None:
        with mock.patch("subprocess.run") as run_mock:
            com_linux = detect.probe_office_com("linux")
            osa_linux = detect.probe_osascript("linux")
            osa_win = detect.probe_osascript("win32")
            com_mac = detect.probe_office_com("darwin")
        run_mock.assert_not_called()
        self.assertEqual(com_linux, {"available": False, "reason": "not windows"})
        self.assertEqual(com_mac, {"available": False, "reason": "not windows"})
        self.assertEqual(osa_linux, {"available": False, "reason": "not darwin"})
        self.assertEqual(osa_win, {"available": False, "reason": "not darwin"})

    def test_darwin_system_profiler_timeout_degrades_to_none(self) -> None:
        with (
            mock.patch("shutil.which", return_value="/usr/sbin/system_profiler"),
            mock.patch("subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="system_profiler", timeout=20)),
        ):
            res = detect.probe_fonts("darwin")
        self.assertEqual(res["tool"], "none")
        self.assertTrue(any("timed out" in w for w in res["warnings"]))


class TestSkillsDirProbe(unittest.TestCase):
    """Verify ~/.claude/skills/pptx source inference."""

    def test_skills_dir_source_inference(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            self.assertIsNone(detect.probe_skills_dir(home)["official_pptx"])

            pptx_dir = home / ".claude" / "skills" / "pptx"
            pptx_dir.mkdir(parents=True)
            self.assertEqual(detect.probe_skills_dir(home)["official_pptx"], {"source": "manual", "revision": None})

            (pptx_dir / "plugin.json").write_text("{}", encoding="utf-8")
            self.assertEqual(detect.probe_skills_dir(home)["official_pptx"], {"source": "marketplace", "revision": None})

            (pptx_dir / "plugin.json").unlink()
            (pptx_dir / ".git").mkdir()
            self.assertEqual(detect.probe_skills_dir(home)["official_pptx"]["source"], "manual")


class TestSofficeRealProbe(unittest.TestCase):
    """Run real soffice headless PDF probe when soffice is installed."""

    @unittest.skipUnless(shutil.which("soffice") is not None, "soffice not installed")
    def test_real_soffice_probe(self) -> None:
        res = detect.probe_soffice()
        self.assertTrue(res["probe_ok"], msg=f"soffice probe failed: {res}")
        self.assertIsNotNone(res["bin"])
        self.assertIsInstance(res["probe_seconds"], float)
        self.assertGreaterEqual(res["probe_seconds"], 0.0)


if __name__ == "__main__":
    unittest.main()
