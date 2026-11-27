# Copy and microcopy

Load this whenever you write any visible text. Copy is part of the design. Generic AI copy is the
fastest way to make a product look generated.

## Rules

1. **Sentence case** for headings, buttons, labels and menus: "Create invoice", not "Create Invoice".
   Proper nouns keep their capitals.
2. **Be concrete.** Say what the product does, for whom, with a real detail:
   - Bad: "Supercharge your workflow with seamless collaboration."
   - Good: "Turn a shipping manifest into an invoice in two clicks."
3. **No invented proof.** No fake user counts ("Trusted by 10,000+ teams"), invented testimonials,
   made-up logos, ratings or "as seen in" claims.
   - If you don't have real data, leave a clearly marked placeholder for the owner: `[customer quote:
     needs approval]`.
   - Never present invented numbers as fact.
4. **Buttons are verbs that name the outcome:** "Send invoice", "Save changes", "Delete 3 files". Avoid
   "Submit", "OK" and "Click here".
5. **Link text describes the destination:** "Read the pricing guide". Never "here" or "click here".
6. **No exclamation marks** in headings or buttons. Calm confidence reads as more trustworthy.
7. **Numbers:** use digits ("3 invoices"), the user's locale for dates and currency, and units always.

## Banned phrases (static_audit C01-C16)

supercharge, unlock the power/potential, seamless, revolutionize, game-changer, next level,
cutting-edge, state-of-the-art, elevate your, empower your, harness the power, effortless,
lightning-fast, world-class, best-in-class, unleash, "in today's fast-paced world", all-in-one platform.
Add your own with `rules.extra_banned_phrases` in `design-override.json`.

## States

| State | Pattern | Example |
|---|---|---|
| Empty (first use) | What goes here + first action | "No invoices yet. Create one from a shipment or import a CSV." [Create invoice] |
| Empty (no results) | What was searched + a way out | "No customers match 'acme ltd'. Check the spelling or clear filters." |
| Loading | Usually no text: a skeleton. For waits longer than 3s, say what is happening | "Importing 1,240 rows..." |
| Error | What happened + why if known + what to do | "Couldn't save the invoice: the connection dropped. Your changes are kept. [Try again]" |
| Success | Confirm the result, offer the next step or undo | "Invoice #104 sent to anna@harbor.co. [Undo]" |
| Destructive confirm | Name the object and the consequence | "Delete 'Q3 report'? This removes it for everyone and can't be undone." [Delete report] [Cancel] |

Never write "Oops!" or "Something went wrong" alone (C23). Don't blame the user ("You entered an
invalid date" becomes "Enter a date like 14/03/2026").

## Form copy

- Labels are short nouns: "Work email".
- Hints sit below the label and explain format or why you ask: "We'll send receipts here."
- Errors are specific and polite: "Enter an email address like name@company.com".

## Voice by surface

- **Brand:** a point of view, specific nouns, short sentences. One idea per section.
- **Utility:** neutral and terse. The interface should disappear. No marketing language inside the
  product.
