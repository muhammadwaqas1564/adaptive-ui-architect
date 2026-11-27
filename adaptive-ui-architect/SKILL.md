---
name: adaptive-ui-architect
description: Designs and builds distinctive, production-ready web apps, dashboards and native iOS/Android screens. Three effort modes (fast, balanced, studio) and brand vs utility surfaces. An offline token library covers 136 industries, with contrast-checked palettes, font pairings and motion. Code is verified statically (84 rules) and in a headless browser (contrast, overflow, overlap, target size, focus). Use when creating, redesigning or auditing UI/UX in React, Next.js, Tailwind, HTML/CSS, Vue, Svelte, SwiftUI or Jetpack Compose. Not for backend APIs, database work or non-visual scripts.
summary: Distinctive, accessible UI for web, dashboards, SwiftUI and Jetpack Compose. Fast, balanced and studio modes, an offline token library for 136 industries, and two audits (84 static rules plus a headless-browser pass) that catch AI-looking design, contrast, overflow and focus bugs.
version: 1.0.0
license: MIT
compatibility: Works offline. Python 3.9+ for the scripts (standard library); Playwright plus Chrome, Edge or Chromium for the optional rendered audit.
metadata:
  author: Muhammad Waqas
  platforms: claude-code, cursor, codex-cli, gemini-cli, agensi
tags: [ui-design, ux, frontend, tailwind, react, swiftui, jetpack-compose, accessibility, wcag, design-system, dashboard]
keywords: [UI design, web design, dashboard design, design tokens, Tailwind v4, shadcn, SwiftUI, Liquid Glass, Material 3 Expressive, WCAG 2.2, accessibility audit, AI slop]
use_cases:
  - Build a landing page or web app that does not look AI-generated
  - Design a dense, fast admin dashboard without design pushback
  - Create native SwiftUI or Jetpack Compose screens with platform-correct tokens
  - Audit an existing UI for contrast, overflow, focus and generic-design problems
docs_url: https://github.com/muhammadwaqas1564/adaptive-ui-architect
---

# Adaptive UI Architect

Build interfaces that look deliberately designed, work for everyone, and are verified before you
present them. Match the effort to the task. Load only the reference files the task needs.

Arguments, when given: `--mode fast|balanced|studio`, `--surface brand|utility`, `--research offline|live`.

## Ground rules

1. **No invented proof.** No fake user counts, testimonials, logos, ratings or metrics. Use real
   content, or a clearly marked placeholder: `[customer quote: needs approval]`.
2. **Tokens, not ad-hoc values.** Colors, fonts, radii and motion come from `domain_lookup.py` or the
   project's `design-override.json`. Don't scatter hex values through components.
3. **Accessible by default:**
   - WCAG 2.2 AA contrast;
   - visible focus;
   - labels on every control;
   - 24px+ targets on the web, 44pt on iOS, 48dp on Android;
   - reduced-motion support.
4. **Every data view has loading, empty and error states.**
5. **Verify before presenting.** Run the audits, fix what they report, and report the real results.
   Never claim a check passed that you did not run.
6. Respect the user's stack: their framework, component library and existing tokens win.

## Step 0: Project overrides

If `design-override.json` exists in the project root, read it first
(schema: `assets/design-override.schema.json`; example: `examples/design-override.example.json`).
Its values win over the defaults:
- `industry`, `surface`, `mode`, `research`, `platforms`, `component_library`;
- `brand` colors, fonts and radius;
- `rules.disable`, `rules.allowed_colors`, `rules.extra_banned_phrases`;
- `rules.custom`: plain-language rules you must follow.

## Step 1: Classify the task

**Platform:** detect it from the files and the request.
- `*.tsx` / `*.jsx` / `next.config.*`: React / Next.js.
- `*.vue`, `*.svelte`, `*.astro` and `*.html`: as named.
- `*.swift` with `import SwiftUI`: iOS.
- `*.kt` with `@Composable`: Android.
- Flutter and React Native: apply the web principles and the closest native reference (Material or
  iOS), and use the static audit on Dart/JSX code where it applies.

**Surface:**
- **Brand:** marketing sites, landing pages, consumer apps, portfolios.
  - Distinctive: material-derived palette, expressive type, one focal point per screen.
- **Utility:** dashboards, admin panels, CRUD, internal tools, analytics.
  - Clarity and speed: dense tables, persistent filters, familiar patterns, keyboard support.
  - Do not push back on standard layouts. Load `references/utility-dashboards.md`.
- If unclear: data tables, forms or settings mean utility; persuasion or storytelling means brand.

**Mode:** what the user asked for, the override, or this default:

| Mode | When | What you do |
|---|---|---|
| fast | MVPs, internal tools, small components, "just build it" | One direction, built straight away. Tokens from the matrix. Static audit. |
| balanced (default) | Product features, new screens | Two short directions (a few lines each: palette, type, layout idea). Pick one with the user, or the better fit if they are away, then build. Both audits for web. |
| studio | Flagship launches, rebrands, "make it exceptional" | Three directions, each with a rationale tied to the audience. A reference teardown (see Research). Build the chosen one, then both audits, then a refinement pass. |

**Research:**
- `offline` (default): use the matrix and your own knowledge. No browsing.
- `live`, and only when asked and web access exists: look at 2-3 relevant competitors or category
  leaders and at current font availability. Name the sources, and never copy a brand's identity.

## Step 2: Tokens

