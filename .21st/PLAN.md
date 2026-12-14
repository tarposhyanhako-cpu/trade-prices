# Productica, 21st alternative: plan

Written 14 Dec 2026, before any code. Branch `alt-21st` of tarposhyanhako-cpu/trade-prices. Never merged or deployed.

## How 21st was used

The 21st skills say: look at references first, take structure from what several of them agree on, and build in the project's own fonts and colours (never the references' look). The 21st connector and command line search need a 21st.dev sign-in, which is not done yet, so the references were read on 21st.dev's public pages in Chrome. The command line tool's `init --design-context` and `review` run without sign-in and are used.

References looked at on 21st.dev (14 Dec):

| Reference | What it shows | What we take |
|---|---|---|
| [Editorial Image Hero](https://21st.dev/@felipemenezes098/components/hero-07) (felipemenezes098, MIT, 452 saves) | Full-width landscape photo on top; short line on the left, serif headline, text and buttons on the right, below the photo | Home hero: photo band with no text on it, statement below it in two columns |
| [hero-05](https://21st.dev/@felipemenezes098/components/hero-05) (same author) | Headline at the top, photo band below | Confirms photo and text kept apart, serif headline |
| [Editorial service list](https://21st.dev/@ibrandify/components/editorial-service-list) (ibrandify) | Heading left, intro right, then ruled rows: name left, text right | "What we do" and report series as ruled rows. Its numbers and small caps label are NOT taken (banned list) |
| Footer search ("footer minimal columns"): 3 of the top results | Brand block left, 3 to 4 link columns, thin base row | Keep the footer shape, lighten it |
| Team search ("team section grid board"): all top results show faces | Photo grid | Not used: the Board has no names or faces yet |

Think tank check (Chrome, 14 Dec, plus the 10-site study already in website/think-tank-study/):

* Home: 7 of 10 think tanks lead with a photo (Bruegel, PIIE, Kiel, ERIA, Chatham House, Brookings, Resolution Foundation). Chatham House and PIIE keep the headline beside the photo, not on it.
* About: Bruegel and IFS both use a title, one plain statement of who they are, then a row of section links across the page, then one narrow reading column. Bruegel puts the header on a dark band.
* Support: PIIE uses a title band and one short paragraph, then one action.
* Events: Resolution Foundation uses a plain title and a list with date and sign-up per event.

## Direction: "Editorial, photo above, words below"

One idea for the whole site: pictures and words never sit on top of each other. Photo bands are clean; text sits on white or navy, in a wide serif.

Kept as is (site rules): the menu (Tools, Reports, Data, Events, About, Support Productica), the logo, the fonts (Source Serif 4, Source Sans 3), navy and blue, the Ararat photo and its credit, every sentence of content (no new claims), no charts or figures on the home page.

### Shared parts
* Header: same items. Slightly taller, a navy 3px line at the very top of the page as the institute's mark. Support Productica as an outlined button-like link at the end of the menu (21st headers and PIIE both set the support link apart).
* Page header for inner pages (Bruegel and IFS pattern): breadcrumb, big serif title, one statement in larger text, then a row of in-page section links across the page with a rule under it. Replaces the left "On this page" box.
* Reading column about 68 characters wide.
* Footer: same columns, navy, more space, logo top left.
* No animation. Visible focus rings. Touch targets at least 44px on phone.

### Home
1. Photo band, full width, about 62% of the screen height on desktop and 4:3 on phone. No overlay, no gradient, no text on it.
2. Under the photo (Editorial Image Hero layout): left column, the photo caption and credit in small text; right column, the H1 "Research on Armenia's competitiveness and productivity", the mission sentence, one filled button "About Productica" and one plain text link "Support Productica".
3. Why it matters: heading left, the two paragraphs right (two-column editorial row).
4. What we do: ruled rows. Name left as a link (Research, Data, Events), text right. The whole row is the link target.
5. Support band: navy, one sentence and one button.

### About
Bruegel/IFS header with section links (Competitiveness and productivity, Our work, How we work, Funding, Board, People, Contact). Definitions and principles as ruled two-column rows (term left, text right). Adds a Board section with only what Jigyar said: Productica has a Board, and members will be listed here later (no names, no faces).

### Reports
Header with section links. "Published": an empty state that says no reports have been published yet, set as a ruled panel. Report series as ruled rows.

### Data
Header. Table restyled (more air, sticky first column on phone stays readable). "Being built" shown as a simple period line: 1960 to 1990 (Armenian SSR yearbooks), from 1990 (Armstat), one series with a source note per period. All words already on the page.

### Events
Header and an empty state panel. No invented events.

### Support
Header. One membership block, ruled top and bottom: "$3 a month", the sentence about free access, the disabled "Membership opens soon" button.

### Tools
Same list, restyled to the new rows.

## Banned list check
No arrows on buttons, no dots between words, no eyebrow labels, no cream, no single italic word, no cards with shadows, no "quiet"/"real", no numbered sections, no pulsing dots, no glows, no Instrument Serif, no coloured left borders, no three icon cards, no pills, no made-up stats, no two-word sentences, no fade-ins, no dithering.

## Process
1. Build all of the above on `alt-21st`.
2. Round 1 to 3: a second agent, the 21st reviewer (21st-ui-review method: `21st review` first, then code and screenshots, findings grouped by kind), lists what is missing or wrong. The builder fixes each point. Three rounds.
3. Desktop and phone screenshots of every page, and a summary with what the reviewer flagged in each round, in this folder.
