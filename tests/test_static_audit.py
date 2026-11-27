"""static_audit.py: every rule fires on bad code, nothing fires on clean code, options work."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "adaptive-ui-architect"
sys.path.insert(0, str(SKILL / "scripts"))
import static_audit as sa  # noqa: E402

FIX = ROOT / "tests" / "fixtures"

EXPECTED = {
    "landing.html": {"A01", "A02", "A04", "A05", "A09", "A10", "A11", "A17", "A13", "A15", "C01", "C03", "C17", "C18",
                     "C19", "C20", "C21", "C22", "C23", "L01", "L03", "L04", "L05", "Y03"},
    "Pricing.tsx": {"A04", "A06", "A07", "A16", "C02", "C21", "L01", "S01", "S02", "S03", "S04", "S05", "T01", "T02",
                    "T04", "T05", "T06"},
    "styles.css": {"A05", "A12", "L02", "T03", "T09", "T10", "T11", "Y01", "Y02", "Y04", "Y05"},
    "ProfileView.swift": {"I01", "I02", "I03", "I04", "I05", "I06", "I07", "I08", "I09", "I10"},
    "HomeScreen.kt": {"K01", "K02", "K03", "K04", "K05", "K06", "K07", "K08"},
}

# Small snippets for the rules the fixtures do not cover (file name decides the language)
SNIPPETS = {
    "C04": ("a.html", "<p>We revolutionize billing.</p>"),
    "C05": ("a.html", "<p>A true game-changer.</p>"),
    "C06": ("a.html", "<p>Take your sales to the next level.</p>"),
    "C07": ("a.html", "<p>Cutting-edge analytics.</p>"),
    "C08": ("a.html", "<p>Elevate your brand.</p>"),
    "C09": ("a.html", "<p>We empower teams to ship.</p>"),
    "C10": ("a.html", "<p>Harness the power of data.</p>"),
    "C11": ("a.html", "<p>Effortlessly manage invoices.</p>"),
    "C12": ("a.html", "<p>Lightning-fast search.</p>"),
    "C13": ("a.html", "<p>World-class support.</p>"),
    "C14": ("a.html", "<p>Unleash creativity.</p>"),
    "C15": ("a.html", "<p>In today's fast-paced world, speed matters.</p>"),
    "C16": ("a.html", "<p>The all-in-one platform for teams.</p>"),
    "A03": ("a.html", '<input id="q" type="text">'),
    "A08": ("a.html", '<meta name="viewport" content="width=device-width, user-scalable=no">'),
    "A14": ("a.html", '<button aria-hidden="true">Menu</button>'),
    "A17": ("a.css", ".panel { transition: transform 300ms ease; }"),
    "A12": ("a.css", ".spin { animation: spin 1s linear infinite; }"),
    "T07": ("a.html", '<div class="backdrop-blur"></div><div class="backdrop-blur"></div>'
                      '<div class="backdrop-blur"></div><div class="backdrop-blur"></div>'),
    "T08": ("a.html", '<div class="shadow-2xl"></div><div class="shadow-2xl"></div><div class="shadow-2xl"></div>'),
}


def audit_text(name, text, surface="brand", override=None):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / name
        p.write_text(text, encoding="utf-8")
        _, findings = sa.run([str(p)], surface, override)
    return {f.rule for f in findings}


class TestFixtures(unittest.TestCase):
    def test_bad_files_trigger_exactly_the_expected_rules(self):
        _, findings = sa.run([str(FIX / "bad")])
        got = {}
        for f in findings:
            got.setdefault(Path(f.file).name, set()).add(f.rule)
        self.assertEqual(got, EXPECTED)

    def test_clean_files_have_no_findings(self):
        files, findings = sa.run([str(FIX / "good")])
        self.assertEqual(len(files), 6)
        self.assertEqual([(f.rule, Path(f.file).name, f.line) for f in findings], [])

    def test_demo_pages_pass(self):
        _, findings = sa.run([str(SKILL / "examples")])
        self.assertEqual([(f.rule, Path(f.file).name) for f in findings], [])

    def test_snippets(self):
        for rule, (name, text) in SNIPPETS.items():
            with self.subTest(rule=rule):
                self.assertIn(rule, audit_text(name, text))

    def test_every_rule_is_proven_to_fire(self):
        covered = set().union(*EXPECTED.values()) | set(SNIPPETS)
        self.assertEqual(set(sa.RULES) - covered, set(), "rules without a test")
        self.assertGreaterEqual(len(sa.RULES), 55)

    def test_every_rule_has_a_fix(self):
        for rid in sa.RULES:
            self.assertTrue(sa.FIX.get(rid), rid)


class TestPrecision(unittest.TestCase):
    """Patterns from real codebases that must not be flagged."""

    def test_components_and_spread_props(self):
        self.assertEqual(audit_text("a.tsx", "<Input placeholder='Search' />\n<Select value={v} />\n"
                                             "const Field = (props) => <input {...props} />;"), set())

    def test_max_width_is_not_a_fixed_width(self):
        self.assertNotIn("L02", audit_text("a.tsx", '<div className="max-w-[900px] w-full" />'))

    def test_focus_shown_by_background(self):
        self.assertNotIn("A05", audit_text("a.tsx", '<li className="outline-none focus:bg-accent">Item</li>'))

    def test_full_height_rail_is_not_a_small_target(self):
        self.assertNotIn("A16", audit_text("a.tsx", '<button aria-label="Toggle" className="absolute inset-y-0 w-4">'
                                                    '</button>'))

    def test_theme_files_may_define_colors_and_type(self):
        rules = audit_text("Type.kt", "val Typography = Typography(bodyLarge = TextStyle(fontSize = 16.sp))\n"
                                      "val Primary = Color(0xFF1E6B43)")
        self.assertEqual(rules & {"K01", "K02"}, set())
        self.assertNotIn("I07", audit_text("Colors.swift", "let brand = Color(red: 0.1, green: 0.4, blue: 0.3)"))

    def test_small_rotation_is_only_a_note(self):
        rules = audit_text("a.tsx", '<Chevron className="transition-transform rotate-90" />')
        self.assertIn("A17", rules)
        self.assertNotIn("A12", rules)

    def test_inline_icon_label_in_swiftui(self):
        code = ("Button { save() } label: {\n    Image(systemName: \"tray\")\n}\n.accessibilityLabel(\"Save\")\n")
        self.assertNotIn("I05", audit_text("V.swift", code))

    def test_token_definitions_are_not_palette_sprawl(self):
        css = ":root {\n" + "".join(f"  --c{i}: #{i:02d}{i:02d}{i:02d};\n" for i in range(20)) + "}\n"
        self.assertNotIn("T09", audit_text("t.css", css))


class TestOptions(unittest.TestCase):
    def test_utility_surface_skips_brand_tells(self):
        code = (FIX / "bad" / "Pricing.tsx").read_text(encoding="utf-8")
        brand = audit_text("Pricing.tsx", code, "brand")
        utility = audit_text("Pricing.tsx", code, "utility")
        self.assertTrue({"T04", "T05", "T06"} <= brand)
        self.assertEqual(utility & sa.BRAND_ONLY, set())
        self.assertIn("S01", utility)          # accessibility and states still checked

    def test_override_disable_allow_and_ban(self):
        override = {"rules": {"disable": ["C17"], "allowed_colors": ["#3B82F6"], "extra_banned_phrases": ["frictionless"]}}
        rules = audit_text("a.html", "<p>Lorem ipsum</p><p style=\"color: #3B82F6\">Frictionless payments</p>",
                           override=override)
        self.assertNotIn("C17", rules)
        self.assertNotIn("T05", rules)
        self.assertNotIn("T02", rules)
        self.assertIn("C16", rules)

    def test_suppression_comment(self):
        self.assertNotIn("C17", audit_text("a.html", "<p>Lorem ipsum</p> <!-- audit-ignore: C17 -->"))
        self.assertIn("C17", audit_text("a.html", "<p>Lorem ipsum</p> <!-- audit-ignore: C01 -->"))

    def test_cli(self):
        def cli(*args):
            return subprocess.run([sys.executable, str(SKILL / "scripts" / "static_audit.py"), *args],
                                  capture_output=True, text=True)
        r = cli(str(FIX / "bad"), "--format", "json")
        self.assertEqual(r.returncode, 1)
        data = json.loads(r.stdout)
        self.assertFalse(data["passed"])
        self.assertTrue(all({"rule", "severity", "file", "line", "message", "fix"} <= set(f) for f in data["findings"]))
        self.assertEqual(cli(str(FIX / "good"), "--fail-on", "info").returncode, 0)
        self.assertEqual(cli(str(FIX / "bad"), "--fail-on", "none").returncode, 0)
        self.assertEqual(cli("missing-folder").returncode, 2)
        lr = cli("--list-rules")
        self.assertIn(f"{len(sa.RULES)} rules", lr.stdout)


if __name__ == "__main__":
    unittest.main()
