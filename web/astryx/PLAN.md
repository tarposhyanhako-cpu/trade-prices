# Productica website, Astryx version: plan

Branch: `alt-astryx` in tarposhyanhako-cpu/trade-prices. Never merged, never deployed. The live site stays as it is.

## 1. How Astryx is applied

Astryx (Meta's design system, `@astryxdesign/core` 0.7.24) is a React library. Its styles are prebuilt StyleX class names, so they cannot be copied into plain HTML by hand. Two routes were possible:

- Port: copy colours and spacing into `site.css`. This would only imitate Astryx.
- **Prebuilt output (chosen):** write each institute page with real Astryx components, render them to static HTML when the site is built, and ship Astryx's own stylesheet. A small script then wakes up the menus in the browser (hydration), so the Tools menu and the phone menu work.

How it fits the current build:
1. `python3 web/build.py` stays as it is for the four tools (moving the trade tool, the thin bar on tool pages, the data checks).
2. At its end, build.py writes the computed facts it already has (tool list and dates, productivity years and figures, download links) to a small JSON file and runs `node web/astryx/render.mjs`, which writes the institute pages (home, Tools, Reports, Data, Events, About, Support) with Astryx.
3. Astryx's files go to `site/assets/astryx/`: `astryx.css`, the built Productica theme CSS, and one script for the menus.
4. Page text is copied word for word from `web/pages/*`. No new text is written, apart from labels Astryx needs (such as the name of a menu button), which reuse existing words.

## 2. Theme

A Productica theme made the Astryx way: `defineTheme({extends: neutral})`, built with `astryx theme build`.
- Colours: navy #14294A as the accent (links, main button), the logo blue #3346F5 kept for the logo only. Cool grey page background, white sections. No cream.
- Type: Source Serif 4 for headings and Source Sans 3 for text (already self-hosted). Not Instrument Serif.
- Corners: small radius, as on institute sites.
- Light mode only (the brand and the photo are made for it).
- No entrance or scroll animations.

## 3. What 10 think tanks do, and what this version takes

Sources: the earlier studies in website/think-tank-study/ and think-tank-benchmark/ (Bruegel, CEPR, PIIE, Productivity Institute, Kiel, ERIA, Chatham House, Brookings, Resolution Foundation, IFS, ODI), plus pages checked again on 14 Dec 2026: Bruegel Events, PIIE Events and Support, IFS Events, Productivity Institute About, Resolution Foundation About, Kiel Data Hub.

| Part | What they do | Astryx version |
|---|---|---|
| Header | Logo left, 5 to 7 items, "Support PIIE" / "Support us" set apart at the end (PIIE, Chatham, Brookings Donate) | `AppShell` + `TopNav`: logo and name in `TopNavHeading`, menu items, "Support Productica" as a `Button` at the end |
| Tools menu | Wide panel under the bar (CEPR Research, Chatham) | `TopNavMegaMenu` with one `TopNavMegaMenuItem` per tool and "All tools" |
| Phone menu | Menu button, drawer | `AppShell`'s own phone menu (drawer), built from the same `TopNav` |
| Home top | 7 of 10 lead with a photo; Bruegel and ERIA full width | Full-width Ararat photo kept, with the headline on it (`MediaTheme` dark for text on the photo) |
| Home body | Mission and what we do in plain words (IFS, Resolution Foundation) | `Section` blocks; "What we do" as rows (`List` with dividers), not cards |
| Inner page top | Title with one line of intro, breadcrumb under the bar (Productivity Institute, Kiel, IFS); photo bands only when they have their own event photos | `Breadcrumbs`, `Heading` level 1, intro `Text`, on a plain band. No stock photos |
| About | "In this section" side list (Resolution Foundation), tabs (Productivity Institute) | Two columns: "On this page" list on the left (`List` of links), text on the right; the list moves above the text on phones |
| Data | Datasets as a list or table with date and source (Bruegel, Kiel) | `Table` with Dataset, What it covers, Source, Latest data; `List` with dividers on phones |
| Events | Upcoming list; when empty, a plain line | `EmptyState` with the existing sentence |
| Support | Short reason, then one clear action (PIIE Donate box) | `Text` and a disabled `Button` "Membership opens soon" (as now) |
| Footer | Dark band with link columns (Bruegel, Resolution Foundation, Chatham) | `Section` on the theme's inverted colour, `MediaTheme` dark, `Grid` of link `List`s |

## 4. Site rules that win over Astryx
- No made-up content: text only from web/pages and the checked data.
- Menu: Tools, Reports, Data, Events, About, Support Productica.
- Home: no charts, no figures, no tool lists. Ararat photo full width with its credit.
- Nothing from the banned AI-slop list (arrows on buttons, eyebrows, cream, one italic word, sparkles, everything in cards, "quiet", numbered sections, pulsing dots, glows, Instrument Serif, coloured left borders, three icon cards, pills above the headline, "real", made-up stats, two-word sentences, fade-in on scroll, dithering).
- The four tool pages are not redesigned here (only their institute bar stays).

## 5. Steps
1. Theme: define, build, add.
2. Shared frame: header, phone menu, footer.
3. Pages: Home, Tools, Reports, Data, Events, About, Support.
4. Wire into web/build.py and the two workflows (Node setup), so the branch builds the same way as main.
5. Checks: `astryx doctor --built site`, raw-element count, 320 px and 1440 px screenshots, banned list, no placeholder left.
6. Review loop, 3 rounds: a reviewer agent who knows only Astryx's guidance runs Astryx's own review (`astryx docs is-my-code-good`: app fit, components, icons, styling, layout, images, code health) on the built pages and lists what is missing. I fix it, then the next round.
7. Screenshots (desktop 1440 and phone 390) of every page to website/alternatives/astryx/, and a summary of the changes and of each review round.
