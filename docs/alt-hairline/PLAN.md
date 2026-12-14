# Productica, Hairline version: plan

Branch `alt-hairline` of tarposhyanhako-cpu/trade-prices. Never merged or deployed: the live site stays as it is.

## What Hairline is

Hairline (lucasmarkes/hairline, skills `hairline-create` and `hairline-adopt`) is not a page template. It is a way of
drawing: isometric line figures built from rounded solids in one stroke, which answer the pointer. It ships an engine
(`kernel.js`) and ten rules. The Hairline version of the site therefore has two layers:

1. **Figures.** Real Hairline figures, written on the unchanged kernel, built and checked with the skill's own
   `build.mjs`, `validate.mjs` and `look.mjs`. Each is one object and one idea (concepts.md), at most 200 lines.
2. **The page around them.** The site's CSS is redrawn in the same grammar, translated from the ten rules:
   - 04 accent: one highlight. The logo's blue (#3346F5) is the only accent and appears only as a stroke or
     underline that says "this one": the current menu item, a hovered link, a hovered figure part. No fills, glows,
     shadows or gradients anywhere (the photo overlay on the home hero is the one exception, kept from the baseline
     so the headline stays readable). The navy footer is the second exception: it is kept from the live
     site as the page's closing band, drawn with hairlines and sentence-case headings, not restyled to white.
   - 09 radius / draw less: hairline rules (1px, grey) instead of the 3px black rules and boxes; rounded corners
     (8px on buttons, 14px on figure plates, as on Hairline's bench); bright outside, dim inside: outer lines dark,
     inner dividers light.
   - 10 quiet: no uppercase tracked labels; small labels become plain sentence case; figures carry no words.
   - 08 clock: hover changes use the kernel's 260ms stroke ease; the Tools panel opens on the 700ms (.32,.72,0,1)
     curve. Nothing moves on scroll and nothing moves without input (07 cost); reduced motion is honoured.
   - 05 rest: every figure is composed at rest, so a phone user who never touches it still sees a finished drawing.

## What stays (site rules win over the plugin)

- Content: every line of text stays as on the live site. Nothing is invented. Figures are drawings of objects,
  not data: they show no numbers and claim nothing.
- Menu: Tools, Reports, Data, Events, About, Support Productica.
- Home: the full-width Ararat photo stays (Jigyar chose it; Hairline has no answer for a photo, and the think tank
  study found 7 of 10 heroes are photos and none is a drawing). No charts, figures or tool lists on the home page.
- Banned list: no arrows on buttons, no "·" separators in text, no eyebrows, no cream, no italic word in headlines,
  no sparkles, no card grid, no numbered sections, no pulsing dots, no glows, no Instrument Serif, no coloured left
  borders, no three icon cards in a row, no pills above headlines, no "real"/"quiet" in copy, no made-up stats, no
  two-word sentences, no fade-in on scroll, no dithering.

## What top think tanks do (checked before designing)

From the project's benchmark screenshots (Bruegel, CEPR, Chatham House, NEF, Carbon Trust, Aspen, mySociety, CIFS,
Igarapé, PIIE, ERIA, ODI) and a read of Resolution Foundation, The Productivity Institute and Our World in Data:

- Home heroes are photos; none uses a drawing. Keep the photo.
- Section pages (Events, Datasets, Membership) put one image in the page header next to the title
  (Bruegel, Carbon Trust, Aspen, Chatham, CIFS). In the Hairline version that image is a figure.
- Lists of datasets and tools give each item a picture (Bruegel datasets, OWID chart thumbnails,
  The Productivity Institute's "graphic of gauges" for its dashboard). Here each tool gets its own figure.
- Events pages with nothing scheduled are plain text (Resolution Foundation lists events as text). Keep the text;
  the header figure says "empty" without words.

## Figures (8)

| Page | Figure | Object | Pointer | Read-out |
| --- | --- | --- | --- | --- |
| Tools: Productivity, and Data page header | `stairs` | a flight of rounded steps on a plinth, rising unevenly | picks a step; it lifts, neighbours lift less, staggered out | `step 4` |
| Tools: Export and import prices | `yard` | a stack of shipping containers on a quay | picks a container column; it slides out, neighbours staggered | `bay 3` |
| Tools: City prices | `towers` | a city block of towers of different heights, windows as dot codes | picks a tower; it rises, its windows light | `tower 5` |
| Tools: Dram exchange rates | `coins` | stacks of coins on a counter | picks a stack; its coins part (spring) | `stack 2` |
| Reports header (empty state) | `files` | a shelf of magazine file holders, all empty | picks a holder; it tips forward to show it holds nothing | `file 3 · 0` |
| Events header (empty state) | `hall` | a lectern facing rows of empty chairs | picks a chair; it turns out from its row | `seat 2·3` |
| About header (Board, no faces or names) | `table` | a board table with empty chairs round it | picks a chair; it pulls out from the table | `seat 4` |
| Support header | `dial` | the Productica mark built as a solid: a ring with a raised wedge | the pointer's angle round the ring moves the wedge (spring) | `12` (clock position) |

Each figure: rest pose composed with one bright mark; hit test on rest pose; 700ms tweens for choices, springs for
positions; only kernel classes for colour; validated by `validate.mjs` and looked at with `look.mjs`.

On the site the read-out sits in the plate's top-right corner in small monospace, as on Hairline's bench. At rest the
read-out is empty on the site (the kernel's word `rest` is kept in the figure's code and in the aria text only).

## Build

- `web/assets/hairline/kernel.js` (unchanged copy), `web/assets/hairline/host.js` (mounts every
  `<div class="fig" data-hl="name">` on the page, replacing the bench), `web/assets/hairline/<name>.js`.
- `web/build.py`: loads only the figure scripts a page uses; the tool list puts a figure where the chart thumbnail was
  (the charts stay inside each tool); inner page headers get a two-column layout when they have a figure.
- `web/assets/site.css`: restyled as above. `site.js` unchanged except the panel's open/close ease.
- Figures stack under the text on phones, at full width, never under 240px.

## Review loop (3 rounds)

After the build, a separate agent, "the Hairline master", reads the skill (SKILL.md, rules.md, concepts.md, look.md),
the figures, the CSS and the screenshots, runs `validate.mjs`/`look.mjs`, and lists what breaks a rule or the site
rules. The builder fixes each point; this runs three times. Each round's list and fixes are recorded in
`docs/alt-hairline/REVIEW.md`.

## Deliverables

Desktop (1440) and phone (390) screenshots of Home, Tools, Reports, Data, Events, About and Support, each figure's
look sheet, and a short summary, in /mnt/project-files/website/alternatives/hairline/.
