# Design: Productica website (Hallmark alternative)

The locked system. Every Hallmark run reads this first and pages share it. Change it on purpose; the file is the rule.
Written from `web/assets/tokens.css` on branch `alt-hallmark`, 14 December 2026.

## System
- Genre: editorial
- Shape of the first page: Marquee Hero (the Ararat photograph owns the first screen, then a statement and ruled lists)
- Theme: brand (Productica's own navy, the logo's blue, Source Serif 4 and Source Sans 3), not a catalog theme
- Axes: light/roman-serif/chromatic-blue · posture: Committed (the navy field carries the header, page heads, the questions band and the footer; the blue is a signal only)

## Tokens
`web/assets/tokens.css` is the source of truth. The roles:
```css
:root {
  --color-paper: oklch(98.4% 0.005 259);  --color-paper-2: oklch(95.4% 0.009 259);  --color-paper-3: oklch(91.5% 0.012 259);
  --color-ink: oklch(23% 0.04 259);  --color-ink-2: oklch(37% 0.035 259);  --color-muted: oklch(49% 0.028 259);  --color-rule: oklch(86% 0.014 259);
  --color-field: oklch(28.3% 0.067 259);  /* navy #14294A */  --color-on-field: oklch(97.5% 0.006 259);
  --color-accent: oklch(51.1% 0.256 269); /* blue #3346F5 */  --color-accent-ink: oklch(98.4% 0.005 269);  --color-focus: oklch(52% 0.22 269);
  --color-chart-home: oklch(49.9% 0.175 23);  --color-chart-2: oklch(42.6% 0.115 257);  --color-chart-3: oklch(60% 0.03 256);  --color-chart-4: oklch(57.5% 0.037 257);  --color-chart-bar: oklch(81% 0.021 255);  /* chart marks only; chart text is ink-2 or muted */
  --font-display: "Source Serif 4", Georgia, serif;  --font-body: "Source Sans 3", system-ui, sans-serif;  --font-outlier: var(--font-body);
  --radius-card: 2px;  --radius-pill: 999px;  --rule-hair: 1px;  --shadow-card: none;
}
```
The spacing scale, the type scale, the easings and the durations are the scaffold's and live in `tokens.css`. Weights: 400 and 600 only.

## Chrome
- Nav: a navy slab, the ring logo and name left, the menu right, Support Productica set apart by a rule
- Inner pages: a navy head band (breadcrumb, title at display size, one lead line), then the page
- Footer: one grid, the logo in a mast column (1–3) beside three index columns (Institute, Tools, Code and data; two across on phones) and a base line with the photo credit

## Controls
- Primary: ink fill (paper fill on navy) · 2px radius · 48px tall · one per page
- Secondary: a typographic link in 600 weight, underlined

## Motion
- Character: still. No reveal, no fade-in on scroll; only colour changes on hover and the Tools menu. Under reduced motion everything ends at once.

## Exports
`web/assets/tokens.css` in this project.
