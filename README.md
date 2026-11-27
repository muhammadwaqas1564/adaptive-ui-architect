# Adaptive UI Architect

An agent skill for designing and building distinctive, production-ready UI: web apps, dashboards,
SwiftUI and Jetpack Compose. It adapts its effort to the task, uses an offline design-token library,
and verifies the result with two audits before presenting it.

| Piece | What it does |
|---|---|
| **3 modes** | `fast` (one direction, built straight away), `balanced` (two directions), `studio` (three directions plus a refinement pass) |
| **Brand vs utility** | Brand surfaces avoid the generic AI look; dashboards and CRUD get dense, familiar, fast patterns with no design pushback |
| **Domain token matrix** | 136 industry profiles built on 45 material palettes (hex + OKLCH, light + dark, every pair WCAG-checked), 22 variable Google Fonts pairings, radius scales, motion curves |
| **`domain_lookup.py`** | Finds an industry and emits tokens as CSS, Tailwind v4 `@theme`, SwiftUI or Compose |
| **`static_audit.py`** | 84 rules: cliche copy and fake proof, token drift, typography, layout, WCAG 2.2, loading/empty/error states, SwiftUI, Compose. Standard library only |
| **`render_audit.py`** | Headless browser at 375px and 1440px: real contrast, overflow and its cause, overlapping controls, 24px target spacing, focus visibility, order and obscuring |
| **References** | Web (Tailwind v4, View Transitions, `@starting-style`), iOS 26 Liquid Glass, Material 3 Expressive, dashboards, microcopy, WCAG 2.2 |
| **`design-override.json`** | Per-project brand colors, fonts, radius, disabled rules and custom rules (JSON Schema included) |

## Test it on your computer

Git Bash on Windows (use `python3` on macOS/Linux):

```bash
cd adaptive-ui-architect-repo                   # the unzipped folder

# 1. Full test suite (no installs needed; the browser tests skip if Playwright is missing)
python -m unittest discover -s tests

# 2. Tokens for an industry
python adaptive-ui-architect/scripts/domain_lookup.py search "coffee roastery"
python adaptive-ui-architect/scripts/domain_lookup.py emit coffee-roastery --format tailwind
python adaptive-ui-architect/scripts/domain_lookup.py emit medical-imaging --format swiftui

# 3. Static audit: flawed examples versus clean ones
python adaptive-ui-architect/scripts/static_audit.py tests/fixtures/bad
python adaptive-ui-architect/scripts/static_audit.py tests/fixtures/good
python adaptive-ui-architect/scripts/static_audit.py --list-rules

# 4. Rendered audit (one-time setup: Playwright uses your installed Microsoft Edge or Chrome)
python -m pip install playwright
python adaptive-ui-architect/scripts/render_audit.py tests/fixtures/render/bad.html
python adaptive-ui-architect/scripts/render_audit.py adaptive-ui-architect/examples/demo-landing.html --screenshots shots/

# 5. Run the full suite again: the 6 browser tests now run too
python -m unittest discover -s tests
```

Open `adaptive-ui-architect/examples/demo-landing.html` and `demo-dashboard.html` in your browser.
They were built with the skill's tokens and pass both audits.

If `render_audit.py` says no browser was found, either install Chrome or Edge, or run
`python -m playwright install chromium`.

## Layout

```
adaptive-ui-architect/          the skill (upload this folder as a ZIP to Agensi)
  SKILL.md                      router: classify -> tokens -> references -> build -> verify -> present
  references/                   6 guides, loaded only when needed
  scripts/                      domain_lookup.py, static_audit.py, render_audit.py
  assets/                       domain_matrix.json, design-override.schema.json
  examples/                     demo pages + design-override example
tests/                          38 tests: matrix, lookup, static rules (all 84 proven), rendered audit
tools/                          build_matrix.py + colorlib.py (regenerate assets/domain_matrix.json)
```

## How it was verified

- **Static audit:**
  - every one of the 84 rules is shown to fire, and the clean fixtures produce zero findings;
  - false-positive guards come from real codebases: shadcn/ui, Google's compose-samples and the
    Ice Cubes SwiftUI app.
- **Rendered audit:** against pages with known problems. For example, the contrast of `#9a9a9a` on white
  is reported as exactly 2.81:1. A clean page and both demos pass at 375px and 1440px.
- **Token matrix:** the OKLCH values match the CSS reference conversions, every palette meets the
  contrast targets, and the matrix rebuilds identically from `tools/build_matrix.py`.

## License

MIT (c) 2026 Muhammad Waqas
