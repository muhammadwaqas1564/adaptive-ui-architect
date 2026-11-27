# Accessibility: WCAG 2.2 AA checklist

Load this for any audit, and before shipping any UI. `render_audit.py` checks the items marked
**[R]** on the rendered page. `static_audit.py` checks the items marked **[S]** in code. Check the
rest by hand.

## Perceivable

- **1.1.1 Non-text content [S][R]:**
  - every informative image has alt text that says what it shows;
  - decorative images use `alt=""`;
  - icon-only buttons have an accessible name.
- **1.3.1 Info and relationships [S]:**
  - real headings in order;
  - lists are `ul`/`ol`;
  - tables have `th` with scope;
  - form fields have labels.
- **1.4.1 Use of color:** never color alone for status, errors or links in text (underline links).
- **1.4.3 Contrast (minimum) [R]:**
  - text at least 4.5:1;
  - large text (24px+, or 18.66px+ bold) at least 3:1.
  The domain matrix palettes already meet 7:1 for text and 4.5:1 for muted text.
- **1.4.4 Resize text:** usable at 200% zoom. Don't disable zoom [S].
- **1.4.10 Reflow [R]:** no horizontal scrolling at 320px width (render_audit checks 375px; add
  `--viewports 320x640`).
- **1.4.11 Non-text contrast:** UI component boundaries (input borders, focus rings, icons that carry
  meaning) at least 3:1. Use `border_strong` from the palette for input outlines.
- **1.4.12 Text spacing:** layouts survive line-height 1.5 and letter-spacing 0.12em. Don't use fixed
  heights on text containers.
- **1.4.13 Content on hover or focus:** tooltips can be dismissed (Esc), can be hovered, and stay until
  dismissed.

## Operable

- **2.1.1 Keyboard [R]:** everything works with the keyboard alone. No `div` with only `onClick` [S].
- **2.1.2 No keyboard trap:** focus can always move out of a component (modals trap focus *inside*
  intentionally, and release it on close).
- **2.4.3 Focus order [R][S]:** logical order, no positive tabindex.
- **2.4.4 Link purpose [S]:** link text makes sense on its own (no "click here").
- **2.4.7 Focus visible [R][S]:** a clearly visible focus indicator. Use `:focus-visible` with a 2px+
  outline at 3:1 contrast.
- **2.4.11 Focus not obscured (minimum), new in 2.2 [R]:** a focused element is not completely hidden
  by sticky headers, footers or cookie banners. Use `scroll-padding-top` equal to the sticky header
  height.
- **2.5.7 Dragging movements, new in 2.2:** anything done by dragging also works with single clicks or
  taps (move buttons, menus).
- **2.5.8 Target size (minimum), new in 2.2 [R][S]:** targets are at least 24x24 CSS px, or spaced so
  a 24px circle around each touches nothing else. Inline text links are exempt.
  Platform guidance is larger: 44pt on iOS and 48dp on Android.
- **2.3.3 Animation from interactions (AAA, but expected) [S]:** respect `prefers-reduced-motion`.
- **2.2.2 Pause, stop, hide:** auto-moving content (carousels, tickers) longer than 5s can be paused.

## Understandable

- **3.1.1 Language of page [S][R]:** `<html lang="...">`.
- **3.2.6 Consistent help, new in 2.2 (A):** help links or contact are in the same place on every page.
- **3.3.1 / 3.3.3 Error identification and suggestion:** say which field and how to fix it, in text.
- **3.3.2 Labels or instructions [S]:** visible labels. A placeholder is not a label.
- **3.3.7 Redundant entry, new in 2.2 (A):** don't make people re-enter information already given in
  the same process (offer "same as billing address").
- **3.3.8 Accessible authentication (minimum), new in 2.2:**
  - no cognitive tests to log in;
  - allow paste and password managers;
  - offer passkeys or email links.

## Robust

- **4.1.2 Name, role, value:** custom controls expose role, name and state (`aria-expanded`,
  `aria-pressed`, `aria-selected`). Prefer native elements: `button`, `details`, `dialog`, `select`.
- **4.1.3 Status messages:** results and toasts are announced with `role="status"` (polite) or
  `role="alert"` (urgent).

## Native platforms

- **iOS:**
  - support Dynamic Type at accessibility sizes;
  - VoiceOver labels on icon buttons;
  - 44pt targets;
  - honour Reduce Motion, Reduce Transparency and Increase Contrast.
- **Android:**
  - text in sp at 200% font scale;
  - TalkBack `contentDescription`;
  - 48dp targets;
  - test with Switch Access and a keyboard.

## Manual checks render_audit cannot do

- Screen reader pass (VoiceOver, NVDA or TalkBack): headings, landmarks, form errors announced.
- Zoom to 200% and 400% (reflow).
- Content on images or gradients (render_audit reports these as "check by eye").
- Meaning of alt text and link text (tools only check that it exists).
