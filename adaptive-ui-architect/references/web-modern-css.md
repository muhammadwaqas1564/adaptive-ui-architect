# Web: modern CSS and Tailwind v4

Load this for React, Next.js, Vue, Svelte, Astro or plain HTML/CSS work.

## Tokens first

Get tokens for the product's industry, then build on them. Never invent hex values inline.

```bash
python scripts/domain_lookup.py search "<what the product is>"
python scripts/domain_lookup.py emit <industry-id> --format tailwind   # or --format css
```

The first lines of the output include the Google Fonts `<link>` for the profile's fonts. Put it in
`<head>` (Next.js: `next/font/google` with the same family names), or self-host the fonts.

### Tailwind CSS v4 (CSS-first configuration)

v4 is configured in CSS, not in `tailwind.config.js`:

```css
@import "tailwindcss";

@theme {
  --color-*: initial;              /* optional: drop the default palette so only brand colors exist */
  --color-bg: #F3F5F8;
  --color-surface: #FFFFFF;
  --color-text: #121A26;
  --color-muted: #4F5A69;
  --color-border: #D7DDE6;
  --color-accent: #1F4E8C;
  --color-on-accent: #FFFFFF;
  --font-display: "Newsreader", ui-serif, serif;
  --font-body: "Public Sans", ui-sans-serif, system-ui, sans-serif;
  --radius-md: 8px;
  --ease-brand: cubic-bezier(0.2, 0, 0, 1);
}
```

- Each `--color-*` becomes a utility: `bg-surface`, `text-muted`, `border-border`, `bg-accent text-on-accent`.
- `--font-display` becomes `font-display`, `--radius-md` becomes `rounded-md`, and `--ease-brand` becomes `ease-brand`.
- Durations have no theme namespace. Use a variable: `duration-(--duration-base)`.
- Dark mode: redefine the variables under `@media (prefers-color-scheme: dark) { :root { ... } }`. For a
  class toggle, use `@custom-variant dark (&:where(.dark, .dark *));`.
- Arbitrary values (`bg-[#3B82F6]`) are token drift: `static_audit.py` flags them (T01).

### shadcn/ui

- Map tokens onto shadcn's variables (`--background`, `--foreground`, `--primary`,
  `--primary-foreground`, `--muted-foreground`, `--border`, `--ring`) instead of adding parallel ones.
- Keep shadcn's focus rings (`focus-visible:ring-[3px]`). Never remove them without a replacement.

## Layout

- **Container queries** make components respond to their container, not the window. In Tailwind v4,
  mark the parent with `@container` and use `@sm:`, `@md:`... on children. In plain CSS:
  `container-type: inline-size;` plus `@container (min-width: 32rem) { ... }`.
- **Height:** use `min-height: 100dvh` (`min-h-dvh`), not `100vh`, so mobile browser bars don't crop content.
- **Width:** use `width: 100%` with `max-width`, never `100vw` (it overflows when a scrollbar is present).
- **Reading measure:** 60-75 characters (`max-w-prose` / `max-width: 65ch`).
- **Fluid type:** `font-size: clamp(2rem, 1.2rem + 3vw, 3.5rem)` for display sizes only. Keep body text
  at 16-18px.
- **Grids:** `grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr))` before reaching for breakpoints.

## Motion (always behind reduced-motion)

```css
@media (prefers-reduced-motion: no-preference) {
  .card { transition: transform var(--duration-base) var(--ease-brand); }
  .card:hover { transform: translateY(-2px); }
}
```
In Tailwind, use `motion-safe:transition-transform motion-safe:hover:-translate-y-0.5`.

- **`@starting-style`:** entry animations for elements that appear (dialogs, popovers) without JavaScript:
  ```css
  dialog[open] { opacity: 1; transition: opacity 200ms, display 200ms allow-discrete, overlay 200ms allow-discrete; }
  @starting-style { dialog[open] { opacity: 0; } }
  ```
- **View Transitions:**
  - same-document: `document.startViewTransition(() => updateDOM())`;
  - cross-document (multi-page sites): `@view-transition { navigation: auto; }`;
  - name shared elements with `view-transition-name`.
  Feature-detect, and treat it as a progressive enhancement.
- **Scroll-driven animations:** `animation-timeline: view();` with `animation-range: entry 0% cover 30%;`.
  Use them for subtle reveals only. Never hide content until it scrolls into view without a fallback.
- **Performance:** animate only `transform` and `opacity`. Avoid animating `width`, `height`, `top`, `left`.

## Components that look designed, not generated

- One focal point per screen. Size, weight and whitespace create the hierarchy, not extra colors.
- **Spacing scale:** 4/8/12/16/24/32/48/64. Use consistent gaps (`gap-*`), not margins on every child.
- **Buttons:**
  - one primary per view;
  - secondary actions use outline or ghost styles;
  - labels are verbs ("Create invoice").
- **Cards:** only when content is a collection of comparable items. Don't put a card around everything.
- **Icons:** one set (Lucide, Phosphor, Heroicons), one stroke width, sized to the text cap height.
- **Images:** set real `width` and `height` (or `aspect-ratio`) to avoid layout shift, plus `loading="lazy"`
  below the fold.

## Required states (every data view)

- **Loading:** a skeleton that has the shape of the content (not a spinner on a blank page).
- **Empty:** says what will appear and offers the first action.
- **Error:** says what happened, plus a retry. Keep the user's input.
- **Partial or offline:** show stale data with a timestamp rather than nothing.

## Forms

- Visible labels above fields. Placeholders are examples, never labels.
- Inline validation after blur, not on every keystroke. Put errors next to the field
  (`aria-describedby`) and summarise them at the top on submit.
- Use the right input `type`, `autocomplete` and `inputmode` (one-time codes:
  `autocomplete="one-time-code"`).
- While submitting, disable the button and show progress. Don't double-submit.

## Verify

```bash
python scripts/static_audit.py src/
python scripts/render_audit.py http://localhost:5173 --screenshots .audit/
```
