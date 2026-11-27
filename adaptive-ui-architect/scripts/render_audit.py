#!/usr/bin/env python3
"""render_audit.py - rendered visual audit in a headless browser (Playwright).

Opens a page at mobile (375px) and desktop (1440px) widths and checks what is actually on screen:
  contrast   text contrast against the real composited background (WCAG 2.2 SC 1.4.3)
  overflow   horizontal scrolling and the elements that cause it (SC 1.4.10 reflow)
  overlap    interactive elements that cover each other, overlapping text blocks
  targets    interactive targets below 24x24 CSS px without enough spacing (SC 2.5.8)
  focus      presses Tab through the page and checks:
               - focus is visible (SC 2.4.7);
               - focus never lands on hidden elements;
               - the focused element is not covered by sticky content (SC 2.4.11);
               - no positive tabindex.
  basics     lang, title, images without alt, console errors

  python render_audit.py page.html
  python render_audit.py http://localhost:5173 --format json --out render-report.json
  python render_audit.py page.html --screenshots shots/ --viewports 375x812,768x1024,1440x900

Needs: pip install playwright. Browser: uses Playwright's Chromium if installed
(python -m playwright install chromium), otherwise your installed Chrome or Microsoft Edge.
Exit codes: 0 pass, 1 findings at/above --fail-on, 2 usage error, 3 Playwright/browser unavailable.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

__version__ = "1.0.0"
SEV_RANK = {"error": 0, "warn": 1, "info": 2}

COLLECT_JS = r"""
(cfg) => {
  const vw = document.documentElement.clientWidth, vh = window.innerHeight;
  const out = {contrast: [], overflow: [], overlap: [], targets: [], basics: {}, unknownBg: 0, textChecked: 0};
  const seen = new Map(); let uid = 0;
  const sel = (el) => {
    if (!el || el.nodeType !== 1) return "";
    if (el.id) return "#" + el.id;
    let s = el.tagName.toLowerCase();
    const cls = (el.getAttribute("class") || "").trim().split(/\s+/).filter(Boolean).slice(0, 2);
    if (cls.length) s += "." + cls.join(".");
    const p = el.parentElement;
    if (p) { const sib = [...p.children].filter(c => c.tagName === el.tagName); if (sib.length > 1) s += `:nth-of-type(${sib.indexOf(el) + 1})`; }
    return (p && p !== document.body && p !== document.documentElement ? sel(p) + " > " : "") + s;
  };
  const visible = (el) => {
    const cs = getComputedStyle(el), r = el.getBoundingClientRect();
    return cs.display !== "none" && cs.visibility !== "hidden" && parseFloat(cs.opacity) > 0.01 && r.width > 0 && r.height > 0;
  };
  const parse = (c) => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null;
    const p = m[1].split(/[ ,/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; };
  const blend = (top, bot) => { const a = top[3]; return [top[0]*a + bot[0]*(1-a), top[1]*a + bot[1]*(1-a), top[2]*a + bot[2]*(1-a), 1]; };
  const lum = (c) => { const f = (v) => { v /= 255; return v <= 0.04045 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); };
    return 0.2126*f(c[0]) + 0.7152*f(c[1]) + 0.0722*f(c[2]); };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const effectiveBg = (el) => {
    const stack = []; let n = el, image = false;
    while (n && n.nodeType === 1) {
      const cs = getComputedStyle(n);
      if (cs.backgroundImage && cs.backgroundImage !== "none") { image = true; break; }
      const c = parse(cs.backgroundColor); if (c && c[3] > 0) stack.push(c);
      if (c && c[3] >= 1) break;
      n = n.parentElement;
    }
    if (image) return null;
    let bg = [255, 255, 255, 1];
    for (let i = stack.length - 1; i >= 0; i--) bg = blend(stack[i], bg);
    return bg;
  };
  const opacityChain = (el) => { let o = 1, n = el; while (n && n.nodeType === 1) { o *= parseFloat(getComputedStyle(n).opacity); n = n.parentElement; } return o; };

  // ---- contrast: every visible element with its own text
  for (const el of document.body.querySelectorAll("*")) {
    if (["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE", "SVG", "OPTION"].includes(el.tagName)) continue;
    const own = [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join("").trim();
    if (!own || !visible(el)) continue;
    if (el.closest("[disabled], [aria-disabled='true'], [inert]")) continue;
    const r = el.getBoundingClientRect(); if (r.bottom < 0 || r.right < 0) continue;
    out.textChecked++;
    const cs = getComputedStyle(el);
    const bg = effectiveBg(el);
    if (!bg) { out.unknownBg++; continue; }
    let fg = parse(cs.color); if (!fg) continue;
    fg = [fg[0], fg[1], fg[2], fg[3] * opacityChain(el)];
    const shown = blend(fg, bg), cr = ratio(shown, bg);
    const size = parseFloat(cs.fontSize), weight = parseInt(cs.fontWeight) || 400;
    const large = size >= 24 || (size >= 18.66 && weight >= 700);
    const need = large ? 3 : 4.5;
    if (cr + 1e-6 < need) out.contrast.push({selector: sel(el), text: own.slice(0, 60), ratio: Math.round(cr*100)/100, required: need,
      color: cs.color, background: `rgb(${bg.slice(0,3).map(Math.round).join(", ")})`, fontSize: size});
  }

  // ---- overflow
  const sw = document.documentElement.scrollWidth;
  out.basics.scrollWidth = sw; out.basics.viewportWidth = vw;
  if (sw > vw + 1) {
    for (const el of document.body.querySelectorAll("*")) {
      if (!visible(el)) continue;
      const r = el.getBoundingClientRect();
      if (r.right <= vw + 1 && r.left >= -1) continue;
      let clipped = false, p = el.parentElement;
      while (p && p !== document.body) { const ox = getComputedStyle(p).overflowX; if (ox !== "visible") { clipped = true; break; } p = p.parentElement; }
      if (clipped) continue;
      if (el.parentElement && el.parentElement !== document.body) {
        const pr = el.parentElement.getBoundingClientRect(); if (pr.right > vw + 1 && pr.width >= r.width) continue; }
      out.overflow.push({selector: sel(el), right: Math.round(r.right), width: Math.round(r.width)});
      if (out.overflow.length >= 10) break;
    }
  }

  // ---- interactive elements
  const inter = [...document.querySelectorAll("a[href], button, input:not([type=hidden]), select, textarea, [role=button], [role=link], [tabindex]:not([tabindex='-1']), summary")]
    .filter(visible).slice(0, 400);
  const rects = inter.map(el => el.getBoundingClientRect());
  for (let i = 0; i < inter.length; i++) for (let j = i + 1; j < inter.length; j++) {
    const a = rects[i], b = rects[j];
    if (inter[i].contains(inter[j]) || inter[j].contains(inter[i])) continue;
    const w = Math.min(a.right, b.right) - Math.max(a.left, b.left), h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    if (w > 2 && h > 2) out.overlap.push({a: sel(inter[i]), b: sel(inter[j]), area: Math.round(w*h), kind: "interactive"});
  }
  const blocks = [...document.body.querySelectorAll("h1,h2,h3,h4,h5,h6,p,li,label,figcaption,blockquote")].filter(visible).slice(0, 300);
  const br = blocks.map(el => el.getBoundingClientRect());
  for (let i = 0; i < blocks.length; i++) for (let j = i + 1; j < blocks.length; j++) {
    if (blocks[i].contains(blocks[j]) || blocks[j].contains(blocks[i])) continue;
    const a = br[i], b = br[j];
    const w = Math.min(a.right, b.right) - Math.max(a.left, b.left), h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    if (w > 4 && h > 4 && w*h > 0.2 * Math.min(a.width*a.height, b.width*b.height))
      out.overlap.push({a: sel(blocks[i]), b: sel(blocks[j]), area: Math.round(w*h), kind: "text"});
  }

  // ---- target size (2.5.8): < 24px needs a 24px-diameter circle that touches no other target
  inter.forEach((el, i) => {
    const r = rects[i];
    if (r.width >= 24 && r.height >= 24) return;
    if (el.tagName === "A" && el.parentElement) {
      const txt = [...el.parentElement.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim()).length;
      if (txt) return;                     // inline link inside a sentence: exempt
    }
    if (el.tagName === "INPUT" && ["checkbox", "radio"].includes(el.type) && el.labels && el.labels.length) return;
    // SC 2.5.8 spacing exception: a 24px circle centred on this target must not intersect another target,
    // nor the 24px circle of another undersized target.
    const cx = r.left + r.width/2, cy = r.top + r.height/2;
    const crowded = rects.some((o, j) => {
      if (j === i || inter[i].contains(inter[j]) || inter[j].contains(inter[i])) return false;
      const nx = Math.max(o.left, Math.min(cx, o.right)), ny = Math.max(o.top, Math.min(cy, o.bottom));
      if (Math.hypot(nx - cx, ny - cy) < 12) return true;
      const small = o.width < 24 || o.height < 24;
      return small && Math.hypot((o.left + o.width/2) - cx, (o.top + o.height/2) - cy) < 24;
    });
    if (crowded) out.targets.push({selector: sel(el), width: Math.round(r.width), height: Math.round(r.height)});
  });

  // ---- basics
  out.basics.lang = document.documentElement.getAttribute("lang") || "";
  out.basics.title = document.title || "";
  out.basics.imagesWithoutAlt = [...document.images].filter(i => !i.hasAttribute("alt") && visible(i)).map(sel).slice(0, 10);
  out.basics.positiveTabindex = [...document.querySelectorAll("[tabindex]")].filter(e => parseInt(e.getAttribute("tabindex")) > 0).map(sel).slice(0, 10);
  return out;
}
"""

FOCUS_SNAPSHOT_JS = r"""
() => {
  const props = ["outlineStyle", "outlineWidth", "outlineColor", "boxShadow", "borderTopColor", "borderBottomColor",
                 "backgroundColor", "color", "textDecorationLine"];
  const all = [...document.querySelectorAll("a[href], button, input, select, textarea, summary, [tabindex]")];
  all.forEach((el, i) => { el.setAttribute("data-ra-i", i); const cs = getComputedStyle(el);
    el.setAttribute("data-ra-s", JSON.stringify(props.map(p => cs[p]))); });
  return all.length;
}
"""

FOCUS_STATE_JS = r"""
() => {
  const el = document.activeElement;
  if (!el || el === document.body || el === document.documentElement) return null;
  const props = ["outlineStyle", "outlineWidth", "outlineColor", "boxShadow", "borderTopColor", "borderBottomColor",
                 "backgroundColor", "color", "textDecorationLine"];
  const cs = getComputedStyle(el), r = el.getBoundingClientRect();
  const now = props.map(p => cs[p]);
  const before = JSON.parse(el.getAttribute("data-ra-s") || "null");
  let visibleFocus = false;
  if (before) visibleFocus = now.some((v, i) => v !== before[i] && !(i === 0 && v === "none"));
  if (cs.outlineStyle !== "none" && parseFloat(cs.outlineWidth) > 0) visibleFocus = true;
  const hidden = cs.visibility === "hidden" || parseFloat(cs.opacity) < 0.05 || r.width < 1 || r.height < 1;
  let obscured = false;
  if (!hidden) {
    const x = Math.min(Math.max(r.left + r.width/2, 0), window.innerWidth - 1), y = Math.min(Math.max(r.top + r.height/2, 0), window.innerHeight - 1);
    const top = document.elementFromPoint(x, y);
    obscured = !!top && !el.contains(top) && !top.contains(el) && !(top.closest && top.closest("label") && el.labels && [...el.labels].includes(top.closest("label")));
  }
  const label = (el.getAttribute("aria-label") || el.innerText || el.value || el.getAttribute("placeholder") || "").trim().slice(0, 40);
  return {i: el.getAttribute("data-ra-i"), tag: el.tagName.toLowerCase(), label, visibleFocus, hidden, obscured,
          y: Math.round(r.top + window.scrollY), x: Math.round(r.left)};
}
"""


class BrowserUnavailable(Exception):
    pass


def launch(pw, choice: str):
    order = {"auto": ["chromium", "chrome", "msedge"], "chromium": ["chromium"], "chrome": ["chrome"],
             "msedge": ["msedge"]}[choice]
    errors = []
    for name in order:
        try:
            if name == "chromium":
                return pw.chromium.launch(headless=True), "chromium (Playwright)"
            return pw.chromium.launch(channel=name, headless=True), {"chrome": "Google Chrome",
                                                                      "msedge": "Microsoft Edge"}[name]
        except Exception as exc:   # browser missing on this machine: try the next one
            errors.append(f"{name}: {str(exc).splitlines()[0][:120]}")
    raise BrowserUnavailable("; ".join(errors))


def to_url(target: str) -> str:
    if target.startswith(("http://", "https://", "file://")):
        return target
    p = Path(target)
    if not p.exists():
        raise FileNotFoundError(target)
    return p.resolve().as_uri()


def audit_viewport(browser, url, w, h, max_tabs, wait_ms, shot_dir):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                              reduced_motion="reduce", color_scheme="light")
    page = ctx.new_page()
    console_errors = []
    page.on("console", lambda m: console_errors.append(m.text[:200]) if m.type == "error" else None)
    page.on("pageerror", lambda e: console_errors.append(str(e)[:200]))
    page.goto(url, wait_until="load", timeout=45000)
    page.wait_for_timeout(wait_ms)
    data = page.evaluate(COLLECT_JS, {})
    shot = None
    if shot_dir:
        Path(shot_dir).mkdir(parents=True, exist_ok=True)
        shot = str(Path(shot_dir) / f"viewport-{w}x{h}.png")
        page.screenshot(path=shot, full_page=True)
    page.evaluate(FOCUS_SNAPSHOT_JS)
    page.evaluate("() => { document.activeElement && document.activeElement.blur(); window.scrollTo(0, 0); }")
    focus, seen = [], set()
    for _ in range(max_tabs):
        page.keyboard.press("Tab")
        st = page.evaluate(FOCUS_STATE_JS)
        if not st:
            break
        if st["i"] in seen:
            break
        seen.add(st["i"])
        focus.append(st)
    ctx.close()
    findings = []

    def add(sev, check, msg, detail=None):
        findings.append({"severity": sev, "check": check, "message": msg, "detail": detail or {}})
    for c in sorted(data["contrast"], key=lambda c: c["ratio"])[:15]:
        add("error", "contrast", f"Text contrast {c['ratio']}:1 is below {c['required']}:1: \"{c['text']}\"", c)
    if data["unknownBg"]:
        add("info", "contrast", f"{data['unknownBg']} text element(s) sit on an image or gradient: check their contrast "
                                "by eye or add a solid scrim")
    if data["basics"]["scrollWidth"] > data["basics"]["viewportWidth"] + 1:
        culprits = ", ".join(o["selector"] for o in data["overflow"][:4]) or "unknown element"
        add("error", "overflow", f"Page scrolls horizontally ({data['basics']['scrollWidth']}px content in "
                                 f"{data['basics']['viewportWidth']}px). Caused by: {culprits}", {"elements": data["overflow"]})
    for o in data["overlap"][:10]:
        sev = "error" if o["kind"] == "interactive" else "warn"
        add(sev, "overlap", f"Overlapping {o['kind']} elements: {o['a']} and {o['b']} ({o['area']}px\u00b2)", o)
    for t in data["targets"][:10]:
        add("warn", "targets", f"Target {t['selector']} is {t['width']}x{t['height']}px with neighbours closer than "
                               "24px (WCAG 2.2 SC 2.5.8)", t)
    for f in focus:
        name = f"<{f['tag']}> \"{f['label']}\""
        if f["hidden"]:
            add("error", "focus", f"Keyboard focus lands on an invisible element {name}", f)
        elif not f["visibleFocus"]:
            add("error", "focus", f"No visible focus indicator on {name} (SC 2.4.7)", f)
        elif f["obscured"]:
            add("warn", "focus", f"Focused element {name} is covered by other content (SC 2.4.11)", f)
    if data["basics"]["positiveTabindex"]:
        add("warn", "focus", "Positive tabindex changes the focus order: " + ", ".join(data["basics"]["positiveTabindex"]))
    if not data["basics"]["lang"]:
        add("error", "basics", "<html> has no lang attribute")
    if not data["basics"]["title"]:
        add("warn", "basics", "Page has no <title>")
    if data["basics"]["imagesWithoutAlt"]:
        add("error", "basics", "Images without alt: " + ", ".join(data["basics"]["imagesWithoutAlt"]))
    for e in console_errors[:5]:
        add("info", "basics", f"Console error: {e}")
    return {"viewport": f"{w}x{h}", "width": w, "height": h, "text_elements_checked": data["textChecked"],
            "focus_stops": len(focus), "focus_order": [f"{f['tag']}:{f['label']}" for f in focus[:40]],
            "screenshot": shot, "findings": findings}


def run(target, viewports, browser_choice="auto", max_tabs=60, wait_ms=300, shot_dir=None):
    url = to_url(target)                      # argument errors first, before checking for Playwright
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise BrowserUnavailable("Playwright is not installed (pip install playwright)")
    with sync_playwright() as pw:
        browser, name = launch(pw, browser_choice)
        try:
            results = [audit_viewport(browser, url, w, h, max_tabs, wait_ms, shot_dir) for w, h in viewports]
        finally:
            browser.close()
    counts = {s: sum(1 for r in results for f in r["findings"] if f["severity"] == s) for s in SEV_RANK}
    return {"tool": "render_audit", "version": __version__, "url": url, "browser": name, "counts": counts,
            "passed": counts["error"] == 0, "viewports": results}


def render_text(rep) -> str:
    out = [f"render_audit {rep['url']}  ({rep['browser']})"]
    for v in rep["viewports"]:
        out.append(f"\n[{v['viewport']}] {v['text_elements_checked']} text elements, {v['focus_stops']} focus stops")
        if not v["findings"]:
            out.append("  ok: no problems found")
        for f in v["findings"]:
            out.append(f"  {f['severity'].upper():5} {f['check']:<8} {f['message']}")
    c = rep["counts"]
    out.append(f"\n{'PASS' if rep['passed'] else 'FAIL'}: {c['error']} error(s), {c['warn']} warning(s), {c['info']} note(s)")
    return "\n".join(out)


def parse_viewports(s: str):
    vps = []
    for part in s.split(","):
        w, _, h = part.strip().lower().partition("x")
        if not (w.isdigit() and h.isdigit()):
            raise ValueError(f"bad viewport '{part}' (use WIDTHxHEIGHT)")
        vps.append((int(w), int(h)))
    return vps


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="render_audit", description="Rendered visual audit (Playwright).")
    ap.add_argument("target", help="an .html file or a URL (http://localhost:3000)")
    ap.add_argument("--viewports", default="375x812,1440x900")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    ap.add_argument("--out", help="also write the JSON report to this file")
    ap.add_argument("--screenshots", help="folder for full-page screenshots")
    ap.add_argument("--browser", choices=["auto", "chromium", "chrome", "msedge"],
                    default=os.environ.get("RENDER_AUDIT_BROWSER", "auto"))
    ap.add_argument("--max-tabs", type=int, default=60)
    ap.add_argument("--wait", type=int, default=300, help="ms to wait after load (fonts, client rendering)")
    ap.add_argument("--fail-on", choices=["error", "warn", "info", "none"], default="error")
    a = ap.parse_args(argv)
    try:
        vps = parse_viewports(a.viewports)
        rep = run(a.target, vps, a.browser, a.max_tabs, a.wait, a.screenshots)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except FileNotFoundError as exc:
        print(f"error: not found: {exc}", file=sys.stderr)
        return 2
    except BrowserUnavailable as exc:
        print(json.dumps({"tool": "render_audit", "available": False, "reason": str(exc),
                          "fallback": "Run static_audit.py and the manual checks in references/accessibility-wcag22.md. "
                                      "To enable: pip install playwright, then either python -m playwright install "
                                      "chromium or use an installed Chrome / Microsoft Edge."}, indent=2))
        return 3
    if a.out:
        Path(a.out).write_text(json.dumps(rep, indent=2), encoding="utf-8")
    text = json.dumps(rep, indent=2) if a.format == "json" else render_text(rep)
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode("ascii", "replace").decode("ascii"))
    if a.fail_on == "none":
        return 0
    return 1 if any(SEV_RANK[f["severity"]] <= SEV_RANK[a.fail_on] for v in rep["viewports"] for f in v["findings"]) else 0


if __name__ == "__main__":
    sys.exit(main())
