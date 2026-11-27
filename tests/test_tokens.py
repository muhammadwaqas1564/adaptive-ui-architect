"""Domain matrix and domain_lookup.py: data quality, contrast, color math, every emitter."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "adaptive-ui-architect"
sys.path.insert(0, str(SKILL / "scripts"))
sys.path.insert(0, str(ROOT / "tools"))
import domain_lookup as dl  # noqa: E402
from colorlib import contrast, hex_to_oklch_css, hex_to_rgb, oklch_to_hex  # noqa: E402

MATRIX = json.loads((SKILL / "assets" / "domain_matrix.json").read_text(encoding="utf-8"))
# Google Fonts families shipped as variable fonts (checked when the matrix was built)
VARIABLE_FONTS = {"Fraunces", "Source Serif 4", "JetBrains Mono", "Newsreader", "Public Sans", "Roboto Mono", "Literata",
                  "Cormorant", "Mulish", "Space Grotesk", "Inter", "Geist", "Geist Mono", "Bricolage Grotesque", "Figtree",
                  "Schibsted Grotesk", "Atkinson Hyperlegible Next", "Sora", "Manrope", "Playfair Display", "Work Sans",
                  "Fredoka", "Nunito", "Archivo", "Saira", "Rubik", "EB Garamond", "Karla", "Bitter", "Libre Franklin",
                  "Inter Tight", "Unbounded", "Onest", "Lexend", "Hanken Grotesk", "Vollkorn", "Albert Sans"}


class TestMatrix(unittest.TestCase):
    def test_size(self):
        self.assertGreaterEqual(len(MATRIX["industries"]), 120)
        self.assertGreaterEqual(len(MATRIX["palettes"]), 40)
        self.assertGreaterEqual(len(MATRIX["fonts"]), 20)

    def test_references_resolve(self):
        for iid, ind in MATRIX["industries"].items():
            with self.subTest(iid):
                self.assertRegex(iid, r"^[a-z0-9-]+$")
                self.assertIn(ind["palette"], MATRIX["palettes"])
                self.assertIn(ind["fonts"], MATRIX["fonts"])
                self.assertIn(ind["radius"], MATRIX["radius"])
                self.assertIn(ind["motion"], MATRIX["motion"])
                self.assertIn(ind["surface"], ("brand", "utility"))
                self.assertTrue(ind["ergonomics"] and ind["avoid"])
        surfaces = {i["surface"] for i in MATRIX["industries"].values()}
        self.assertEqual(surfaces, {"brand", "utility"})

    def test_every_palette_meets_wcag(self):
        for pid, pal in MATRIX["palettes"].items():
            for mode in ("light", "dark"):
                c = {k: v["hex"] for k, v in pal[mode].items() if k != "contrast"}
                with self.subTest(pid=pid, mode=mode):
                    self.assertGreaterEqual(contrast(c["text"], c["surface"]), 7.0)
                    self.assertGreaterEqual(contrast(c["text"], c["bg"]), 7.0)
                    self.assertGreaterEqual(contrast(c["muted"], c["bg"]), 4.5)
                    self.assertGreaterEqual(contrast(c["muted"], c["surface"]), 4.5)
                    self.assertGreaterEqual(contrast(c["accent"], c["bg"]), 4.5)
                    self.assertGreaterEqual(contrast(c["on_accent"], c["accent"]), 4.5)
                    self.assertGreaterEqual(contrast(c["border_strong"], c["bg"]), 3.0)

    def test_oklch_values_match_hex(self):
        for pid, pal in MATRIX["palettes"].items():
            for mode in ("light", "dark"):
                for role, v in pal[mode].items():
                    if role == "contrast":
                        continue
                    self.assertEqual(v["oklch"], hex_to_oklch_css(v["hex"]))
                    m = re.match(r"oklch\(([\d.]+)% ([\d.]+) ([\d.]+)\)", v["oklch"])
                    back = oklch_to_hex(float(m.group(1)) / 100, float(m.group(2)), float(m.group(3)))
                    diff = max(abs(a - b) for a, b in zip(hex_to_rgb(back), hex_to_rgb(v["hex"])))
                    self.assertLessEqual(diff, 2.5 / 255, f"{pid} {mode} {role}")   # print precision

    def test_color_math_against_css_reference_values(self):
        self.assertEqual(hex_to_oklch_css("#FF0000"), "oklch(62.8% 0.258 29.2)")
        self.assertEqual(hex_to_oklch_css("#FFFFFF"), "oklch(100.0% 0.000 0.0)")
        self.assertAlmostEqual(contrast("#777777", "#FFFFFF"), 4.48, places=2)
        self.assertAlmostEqual(contrast("#000000", "#FFFFFF"), 21.0, places=1)

    def test_fonts_are_real_variable_families(self):
        for fid, f in MATRIX["fonts"].items():
            for k in ("display", "body", "mono"):
                self.assertIn(f[k], VARIABLE_FONTS, f"{fid}.{k}")
            self.assertIn(f["ios_design"], ("default", "serif", "rounded"))

    def test_matrix_is_reproducible(self):
        r = subprocess.run([sys.executable, "-c", "import json,sys; sys.path.insert(0, 'tools');"
                            "import build_matrix as b; print(json.dumps(b.build(), sort_keys=True))"],
                           cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), MATRIX)


class TestLookup(unittest.TestCase):
    def test_search(self):
        self.assertEqual(dl.search(MATRIX, "dental clinic booking")[0]["id"], "dental-clinic")
        self.assertEqual(dl.search(MATRIX, "radiology viewer")[0]["id"], "medical-imaging")
        self.assertEqual(dl.search(MATRIX, "zzzz qqqq"), [])

    def test_every_industry_emits_every_format(self):
        for iid in MATRIX["industries"]:
            p = dl.resolve(MATRIX, iid)
            self.assertEqual(p["warnings"], [], iid)
            css, tw = dl.emit_css(p), dl.emit_css(p, tailwind=True)
            self.assertIn("--color-accent:", css)
            self.assertIn('@import "tailwindcss";', tw)
            self.assertIn("@theme {", tw)
            self.assertIn("prefers-reduced-motion", css)
            self.assertIn("enum Theme {", dl.emit_swiftui(p))
            self.assertIn("lightColorScheme(", dl.emit_compose(p))

    def test_balanced_braces(self):
        p = dl.resolve(MATRIX, "hotel")
        for out in (dl.emit_css(p), dl.emit_css(p, True), dl.emit_swiftui(p), dl.emit_compose(p)):
            body = re.sub(r"/\*.*?\*/", "", out, flags=re.S)
            self.assertEqual(body.count("{"), body.count("}"))
            self.assertEqual(body.count("("), body.count(")"))

    def test_override_merges_and_warns(self):
        ok = dl.resolve(MATRIX, "fintech-payments", json.loads((SKILL / "examples" / "design-override.example.json")
                                                               .read_text(encoding="utf-8")))
        self.assertEqual(ok["colors"]["light"]["accent"], "#0B6E4F")
        self.assertEqual(ok["fonts"]["display"], "Schibsted Grotesk")
        self.assertEqual(ok["radius"]["md"], 10)
        self.assertEqual(ok["warnings"], [])
        bad = dl.resolve(MATRIX, "fintech-payments", {"brand": {"colors": {"light": {"muted": "#CCCCCC", "text": "blue"}}}})
        self.assertTrue(any("muted on bg" in w for w in bad["warnings"]))
        self.assertTrue(any("ignored" in w for w in bad["warnings"]))

    def test_cli(self):
        def cli(*a):
            return subprocess.run([sys.executable, str(SKILL / "scripts" / "domain_lookup.py"), *a],
                                  capture_output=True, text=True)
        self.assertEqual(cli("emit", "hotel", "--format", "swiftui").returncode, 0)
        r = cli("emit", "no-such-thing")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("unknown industry", r.stderr)
        self.assertGreaterEqual(len(cli("list", "--surface", "utility").stdout.splitlines()), 30)
        shown = json.loads(cli("show", "medical-imaging").stdout)
        self.assertEqual(shown["surface"], "utility")


class TestOverrideSchema(unittest.TestCase):
    def test_schema_and_example(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema not installed (pip install jsonschema)")
        schema = json.loads((SKILL / "assets" / "design-override.schema.json").read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator.check_schema(schema)
        v = jsonschema.Draft202012Validator(schema)
        v.validate(json.loads((SKILL / "examples" / "design-override.example.json").read_text(encoding="utf-8")))
        with self.assertRaises(jsonschema.ValidationError):
            v.validate({"rules": {"disable": ["not-a-rule"]}})


if __name__ == "__main__":
    unittest.main()
