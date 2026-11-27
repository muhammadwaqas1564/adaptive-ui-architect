# Adaptive UI Architect (skill)

Build distinctive, accessible UI for the web, dashboards, SwiftUI and Jetpack Compose. Three effort
modes, an offline token library for 136 industries, and two audits that check the result: 84 static
rules, plus a rendered check in a headless browser.

- **For AI agents:** follow `SKILL.md`.
- **For people:**
  ```bash
  python scripts/domain_lookup.py search "coffee roastery"
  python scripts/domain_lookup.py emit coffee-roastery --format tailwind
  python scripts/static_audit.py src/
  python scripts/render_audit.py page.html      # needs: pip install playwright (uses Chrome or Edge)
  ```

The scripts use only the Python standard library (3.9+). Playwright is needed only for `render_audit.py`.

Author: Muhammad Waqas (https://github.com/muhammadwaqas1564). MIT licence.
