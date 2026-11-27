# Utility surfaces: dashboards, admin panels, CRUD and internal tools

Load this when the surface is utility. The goal is speed, clarity and predictability, not novelty.
Familiar patterns are a feature here. Don't push back on standard layouts.

## Layout

- App shell:
  - a persistent sidebar (collapsible to icons) or a top bar;
  - one content area;
  - an optional right detail panel.
- The page header holds the title, a one-line context, and the primary action on the right. Put the
  secondary actions in a menu.
- **Density:**
  - compact rows of 32-40px for experts;
  - comfortable rows of 44-52px for occasional users;
  - offer a density toggle when both kinds of user exist.
- Use whitespace for grouping and borders only between groups. Don't put a card around every number.

## Data tables

- Left-align text, and right-align numbers with tabular figures (`font-variant-numeric: tabular-nums`,
  `tabular-nums`).
- Use a sticky header and a sticky first column on wide tables. Use horizontal scroll *inside* the
  table container, never on the page (`overflow-x: auto` on the wrapper).
- Sorting:
  - show it on the header with an arrow plus `aria-sort`;
  - default to the most useful sort;
  - keep the sort and filters in the URL.
- Show selection with checkboxes, and a bulk-action bar that says how many rows are selected.
- Row actions:
  - one visible primary action, the rest in an overflow menu;
  - destructive actions need a confirmation with the object's name, or an undo toast.
- Empty, loading and error states belong inside the table frame (skeleton rows, not a page spinner).
- Use pagination or virtualisation for more than about 200 rows, and show the total count.

## Filters and search

- Filters persist between visits (URL or local storage) and are always visible as removable chips.
- Search shows what it searched ("12 results for 'invoice 104' in Customers").
- Saved views for repeated filter sets.

## Keyboard

- Provide `/` or `Ctrl/Cmd+K` for search or the command palette, `j`/`k` or arrow keys for rows,
  `Enter` to open and `Esc` to close panels.
- List shortcuts in a `?` help dialog. Never override browser or screen-reader shortcuts.
- Focus is managed:
  - opening a panel focuses its first field;
  - closing it returns focus to the trigger.

## Forms (CRUD)

- Use a single column with labels above the fields. Group related fields with headings.
- Save explicitly with a clear status ("Saved 2 minutes ago"), or autosave with visible state. Never
  silently.
- Validate on blur. On submit, scroll to the first error and focus it.
- Track dirty state: warn before leaving with unsaved changes.

## Charts

- Pick the chart for the question:
  - line for trends over time;
  - bar for comparing categories;
  - a table when exact values matter.
- Pie charts only for 2-4 parts of a whole. Never 3D.
- Label axes with units. Show the time range, and when the data was last updated.
- Use colors from the palette, plus patterns or labels, because colorblind users need more than hue.
  Use a perceptually ordered scale for intensity.
- Every chart has a text summary or a data-table alternative.

## Status and notifications

- Status uses icon + text + color (for example "Failed", "Running", "Paused"), never color alone.
- Toasts confirm and offer undo. Put errors that need action inline, not in a disappearing toast.
- Time: show relative time with the absolute time on hover or in a title, and say the time zone.

## Tokens

```bash
python scripts/domain_lookup.py list --surface utility
python scripts/domain_lookup.py emit analytics-dashboard --format tailwind
```
Utility profiles use crisp radii, instant motion (80-200ms) and data-dense type pairings.

## What to skip in utility mode

- Hero sections, marketing copy, decorative gradients and illustrations in the work area.
- "Delight" animations on frequent actions: they slow experts down.
- Multi-direction design exploration. Ship the standard pattern, done well.
