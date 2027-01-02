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
Armenia are `#B9BAC4`. On a page where every line is Armenia (the economy page), violet is the row that was
chosen and graphite the one it is compared with. With its four neighbours beside it, Armenia is violet, Georgia graphite,
Azerbaijan `#B87300`, Iran `#0B8A83` and Turkey dashed graphite, each with its name at the end of its line. Maps go from light violet `#DCC4F8` (low) to `#45107F` (high); countries without data are
`#E1E4ED`. Text is never grey and never smaller than 16px (the line under the logo is
15px). No gradients, shadows or glows as decoration.

## Type

Headings and large numbers: Newsreader Display. Everything else: Inter. Armenian: Noto Serif and Noto Sans Armenian.
Sizes are tokens: `--h0` home headline, `--h1` page title, `--h2` section, `--h3` 26px, `--lead`, `--body` 18px,
`--small` 16px. Sentence case everywhere. No full stop after a heading or a button.

## Shape and space

Two radii: `--r` 10px for things you press, `--rl` 16px for pictures and panels. Buttons are 52px tall. One page width
(`--w` 1240px), one space between sections (`--sec`). The menu becomes a button at 1080px.

**One grid: three equal columns with a gap of `--g` (32px) on every page.** A heading takes one column and its matter two
(`.two`, `.xp`, `.who`), a dataset turns that round (`.row`: picture two, text one), and three things take one each
(`.three`, `.mv`, `.cols3`). So the left edge of a text always meets a text or a picture above it. Below 860px everything
stacks. Nothing else may set columns of its own.

## Parts

| Class | What it is |
| --- | --- |
| `.ph` | Title band: graphite, one lit object on the right (`{{art:NAME}}`), breadcrumb, `h1`, `.intro`, buttons. The breadcrumb and the title stand at the same height on every page. `.ph-plain` has no picture |
| `.ph.ph-tool` | The lower band of a tool or a dataset, so that its first number is on the first screen. Its name is the headline. No picture on phones and tablets |
| `.sec` / `.sec.paper` | A section on ice / on white. Alternate them |
| `.two` | Heading in the left third, matter in the right two thirds |
| `.mv` | A row of heading, statement and line drawing (About, Podcasts, Blog) |
| `.three` + `.do` | Three things side by side, each with a picture |
| `.three.mini` | The same as a low strip: small picture, name, one line. `{{open_now:Heading\|href,href,href}}` on pages that have nothing of their own yet, "See also" at the end of a tool. `.one`: a single larger item, on an event page: only the dataset about its topic |
| `.ways` | Two ways to act side by side (Support) |
| `.row` + `.shot` + `.facts` | A dataset or tool: screenshot of its page, name, one sentence, facts, buttons |
| `.row.row-s` | A report: its whole first page in one column, its words in two |
| `.row.row-t` | A tool on the Tools page: its picture is 30% smaller than on Data |
| `.mv.mv-h` | Opens a list (Data, Reports, Events): a sentence on what the page is for, under it the title right above the first item, and the line drawing of the page in the last column. Items come and go, this part stays |
| `{{report:SLUG}}` + `.win` | The page of a report: Download, Cite, Share, main findings. Its words are in `web/reports.json`; Cite and Share open a window |
| `{{events_list}}` + `.ev` | The Events page: upcoming events in date order, past ones below, as plain rows in turn ice and white: date, title, type and place. No pictures. All words are in `web/events.json`; an event moves to "Past events" by itself |
| `{{event:SLUG}}` + `.evp` | The page of one event. With `"art"` in `web/events.json` it opens with that event's own finished picture (`web/art-src/event_picture.py`), once, with nothing standing on it; the title and the button come under it. The picture never goes into the Events list |
| `{{event:SLUG}}` + `.ev-r` | The page of an event, without a picture: title, date and place, speakers, agenda, description, partners. A name that is not known yet says "To be announced" |
| `.wl` | A list. The bullet is the wedge of the logo |
| `.zb` / `.zb.zb-2` | First button (violet) / second button (outline). At most one violet button in a group |
| `.close` | The one violet block, at the end of Home |
| `.seg`, `.xp`, `.ch`, `.tbl`, `.br`, `.pick` | Tool pages: switch, explorer, chart, table, bar list, country picker |

