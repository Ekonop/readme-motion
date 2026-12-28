import contextlib
import io
import json
import os
import tempfile
import unittest

from readme_motion.cli import main

FLOW = """diagram flow
name arch
title Edge Gateway   # inline comment
desc One sentence.
accent #38bdf8       # accent
node a "Any Browser" col=0 icon=browser
node b "Gateway" col=1 icon=shield
link a b "Public HTTPS" style=bi tone=signal
"""


class TestCli(unittest.TestCase):
    def _run(self, argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(argv)
        return code, out.getvalue()

    def test_init_scaffolds(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out = self._run(["init", tmp])
            self.assertEqual(code, 0)
            self.assertTrue(os.path.exists(os.path.join(tmp, "diagrams", "arch.motion")))
            self.assertTrue(os.path.exists(os.path.join(tmp, "diagrams", "latency.motion")))
            self.assertTrue(os.path.isdir(os.path.join(tmp, "docs", "assets")))
            self.assertIn("created", out)

    def test_init_with_skill(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _ = self._run(["init", tmp, "--skill"])
            self.assertEqual(code, 0)
            skill = os.path.join(tmp, ".agents", "skills", "readme-motion", "SKILL.md")
            self.assertTrue(os.path.exists(skill))
            self.assertGreater(os.path.getsize(skill), 100)

    def test_render_json_and_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = os.path.join(tmp, "arch.motion")
            with open(spec, "w", encoding="utf-8") as handle:
                handle.write(FLOW)
            outdir = os.path.join(tmp, "docs", "assets")
            code, out = self._run(["render", spec, "-o", outdir, "--json"])
            self.assertEqual(code, 0)
            data = json.loads(out)
            self.assertEqual(data["diagram"], "arch")
            self.assertEqual([f["theme"] for f in data["files"]], ["dark", "light"])
            self.assertIn("<picture>", data["snippet"])
            self.assertIn("prefers-color-scheme: dark", data["snippet"])
            for item in data["files"]:
                self.assertTrue(os.path.exists(item["path"]))

            code, out = self._run(["check", outdir, "--json"])
            self.assertEqual(code, 0)
            results = json.loads(out)
            self.assertEqual(len(results), 2)
            self.assertTrue(all(r["ok"] for r in results))
            self.assertTrue(all(not r["warnings"] for r in results), results)

    def test_snippet_prints_picture(self):
        code, out = self._run(["snippet", "arch", "-o", "docs/assets", "--width", "720"])
        self.assertEqual(code, 0)
        self.assertIn("<picture>", out)
        self.assertIn('width="720"', out)
        self.assertIn("docs/assets/arch-dark.svg", out)

    def test_icons_lists_names(self):
        code, out = self._run(["icons"])
        self.assertEqual(code, 0)
        self.assertIn("browser", out)
        self.assertEqual(len(out.split()), 19)

    def test_check_fails_on_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = os.path.join(tmp, "bad.svg")
            with open(bad, "w", encoding="utf-8") as handle:
                handle.write('<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>')
            code, out = self._run(["check", bad])
            self.assertEqual(code, 1)
            self.assertIn("FAIL", out)

    def test_bad_spec_returns_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = os.path.join(tmp, "bad.motion")
            with open(spec, "w", encoding="utf-8") as handle:
                handle.write("diagram nope\n")
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                code = main(["render", spec, "-o", tmp])
            self.assertEqual(code, 1)
            self.assertIn("unknown diagram kind", err.getvalue())


if __name__ == "__main__":
    unittest.main()
