# Productica: one style for every page

Graphite, violet and ice. All values live in the first `:root` block of `web/assets/site.css`: change one there and it
changes on every page, header and footer included. Tool pages (Price Monitor, Productivity, Dram, Export Edge,
Navigator) load `web/assets/tool.css` as well.

## Colour: what each one means

| Colour | Value | Use it for |
| --- | --- | --- |
| Graphite | `#161616` `--ink` `--navy` | Text, title bands, footer, second buttons |
| Violet | `#8A2BE2` `--violet` | What a visitor can press, what is chosen, and Armenia in every chart |
| Dark violet | `#6A1BB5` `--violet-d` | Links in text; the violet button under the pointer |
| Light violet | `#C79BF5` `--violet-l` | Violet on graphite. Plain violet is too dark there (3.0 to 1) |
| Ice | `#F4F6FC` `--bg` | The page |
| White | `#FFFFFF` `--paper` | Every second section, panels |
| Lines | `#D5D9E6` / `#3D3D40` | Hairlines on light / on graphite |

Charts: Armenia is violet. Other countries, in this order: `#161616`, `#7C7C86`, `#B57BF0`, `#C97F00`. Bars that are not
Armenia are `#B9BAC4`. Text is never grey and never smaller than 16px. No gradients, shadows or glows as decoration.

## Type

Headings and large numbers: Newsreader Display. Everything else: Inter. Armenian: Noto Serif and Noto Sans Armenian.
Sizes are tokens: `--h0` home headline, `--h1` page title, `--h2` section, `--h3` 26px, `--lead`, `--body` 18px,
`--small` 16px. Sentence case everywhere. No full stop after a heading or a button.

## Shape and space

Two radii: `--r` 10px for things you press, `--rl` 16px for pictures and panels. Buttons are 52px tall. One page width
(`--w` 1240px), one column gap (`--g` 32px), one space between sections (`--sec`). The menu becomes a button at 1080px.

## Parts

| Class | What it is |
| --- | --- |
| `.ph` | Title band: graphite, one lit object on the right (`{{art:NAME}}`), breadcrumb, `h1`, `.intro`, buttons. `.ph-plain` has no picture |
| `.sec` / `.sec.paper` | A section on ice / on white. Alternate them |
| `.two` | Heading in the left third, matter in the right two thirds |
| `.mv` | A row of heading, statement and line drawing (About, Podcasts, Blog) |
| `.three` + `.do` | Three things side by side, each with a picture |
| `.row` + `.shot` + `.facts` | A dataset or tool: screenshot of its page, name, one sentence, facts, buttons |
| `.wl` | A list. The bullet is the wedge of the logo |
| `.zb` / `.zb.zb-2` | First button (violet) / second button (outline). At most one violet button in a group |
| `.close` | The one violet block, at the end of Home |
| `.seg`, `.xp`, `.ch`, `.tbl`, `.br`, `.pick` | Tool pages: switch, explorer, chart, table, bar list, country picker |

## Pictures

One landscape, many things: every band is the same night scene of faceted hills with one object. How they are made:
`web/art-src/README.md`. A new page gets a new object, rendered with the same light and camera, never a photo.
A tool or dataset is shown by a screenshot of its page (`web/screenshots.py`).
On white rows use a line drawing instead (`<figure class="fig" data-hl="NAME">`, from `web/assets/hairline/`).

## Motion

Two things move by themselves, once, on the first page of a visit: the logo sets itself, and on Home the light crosses
Mount Ararat. Everything else answers the visitor. Nothing fades in on scroll. Visitors who switch motion off get none.

## Words

Simple and concrete. The audience is "Companies". Productica is an institute, not an agency: never "we help". No
question as a headline, no invented numbers, names or quotes. What does not exist yet says so.

## New page

Put `web/pages/NAME/index.html` in place with its title and description on top, add it to `web/config.json` if it belongs
in the menu, run `python3 web/build.py`, then add it to `qa/pa11y.json` and `qa/lighthouserc.json`.
