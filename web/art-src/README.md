# Where the pictures come from

Every dark band is one night scene: faceted hills in graphite and violet, lit from the upper left, with one object
that says what the page is about. The scenes are built in Blender from the scripts here. Nothing is a stock photo
and nothing was made by an image generator.

| Script | Makes |
| --- | --- |
| `facets.py` | The shared kit: facets, light, camera, and the colour ramp from graphite over violet to ice |
| `things.py NAME band 2880 840 40` / `NAME tile 1200 900 40` | One object on its hills, wide or 4:3. Names: about, report, hour, data, events, tools, price, edge, dram, industry, podcast, blog, careers, hills, lost |
| `handshake.py band 2880 840` / `handshake.py tile 1200 900` | The handshake on Support Our Work: Jigyar's own picture, `support-handshake.png`, cut out and set on the hills of `things.py hills` (render those first). It is not redrawn |
| `elevation.py`, then `ararat.py 3200 1200 48 hero` | Mount Ararat on the home page, from measured heights (SRTM, courtesy of the U.S. Geological Survey, from the Terrain Tiles collection). Heights are drawn 1.42 times taller than they are |
| `close.py` | The hills in the violet block at the end of the home page |
| `audience.py NAME sq 1200 1200 48` | The five pictures of "Who our work serves" on Home: gov, biz, res, don, med. `audience.py abacus …` makes the abacus of the Data page. The exact calls stand at the top of the file |
| `event_picture.py [NAME ...]` | The finished picture of an event, title included: wide (2000 x 512) for the top of its page, and a card (1200 x 630) for phones, link previews and posts. Each event has its own drawing. `labour`: a clock with Ararat, a turbine and a network; the white line is output per hour worked, 2008-2024, the thin ones total factor productivity and hours per worker. `complexity`: goods as cells that touch; one cell holds Armenia’s exports of 2024. `competitiveness`: a stone arch whose stones are the actions (the road and the bars show no data). Icons: Lucide (ISC licence) |
| `export.py [NAME ...]` | Turns the renders in `out/` into the WebP files in `web/assets/art/` |
| `logos.py` | Logo and icon PNGs and the link picture of the home page (needs Playwright) |
| `share.py [NAME ...]` | The link picture of every other page: logo, title and the thing from the page's band (needs Playwright; set CHROME if it has no browser) |

The unicorn of Armenia’s Export Edge (`edge`) is built plane by plane in `t_edge`: a row of cross-sections for the head and one for the
neck, and curves for the locks of the mane. Change a number there and render again.

The eight stones on the Productivity Monitor page are a chart: their heights follow Armenia’s output per hour in every second year up to the
latest one, from `data/productivity/productivity.csv`. In `things.py` they are called `data`, on the site `output`.

`original/` keeps Jigyar's own pictures, which the home page used before: `mountain-2400.jpg` (Mount Ararat) and the five `audience-*.jpg`
with the Armenian flag of the government building.

Setup: Python 3.13 with `pip install bpy numpy pillow scipy`. A tile takes about 30 seconds on four cores.

Icons on Support Our Work: layers and people from Lucide (ISC licence), speech bubbles drawn to match.