```bash
python scripts/domain_lookup.py search "<what the product is>"        # find the industry profile
python scripts/domain_lookup.py show <industry-id>                    # palette, fonts, radius, motion, ergonomics
python scripts/domain_lookup.py emit <industry-id> --format tailwind  # or css | swiftui | compose | json
python scripts/domain_lookup.py emit <industry-id> --format css --override design-override.json
```

Run the scripts from this skill's `scripts/` folder (or write each one unchanged to a temporary file
and run it there). Each profile includes:
- light and dark palettes in hex plus OKLCH, contrast-checked;
- a variable Google Fonts pairing and the native iOS design;
- a radius scale and motion curves (CSS, SwiftUI and Compose equivalents);
- density, ergonomics notes, and what to avoid.

Follow the `ergonomics` and `avoid` lists in the profile. Read only the JSON you need
(`show`/`emit`), never the whole matrix.

If no profile fits, pick the closest one and adapt the accent. Keep the contrast rules: text 4.5:1,
UI boundaries 3:1.

## Step 3: Load the references you need (only those)

| Situation | Read |
|---|---|
| Web (any framework) | `references/web-modern-css.md` |
| SwiftUI | `references/ios-swiftui-native.md` |
| Jetpack Compose | `references/android-compose-native.md` |
| Utility surface | `references/utility-dashboards.md` |
| Any visible text (always for brand) | `references/copy-and-microcopy.md` |
| Audits, forms, complex widgets | `references/accessibility-wcag22.md` |

## Step 4: Design and build

**Brand surfaces (avoid the generic AI look):**
- **Hierarchy:** one clear focal point per screen, made by size, weight and space, not by more colors.
- **Color:** use the industry palette. No default purple-to-pink gradients, no gradient text, no glass
  on every card.
- **Type:**
  - use the profile's display face for headings and the body face at 16-18px;
  - sentence case;
  - 60-75 character lines.
- **Layout:** asymmetric where it helps the story; real product imagery or honest illustration. No
  stock "people pointing at laptops".
- **Motion:** purposeful (state change, continuity), from the profile's curves, and always with a
  reduced-motion fallback.

**Utility surfaces:**
- the standard app shell, a dense or comfortable data table, filters kept in the URL, keyboard
  shortcuts, inline validation, toasts with undo;
- see `references/utility-dashboards.md`.

**Native:**
- SwiftUI: `NavigationStack`, `@Observable`, Dynamic Type text styles, SF Symbols with labels.
  Liquid Glass only on controls and navigation, gated with `#available(iOS 26, *)`.
- Compose: `MaterialTheme` tokens, `NavigationSuiteScaffold`, `enableEdgeToEdge()`, `StateFlow` with
  `collectAsStateWithLifecycle()`. Check the material3 version before using Material 3 Expressive APIs.

**Every screen:**
- loading, empty and error states;
- visible focus;
- labels;
- targets of 24px or more (44pt / 48dp native);
- no horizontal scrolling at 375px.

## Step 5: Verify (always, before presenting)

**Static audit** (every platform; standard library only):
```bash
python scripts/static_audit.py <changed files or src/> --format json
```
- Fix every `error`. Fix `warn` findings unless there is a reason not to, and state the reason.
- `info` findings are suggestions.
- Utility surfaces skip the brand-only checks automatically, or pass `--surface utility`.
- Silence a deliberate, checked exception with an `audit-ignore: RULE` comment on that line.

**Rendered audit** (web; needs Playwright plus Chrome, Edge or Chromium):
```bash
python scripts/render_audit.py <page.html or http://localhost:PORT> --format json --screenshots .audit/
```
- It checks contrast on the real rendered colors, overflow at 375px and 1440px, overlapping controls,
  24px target spacing, focus visibility and order, and focus hidden under sticky headers.
- Fix the reported problems and run it again until there are no errors.
- If it returns `"available": false` (exit code 3), say so. Then do the manual checklist in
  `references/accessibility-wcag22.md`, and offer the setup: `pip install playwright` (it uses an
  installed Chrome or Edge, or `python -m playwright install chromium`).
- Native apps: there is no rendered audit. Review against the platform reference, and suggest
  checking Xcode's Accessibility Inspector or Android's Accessibility Scanner.

**Studio mode** adds a refinement pass after the audits. Look at the screenshots:
- spacing rhythm;
- alignment;
- hierarchy;
- one detail that makes the design ownable.

## Step 6: Present

Keep it short:
1. What you built, and the direction chosen (and why, in one line).
2. The tokens used: industry profile, palette, fonts, or the user's overrides.
3. Audit results exactly as reported:
   - "Static audit: 0 errors, 2 warnings (explained)";
   - "Rendered audit: passed at 375px and 1440px".
   Or what could not be run.
4. Anything the user must provide: real copy, images, testimonials, brand assets.

## Scripts

| Script | Needs | Purpose |
|---|---|---|
| `scripts/domain_lookup.py` | Python 3.9+ | Industry profiles and tokens: search, show, emit CSS/Tailwind/SwiftUI/Compose |
| `scripts/static_audit.py` | Python 3.9+ | 84 rules across copy, tokens, typography, layout, accessibility, states, SwiftUI and Compose |
| `scripts/render_audit.py` | Playwright plus a Chromium browser | Rendered contrast, overflow, overlap, target size, focus |

`python scripts/static_audit.py --list-rules` lists every rule.
