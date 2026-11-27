#!/usr/bin/env python3
"""domain_lookup.py - query assets/domain_matrix.json and emit ready-to-use design tokens.

Reads only the profile you ask for, so the agent never loads the whole matrix into context.
Standard library only, Python 3.9+, works offline.

  python domain_lookup.py search "dental clinic booking"     best matching industry profiles
  python domain_lookup.py list [--sector health] [--surface utility]
  python domain_lookup.py show medical-imaging               resolved profile (JSON)
  python domain_lookup.py emit medical-imaging --format tailwind|css|swiftui|compose|json
  python domain_lookup.py emit fintech-payments --format css --override design-override.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

MATRIX = Path(__file__).resolve().parent.parent / "assets" / "domain_matrix.json"
ROLES = ("bg", "surface", "text", "muted", "border", "border_strong", "accent", "on_accent")
HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


# ----------------------------------------------------------------------------- color helpers
def _lum(h):
    def lin(c):
        c = int(c, 16) / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(h[i:i + 2]) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    la, lb = _lum(a), _lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


# ----------------------------------------------------------------------------- data
def load_matrix(path: Path = MATRIX) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        sys.exit(f"domain matrix not found at {path}")


def load_override(path):
    if not path:
        return {}
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        sys.exit(f"override file not found: {path}")
    except ValueError as exc:
        sys.exit(f"override file is not valid JSON: {exc}")
    if not isinstance(data, dict):
        sys.exit("override file must contain a JSON object")
    return data


def resolve(m: dict, industry: str, override: dict = None) -> dict:
    """Industry profile with palette, fonts, radius and motion expanded; override values win."""
    if industry not in m["industries"]:
        close = search(m, industry, 3)
        hint = f" Did you mean: {', '.join(c['id'] for c in close)}?" if close else ""
        sys.exit(f"unknown industry '{industry}'.{hint} (python domain_lookup.py list)")
    ind = dict(m["industries"][industry], id=industry)
    override = override or {}
    surface = override.get("surface") if override.get("surface") in ("brand", "utility") else ind["surface"]
    pal = m["palettes"][ind["palette"]]
    colors = {mode: {r: pal[mode][r]["hex"] for r in ROLES} for mode in ("light", "dark")}
    brand = override.get("brand") or {}
    warnings = []
    for mode in ("light", "dark"):
        for role, val in ((brand.get("colors") or {}).get(mode) or {}).items():
            if role in ROLES and isinstance(val, str) and HEX_RE.match(val):
                colors[mode][role] = val.upper()
            else:
                warnings.append(f"override colors.{mode}.{role} ignored (roles: {', '.join(ROLES)}; values #RRGGBB)")
    for mode, c in colors.items():
        checks = [("text", "surface", 4.5), ("muted", "bg", 4.5), ("on_accent", "accent", 4.5),
                  ("accent", "bg", 3.0), ("border_strong", "bg", 3.0)]
        for fg, bg, need in checks:
            ratio = contrast(c[fg], c[bg])
            if ratio < need:
                warnings.append(f"{mode}: {fg} on {bg} is {ratio:.2f}:1, below {need}:1 (WCAG 2.2)")
    fonts = dict(m["fonts"][ind["fonts"]])
    for k in ("display", "body", "mono"):
        if isinstance((brand.get("fonts") or {}).get(k), str):
            fonts[k] = brand["fonts"][k]
    radius = dict(m["radius"][ind["radius"]])
    for k, v in (brand.get("radius") or {}).items():
        if k in ("sm", "md", "lg", "xl") and isinstance(v, (int, float)):
            radius[k] = v
    return {"industry": ind, "surface": surface, "density": ind["density"], "palette_id": ind["palette"],
            "material": pal["material"], "colors": colors, "fonts": fonts, "radius": radius,
            "motion": dict(m["motion"][ind["motion"]], id=ind["motion"]),
            "component_library": override.get("component_library"), "warnings": warnings}


def search(m: dict, query: str, limit: int = 5) -> list:
    words = [w for w in re.findall(r"[a-z0-9]+", query.lower()) if len(w) > 1]
    scored = []
    for iid, ind in m["industries"].items():
        hay = " ".join([iid.replace("-", " "), ind["name"].lower(), ind["sector"], " ".join(ind["ergonomics"]).lower()])
        score = sum(3 if w in iid or w in ind["name"].lower() else 1 for w in words if w in hay)
        if score:
            scored.append((score, iid))
    scored.sort(key=lambda s: (-s[0], s[1]))
    return [{"id": iid, "name": m["industries"][iid]["name"], "surface": m["industries"][iid]["surface"],
             "score": sc} for sc, iid in scored[:limit]]


# ----------------------------------------------------------------------------- emitters
def _font_stack(name, kind):
    fallback = {"mono": "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace",
                "serif": "ui-serif, Georgia, 'Times New Roman', serif"}.get(kind, "ui-sans-serif, system-ui, sans-serif")
    return f'"{name}", {fallback}'


def _google_link(fonts):
    fams = sorted({fonts["display"], fonts["body"], fonts["mono"]})
    q = "&".join("family=" + f.replace(" ", "+") + ":wght@300..800" if "Mono" not in f
                 else "family=" + f.replace(" ", "+") + ":wght@400..700" for f in fams)
    return f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{q}&display=swap">'


def emit_css(p, tailwind=False) -> str:
    c, f, r, mo = p["colors"], p["fonts"], p["radius"], p["motion"]
    disp_kind = "serif" if f["ios_design"] == "serif" else "sans"
    body_kind = "serif" if f["ios_design"] == "serif" and f["body"] == f["display"] else "sans"
    lines = [f"/* {p['industry']['name']} - {p['material']} ({p['surface']} surface, {p['density']} density)",
             f"   Fonts: {_google_link(f)} */"]
    if tailwind:
        lines += ['@import "tailwindcss";', "", "@theme {"]
    else:
        lines += [":root {"]
    for role in ROLES:
        lines.append(f"  --color-{role.replace('_', '-')}: {c['light'][role]};")
    lines += [f"  --font-display: {_font_stack(f['display'], disp_kind)};",
              f"  --font-body: {_font_stack(f['body'], body_kind)};",
              f"  --font-mono: {_font_stack(f['mono'], 'mono')};"]
    for k in ("sm", "md", "lg", "xl"):
        lines.append(f"  --radius-{k}: {r[k]}px;")
    lines += [f"  --ease-brand: {mo['easing']};", f"  --duration-fast: {mo['fast_ms']}ms;",
              f"  --duration-base: {mo['base_ms']}ms;", f"  --duration-slow: {mo['slow_ms']}ms;", "}", ""]
    lines += ["@media (prefers-color-scheme: dark) {", "  :root {"]
    for role in ROLES:
        lines.append(f"    --color-{role.replace('_', '-')}: {c['dark'][role]};")
    lines += ["  }", "}", "", "@media (prefers-reduced-motion: reduce) {", "  :root {",
              "    --duration-fast: 0ms;", "    --duration-base: 0ms;", "    --duration-slow: 0ms;", "  }", "}"]
    if tailwind:
        lines += ["", "/* Utilities: bg-bg bg-surface text-text text-muted border-border bg-accent text-on-accent",
                  "   font-display font-body rounded-md ease-brand duration-(--duration-base)",
                  "   Optional: add --color-*: initial; at the top of @theme to remove the default palette. */"]
    else:
        lines += ["", "body { background: var(--color-bg); color: var(--color-text); font-family: var(--font-body); }",
                  "h1, h2, h3 { font-family: var(--font-display); }",
                  ":focus-visible { outline: 2px solid var(--color-accent); outline-offset: 2px; }"]
    return "\n".join(lines) + "\n"


def _hex_swift(h):
    return f"0x{h[1:]}"


def emit_swiftui(p) -> str:
    c, f, r, mo = p["colors"], p["fonts"], p["radius"], p["motion"]
    out = [f"// {p['industry']['name']} - {p['material']}. Generated by domain_lookup.py",
           "import SwiftUI", "#if canImport(UIKit)", "import UIKit", "#endif", "",
           "extension Color {",
           "    /// Light/dark adaptive color from two sRGB hex values.",
           "    init(light: UInt32, dark: UInt32) {",
           "        #if canImport(UIKit)",
           "        self.init(uiColor: UIColor { traits in",
           "            let v = traits.userInterfaceStyle == .dark ? dark : light",
           "            return UIColor(red: CGFloat((v >> 16) & 0xFF) / 255, green: CGFloat((v >> 8) & 0xFF) / 255,",
           "                           blue: CGFloat(v & 0xFF) / 255, alpha: 1)",
           "        })",
           "        #else",
           "        self.init(red: Double((light >> 16) & 0xFF) / 255, green: Double((light >> 8) & 0xFF) / 255,",
           "                  blue: Double(light & 0xFF) / 255)",
           "        #endif",
           "    }",
           "}", "", "enum Theme {"]
    for role in ROLES:
        name = re.sub(r"_(\w)", lambda mm: mm.group(1).upper(), role)
        out.append(f"    static let {name} = Color(light: {_hex_swift(c['light'][role])}, dark: {_hex_swift(c['dark'][role])})")
    design = {"serif": ".serif", "rounded": ".rounded"}.get(f["ios_design"], ".default")
    out += ["",
            f"    // Display: {f['display']} on the web -> system design {design} on iOS (keeps Dynamic Type).",
            f"    static func display(_ style: Font.TextStyle = .largeTitle) -> Font {{ .system(style, design: {design}).weight(.semibold) }}",
            f"    static func body(_ style: Font.TextStyle = .body) -> Font {{ .system(style, design: {'.serif' if design == '.serif' and f['body'] == f['display'] else '.default'}) }}",
            "    static func mono(_ style: Font.TextStyle = .body) -> Font { .system(style, design: .monospaced) }",
            ""]
    for k in ("sm", "md", "lg", "xl"):
        out.append(f"    static let radius{k.upper()}: CGFloat = {r[k]}")
    out += [f"    static let animation: Animation = {mo['swiftui']}   // respect Reduce Motion: see ios-swiftui-native.md",
            "    static let minTapTarget: CGFloat = 44", "}"]
    return "\n".join(out) + "\n"


def emit_compose(p) -> str:
    c, f, r, mo = p["colors"], p["fonts"], p["radius"], p["motion"]

    def k(h):
        return f"Color(0xFF{h[1:]})"
    out = [f"// {p['industry']['name']} - {p['material']}. Generated by domain_lookup.py",
           "package com.example.ui.theme", "",
           "import androidx.compose.foundation.shape.RoundedCornerShape",
           "import androidx.compose.material3.Shapes",
           "import androidx.compose.material3.darkColorScheme",
           "import androidx.compose.material3.lightColorScheme",
           "import androidx.compose.ui.graphics.Color",
           "import androidx.compose.ui.unit.dp", ""]
    for mode, fn in (("light", "lightColorScheme"), ("dark", "darkColorScheme")):
        x = c[mode]
        out += [f"val {mode.capitalize()}Colors = {fn}(",
                f"    primary = {k(x['accent'])},", f"    onPrimary = {k(x['on_accent'])},",
                f"    background = {k(x['bg'])},", f"    onBackground = {k(x['text'])},",
                f"    surface = {k(x['surface'])},", f"    onSurface = {k(x['text'])},",
                f"    surfaceVariant = {k(x['bg'])},", f"    onSurfaceVariant = {k(x['muted'])},",
                f"    outline = {k(x['border_strong'])},", f"    outlineVariant = {k(x['border'])},", ")", ""]
    out += ["val AppShapes = Shapes(",
            f"    small = RoundedCornerShape({r['sm']}.dp),", f"    medium = RoundedCornerShape({r['md']}.dp),",
            f"    large = RoundedCornerShape({r['lg']}.dp),",
            f"    extraLarge = RoundedCornerShape({min(r['xl'], 48)}.dp),", ")", "",
            f"// Fonts: {f['display']} (display) and {f['body']} (body) via androidx.compose.ui:ui-text-google-fonts,",
            "// or bundle the .ttf files in res/font. Keep sizes in MaterialTheme.typography (sp), never hard-coded.",
            f"// Motion: {mo['compose']} (MaterialExpressiveTheme motionScheme) - {mo['note']}.",
            "// Minimum touch target: 48.dp (Modifier.minimumInteractiveComponentSize())."]
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="domain_lookup", description="Industry design tokens, offline.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("search")
    p.add_argument("query")
    p.add_argument("-n", type=int, default=5)
    p = sub.add_parser("list")
    p.add_argument("--sector")
    p.add_argument("--surface", choices=["brand", "utility"])
    p = sub.add_parser("show")
    p.add_argument("industry")
    p.add_argument("--override")
    p = sub.add_parser("emit")
    p.add_argument("industry")
    p.add_argument("--format", choices=["css", "tailwind", "swiftui", "compose", "json"], default="css")
    p.add_argument("--override")
    p = sub.add_parser("sectors")
    a = ap.parse_args(argv)
    m = load_matrix()
    if a.cmd == "search":
        res = search(m, a.query, a.n)
        if not res:
            print("no match; try: python domain_lookup.py list")
            return 1
        for r in res:
            print(f"{r['id']:<24} {r['surface']:<8} {r['name']}")
        return 0
    if a.cmd == "sectors":
        for s in sorted({i['sector'] for i in m['industries'].values()}):
            print(s)
        return 0
    if a.cmd == "list":
        for iid, ind in sorted(m["industries"].items()):
            if (a.sector and ind["sector"] != a.sector) or (a.surface and ind["surface"] != a.surface):
                continue
            print(f"{iid:<24} {ind['sector']:<12} {ind['surface']:<8} {ind['name']}")
        return 0
    prof = resolve(m, a.industry, load_override(getattr(a, "override", None)))
    for w in prof["warnings"]:
        print(f"warning: {w}", file=sys.stderr)
    if a.cmd == "show" or a.format == "json":
        print(json.dumps(prof, indent=2, ensure_ascii=False))
    elif a.format in ("css", "tailwind"):
        print(emit_css(prof, tailwind=a.format == "tailwind"), end="")
    elif a.format == "swiftui":
        print(emit_swiftui(prof), end="")
    else:
        print(emit_compose(prof), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