Every email link is a plain `mailto:` link in the page. `site.js` turns a click on it into the "Write to us" window (copy the
address, Gmail, Outlook, mail program), because a mailto link alone does nothing for people who read their mail on a web page.
No class or id may contain the word "ad", "banner" or "sponsor": ad blockers hide it.

A title band has one action, the next thing a visitor can do. It never holds a row of links to the parts of the page (Jigyar, 1 January 2027). On Data and Reports it says what the page is for and does not name or count what is listed below.
On a laptop the heading in the left column stays in view while its matter scrolls. A linked name is underlined.

Every tool ends the same way: where the numbers come from, how to cite them (with a Copy button that says "Copied" for two
seconds), the downloads, "See also". While data loads the page says "Loading the data"; if it fails it says so and asks to
reload the page. On phones the header is solid graphite, tables show their most important columns, and nothing scrolls sideways.

## Pictures

One landscape, many things: every band is the same night scene of faceted hills with one object. How they are made:
`web/art-src/README.md`. A new page gets a new object, rendered with the same light and camera, never a photo.
A tool or dataset is shown by a screenshot of its page: `{{shot:NAME}}` writes the picture in two sizes (1920 and 1080 px wide, WebP), which `web/screenshots.py` takes. Every picture starts below the header and the dark band. The Price Monitor's card shows the tool itself, because without its band the landing page is text only. `{{years:productivity/}}` writes a dataset's years after its name, read from the data.
On white rows use a line drawing instead (`<figure class="fig" data-hl="NAME">`, from `web/assets/hairline/`).

Phones get pictures of their own where a scaled-down one would be unreadable: `ararat-phone.webp`, `price-monitor-phone.webp`,
and the 1080 px screenshots. Each page also has a picture for shared links, `web/assets/share/NAME.jpg` (`web/art-src/share.py`).

## Loading and printing

`web/assets/fonts.css` holds two stand-in fonts with the measures of Inter and Newsreader, so nothing moves when the fonts
arrive. Flags are emoji; where a computer has none (Windows), `fonts/flags.woff2` is loaded. Every page prints with the logo on
top, charts in colour, no menus and no buttons: the `@media print` block at the end of `site.css`.

## Menu and footer

Tools in the menu is a link to the Tools page. The chevron beside it opens the panel with the tools; so does the mouse over either. The button for
supporters says "Support us" everywhere. The footer holds no mission text and no Funding link (Jigyar, 2 January 2027).
Data, Research and Events keep this order and the same short line and sentence on Home, About and at the top of their own pages.

## Motion

One idea carries all of it: the site is a stack of sheets. It lives in `web/assets/motion.css` and `motion.js`, with no
library.

- Sections: the dark band stays put while the next sheet slides over it.
- Pages: the next page slides over the last. A clicked picture grows into the band of the page it opens. Going back wipes
  the other way. A browser without page transitions just opens the page.
- Depth: pictures move a little slower than the page. Keep it small enough that nobody names it.
- Pictures and screenshots are uncovered the first time they are reached, as if from under a cloth.
- Pointer: a light follows it on the landscape, cards lean slightly, and buttons fill from the side it came in.

Nothing fades in on scroll, nothing loops, and text is always readable without waiting. The logo sets itself and light
crosses Mount Ararat once, on the first page of a visit. Tool pages get only the page change and the buttons. Visitors who
switch motion off get none, and without JavaScript or on paper every page is complete.

**Speed.** Pages open at once because they are fetched before the click: `web/assets/fast.js` (the menu pages and their top
pictures, once a page has loaded) and the speculation rules in `FAST` in `web/build.py` (the page under the resting pointer, and a
tool from its own landing page). Nothing is stored beyond the browser's ten-minute cache. Do not start timers, downloads or
requests to other sites on page load: they would run for pages that are only being prepared.

## Words

Simple and concrete. The audience is "Companies". Productica is an institute, not an agency: never "we help". No
question as a headline, no invented numbers, names or quotes. What does not exist yet says so.

## New page

Put `web/pages/NAME/index.html` in place with its title and description on top, add it to `web/config.json` if it belongs
in the menu, run `python3 web/build.py`, then add it to `qa/pa11y.json` and `qa/lighthouserc.json`.
