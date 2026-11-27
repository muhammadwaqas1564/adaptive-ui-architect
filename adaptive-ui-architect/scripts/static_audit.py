#!/usr/bin/env python3
"""static_audit.py - zero-dependency UI code auditor (Python 3.9+ standard library).

Scans HTML, CSS/SCSS, JSX/TSX, Vue, Svelte, Astro, SwiftUI and Jetpack Compose source for:
- generic "AI-looking" design tells and cliche copy;
- hard-coded colors and other token drift;
- accessibility problems (WCAG 2.2);
- missing loading, error and empty states;
- platform mistakes in SwiftUI and Compose.
Every finding has a rule id, a severity, a line and a fix.

  python static_audit.py src/                          audit a folder (text report)
  python static_audit.py index.html --format json      machine-readable report
  python static_audit.py app/ --surface utility        dashboards / admin: brand-only tells are skipped
  python static_audit.py src/ --override design-override.json
  python static_audit.py src/ --fail-on warn            exit 1 if any warning or error (CI)
  python static_audit.py --list-rules

Silence a checked line with:  audit-ignore   or   audit-ignore: A05, T01   (in a comment on that line)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

__version__ = "1.0.0"
SEV_RANK = {"error": 0, "warn": 1, "info": 2}
MARKUP = {".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".astro"}
STYLE = {".css", ".scss", ".sass", ".less"}
SCRIPT = {".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".astro"}
SWIFT, KOTLIN = {".swift"}, {".kt", ".kts"}
ALL_EXT = MARKUP | STYLE | SCRIPT | SWIFT | KOTLIN
SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".next", ".nuxt", ".svelte-kit", "out", "coverage", "Pods",
             ".gradle", "DerivedData", "vendor", ".venv", "venv", "__pycache__", ".turbo", ".output"}
THEME_FILE = re.compile(r"(theme|colou?rs?|palette|type|typography|fonts?|tokens?|dimens?|designsystem|design-system)"
                        r"[^/\\]*\.(kt|kts|swift)$|[/\\](theme|designsystem|design-system|tokens)[/\\]", re.I)
BRAND_ONLY = {"T04", "T05", "T06", "T07", "T08", "Y03", "C22"}

# ----------------------------------------------------------------------------- rule catalogue
RULES = {
    # copy & microcopy
    "C01": ("warn", "Cliche copy: 'supercharge'", r"\bsupercharg(e|es|ed|ing)\b"),
    "C02": ("warn", "Cliche copy: 'unlock the power/potential'", r"\bunlock (the |your )?(full )?(power|potential)\b"),
    "C03": ("warn", "Cliche copy: 'seamless'", r"\bseamless(ly)?\b"),
    "C04": ("warn", "Cliche copy: 'revolutionize'", r"\brevolutioni[sz](e|es|ed|ing)\b"),
    "C05": ("warn", "Cliche copy: 'game-changer'", r"\bgame[- ]?chang(er|ing)\b"),
    "C06": ("warn", "Cliche copy: 'next level'", r"\bnext[- ]level\b|\bto the next level\b"),
    "C07": ("warn", "Cliche copy: 'cutting-edge / state-of-the-art'", r"\bcutting[- ]edge\b|\bstate[- ]of[- ]the[- ]art\b"),
    "C08": ("warn", "Cliche copy: 'elevate your ...'", r"\belevate (your|the)\b"),
    "C09": ("warn", "Cliche copy: 'empower ...'", r"\bempower(s|ing)? (you|your|teams|businesses|creators)\b"),
    "C10": ("warn", "Cliche copy: 'harness the power'", r"\bharness the power\b"),
    "C11": ("warn", "Cliche copy: 'effortless'", r"\beffortless(ly)?\b"),
    "C12": ("warn", "Cliche copy: 'lightning/blazing fast'", r"\b(lightning|blazing(ly)?)[- ]fast\b"),
    "C13": ("warn", "Cliche copy: 'world-class / best-in-class'", r"\b(world|best)[- ]in[- ]class\b|\bworld[- ]class\b"),
    "C14": ("warn", "Cliche copy: 'unleash'", r"\bunleash(es|ed|ing)?\b"),
    "C15": ("warn", "Cliche copy: 'in today's fast-paced world'", r"\bin today'?s (fast[- ]paced|digital|ever[- ]changing)\b"),
    "C16": ("warn", "Cliche copy: 'all-in-one platform/solution'", r"\ball[- ]in[- ]one (platform|solution|workspace)\b"),
    "C17": ("error", "Placeholder text (lorem ipsum)", r"\blorem ipsum\b"),
    "C18": ("error", "Unverified social-proof metric", r"\b(trusted by|loved by|join|used by)\s+(over\s+)?\d[\d,.]*\s*[kKmM]?\+?\s+(happy\s+)?(teams|users|customers|companies|developers|businesses|creators|people)\b"),
    "C19": ("warn", "Testimonial with invented-looking attribution", r"([\u2014\u2013-]|&mdash;|&ndash;|&#8212;)\s*[A-Z][a-z]+ [A-Z][a-z]+,\s*(CEO|CTO|COO|Founder|Co-?founder|VP|Head of)\b"),
    "C20": ("warn", "Link text 'click here' / 'here'", r">\s*(click here|here|read more)\s*</a>"),
    "C21": ("info", "Title Case heading (use sentence case)", None),
    "C22": ("info", "Exclamation mark in a heading or button", None),
    "C23": ("warn", "Error copy without cause or next step ('Oops', 'Something went wrong')", r"\b(oops!?|something went wrong)\b"),
    # tokens & color
    "T01": ("warn", "Arbitrary hex color in a Tailwind class (use a theme token)", r"\b(bg|text|border|from|via|to|fill|stroke|ring|outline|decoration|accent|caret|shadow|divide|placeholder)-\[#[0-9a-fA-F]{3,8}\]"),
    "T02": ("warn", "Inline style with a hard-coded color", r"style\s*=\s*(\{\{|\")[^\n]*?(color|background(-color)?|border(-color)?)\s*:\s*['\"]?#[0-9a-fA-F]{3,8}"),
    "T03": ("warn", "Hard-coded color outside the token definitions", None),
    "T04": ("info", "Default 'AI gradient' (purple/indigo to pink/blue)", r"\bfrom-(purple|violet|indigo|fuchsia)-\d{2,3}\b[^\"'`\n]*\b(via|to)-(pink|purple|blue|indigo|fuchsia|cyan|violet)-\d{2,3}\b"),
    "T05": ("info", "Framework default accent hex (#3B82F6 / #6366F1 / #8B5CF6...)", r"#(3B82F6|2563EB|6366F1|4F46E5|8B5CF6|7C3AED|A855F7)\b"),
    "T06": ("info", "Gradient-clipped text", r"bg-clip-text[^\"'\n]*text-transparent|text-transparent[^\"'\n]*bg-clip-text|background-clip\s*:\s*text"),
    "T07": ("info", "Glassmorphism overuse (more than 3 blurred surfaces)", None),
    "T08": ("info", "Heavy decorative shadows (more than 2 x shadow-2xl or blur >= 50px)", None),
    "T09": ("warn", "Palette sprawl (more than 12 distinct raw hex colors in one file)", None),
    "T10": ("info", "z-index 9999 arms race", r"z-index\s*:\s*\d{4,}|\bz-\[\d{4,}\]"),
    "T11": ("info", "!important overuse (more than 5)", None),
    # typography
    "Y01": ("warn", "Text smaller than 12px", r"font-size\s*:\s*(([0-9]|1[01])(\.\d+)?px|0?\.[0-6]\d*rem)\b|\btext-\[(\d|1[01])px\]"),
    "Y02": ("warn", "More than 3 font families", None),
    "Y03": ("info", "Brand surface using only a default font (Inter/Roboto/Arial/system)", None),
    "Y04": ("warn", "Paragraph with no line-height (leading-none / line-height: 1)", r"<p\b[^>]*\bleading-none\b|line-height\s*:\s*1(\.0)?\s*;"),
    "Y05": ("info", "Justified text (uneven spacing, harder for dyslexic readers)", r"text-align\s*:\s*justify|\btext-justify\b"),
    # layout
    "L01": ("warn", "100vw / w-screen width (horizontal overflow when a scrollbar is present)", r"\bw-screen\b|width\s*:\s*100vw"),
    "L02": ("warn", "Fixed width wider than a phone (no max-width)", r"(?<![\w-])(min-)?width\s*:\s*([7-9]\d{2}|\d{4,})px|(?<![\w-])(min-)?w-\[([7-9]\d{2}|\d{4,})px\]"),
    "L03": ("warn", "overflow-x hidden on html/body hides layout bugs", None),
    "L04": ("error", "HTML document without a viewport meta tag", None),
    "L05": ("info", "100vh full-height section (use 100dvh/100svh on mobile)", r"height\s*:\s*100vh|\bh-screen\b|\bmin-h-screen\b"),
    # accessibility
    "A01": ("error", "Image without alt text", None),
    "A02": ("error", "Icon-only button without an accessible name", None),
    "A03": ("warn", "Form field without a label", None),
    "A04": ("warn", "Placeholder used as the only label", None),
    "A05": ("error", "Focus outline removed with no visible replacement", None),
    "A06": ("warn", "Positive tabindex (breaks natural focus order)", r"tab[iI]ndex\s*=\s*[\"'{]?\s*[1-9]"),
    "A07": ("error", "Click handler on a non-interactive element (div/span/li)", None),
    "A08": ("error", "Zoom disabled (user-scalable=no / maximum-scale=1)", r"user-scalable\s*=\s*(no|0)|maximum-scale\s*=\s*1(\.0)?\b"),
    "A09": ("error", "<html> without a lang attribute", None),
    "A10": ("warn", "Skipped heading level", None),
    "A11": ("warn", "Autoplaying media without muted/controls", None),
    "A12": ("warn", "Animation without a prefers-reduced-motion fallback", None),
    "A13": ("warn", "target=_blank without rel=noopener", None),
    "A14": ("error", "aria-hidden on a focusable element", r"<(a|button|input|select|textarea)\b[^>]*aria-hidden\s*=\s*[\"'{]?true"),
    "A15": ("warn", "Link without href (not keyboard reachable)", None),
    "A16": ("warn", "Tap target below 24x24px (WCAG 2.2 SC 2.5.8)", None),
    "A17": ("info", "Movement transition without a reduced-motion variant (check that it is small)", None),
    # states
    "S01": ("warn", "Data fetching without a loading state", None),
    "S02": ("warn", "Data fetching without an error state", None),
    "S03": ("info", "List rendering without an empty state", None),
    "S04": ("info", "Form submit without a pending/disabled state", None),
    "S05": ("warn", "alert() used for user feedback", r"(?<![\w.])alert\s*\("),
    # SwiftUI
    "I01": ("warn", "Fixed font size (breaks Dynamic Type)", r"\.system\(size:\s*\d"),
    "I02": ("warn", "NavigationView is deprecated (NavigationStack / NavigationSplitView)", r"\bNavigationView\s*\{"),
    "I03": ("info", "ObservableObject/@Published (prefer @Observable on iOS 17+)", r"\bObservableObject\b|@Published\b|@StateObject\b"),
    "I04": ("warn", "Tap target below 44x44pt", None),
    "I05": ("warn", "Icon-only Button without accessibilityLabel", None),
    "I06": ("info", ".onTapGesture used as a button (use Button for accessibility)", r"\.onTapGesture\s*\{"),
    "I07": ("warn", "Hard-coded color outside the theme (use asset catalog / Theme)", r"\bColor\(\s*red:|\bUIColor\(\s*red:|\bColor\(\s*hex:|\bColor\(\s*#"),
    "I08": ("warn", "Liquid Glass API without an iOS 26 availability gate", None),
    "I09": ("warn", "Repeating animation without a Reduce Motion check", None),
    "I10": ("info", ".foregroundColor is deprecated (use .foregroundStyle)", r"\.foregroundColor\("),
    # Jetpack Compose
    "K01": ("warn", "Hard-coded Color(0x...) outside the theme", r"\bColor\(\s*0x[0-9A-Fa-f]{6,8}\s*\)"),
    "K02": ("warn", "Hard-coded fontSize (use MaterialTheme.typography)", r"fontSize\s*=\s*\d+(\.\d+)?\.sp"),
    "K03": ("warn", "Clickable element below 48dp", None),
    "K04": ("warn", "Interactive icon with contentDescription = null", None),
    "K05": ("warn", "Activity without enableEdgeToEdge()", None),
    "K06": ("info", "LiveData in Compose UI (prefer StateFlow)", r"\bobserveAsState\(|\bMutableLiveData<"),
    "K07": ("info", "collectAsState() without lifecycle awareness", r"\.collectAsState\("),
    "K08": ("info", "Manual NavigationBar/NavigationRail switching (use NavigationSuiteScaffold)", None),
}
FIX = {
    **{f"C{n:02d}": "Say what the product does, concretely: who it is for, what it changes, with a real number "
                    "or example." for n in range(1, 17)},
    "C17": "Replace with real or realistic content before shipping.",
    "C18": "Use a real, sourced number (and link it) or remove the claim.",
    "C19": "Use real, permissioned testimonials with full attribution, or remove them.",
    "C20": "Make the link text describe the destination: 'Read the pricing guide'.",
    "C21": "Use sentence case: 'Manage your invoices', not 'Manage Your Invoices'.",
    "C22": "Drop the exclamation mark; let the content carry the energy.",
    "C23": "Say what happened and what to do next: 'Couldn't save - check your connection and try again.'",
    "T01": "Define the color once in @theme / tokens and use the token class (bg-accent).",
    "T02": "Move the color to a CSS variable / theme token.",
    "T03": "Reference a token: color: var(--color-text).",
    "T04": "Pick an accent from the product's material palette (python domain_lookup.py emit <industry>).",
    "T05": "Replace framework-default accents with a deliberate brand token.",
    "T06": "Use solid, high-contrast text; gradients on text often fail contrast.",
    "T07": "Reserve blur for one floating layer (nav or sheet); use solid surfaces elsewhere.",
    "T08": "Use one subtle elevation scale; strong shadows only for floating layers.",
    "T09": "Collapse the colors into a token set (bg, surface, text, muted, border, accent).",
    "T10": "Define a small z-index scale (base, dropdown, sticky, overlay, modal, toast).",
    "T11": "Fix specificity instead of forcing it.",
    "Y01": "Use at least 12px (14-16px for body text).",
    "Y02": "Use at most a display, a body and a mono family.",
    "Y03": "Pick a pairing that fits the industry (python domain_lookup.py show <industry>).",
    "Y04": "Body text needs line-height 1.4-1.7 (leading-relaxed).",
    "Y05": "Use left-aligned text (text-align: start).",
    "L01": "Use width: 100% (w-full).",
    "L02": "Use max-width with width: 100% (max-w-[960px] w-full).",
    "L03": "Find the overflowing element (render_audit.py reports it) and fix it instead of hiding it.",
    "L04": "Add <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">.",
    "L05": "Use min-height: 100dvh (min-h-dvh) so mobile browser bars don't crop content.",
    "A01": "Add alt text that says what the image shows, or alt=\"\" if it is decorative.",
    "A02": "Add aria-label (\"Close dialog\") or visually hidden text inside the button.",
    "A03": "Add <label for=...> or aria-label / aria-labelledby.",
    "A04": "Keep a visible label; placeholders disappear while typing and are low contrast.",
    "A05": "Add a :focus-visible style (outline: 2px solid var(--color-accent); outline-offset: 2px).",
    "A06": "Use tabindex=\"0\" or rely on DOM order.",
    "A07": "Use <button> (or role=\"button\", tabIndex=0 and Enter/Space key handling).",
    "A08": "Remove user-scalable=no / maximum-scale; people must be able to zoom.",
    "A09": "Add lang, e.g. <html lang=\"en\">.",
    "A10": "Go down one level at a time (h1 -> h2 -> h3); style with classes, not heading levels.",
    "A11": "Add muted and controls, or don't autoplay.",
    "A12": "Wrap motion in @media (prefers-reduced-motion: no-preference) or use motion-safe: / motion-reduce:.",
    "A13": "Add rel=\"noopener noreferrer\".",
    "A14": "Remove aria-hidden from focusable elements (or make them unfocusable).",
    "A15": "Use <a href> for navigation or <button> for actions.",
    "A16": "Make interactive targets at least 24x24px (44px recommended on touch).",
    "A17": "Small transitions (a rotating chevron) are fine; for slides, parallax or large moves add motion-reduce:/@media.",
    "S01": "Show a skeleton or spinner while loading (isLoading / isPending / Suspense).",
    "S02": "Show an inline error with a retry action.",
    "S03": "Render an empty state that explains what will appear and how to add the first item.",
    "S04": "Disable the submit button and show progress while submitting.",
    "S05": "Show inline feedback or a toast region with role=\"status\".",
    "I01": "Use text styles (.font(.body)) or Font.custom(_:size:relativeTo:).",
    "I02": "Use NavigationStack (or NavigationSplitView on iPad).",
    "I03": "Use the @Observable macro with @State / @Environment.",
    "I04": "Make tap targets at least 44x44pt (.frame(minWidth: 44, minHeight: 44) / .contentShape).",
    "I05": "Add .accessibilityLabel(\"Reply\") or use Label(\"Reply\", systemImage:) with .labelStyle(.iconOnly); "
           "an SF Symbol's built-in name rarely describes the action.",
    "I06": "Use Button { } label: { } so VoiceOver and keyboard users can activate it.",
    "I07": "Define colors in the asset catalog or a Theme enum (python domain_lookup.py emit <id> --format swiftui).",
    "I08": "Wrap in if #available(iOS 26, *) { ... } else { ...material fallback... }.",
    "I09": "Check @Environment(\\.accessibilityReduceMotion) and skip repeating animations when it is on.",
    "I10": "Use .foregroundStyle(...).",
    "K01": "Put colors in the theme (lightColorScheme/darkColorScheme) and use MaterialTheme.colorScheme.",
    "K02": "Use MaterialTheme.typography.<style> so text scales with user settings.",
    "K03": "Use at least 48.dp, or Modifier.minimumInteractiveComponentSize().",
    "K04": "Give the icon a contentDescription (or label the IconButton).",
    "K05": "Call enableEdgeToEdge() in onCreate and handle WindowInsets.",
    "K06": "Expose StateFlow from the ViewModel and collect with collectAsStateWithLifecycle().",
    "K07": "Use collectAsStateWithLifecycle() (lifecycle-runtime-compose).",
    "K08": "Use NavigationSuiteScaffold (material3-adaptive-navigation-suite) for phone/tablet chrome.",
}


@dataclass
class Finding:
    rule: str
    severity: str
    file: str
    line: int
    message: str
    fix: str
    snippet: str = ""


# ----------------------------------------------------------------------------- helpers
def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def iter_tags(text: str, names):
    """Yield (tag_name, start, end, attrs_text) for opening tags, robust to quotes and {...} in JSX."""
    pat = re.compile(r"<(" + "|".join(names) + r")(?=[\s/>])")   # lowercase = native element, not a component
    for m in pat.finditer(text):
        i, depth, quote = m.end(), 0, None
        while i < len(text):
            ch = text[i]
            if quote:
                if ch == quote:
                    quote = None
            elif ch in "\"'`":
                quote = ch
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth = max(0, depth - 1)
            elif ch == ">" and depth == 0:
                break
            i += 1
        yield m.group(1).lower(), m.start(), i + 1, text[m.end():i]


def has_attr(attrs: str, *names) -> bool:
    return any(re.search(r"(^|\s)" + re.escape(n) + r"\s*(=|\s|$|/)", attrs) for n in names)


def visible_text(fragment: str) -> str:
    t = re.sub(r"<[^>]*>", " ", fragment)
    t = re.sub(r"\{/\*.*?\*/\}", " ", t, flags=re.S)
    return re.sub(r"\s+", " ", t).strip()


# ----------------------------------------------------------------------------- auditor
class Auditor:
    def __init__(self, surface="auto", override=None):
        self.surface = surface
        self.override = override or {}
        rules = self.override.get("rules") or {}
        self.disabled = {str(r).upper() for r in rules.get("disable") or []}
        self.allowed_colors = {c.upper().lstrip("#") for c in rules.get("allowed_colors") or [] if isinstance(c, str)}
        self.extra_phrases = [p for p in rules.get("extra_banned_phrases") or [] if isinstance(p, str) and p.strip()]
        self.findings = []

    def add(self, rule, path, text, pos_or_line, detail="", by_line=False):
        if rule in self.disabled:
            return
        if self.file_surface == "utility" and rule in BRAND_ONLY:
            return
        line = pos_or_line if by_line else line_of(text, pos_or_line)
        src = text.splitlines()[line - 1] if 0 < line <= text.count("\n") + 1 else ""
        m = re.search(r"audit-ignore(?::\s*([\w, ]+))?", src)
        if m and (not m.group(1) or rule in {x.strip().upper() for x in m.group(1).split(",")}):
            return
        if any(f.rule == rule and f.file == path and f.line == line for f in self.findings):
            return
        sev, title, _ = RULES.get(rule, ("warn", rule, None))
        self.findings.append(Finding(rule, sev, path, line, title + (f": {detail}" if detail else ""),
                                     FIX.get(rule, ""), src.strip()[:160]))

    # ---- surface detection
    @staticmethod
    def detect_surface(text: str, path: str) -> str:
        p = path.lower()
        if re.search(r"(dashboard|admin|settings|console|table|grid|crud|report|analytics)", p):
            return "utility"
        signals = len(re.findall(r"<table\b|DataGrid|<thead\b|useTable|columns\s*=|LazyVerticalGrid|Table\s*\(", text))
        return "utility" if signals >= 2 else "brand"

    def audit_file(self, path: Path, display: str):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            self.findings.append(Finding("IO", "error", display, 0, f"could not read file: {exc}", ""))
            return
        ext = path.suffix.lower()
        self.file_surface = self.surface if self.surface in ("brand", "utility") else self.detect_surface(text, display)
        self.regex_rules(text, display, ext)
        if ext in MARKUP:
            self.markup_rules(text, display, ext)
        if ext in MARKUP or ext in STYLE:
            self.style_rules(text, display, ext)
        if ext in SCRIPT:
            self.state_rules(text, display)
        if ext in SWIFT:
            self.swift_rules(text, display)
        if ext in KOTLIN:
            self.kotlin_rules(text, display, path.name)

    def regex_rules(self, text, path, ext):
        web = ext in MARKUP | STYLE | SCRIPT
        for rid, (_, _, pattern) in RULES.items():
            if not pattern:
                continue
            fam = rid[0]
            if fam in "TYLA" and not web:
                continue
            if fam == "S" and ext not in SCRIPT:
                continue
            if fam == "I" and ext not in SWIFT:
                continue
            if fam == "K" and ext not in KOTLIN:
                continue
            if fam == "C" and ext in STYLE:
                continue
            flags = re.I if fam == "C" else 0
            for m in re.finditer(pattern, text, flags):
                if rid == "T05" and m.group(1).upper() in self.allowed_colors:
                    continue
                if rid in ("T01", "T02") and re.search(r"#([0-9a-fA-F]{3,8})", m.group(0)) and \
                        re.search(r"#([0-9a-fA-F]{3,8})", m.group(0)).group(1).upper() in self.allowed_colors:
                    continue
                self.add(rid, path, text, m.start(), f"'{m.group(0)[:60]}'")
        for phrase in self.extra_phrases:
            for m in re.finditer(re.escape(phrase), text, re.I):
                self.add("C16", path, text, m.start(), f"banned by design-override: '{phrase}'")

    # ---- markup
    def markup_rules(self, text, path, ext):
        is_html = ext in (".html", ".htm")
        for name, s, e, attrs in iter_tags(text, ["img"]):
            if not has_attr(attrs, "alt") and "aria-hidden" not in attrs and 'role="presentation"' not in attrs:
                self.add("A01", path, text, s)
        for name, s, e, attrs in iter_tags(text, ["button"]):
            close = text.find("</button>", e)
            inner = text[e:close] if close != -1 else ""
            label = visible_text(inner)
            has_icon = bool(re.search(r"<(svg|i|img|[A-Z]\w*Icon|Icon\w*|[A-Z]\w*)\b", inner))
            if has_icon and not label and not has_attr(attrs, "aria-label", "aria-labelledby", "title"):
                self.add("A02", path, text, s)
            if label.endswith("!"):
                self.add("C22", path, text, s, f"'{label[:40]}'")
            small = lambda k: re.search(r"(?<![\w-])" + k + r"-([1-5])(?![\d.\w])", attrs)  # noqa: E731
            tiny = small("size") or (small("h") and small("w"))
            if tiny and not re.search(r"\b(min-h|min-w)-(6|8|10|11|12)\b|(?<![\w-])p-[2-9]\b", attrs):
                self.add("A16", path, text, s)
        labels_for = set(re.findall(r"(?:for|htmlFor)\s*=\s*[\"']([^\"']+)[\"']", text))
        for name, s, e, attrs in iter_tags(text, ["input", "select", "textarea"]):
            typ = re.search(r"type\s*=\s*[\"']([^\"']+)", attrs)
            if typ and typ.group(1).lower() in ("hidden", "submit", "button", "reset", "image"):
                continue
            if "{..." in attrs:
                continue   # generic component: the caller passes the label
            idm = re.search(r"\bid\s*=\s*[\"']([^\"']+)", attrs)
            before = text[max(0, s - 300):s]
            wrapped = before.rfind("<label") > before.rfind("</label>")
            labelled = has_attr(attrs, "aria-label", "aria-labelledby") or (idm and idm.group(1) in labels_for) or wrapped
            if not labelled:
                self.add("A04" if has_attr(attrs, "placeholder") else "A03", path, text, s, f"<{name}>")
        for name, s, e, attrs in iter_tags(text, ["div", "span", "li", "td", "tr", "section", "article"]):
            if re.search(r"(^|\s)(onClick|onclick|@click|v-on:click|on:click)\s*=", attrs) and ".focus()" not in attrs:
                if not (re.search(r"role\s*=", attrs) and re.search(r"tab[iI]ndex", attrs)):
                    self.add("A07", path, text, s, f"<{name} onClick>")
        for name, s, e, attrs in iter_tags(text, ["a"]):
            if not has_attr(attrs, "href", ":href", "v-bind:href", "to") and "{..." not in attrs:
                self.add("A15", path, text, s)
            if re.search(r"target\s*=\s*[\"'{]?_blank", attrs) and not re.search(r"noopener|noreferrer", attrs):
                self.add("A13", path, text, s)
        for name, s, e, attrs in iter_tags(text, ["video", "audio"]):
            if has_attr(attrs, "autoplay", "autoPlay") and not (has_attr(attrs, "muted") and has_attr(attrs, "controls")):
                self.add("A11", path, text, s)
        if is_html and re.search(r"<html\b", text, re.I):
            for name, s, e, attrs in iter_tags(text, ["html"]):
                if not has_attr(attrs, "lang"):
                    self.add("A09", path, text, s)
            if not re.search(r"<meta[^>]+name\s*=\s*[\"']viewport", text, re.I):
                self.add("L04", path, text, 0)
        last = 0
        for m in re.finditer(r"<h([1-6])\b[^>]*>(.*?)</h\1>", text, re.S | re.I):
            lvl = int(m.group(1))
            if last and lvl > last + 1:
                self.add("A10", path, text, m.start(), f"h{last} -> h{lvl}")
            last = lvl
            words = visible_text(m.group(2))
            if words.endswith("!"):
                self.add("C22", path, text, m.start(), f"'{words[:40]}'")
            if "{" not in words:
                ws = re.findall(r"[A-Za-z][A-Za-z']+", words)
                rest = [w for w in ws[1:] if len(w) >= 4 and not w.isupper()]
                if len(ws) >= 3 and len(rest) >= 2 and all(w[0].isupper() for w in rest):
                    self.add("C21", path, text, m.start(), f"'{words[:50]}'")

    # ---- style (css files and css/tailwind inside markup)
    def style_rules(self, text, path, ext):
        token_def = re.compile(r"^\s*--[\w-]+\s*:")
        raw = []
        in_tokens = False
        for i, line in enumerate(text.splitlines(), 1):
            if re.search(r"(:root|@theme|\[data-theme|\.dark\s*\{|:host)", line):
                in_tokens = True
            if in_tokens and "}" in line and not token_def.match(line):
                in_tokens = False
            for m in re.finditer(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b", line):
                if m.group(1).upper() in self.allowed_colors or token_def.match(line) or in_tokens:
                    continue
                if re.search(r"(color|background|border|fill|stroke|shadow|outline)[\w-]*\s*:", line):
                    raw.append((i, m.group(0)))
        if ext in STYLE:
            for i, val in raw[:8]:
                self.add("T03", path, text, i, val, by_line=True)
        distinct = {v.upper() for _, v in raw}          # token definitions are not sprawl
        if len(distinct) > 12:
            self.add("T09", path, text, 0, f"{len(distinct)} colors")
        blur = len(re.findall(r"backdrop-blur|backdrop-filter\s*:", text))
        if blur > 3:
            self.add("T07", path, text, text.find("backdrop"), f"{blur} blurred surfaces")
        big = len(re.findall(r"\bshadow-2xl\b", text)) + len(re.findall(r"box-shadow\s*:[^;]*\b([5-9]\d|\d{3,})px", text))
        if big > 2:
            self.add("T08", path, text, max(text.find("shadow"), 0), f"{big} heavy shadows")
        imp = len(re.findall(r"!important", text))
        if imp > 5:
            self.add("T11", path, text, text.find("!important"), f"{imp} uses")
        fams = {f.strip().strip("'\"").lower() for decl in re.findall(r"font-family\s*:\s*([^;}{]+)", text)
                for f in decl.split(",")[:1]} - {"inherit", "var(--font-body)", "var(--font-display)", "var(--font-mono)"}
        fams = {f for f in fams if not f.startswith("var(")}
        if len(fams) > 3:
            self.add("Y02", path, text, text.find("font-family"), ", ".join(sorted(fams)))
        if fams and fams <= {"inter", "roboto", "arial", "helvetica", "system-ui", "sans-serif", "-apple-system"} \
                and self.file_surface == "brand":
            self.add("Y03", path, text, text.find("font-family"), ", ".join(sorted(fams)))
        if re.search(r"(html|body)[^{]*\{[^}]*overflow-x\s*:\s*hidden", text, re.I) or \
                re.search(r"<body[^>]*overflow-x-hidden", text):
            pos = re.search(r"overflow-x\s*:\s*hidden|overflow-x-hidden", text).start()
            self.add("L03", path, text, pos)
        outline_off = re.search(r"outline\s*:\s*(none|0)\b|\boutline-none\b|focus:outline-none", text)
        replaced = re.search(r":focus-visible|focus-visible:|focus-within:|:focus-within|"
                             r"focus:(ring|bg|text|border|shadow|outline|underline)|"
                             r"data-\[(active|highlighted|focused|focus)[^\]]*\]:(ring|bg|border)", text) or \
            re.search(r":focus\s*\{[^}]*(box-shadow\s*:|outline\s*:(?!\s*(none|0)\b)[^;}]+)", text)
        if outline_off and not replaced:
            self.add("A05", path, text, outline_off.start())
        handles = re.search(r"prefers-reduced-motion|motion-reduce:|motion-safe:|useReducedMotion|reducedMotion", text)
        anim = re.search(r"@keyframes|animation\s*:|(?<![\w-])animate-(?!none)[a-z]", text)
        move = re.search(r"transition\s*:[^;]*\b(transform|all|top|left|right|bottom|margin|width|height)\b|"
                         r"\btransition-(all|transform)\b|\btransition\b[^\"'`]*\b(translate|scale|rotate)-", text)
        if anim and not handles:
            self.add("A12", path, text, anim.start())
        elif move and not handles:
            self.add("A17", path, text, move.start())

    # ---- states
    def state_rules(self, text, path):
        fetch = re.search(r"\bfetch\(|\baxios\.|\buseQuery\(|\buseSWR\(|\buseFetch\(|\$fetch\(|\buseInfiniteQuery\(", text)
        if fetch:
            if not re.search(r"loading|isLoading|isPending|pending|Skeleton|Spinner|<Suspense|isFetching", text):
                self.add("S01", path, text, fetch.start())
            if not re.search(r"\berror\b|isError|\.catch\(|catch\s*\(|ErrorBoundary|onError", text, re.I):
                self.add("S02", path, text, fetch.start())
        listing = re.search(r"\{\s*[\w.?]+\.map\(\s*\(?\w", text)
        if listing and fetch and not re.search(r"length\s*===?\s*0|!\s*[\w.?]+\.length|\.length\s*<\s*1|isEmpty|"
                                               r"EmptyState|empty|No \w+ yet|Nothing (here|yet)", text, re.I):
            self.add("S03", path, text, listing.start())
        submit = re.search(r"onSubmit\s*=|@submit|on:submit|handleSubmit", text)
        if submit and not re.search(r"disabled|isSubmitting|pending|isPending|loading|useFormStatus", text):
            self.add("S04", path, text, submit.start())

    # ---- SwiftUI
    def swift_rules(self, text, path):
        if THEME_FILE.search(path):
            self.findings = [f for f in self.findings if not (f.file == path and f.rule in ("I01", "I07"))]
        lines = text.splitlines()
        for i, line in enumerate(lines, 1):
            m = re.search(r"\.frame\(\s*width:\s*(\d+(?:\.\d+)?)\s*,\s*height:\s*(\d+(?:\.\d+)?)", line)
            if m and float(m.group(1)) < 44 and float(m.group(2)) < 44:
                ctx = "\n".join(lines[max(0, i - 6):i])
                if re.search(r"\bButton\b|onTapGesture|Toggle\b", ctx) and "contentShape" not in "\n".join(lines[i - 1:i + 2]):
                    self.add("I04", path, text, i, f"{m.group(1)}x{m.group(2)}pt", by_line=True)
            if re.search(r"Image\(systemName:", line):
                ctx_before = "\n".join(lines[max(0, i - 4):i - 1])
                in_button = re.search(r"\bButton\b.*(\{|label:\s*\{)\s*$|\blabel:\s*\{\s*$", ctx_before, re.M)
                if in_button:
                    # the label closure: from the Image line to the first line that only closes it
                    j = i - 1
                    while j < len(lines) and lines[j].strip() != "}" and j < i + 8:
                        j += 1
                    closure = "\n".join(lines[i - 1:j])
                    after = lines[j + 1] if j + 1 < len(lines) and lines[j + 1].strip().startswith(".") else ""
                    if not re.search(r"accessibilityLabel|\bLabel\(|\bText\(", closure + "\n" + after):
                        self.add("I05", path, text, i, by_line=True)
        if re.search(r"\.glassEffect\(|GlassEffectContainer|\.buttonStyle\(\.glass", text) and \
                not re.search(r"#available\(\s*iOS\s+2[6-9]|@available\(\s*iOS\s+2[6-9]", text):
            self.add("I08", path, text, re.search(r"\.glassEffect\(|GlassEffectContainer|\.buttonStyle\(\.glass", text).start())
        rep = re.search(r"\.repeatForever\(", text)
        if rep and "accessibilityReduceMotion" not in text:
            self.add("I09", path, text, rep.start())

    # ---- Compose
    def kotlin_rules(self, text, path, filename):
        lines = text.splitlines()
        if THEME_FILE.search(path):
            self.findings = [f for f in self.findings if not (f.file == path and f.rule in ("K01", "K02"))]
        for i, line in enumerate(lines, 1):
            m = re.search(r"\.size\(\s*(\d+)\.dp\s*\)", line)
            if m and int(m.group(1)) < 48:
                ctx = "\n".join(lines[max(0, i - 3):i + 2])
                if ".clickable" in ctx and "minimumInteractiveComponentSize" not in ctx:
                    self.add("K03", path, text, i, f"{m.group(1)}.dp", by_line=True)
            if re.search(r"Icon\([^)]*contentDescription\s*=\s*null", line) or \
                    (re.search(r"contentDescription\s*=\s*null", line) and "Icon" in "\n".join(lines[max(0, i - 3):i])):
                ctx = "\n".join(lines[max(0, i - 4):i])
                if re.search(r"IconButton|\.clickable|FloatingActionButton", ctx + line):
                    self.add("K04", path, text, i, by_line=True)
        act = re.search(r"class\s+\w+\s*:\s*(ComponentActivity|AppCompatActivity)\(", text)
        if act and "enableEdgeToEdge" not in text:
            self.add("K05", path, text, act.start())
        if re.search(r"\bNavigationBar\s*[({]", text) and re.search(r"\bNavigationRail\s*[({]", text) and \
                "NavigationSuiteScaffold" not in text:
            self.add("K08", path, text, re.search(r"\bNavigationRail\s*[({]", text).start())


def iter_files(paths):
    for p in paths:
        p = Path(p)
        if p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file() and f.suffix.lower() in ALL_EXT and not (set(f.parts) & SKIP_DIRS) \
                        and not f.name.endswith((".min.css", ".min.js", ".d.ts")):
                    yield f
        elif p.is_file():
            yield p


def run(paths, surface="auto", override=None):
    aud = Auditor(surface, override)
    files = list(iter_files(paths))
    for f in files:
        aud.audit_file(f, str(f))
    aud.findings.sort(key=lambda x: (x.file, SEV_RANK.get(x.severity, 3), x.line, x.rule))
    return files, aud.findings


def render_text(files, findings) -> str:
    out, cur = [], None
    for f in findings:
        if f.file != cur:
            cur = f.file
            out.append(f"\n{cur}")
        out.append(f"  {f.severity.upper():5} {f.rule}  line {f.line:<5} {f.message}")
        if f.fix:
            out.append(f"        fix: {f.fix}")
    counts = {s: sum(1 for f in findings if f.severity == s) for s in SEV_RANK}
    status = "FAIL" if counts["error"] else ("WARN" if counts["warn"] else "PASS")
    out.append(f"\n{status}: {len(files)} file(s), {counts['error']} error(s), {counts['warn']} warning(s), "
               f"{counts['info']} note(s)")
    return "\n".join(out).lstrip("\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="static_audit", description="Zero-dependency UI code auditor.")
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    ap.add_argument("--surface", choices=["auto", "brand", "utility"], default="auto")
    ap.add_argument("--override", help="design-override.json (rules.disable, rules.allowed_colors, ...)")
    ap.add_argument("--fail-on", choices=["error", "warn", "info", "none"], default="error")
    ap.add_argument("--list-rules", action="store_true")
    ap.add_argument("--version", action="version", version=f"static_audit {__version__}")
    a = ap.parse_args(argv)
    if a.list_rules:
        for rid, (sev, title, _) in RULES.items():
            print(f"{rid}  {sev:5}  {title}")
        print(f"\n{len(RULES)} rules")
        return 0
    if not a.paths:
        ap.print_usage()
        print("error: give files or folders to audit", file=sys.stderr)
        return 2
    missing = [p for p in a.paths if not Path(p).exists()]
    if missing:
        print(f"error: not found: {', '.join(missing)}", file=sys.stderr)
        return 2
    override = {}
    if a.override:
        try:
            override = json.loads(Path(a.override).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            print(f"error: cannot read override: {exc}", file=sys.stderr)
            return 2
    surface = a.surface if a.surface != "auto" else (override.get("surface") or "auto")
    files, findings = run(a.paths, surface, override)
    if a.format == "json":
        counts = {s: sum(1 for f in findings if f.severity == s) for s in SEV_RANK}
        print(json.dumps({"tool": "static_audit", "version": __version__, "files": len(files), "counts": counts,
                          "passed": counts["error"] == 0, "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        try:
            print(render_text(files, findings))
        except UnicodeEncodeError:
            print(render_text(files, findings).encode("ascii", "replace").decode("ascii"))
    if a.fail_on == "none":
        return 0
    limit = SEV_RANK[a.fail_on]
    return 1 if any(SEV_RANK[f.severity] <= limit for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
