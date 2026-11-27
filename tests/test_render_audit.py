"""render_audit.py in a real headless browser (skipped when Playwright or a browser is unavailable)."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "adaptive-ui-architect"
SCRIPT = SKILL / "scripts" / "render_audit.py"
sys.path.insert(0, str(SKILL / "scripts"))
import render_audit as ra  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "render"


def browser_available():
    try:
        ra.run(str(FIX / "good.html"), [(320, 480)], max_tabs=1, wait_ms=0)
        return True, ""
    except ra.BrowserUnavailable as exc:
        return False, str(exc)


AVAILABLE, WHY = browser_available()


@unittest.skipUnless(AVAILABLE, f"no Playwright/browser: {WHY}")
class TestRendered(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bad = ra.run(str(FIX / "bad.html"), [(375, 812), (1440, 900)])

    def checks(self, viewport):
        v = next(v for v in self.bad["viewports"] if v["viewport"] == viewport)
        return [(f["severity"], f["check"], f["message"]) for f in v["findings"]]

    def test_contrast_uses_real_colors(self):
        c = [f for f in self.bad["viewports"][0]["findings"] if f["check"] == "contrast"]
        self.assertEqual(len(c), 1)
        self.assertEqual(c[0]["detail"]["ratio"], 2.81)             # #9a9a9a on white
        self.assertIn("too light", c[0]["message"])

    def test_overflow_only_on_mobile(self):
        mobile = [m for s, c, m in self.checks("375x812") if c == "overflow"]
        self.assertEqual(len(mobile), 1)
        self.assertIn("banner", mobile[0])
        self.assertFalse([m for s, c, m in self.checks("1440x900") if c == "overflow"])

    def test_overlap_targets_focus_basics(self):
        found = self.checks("375x812")
        msgs = " | ".join(m for _, _, m in found)
        self.assertIn("Overlapping interactive elements", msgs)
        self.assertIn("16x16px", msgs)                                 # tool buttons too small and crowded
        self.assertIn('No visible focus indicator on <button> "No focus ring"', msgs)
        self.assertIn("invisible element", msgs)
        self.assertIn("Positive tabindex", msgs)
        self.assertIn("no lang attribute", msgs)
        self.assertIn("Images without alt", msgs)
        self.assertFalse(self.bad["passed"])

    def test_clean_page_and_demos_pass(self):
        for page in (FIX / "good.html", SKILL / "examples" / "demo-dashboard.html", SKILL / "examples" / "demo-landing.html"):
            with self.subTest(page=page.name):
                rep = ra.run(str(page), [(375, 812), (1440, 900)])
                problems = [f["message"] for v in rep["viewports"] for f in v["findings"]
                            if f["severity"] in ("error", "warn")]
                self.assertEqual(problems, [])

    def test_cli_json_and_screenshots(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, str(SCRIPT), str(FIX / "good.html"), "--format", "json",
                                "--screenshots", d, "--viewports", "375x812"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            rep = json.loads(r.stdout)
            self.assertTrue(rep["passed"])
            self.assertTrue((Path(d) / "viewport-375x812.png").exists())
        bad = subprocess.run([sys.executable, str(SCRIPT), str(FIX / "bad.html")], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 1)


class TestFallback(unittest.TestCase):
    def test_without_playwright(self):
        code = ("import sys; sys.modules['playwright'] = None; sys.modules['playwright.sync_api'] = None;"
                f"sys.argv = ['render_audit.py', {str(FIX / 'good.html')!r}];"
                f"sys.path.insert(0, {str(SKILL / 'scripts')!r}); import render_audit;"
                "sys.exit(render_audit.main())")
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        self.assertEqual(r.returncode, 3)
        rep = json.loads(r.stdout)
        self.assertFalse(rep["available"])
        self.assertIn("static_audit.py", rep["fallback"])

    def test_bad_arguments(self):
        r = subprocess.run([sys.executable, str(SCRIPT), "missing.html"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        r = subprocess.run([sys.executable, str(SCRIPT), str(FIX / "good.html"), "--viewports", "big"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
