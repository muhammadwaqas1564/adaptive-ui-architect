"""Build assets/domain_matrix.json.

Light palettes are hand-picked from physical materials. Everything else is computed in OKLCH:
dark variants, muted text, borders and on-accent text. Every pair is then corrected until it meets
WCAG 2.2 contrast:
- text and muted text >= 4.5:1;
- accent as a control >= 3:1;
- on-accent text >= 4.5:1;
- strong borders (input outlines) >= 3:1.

  python tools/build_matrix.py        (writes adaptive-ui-architect/assets/domain_matrix.json)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from colorlib import (adjust_for_contrast, contrast, hex_to_oklch_css, hex_to_rgb,  # noqa: E402
                      oklch_to_hex, rgb_to_oklch)

OUT = HERE.parent / "adaptive-ui-architect" / "assets" / "domain_matrix.json"

# id: (material, light bg, surface, text, accent)
PALETTES = {
    "graphite-brass": ("Graphite and aged brass", "#F6F4EF", "#FFFFFF", "#1C1B19", "#9A6B1F"),
    "terracotta-clay": ("Fired terracotta and raw clay", "#FBF6F1", "#FFFFFF", "#2A1D17", "#B4532A"),
    "sage-linen": ("Sage leaves on undyed linen", "#F5F6F0", "#FFFFFF", "#1E241D", "#4F6B45"),
    "harbor-navy": ("Harbor navy and sailcloth", "#F3F5F8", "#FFFFFF", "#121A26", "#1F4E8C"),
    "surgical-teal": ("Surgical teal on sterile white", "#F4F8F8", "#FFFFFF", "#102221", "#0F766E"),
    "ledger-green": ("Banker's ledger green and paper", "#F5F7F4", "#FFFFFF", "#131A14", "#1E6B43"),
    "ink-paper": ("Letterpress ink on cotton paper", "#FAF8F3", "#FFFFFF", "#161514", "#A3262A"),
    "carbon-phosphor": ("Carbon black and phosphor terminal green", "#F4F5F7", "#FFFFFF", "#0F1115", "#157F3C"),
    "basalt-lava": ("Basalt rock and cooling lava", "#F6F4F3", "#FFFFFF", "#1B1716", "#C2410C"),
    "glacier-ice": ("Glacier ice and meltwater", "#F2F7F9", "#FFFFFF", "#0F1D24", "#0E6E8C"),
    "kelp-ocean": ("Kelp forest and deep ocean", "#F1F6F4", "#FFFFFF", "#0E1F1C", "#13675A"),
    "oak-leather": ("Oak panelling and saddle leather", "#F7F4EE", "#FFFFFF", "#1F1A14", "#7A4A1E"),
    "marble-gold": ("Carrara marble and gold leaf", "#FAF9F6", "#FFFFFF", "#191816", "#8A6D2C"),
    "concrete-safety": ("Poured concrete and safety amber", "#F3F3F1", "#FFFFFF", "#1A1A18", "#B45309"),
    "porcelain-cobalt": ("Porcelain glaze and cobalt", "#F6F7FA", "#FFFFFF", "#141824", "#2446A6"),
    "cotton-indigo": ("Raw cotton and indigo denim", "#F7F7F5", "#FFFFFF", "#17181F", "#3C3F8F"),
    "olive-grove": ("Olive grove and sun-dried stone", "#F8F7F0", "#FFFFFF", "#1D1C12", "#5F6F1E"),
    "espresso-crema": ("Espresso and crema", "#F8F4EF", "#FFFFFF", "#21170F", "#8B4A22"),
    "chalkboard": ("Slate chalkboard and chalk", "#F5F6F2", "#FFFFFF", "#1B2220", "#2F6F5E"),
    "crayon-primary": ("Crayon red on construction paper", "#FFFBF2", "#FFFFFF", "#1E1B16", "#C8372A"),
    "clay-court": ("Clay tennis court and chalk lines", "#F8F3EE", "#FFFFFF", "#221812", "#B5471B"),
    "asphalt-lane": ("Asphalt and lane-marking amber", "#F3F4F5", "#FFFFFF", "#15171A", "#B26A00"),
    "granite-steel": ("Granite and brushed steel blue", "#F2F4F6", "#FFFFFF", "#0F141A", "#1D5D7A"),
    "sandstone": ("Sandstone and bronze", "#F7F3EC", "#FFFFFF", "#231E17", "#8C5A2B"),
    "meadow": ("Spring meadow and tilled soil", "#F4F6EE", "#FFFFFF", "#1A2015", "#4D7C0F"),
    "stain-eosin": ("Hematoxylin and eosin slide stain", "#FAF7F9", "#FFFFFF", "#1E1520", "#9D2B6B"),
    "vinyl-neon": ("Vinyl black and neon sign pink", "#FAF8FB", "#FFFFFF", "#17141C", "#C02561"),
    "film-grain": ("Film stock and cinema velvet", "#F4F3F1", "#FFFFFF", "#121212", "#A61B1B"),
    "parchment-ink": ("Parchment and iron-gall ink", "#F8F3E7", "#FFFDF8", "#2A2218", "#7C2D12"),
    "copper-wire": ("Copper wire and cable sheathing", "#F6F4F2", "#FFFFFF", "#1C1916", "#A1501F"),
    "solar-cell": ("Solar cell navy and sun gold", "#F4F6F8", "#FFFFFF", "#121820", "#9A6A0B"),
    "hearth": ("Hearth brick and woven wool", "#F8F5F0", "#FFFFFF", "#241D16", "#9C4F2E"),
    "pine-trail": ("Pine needles and trail dirt", "#F3F5F0", "#FFFFFF", "#172016", "#2F6B3A"),
    "sapphire-vault": ("Sapphire and vault steel", "#F4F5F8", "#FFFFFF", "#121626", "#23367A"),
    "cleanroom": ("Cleanroom white and wafer blue", "#F5F6F7", "#FFFFFF", "#131518", "#0B6E99"),
    "rose-clay": ("Rose clay and rice paper", "#FBF6F6", "#FFFFFF", "#241A1C", "#A8445F"),
    "mineral-spring": ("Mineral spring and river stone", "#F2F6F5", "#FFFFFF", "#142019", "#2F7A6B"),
    "newsprint": ("Newsprint and press red", "#F5F4F0", "#FFFFFF", "#141414", "#B3261E"),
    "blueprint": ("Blueprint cyanotype", "#F2F5F9", "#FFFFFF", "#0F1A2A", "#1B4F9C"),
    "lab-neutral": ("Lab bench neutral and instrument blue", "#F7F8F9", "#FFFFFF", "#14171A", "#2F5596"),
    "civic-stone": ("Civic limestone and flag blue", "#F4F4F2", "#FFFFFF", "#1A1C1E", "#1F5F8B"),
    "warm-felt": ("Warm felt and hand-painted signs", "#FAF5EF", "#FFFFFF", "#231B14", "#B0482B"),
    "console-green": ("Console plastic and power-LED green", "#F4F5F7", "#FFFFFF", "#12141A", "#0F7A43"),
    "ivory-silk": ("Ivory silk and copper foil", "#FBF8F3", "#FFFFFF", "#251F1A", "#8E5B3E"),
    "rust-iron": ("Rusted iron and machine grease", "#F4F2EF", "#FFFFFF", "#1B1815", "#9A3412"),
}

# Google Fonts families that ship as variable fonts. ios/android give the native equivalent.
FONTS = {
    "editorial": ("Fraunces", "Source Serif 4", "JetBrains Mono", "serif", "Literary, high-contrast headlines"),
    "newsroom": ("Newsreader", "Public Sans", "Roboto Mono", "serif", "Credible news and reports"),
    "bookish": ("Literata", "Literata", "Roboto Mono", "serif", "Long-form reading"),
    "couture": ("Cormorant", "Mulish", "Roboto Mono", "serif", "Luxury and fashion"),
    "precise-tech": ("Space Grotesk", "Inter", "JetBrains Mono", "default", "Technical products"),
    "developer": ("Geist", "Geist", "Geist Mono", "default", "Developer tools, code-adjacent UI"),
    "friendly-product": ("Bricolage Grotesque", "Figtree", "Roboto Mono", "default", "Approachable consumer apps"),
    "trust-finance": ("Schibsted Grotesk", "Public Sans", "Roboto Mono", "default", "Money and trust"),
    "clinical": ("Atkinson Hyperlegible Next", "Atkinson Hyperlegible Next", "Roboto Mono", "default",
                 "Maximum legibility for health and public services"),
    "geometric": ("Sora", "Manrope", "JetBrains Mono", "default", "Modern, clean geometry"),
    "hospitality": ("Playfair Display", "Work Sans", "Roboto Mono", "serif", "Warm, premium hospitality"),
    "playful": ("Fredoka", "Nunito", "Roboto Mono", "rounded", "Kids and casual apps"),
    "industrial": ("Archivo", "Archivo", "Roboto Mono", "default", "Sturdy, utilitarian"),
    "athletic": ("Saira", "Rubik", "Roboto Mono", "default", "Sports and energy"),
    "civic": ("Public Sans", "Public Sans", "Roboto Mono", "default", "Government and public sector"),
    "literary": ("EB Garamond", "Karla", "Roboto Mono", "serif", "Culture, books, museums"),
    "slab": ("Bitter", "Libre Franklin", "Roboto Mono", "serif", "Practical and sturdy"),
    "data-dense": ("Inter Tight", "Inter", "Roboto Mono", "default", "Dashboards and tables"),
    "expressive": ("Unbounded", "Onest", "JetBrains Mono", "default", "Bold launches and media"),
    "learning": ("Lexend", "Lexend", "Roboto Mono", "default", "Education and reading support"),
    "calm": ("Hanken Grotesk", "Hanken Grotesk", "Roboto Mono", "default", "Calm wellness and care"),
    "crafted": ("Vollkorn", "Albert Sans", "Roboto Mono", "serif", "Craft, food and makers"),
}

RADIUS = {
    "crisp": {"sm": 2, "md": 4, "lg": 6, "xl": 10, "note": "precise, technical, data-dense"},
    "standard": {"sm": 4, "md": 8, "lg": 12, "xl": 16, "note": "neutral product default"},
    "soft": {"sm": 8, "md": 12, "lg": 18, "xl": 24, "note": "friendly consumer surfaces"},
    "round": {"sm": 12, "md": 20, "lg": 28, "xl": 999, "note": "playful, pill-shaped controls"},
}

MOTION = {
    "instant": {"easing": "cubic-bezier(0.4, 0, 0.2, 1)", "fast_ms": 80, "base_ms": 140, "slow_ms": 200,
                "swiftui": ".snappy", "compose": "MotionScheme.standard()", "note": "utility: never make people wait"},
    "precise": {"easing": "cubic-bezier(0.2, 0, 0, 1)", "fast_ms": 120, "base_ms": 200, "slow_ms": 300,
                "swiftui": ".snappy", "compose": "MotionScheme.standard()", "note": "crisp product UI"},
    "calm": {"easing": "cubic-bezier(0.25, 0.1, 0.25, 1)", "fast_ms": 200, "base_ms": 300, "slow_ms": 450,
             "swiftui": ".smooth", "compose": "MotionScheme.standard()", "note": "health, finance, trust"},
    "editorial": {"easing": "cubic-bezier(0.16, 1, 0.3, 1)", "fast_ms": 250, "base_ms": 400, "slow_ms": 700,
                  "swiftui": ".smooth(duration: 0.5)", "compose": "MotionScheme.expressive()",
                  "note": "long ease-out for reveals and page transitions"},
    "springy": {"easing": "cubic-bezier(0.34, 1.56, 0.64, 1)", "fast_ms": 180, "base_ms": 260, "slow_ms": 380,
                "swiftui": ".bouncy", "compose": "MotionScheme.expressive()",
                "note": "slight overshoot; keep to small elements, disable with reduced motion"},
}

# id, name, sector, surface, palette, fonts, radius, motion, density, ergonomics, avoid
INDUSTRIES = [
    # health and science
    ("medical-imaging", "Medical imaging & radiology", "health", "utility", "surgical-teal", "clinical", "crisp", "instant", "compact",
     "dark viewing mode for images; keyboard shortcuts for window/level; never color-only status", "decorative gradients near images; playful motion"),
    ("telehealth", "Telehealth & virtual care", "health", "brand", "mineral-spring", "clinical", "soft", "calm", "comfortable",
     "large tap targets; clear appointment status; plain-language copy", "medical jargon in CTAs; aggressive urgency"),
    ("hospital-ops", "Hospital operations", "health", "utility", "surgical-teal", "data-dense", "crisp", "instant", "compact",
     "bed/queue boards readable at distance; status by icon + text", "low-contrast muted text on dense tables"),
    ("pharmacy", "Pharmacy & prescriptions", "health", "brand", "surgical-teal", "clinical", "standard", "calm", "comfortable",
     "dosage text never truncated; refill reminders", "promo banners competing with safety info"),
    ("mental-health", "Mental health & therapy", "health", "brand", "mineral-spring", "calm", "soft", "calm", "comfortable",
     "gentle pacing; easy exit and crisis link always visible", "streaks or guilt-driven nudges"),
    ("fitness-tracking", "Fitness tracking", "health", "brand", "clay-court", "athletic", "soft", "springy", "comfortable",
     "glanceable metrics; one-hand reach on mobile", "tiny numerals; walls of charts"),
    ("nutrition", "Nutrition & meal planning", "health", "brand", "olive-grove", "crafted", "soft", "calm", "comfortable",
     "scannable ingredient lists; portion visuals", "diet-shaming copy"),
    ("dental-clinic", "Dental clinic", "health", "brand", "mineral-spring", "calm", "soft", "calm", "comfortable",
     "booking above the fold; insurance info easy to find", "stock smiling-teeth hero images"),
    ("veterinary", "Veterinary care", "health", "brand", "sage-linen", "friendly-product", "soft", "calm", "comfortable",
     "pet profiles; emergency number prominent", "cutesy copy in clinical moments"),
    ("biotech-research", "Biotech research", "science", "brand", "stain-eosin", "precise-tech", "crisp", "precise", "comfortable",
     "show data provenance; figures with units", "sci-fi DNA helix clip art"),
    ("lab-informatics", "Lab informatics (LIMS)", "science", "utility", "lab-neutral", "data-dense", "crisp", "instant", "compact",
     "sample tables with frozen headers; barcode-first input", "modal-heavy workflows"),
    ("clinical-trials", "Clinical trials", "science", "utility", "lab-neutral", "clinical", "standard", "calm", "compact",
     "audit trails visible; consent status clear", "ambiguous date formats"),
    ("genomics", "Genomics", "science", "utility", "stain-eosin", "developer", "crisp", "precise", "compact",
     "monospace for sequences; zoomable tracks", "rainbow color scales"),
    ("climate-science", "Climate science", "science", "brand", "glacier-ice", "newsroom", "standard", "editorial", "comfortable",
     "perceptually uniform color scales; cite sources", "doom imagery as decoration"),
    ("astronomy", "Astronomy & space", "science", "brand", "harbor-navy", "precise-tech", "standard", "editorial", "comfortable",
     "dark mode first; red-light friendly accents", "starfield backgrounds behind text"),
    # money
    ("retail-banking", "Retail banking", "finance", "brand", "sapphire-vault", "trust-finance", "standard", "calm", "comfortable",
     "balances first; confirmation for money movement", "gamified confetti on payments"),
    ("fintech-payments", "Payments & fintech", "finance", "brand", "ledger-green", "trust-finance", "standard", "precise", "comfortable",
     "fees shown before confirm; receipts", "dark patterns around cancellation"),
    ("trading-platform", "Trading & brokerage", "finance", "utility", "carbon-phosphor", "data-dense", "crisp", "instant", "compact",
     "tabular numerals; red/green plus arrows; latency indicators", "animated price tickers without pause"),
    ("crypto-wallet", "Crypto wallet", "finance", "brand", "carbon-phosphor", "precise-tech", "standard", "precise", "comfortable",
     "address verification steps; network shown on every send", "neon gradients; hype copy"),
    ("accounting", "Accounting & bookkeeping", "finance", "utility", "ledger-green", "data-dense", "crisp", "instant", "compact",
     "keyboard entry; reconciliation states", "rounded totals hiding cents"),
    ("insurance", "Insurance", "finance", "brand", "harbor-navy", "trust-finance", "standard", "calm", "comfortable",
     "claim status timeline; plain-language coverage", "fear-based hero copy"),
    ("wealth-management", "Wealth management", "finance", "brand", "marble-gold", "couture", "standard", "calm", "comfortable",
     "quiet luxury; performance with benchmark", "flashy charts without context"),
    ("payroll-hr", "Payroll & HR", "finance", "utility", "civic-stone", "data-dense", "standard", "instant", "compact",
     "bulk actions; pay-run review step", "ambiguous approval states"),
    ("expense-management", "Expense management", "finance", "utility", "ledger-green", "friendly-product", "standard", "instant", "compact",
     "receipt capture first; policy hints inline", "multi-page forms for one receipt"),
    ("tax-filing", "Tax filing", "finance", "brand", "civic-stone", "trust-finance", "standard", "calm", "comfortable",
     "progress through sections; save and resume", "jargon without explanations"),
    # software and data
    ("developer-tools", "Developer tools", "software", "utility", "carbon-phosphor", "developer", "crisp", "instant", "compact",
     "command palette; copyable code blocks; dark mode", "marketing fluff inside the product"),
    ("devops-observability", "DevOps & observability", "software", "utility", "granite-steel", "developer", "crisp", "instant", "compact",
     "time-range controls; incident severity colors with labels", "auto-refresh that steals focus"),
    ("api-platform", "API platform", "software", "brand", "carbon-phosphor", "developer", "crisp", "precise", "comfortable",
     "runnable examples; versioned docs", "screenshot-only docs"),
    ("analytics-dashboard", "Analytics dashboard", "software", "utility", "lab-neutral", "data-dense", "standard", "instant", "compact",
     "filters persist; export; empty states explain next step", "3D charts; pie charts with many slices"),
    ("data-platform", "Data platform & BI", "software", "utility", "blueprint", "data-dense", "crisp", "instant", "compact",
     "query history; schema browser", "hidden truncation of results"),
    ("ai-ml-platform", "AI / ML platform", "software", "utility", "granite-steel", "precise-tech", "standard", "precise", "compact",
     "experiment comparison tables; run status", "glowing brain imagery; purple gradients"),
    ("cybersecurity", "Cybersecurity", "software", "utility", "granite-steel", "developer", "crisp", "instant", "compact",
     "severity triage; evidence links", "hacker-movie green on black"),
    ("project-management", "Project management", "software", "utility", "lab-neutral", "friendly-product", "standard", "precise", "compact",
     "keyboard shortcuts; bulk edit; clear ownership", "notification overload"),
    ("crm", "CRM & sales", "software", "utility", "harbor-navy", "data-dense", "standard", "instant", "compact",
     "pipeline board plus table view; quick log", "vanity metrics on home"),
    ("customer-support", "Customer support desk", "software", "utility", "mineral-spring", "friendly-product", "standard", "instant", "compact",
     "SLA timers; macros; customer context side panel", "hiding the reply box below the fold"),
    ("design-tools", "Design & creative tools", "software", "utility", "lab-neutral", "precise-tech", "standard", "precise", "compact",
     "canvas first; panels collapsible", "chrome that competes with the canvas"),
    ("no-code", "No-code builder", "software", "brand", "porcelain-cobalt", "friendly-product", "soft", "springy", "comfortable",
     "templates to start; undo everywhere", "blank canvas with no guidance"),
    ("saas-marketing", "B2B SaaS marketing site", "software", "brand", "graphite-brass", "precise-tech", "standard", "editorial", "comfortable",
     "real product screenshots; pricing transparency", "fake logos and invented metrics"),
    ("open-source-project", "Open-source project site", "software", "brand", "carbon-phosphor", "developer", "crisp", "precise", "comfortable",
     "install command above the fold; link to repo", "enterprise sales language"),
    ("it-admin", "IT admin console", "software", "utility", "civic-stone", "data-dense", "crisp", "instant", "compact",
     "audit log; role-based visibility; dangerous actions confirmed", "unlabeled toggles"),
    # commerce
    ("fashion-ecommerce", "Fashion e-commerce", "commerce", "brand", "cotton-indigo", "couture", "crisp", "editorial", "comfortable",
     "large product photos; size guide near CTA", "countdown timers that reset"),
    ("luxury-goods", "Luxury goods", "commerce", "brand", "marble-gold", "couture", "crisp", "editorial", "comfortable",
     "generous whitespace; craftsmanship story", "discount badges"),
    ("grocery-delivery", "Grocery delivery", "commerce", "brand", "olive-grove", "friendly-product", "soft", "precise", "compact",
     "fast re-order; substitutions clear", "tiny quantity steppers"),
    ("marketplace", "Two-sided marketplace", "commerce", "brand", "terracotta-clay", "friendly-product", "standard", "precise", "comfortable",
     "trust signals from real reviews; seller info", "fabricated testimonials"),
    ("electronics-retail", "Electronics retail", "commerce", "brand", "cleanroom", "precise-tech", "standard", "precise", "comfortable",
     "spec comparison tables; stock status", "spec sheets as images"),
    ("furniture-home", "Furniture & home goods", "commerce", "brand", "hearth", "crafted", "soft", "editorial", "comfortable",
     "room context photos; dimensions in both units", "endless carousels"),
    ("beauty-cosmetics", "Beauty & cosmetics", "commerce", "brand", "rose-clay", "couture", "soft", "editorial", "comfortable",
     "shade finder; ingredient lists", "airbrushed-only imagery"),
    ("pet-supplies", "Pet supplies", "commerce", "brand", "warm-felt", "playful", "round", "springy", "comfortable",
     "subscribe and save clarity; pet profile", "cluttered promo grids"),
    ("subscription-box", "Subscription box", "commerce", "brand", "terracotta-clay", "friendly-product", "soft", "springy", "comfortable",
     "skip/pause as easy as subscribe", "hidden cancellation"),
    ("b2b-wholesale", "B2B wholesale ordering", "commerce", "utility", "rust-iron", "industrial", "crisp", "instant", "compact",
     "quick order by SKU; price tiers visible", "consumer-style hero sections"),
    ("point-of-sale", "Point of sale", "commerce", "utility", "graphite-brass", "data-dense", "standard", "instant", "compact",
     "huge tap targets; offline state; receipt options", "small text under bright lighting"),
    ("inventory", "Inventory & warehouse", "commerce", "utility", "concrete-safety", "industrial", "crisp", "instant", "compact",
     "scanner input; bin locations; low-stock alerts", "drag and drop as the only way"),
    # food and hospitality
    ("restaurant", "Restaurant", "hospitality", "brand", "espresso-crema", "hospitality", "soft", "editorial", "comfortable",
     "menu as HTML text, not PDF; hours and booking up top", "autoplay video headers"),
    ("coffee-roastery", "Coffee roastery", "hospitality", "brand", "espresso-crema", "crafted", "soft", "editorial", "comfortable",
     "origin and roast details; subscription", "generic stock latte art"),
    ("hotel", "Hotel & resort", "hospitality", "brand", "ivory-silk", "hospitality", "soft", "editorial", "comfortable",
     "date picker that works on mobile; total price early", "surprise fees at checkout"),
    ("travel-booking", "Travel booking", "hospitality", "brand", "pine-trail", "friendly-product", "standard", "precise", "comfortable",
     "filters that keep state; price calendar", "fake scarcity messages"),
    ("food-delivery", "Food delivery", "hospitality", "brand", "basalt-lava", "friendly-product", "soft", "springy", "comfortable",
     "live order status; reorder", "notification spam"),
    ("winery-brewery", "Winery & brewery", "hospitality", "brand", "oak-leather", "crafted", "standard", "editorial", "comfortable",
     "age gate done respectfully; tasting notes", "faux-vintage clutter"),
    ("events-venue", "Events & venues", "hospitality", "brand", "vinyl-neon", "expressive", "standard", "editorial", "comfortable",
     "lineup and date first; accessible seating info", "tiny ticket buttons"),
    ("catering", "Catering", "hospitality", "brand", "olive-grove", "crafted", "soft", "calm", "comfortable",
     "quote request form; menu packages", "image-only menus"),
    ("recipe-cooking", "Recipes & cooking", "hospitality", "brand", "olive-grove", "crafted", "soft", "calm", "comfortable",
     "recipe card first, story later; step timers; screen-awake mode", "life story before the ingredients"),
    # mobility and industry
    ("ride-hailing", "Ride hailing", "mobility", "brand", "asphalt-lane", "precise-tech", "soft", "precise", "comfortable",
     "map first; ETA and price before confirm", "low-contrast map overlays"),
    ("ev-charging", "EV charging", "mobility", "utility", "solar-cell", "precise-tech", "standard", "precise", "comfortable",
     "charger status at a glance; plug types", "ambiguous availability colors"),
    ("logistics-fleet", "Logistics & fleet", "mobility", "utility", "rust-iron", "data-dense", "crisp", "instant", "compact",
     "map + table sync; exceptions first", "map-only views"),
    ("automotive", "Automotive brand", "mobility", "brand", "granite-steel", "expressive", "crisp", "editorial", "comfortable",
     "configurator with clear price changes", "heavy scroll-jacking"),
    ("aviation", "Aviation & airlines", "mobility", "brand", "harbor-navy", "precise-tech", "standard", "precise", "comfortable",
     "boarding pass offline; gate changes prominent", "upsells blocking check-in"),
    ("public-transit", "Public transit", "mobility", "utility", "civic-stone", "civic", "standard", "instant", "comfortable",
     "line colors plus names; real-time delays", "color as the only line identifier"),
    ("bike-scooter", "Bike & scooter sharing", "mobility", "brand", "meadow", "friendly-product", "round", "springy", "comfortable",
     "unlock flow in two taps; parking rules", "tiny map pins"),
    ("manufacturing", "Manufacturing (MES)", "industry", "utility", "rust-iron", "industrial", "crisp", "instant", "compact",
     "glove-friendly targets; andon states", "light gray text on shop-floor screens"),
    ("construction", "Construction", "industry", "utility", "concrete-safety", "industrial", "crisp", "instant", "comfortable",
     "outdoor-readable contrast; photo documentation", "fine-print safety info"),
    ("energy-utilities", "Energy & utilities", "industry", "brand", "copper-wire", "trust-finance", "standard", "calm", "comfortable",
     "outage map; bill explanations", "unexplained kWh jargon"),
    ("renewable-energy", "Renewable energy", "industry", "brand", "solar-cell", "precise-tech", "standard", "editorial", "comfortable",
     "real output data; savings estimates with assumptions", "greenwashing copy"),
    ("oil-gas", "Oil & gas operations", "industry", "utility", "basalt-lava", "industrial", "crisp", "instant", "compact",
     "alarm hierarchy; shift handover notes", "alarm floods without grouping"),
    ("semiconductors", "Semiconductors & hardware", "industry", "brand", "cleanroom", "precise-tech", "crisp", "precise", "comfortable",
     "datasheets as HTML; part search", "PDF-only specs"),
    ("agriculture", "Agriculture & farming", "industry", "utility", "meadow", "industrial", "standard", "calm", "comfortable",
     "field maps; offline sync; sunlight-readable", "small type for outdoor use"),
    ("mining", "Mining", "industry", "utility", "basalt-lava", "industrial", "crisp", "instant", "compact",
     "safety status first; shift dashboards", "decorative charts"),
    ("robotics", "Robotics", "industry", "brand", "granite-steel", "precise-tech", "crisp", "precise", "comfortable",
     "real demo footage with captions; specs", "sci-fi robot renders"),
    # public and education
    ("government-services", "Government services", "public", "utility", "civic-stone", "civic", "standard", "calm", "comfortable",
     "plain language; one thing per page; accessible forms", "marketing tone; captchas without alternatives"),
    ("civic-tech", "Civic tech & open data", "public", "brand", "civic-stone", "civic", "standard", "calm", "comfortable",
     "data downloads; methodology pages", "jargon-heavy headings"),
    ("legal-services", "Legal services", "public", "brand", "oak-leather", "editorial", "crisp", "calm", "comfortable",
     "practice areas clear; contact with confidentiality note", "gavel and scales clip art"),
    ("legal-tech", "Legal tech & contracts", "public", "utility", "oak-leather", "data-dense", "crisp", "instant", "compact",
     "clause diff view; version history", "reflowing documents during review"),
    ("nonprofit", "Nonprofit & charity", "public", "brand", "warm-felt", "friendly-product", "soft", "calm", "comfortable",
     "impact with real numbers and sources; easy donate", "guilt-heavy imagery"),
    ("political-campaign", "Political campaign", "public", "brand", "newsprint", "newsroom", "crisp", "precise", "comfortable",
     "issues pages; volunteer sign-up", "fabricated endorsements"),
    ("k12-education", "K-12 education", "education", "brand", "crayon-primary", "learning", "round", "springy", "comfortable",
     "parent and student paths; readable type", "tiny tap targets for kids"),
    ("higher-education", "University & higher education", "education", "brand", "chalkboard", "literary", "standard", "editorial", "comfortable",
     "program finder; deadlines prominent", "stock campus drone shots everywhere"),
    ("online-courses", "Online courses (e-learning)", "education", "brand", "chalkboard", "learning", "soft", "calm", "comfortable",
     "progress and resume; captions on every video", "autoplay with sound"),
    ("language-learning", "Language learning", "education", "brand", "crayon-primary", "playful", "round", "springy", "comfortable",
     "short lessons; audio controls; streaks optional", "punishing streak loss"),
    ("lms-admin", "LMS administration", "education", "utility", "chalkboard", "data-dense", "standard", "instant", "compact",
     "gradebook keyboard entry; bulk enrolment", "modal stacks"),
    ("library-archive", "Library & archive", "education", "brand", "parchment-ink", "literary", "crisp", "calm", "comfortable",
     "search first; citation export", "ornamental type for body text"),
    ("museum", "Museum & gallery", "culture", "brand", "marble-gold", "literary", "crisp", "editorial", "comfortable",
     "visit info up top; art large and uncropped", "text over artworks"),
    # media and culture
    ("news-publisher", "News publisher", "media", "brand", "newsprint", "newsroom", "crisp", "precise", "comfortable",
     "readable article width; correction notices", "autoplay video and pop-up stacks"),
    ("magazine", "Magazine & longform", "media", "brand", "ink-paper", "editorial", "crisp", "editorial", "comfortable",
     "measure 60-75 characters; pull quotes", "ads breaking paragraphs"),
    ("podcast", "Podcast", "media", "brand", "vinyl-neon", "expressive", "soft", "springy", "comfortable",
     "persistent player; transcripts", "player without keyboard support"),
    ("music-streaming", "Music streaming", "media", "brand", "vinyl-neon", "expressive", "soft", "springy", "compact",
     "dark mode first; queue control", "album art behind text without scrim"),
    ("video-streaming", "Video streaming", "media", "brand", "film-grain", "expressive", "standard", "editorial", "comfortable",
     "continue watching first; captions settings", "autoplay previews with sound"),
    ("photography-portfolio", "Photography portfolio", "media", "brand", "film-grain", "literary", "crisp", "editorial", "comfortable",
     "images first, chrome minimal; fast loading", "watermarks over the whole image"),
    ("book-publishing", "Book publishing", "media", "brand", "parchment-ink", "bookish", "crisp", "editorial", "comfortable",
     "excerpts readable on mobile; author pages", "covers as tiny thumbnails"),
    ("gaming-studio", "Game studio", "media", "brand", "console-green", "expressive", "standard", "springy", "comfortable",
     "trailer with captions; platforms and dates clear", "unskippable intros"),
    ("esports", "Esports", "media", "brand", "vinyl-neon", "athletic", "crisp", "springy", "compact",
     "live match states; schedules in local time", "flashing effects without warning"),
    ("creator-economy", "Creator platform", "media", "brand", "rose-clay", "friendly-product", "soft", "springy", "comfortable",
     "earnings clarity; content calendar", "vanity follower counts as the hero"),
    ("social-network", "Social network", "media", "brand", "porcelain-cobalt", "friendly-product", "soft", "springy", "comfortable",
     "chronological option; clear privacy settings", "infinite scroll with no end state"),
    ("dating", "Dating", "media", "brand", "rose-clay", "friendly-product", "round", "springy", "comfortable",
     "safety tools visible; respectful copy", "manipulative paywalls"),
    ("community-forum", "Community forum", "media", "utility", "warm-felt", "friendly-product", "standard", "precise", "compact",
     "thread readability; moderation tools", "nested replies without indentation cues"),
    # lifestyle and services
    ("real-estate", "Real estate", "lifestyle", "brand", "sandstone", "hospitality", "standard", "editorial", "comfortable",
     "map + list; price history; floor plans", "carousels as the only photo view"),
    ("property-management", "Property management", "lifestyle", "utility", "sandstone", "data-dense", "standard", "instant", "compact",
     "maintenance requests with status; rent ledger", "unread counts without filters"),
    ("architecture-studio", "Architecture studio", "lifestyle", "brand", "concrete-safety", "geometric", "crisp", "editorial", "comfortable",
     "project grids; drawings zoomable", "illegible thin type on photos"),
    ("interior-design", "Interior design", "lifestyle", "brand", "hearth", "couture", "soft", "editorial", "comfortable",
     "before/after; material swatches", "endless masonry without context"),
    ("home-services", "Home services & trades", "lifestyle", "brand", "warm-felt", "slab", "standard", "precise", "comfortable",
     "call and quote buttons sticky on mobile; service areas", "hidden phone numbers"),
    ("wedding-events", "Weddings & events", "lifestyle", "brand", "ivory-silk", "hospitality", "soft", "editorial", "comfortable",
     "RSVP flow; schedule; venue map", "script fonts for body text"),
    ("fashion-brand", "Fashion brand", "lifestyle", "brand", "cotton-indigo", "couture", "crisp", "editorial", "comfortable",
     "lookbook storytelling; shop the look", "low-contrast text on photos"),
    ("spa-wellness", "Spa & wellness", "lifestyle", "brand", "mineral-spring", "calm", "soft", "calm", "comfortable",
     "booking calendar; treatment durations and prices", "spa stock imagery clichés"),
    ("yoga-studio", "Yoga & pilates studio", "lifestyle", "brand", "sage-linen", "calm", "soft", "calm", "comfortable",
     "class schedule filters; beginner info", "sanskrit-only headings"),
    ("sports-club", "Sports club", "lifestyle", "brand", "clay-court", "athletic", "standard", "springy", "comfortable",
     "fixtures and results; membership", "sponsor logos above content"),
    ("outdoor-gear", "Outdoor gear", "lifestyle", "brand", "pine-trail", "industrial", "standard", "precise", "comfortable",
     "specs and conditions; size charts", "tiny product photos"),
    ("travel-guide", "Travel guide & blog", "lifestyle", "brand", "pine-trail", "editorial", "soft", "editorial", "comfortable",
     "maps with lists; offline save", "popups before content"),
    ("parenting", "Parenting & family", "lifestyle", "brand", "crayon-primary", "friendly-product", "round", "calm", "comfortable",
     "one-hand use; trustworthy sources", "fear-based headlines"),
    ("senior-care", "Senior care", "lifestyle", "brand", "sage-linen", "clinical", "soft", "calm", "comfortable",
     "18px+ body text; phone contact prominent", "gestures as the only control"),
    ("kids-app", "Kids app", "lifestyle", "brand", "crayon-primary", "playful", "round", "springy", "comfortable",
     "big targets; parent gate for purchases", "dark patterns and ads"),
    ("craft-maker", "Craft & maker shop", "lifestyle", "brand", "terracotta-clay", "crafted", "soft", "calm", "comfortable",
     "process photos; materials", "generic marketplace look"),
    ("personal-portfolio", "Personal portfolio", "lifestyle", "brand", "ink-paper", "editorial", "crisp", "editorial", "comfortable",
     "work first; contact simple", "skill bars with percentages"),
    ("productivity-app", "Personal productivity app", "software", "utility", "lab-neutral", "friendly-product", "standard", "instant", "comfortable",
     "quick capture; keyboard shortcuts; sync status", "onboarding walls"),
    ("note-taking", "Notes & knowledge base", "software", "utility", "parchment-ink", "bookish", "standard", "instant", "comfortable",
     "fast search; readable editor width", "toolbars covering text"),
    ("calendar-scheduling", "Calendar & scheduling", "software", "utility", "porcelain-cobalt", "data-dense", "standard", "instant", "compact",
     "time zones explicit; drag plus keyboard", "color-only event categories"),
    ("messaging", "Messaging & chat", "software", "utility", "porcelain-cobalt", "friendly-product", "soft", "precise", "compact",
     "composer always reachable; read states", "animated typing everywhere"),
    ("email-client", "Email client", "software", "utility", "lab-neutral", "data-dense", "standard", "instant", "compact",
     "triage shortcuts; undo send", "hidden archive/delete"),
    ("password-manager", "Password manager", "software", "utility", "sapphire-vault", "precise-tech", "standard", "precise", "compact",
     "copy feedback; breach alerts with steps", "auto-reveal of secrets"),
    ("smart-home", "Smart home", "software", "brand", "cleanroom", "geometric", "soft", "calm", "comfortable",
     "device states readable at a glance; offline device errors", "unlabeled icon-only toggles"),
    ("wearables", "Wearables companion app", "software", "brand", "console-green", "athletic", "round", "springy", "comfortable",
     "sync status; glanceable rings with numbers", "charts without units"),
    ("hr-recruiting", "Recruiting & ATS", "software", "utility", "harbor-navy", "data-dense", "standard", "instant", "compact",
     "candidate pipeline; interview scheduling", "unconscious-bias-prone photo grids"),
    ("job-board", "Job board", "commerce", "brand", "graphite-brass", "friendly-product", "standard", "precise", "comfortable",
     "salary ranges visible; filters", "fake application counts"),
    ("freelance-platform", "Freelance platform", "commerce", "brand", "terracotta-clay", "friendly-product", "standard", "precise", "comfortable",
     "escrow status; portfolio previews", "hidden fees"),
    ("coworking", "Coworking space", "lifestyle", "brand", "sandstone", "geometric", "soft", "calm", "comfortable",
     "booking and day passes; photos of real space", "lifestyle stock photos"),
    ("church-faith", "Faith community", "public", "brand", "ivory-silk", "literary", "soft", "calm", "comfortable",
     "service times; livestream; giving", "cluttered event calendars"),
    ("funeral-services", "Funeral services", "public", "brand", "sage-linen", "literary", "soft", "calm", "comfortable",
     "calm tone; price transparency; contact by phone", "bright accents and upbeat motion"),
    ("cannabis-retail", "Cannabis retail", "commerce", "brand", "meadow", "friendly-product", "soft", "calm", "comfortable",
     "age gate; dosage information; local compliance", "stoner clichés"),
    ("art-supplies", "Art supplies", "commerce", "brand", "crayon-primary", "crafted", "soft", "springy", "comfortable",
     "color swatches accurate; project ideas", "low-contrast pastel text"),
]


def derive(pid, spec):
    material, bg, surface, text, accent = spec
    L, C, H = rgb_to_oklch(hex_to_rgb(accent))
    light = {"bg": bg, "surface": surface, "text": text, "accent": accent}
    bl, bc, bh = rgb_to_oklch(hex_to_rgb(bg))
    tl, tc, th = rgb_to_oklch(hex_to_rgb(text))
    light["muted"] = oklch_to_hex(0.50, min(tc + 0.01, 0.03), th)
    light["border"] = oklch_to_hex(bl - 0.09, min(bc + 0.01, 0.02), bh)
    light["border_strong"] = oklch_to_hex(0.62, min(tc + 0.01, 0.03), th)
    dark = {"bg": oklch_to_hex(0.17, min(C * 0.12, 0.014), H), "surface": oklch_to_hex(0.215, min(C * 0.14, 0.016), H),
            "text": oklch_to_hex(0.94, min(C * 0.06, 0.012), H), "accent": oklch_to_hex(max(L, 0.74), C, H)}
    dark["muted"] = oklch_to_hex(0.74, min(C * 0.08, 0.02), H)
    dark["border"] = oklch_to_hex(0.30, min(C * 0.12, 0.02), H)
    dark["border_strong"] = oklch_to_hex(0.55, min(C * 0.12, 0.03), H)
    for mode, p, d in (("light", light, -1), ("dark", dark, +1)):
        p["text"] = adjust_for_contrast(p["text"], p["surface"], 7.0, d)
        p["muted"] = adjust_for_contrast(p["muted"], p["surface"], 4.5, d)
        p["muted"] = adjust_for_contrast(p["muted"], p["bg"], 4.5, d)
        p["border_strong"] = adjust_for_contrast(p["border_strong"], p["bg"], 3.0, d)
        p["accent"] = adjust_for_contrast(p["accent"], p["bg"], 4.5, d)      # usable as link text too
        white, ink = "#FFFFFF", p["text"] if mode == "light" else dark["bg"]
        p["on_accent"] = white if contrast(white, p["accent"]) >= contrast(ink, p["accent"]) else ink
        if contrast(p["on_accent"], p["accent"]) < 4.5:
            p["accent"] = adjust_for_contrast(p["accent"], p["on_accent"], 4.5, -1 if p["on_accent"] == white else +1)
    out = {"material": material, "light": {}, "dark": {}}
    for mode, p in (("light", light), ("dark", dark)):
        for role in ("bg", "surface", "text", "muted", "border", "border_strong", "accent", "on_accent"):
            out[mode][role] = {"hex": p[role], "oklch": hex_to_oklch_css(p[role])}
        out[mode]["contrast"] = {
            "text_on_surface": round(contrast(p["text"], p["surface"]), 2),
            "muted_on_bg": round(contrast(p["muted"], p["bg"]), 2),
            "accent_on_bg": round(contrast(p["accent"], p["bg"]), 2),
            "on_accent_on_accent": round(contrast(p["on_accent"], p["accent"]), 2),
            "border_strong_on_bg": round(contrast(p["border_strong"], p["bg"]), 2)}
    return out


def build():
    palettes = {pid: derive(pid, spec) for pid, spec in PALETTES.items()}
    fonts = {fid: {"display": d, "body": b, "mono": m, "ios_design": ios, "use": use,
                   "google_fonts": "https://fonts.google.com/?query=" + "+".join(sorted({d, b})).replace(" ", "%20")}
             for fid, (d, b, m, ios, use) in FONTS.items()}
    industries = {}
    for row in INDUSTRIES:
        iid, name, sector, surface, pal, fnt, rad, mot, dens, ergo, avoid = row
        assert iid not in industries, iid
        assert pal in palettes and fnt in fonts and rad in RADIUS and mot in MOTION, iid
        assert surface in ("brand", "utility") and dens in ("compact", "comfortable"), iid
        industries[iid] = {"name": name, "sector": sector, "surface": surface, "palette": pal, "fonts": fnt,
                           "radius": rad, "motion": mot, "density": dens,
                           "ergonomics": [s.strip() for s in ergo.split(";")],
                           "avoid": [s.strip() for s in avoid.split(";")]}
    return {"version": "1.0.0",
            "about": "Industry design profiles for Adaptive UI Architect. Light palettes are hand-picked from "
                     "physical materials; dark variants, muted, border and on-accent colors are derived in OKLCH "
                     "and corrected to meet WCAG 2.2 contrast (text >= 7:1, muted >= 4.5:1, accent >= 4.5:1 on bg, "
                     "on-accent >= 4.5:1, strong borders >= 3:1). Fonts are Google Fonts variable families.",
            "palettes": palettes, "fonts": fonts, "radius": RADIUS, "motion": MOTION, "industries": industries}


if __name__ == "__main__":
    data = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    print(f"wrote {OUT}: {len(data['industries'])} industries, {len(data['palettes'])} palettes, "
          f"{len(data['fonts'])} font pairings, {OUT.stat().st_size // 1024} KB")
