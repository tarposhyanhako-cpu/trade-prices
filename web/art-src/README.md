# Where the pictures come from

Every dark band is one night scene: faceted hills in graphite and violet, lit from the upper left, with one object
that says what the page is about. The scenes are built in Blender from the scripts here. Nothing is a stock photo
and nothing was made by an image generator.

| Script | Makes |
| --- | --- |
| `facets.py` | The shared kit: facets, light, camera, and the colour ramp from graphite over violet to ice |
| `things.py NAME band 2880 840 40` / `NAME tile 1200 900 40` | One object on its hills, wide or 4:3. Names: about, report, hour, data, events, tools, price, edge, dram, industry, podcast, blog, careers, support3, lost |
| `elevation.py`, then `ararat.py 3200 1200 48 hero` | Mount Ararat on the home page, from measured heights (SRTM, courtesy of the U.S. Geological Survey, from the Terrain Tiles collection). Heights are drawn 1.42 times taller than they are |
| `close.py` | The hills in the violet block at the end of the home page |
| `audience.py` | The five audience pictures on Home: Jigyar's own pictures in `original/`, in the new colours and centred |
| `export.py [NAME ...]` | Turns the renders in `out/` into the WebP files in `web/assets/art/` |
| `logos.py` | Logo and icon PNGs and the link-preview picture (needs Playwright) |

The eight stones on the Data page are a chart: their heights follow Armenia’s output per hour in every second year up to the latest one, from
`data/productivity/productivity.csv`.

`original/mountain-2400.jpg` is Jigyar's own Ararat, which the home page used before.

Setup: Python 3.13 with `pip install bpy numpy pillow scipy`. A tile takes about 30 seconds on four cores.
