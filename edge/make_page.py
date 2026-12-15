"""Write the mockup page web/pages/data/edge/index.html from out/armenia_products.csv."""
import sys, json, math, html, csv
import pandas as pd

OUT, PAGE, CSVOUT = sys.argv[1], sys.argv[2], sys.argv[3]
E = html.escape
df = pd.read_csv(f"{OUT}/armenia_products.csv", dtype={"hs6": str})
S = json.load(open(f"{OUT}/summary.json"))

SHORT = {
 "711319": "Gold jewellery", "240411": "Heated tobacco sticks", "711590": "Other articles of precious metal",
 "842191": "Parts of centrifuges", "900140": "Glass spectacle lenses",
 "261390": "Molybdenum ore", "760711": "Aluminium foil", "261310": "Roasted molybdenum ore",
 "030211": "Fresh trout", "060311": "Cut roses", "081010": "Fresh strawberries", "740319": "Refined copper",
 "854149": "Photosensitive semiconductors", "844339": "Printers and copiers", "040640": "Blue cheese",
 "060319": "Other cut flowers", "020410": "Fresh lamb", "850239": "Electric generating sets",
 "080929": "Fresh sweet cherries", "030199": "Live fish", "282570": "Molybdenum oxides",
 "200860": "Preserved cherries", "911120": "Watch cases", "200210": "Preserved tomatoes",
 "940561": "LED signs and name-plates", "853910": "Sealed-beam lamps",
 "260300": "Copper ore", "240220": "Cigarettes", "220820": "Brandy", "720270": "Ferro-molybdenum",
 "261690": "Precious-metal ore", "030314": "Frozen trout", "710229": "Industrial diamonds",
}
base = df[df.material & df.own_product & df.strong].copy()
base["tests"] = base[["complex", "growing", "few_rivals"]].sum(axis=1) + 1
edge = base[base.tests == 4].sort_values("arm_export", ascending=False)
near = base[base.tests == 3].sort_values("arm_export", ascending=False)
own_total = df[df.own_product].arm_export.sum()
all_total = df.arm_export.sum()

def m(v):
    v = v / 1e6
    return f"{v:,.0f}" if v >= 10 else f"{v:.1f}"
def pct(v, d=0):
    if abs(v) < 0.01 and v != 0: d = 1
    return f"{v*100:+.{d}f}%".replace("-", "−")
def name(r):
    return SHORT.get(r.hs6) or r["name"].split(";")[0]

# ---------- chart: complexity (x) against world demand (y), Armenia's own strong exports
W, H, L, R, T, B = 1000, 560, 64, 24, 24, 56
x0, x1, y0, y1 = -2.5, 1.5, -0.6, 0.6
X = lambda v: L + (min(max(v, x0), x1) - x0) / (x1 - x0) * (W - L - R)
Y = lambda v: T + (y1 - min(max(v, y0), y1)) / (y1 - y0) * (H - T - B)
mx = base.arm_export.max()
rad = lambda v: 3 + 26 * math.sqrt(v / mx)
svg = [f'<svg class="ed-ch" viewBox="0 0 {W} {H}" role="img" aria-labelledby="ch-t ch-d">',
       '<title id="ch-t">Armenia\'s strong exports by complexity and world demand</title>',
       f'<desc id="ch-d">{len(base)} products Armenia makes and exports more of than its size suggests. '
       f'{len(edge)} are complex, in growing world demand and made by few countries.</desc>',
       f'<rect x="{X(0):.0f}" y="{Y(y1):.0f}" width="{X(x1)-X(0):.0f}" height="{Y(0)-Y(y1):.0f}" fill="#E8EDF4"/>',
       f'<text class="ed-q" x="{X(x1)-10:.0f}" y="{Y(y1)+22:.0f}" text-anchor="end">Complex and in growing demand</text>']
for v in [-0.6, -0.4, -0.2, 0, 0.2, 0.4, 0.6]:
    svg.append(f'<line x1="{L}" x2="{W-R}" y1="{Y(v):.0f}" y2="{Y(v):.0f}" class="{"ed-z" if v == 0 else "ed-g"}"/>'
               f'<text class="ed-ax" x="{L-10}" y="{Y(v)+5:.0f}" text-anchor="end">{pct(v) if v else "0%"}</text>')
for v in [-2, -1, 0, 1]:
    svg.append(f'<line x1="{X(v):.0f}" x2="{X(v):.0f}" y1="{T}" y2="{H-B}" class="{"ed-z" if v == 0 else "ed-g"}"/>'
               f'<text class="ed-ax" x="{X(v):.0f}" y="{H-B+22}" text-anchor="middle">{v:+d}'.replace("+0", "0").replace("-", "−") + '</text>')
svg.append(f'<text class="ed-at" x="{(L+W-R)/2:.0f}" y="{H-8}" text-anchor="middle">Product complexity (0 = world average; higher = made by fewer, more diversified economies)</text>')
svg.append(f'<text class="ed-at" transform="translate(16 {(T+H-B)/2:.0f}) rotate(-90)" text-anchor="middle">Change in world imports, 2022 to 2024</text>')
lab = set(edge.hs6) | {"261390", "760711", "030211", "240220", "220820", "720270", "260300"}
for _, r in base.sort_values("arm_export", ascending=False).iterrows():
    e = r.tests == 4
    cx, cy, rr = X(r.pci), Y(r.demand_growth), rad(r.arm_export)
    tip = f"{name(r)}: ${m(r.arm_export)}m a year, complexity {r.pci:+.2f}, world imports {pct(r.demand_growth)}"
    svg.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rr:.1f}" class="{"ed-e" if e else "ed-o"}"><title>{E(tip)}</title></circle>')
for _, r in base[base.hs6.isin(lab)].iterrows():
    cx, cy, rr = X(r.pci), Y(r.demand_growth), rad(r.arm_export)
    anchor, dx, dy = ("end", -rr - 6, 5) if r.pci > 0.7 else ("start", rr + 6, 5)
    pos = {"711319": ("middle", 0, -rr - 8), "240411": ("start", 4, 24), "711590": ("start", 6, -10),
           "030211": ("middle", 0, -rr - 8), "240220": ("end", -rr - 6, 5), "842191": ("start", rr + 6, 5)}
    if r.hs6 in pos:
        anchor, dx, dy = pos[r.hs6]
    svg.append(f'<text class="ed-l{" b" if r.tests == 4 else ""}" x="{cx+dx:.0f}" y="{cy+dy:.0f}" text-anchor="{anchor}">{E(name(r))}</text>')
svg.append("</svg>")

def missed(r):
    if r.tests == 4: return ""
    return ("Not complex" if not r.complex else "World demand fell" if not r.growing else "Many rivals")

def rows(d):
    out = []
    for _, r in d.iterrows():
        out.append(f'<tr><td><span class="ed-n">{E(name(r))}</span><span class="ed-hs">HS {r.hs6[:4]}.{r.hs6[4:]}</span></td>'
                   f'<td class="n">{m(r.arm_export)}</td><td class="n">{int(r.arm_rank)}</td>'
                   f'<td class="n">{r.arm_share*100:.1f}%</td><td class="n">{int(r.n_rca)}</td>'
                   f'<td class="n">{r.pci:+.2f}</td><td class="n">{pct(r.demand_growth)}</td>'
                   + (f'<td>{missed(r)}</td>' if r.tests < 4 else "") + "</tr>")
    return "\n".join(out)

head = ('<tr><th>Product</th><th class="n">Armenia&rsquo;s exports, $ million a year</th><th class="n">Armenia&rsquo;s world rank</th>'
        '<th class="n">Share of world exports</th><th class="n">Countries that specialise in it</th>'
        '<th class="n">Complexity</th><th class="n">World imports, 2022 to 2024</th>')

page = f'''<!-- title: Armenia's export edge
description: The products Armenia makes that are complex, in growing world demand and made by few countries. Productica's calculation from UN Comtrade data, 2022-2024. -->
<section class="ph">
  <div class="in">
    <nav class="crumb" aria-label="Breadcrumb"><a href="{{{{root}}}}">Home</a> <span aria-hidden="true">›</span> <a href="{{{{root}}}}data/">Data</a> <span aria-hidden="true">›</span> <span aria-current="page">Armenia&rsquo;s export edge</span></nav>
    <h1>Armenia&rsquo;s export edge</h1>
    <p class="intro">A country competes best where it makes what few others can, in products the world wants more of. This indicator finds the goods where Armenia already holds that position, and those one step away from it.</p>
  </div>
</section>

<section class="sec ed-key">
  <div class="in">
    <div class="ed-figs">
      <p><b>{len(edge)}</b> products pass all four tests</p>
      <p><b>${m(edge.arm_export.sum())} million</b> a year of exports from them, {edge.arm_export.sum()/own_total*100:.0f}% of the goods Armenia makes itself</p>
      <p><b>{len(near)}</b> more products pass three of the four</p>
    </div>
    <p class="ed-src">Average of 2022 to 2024. Goods only. Re-exports are left out: Armenia&rsquo;s exports in UN data average ${all_total/1e9:.1f} billion a year, of which ${own_total/1e9:.1f} billion are goods it does not also import in similar amounts.</p>
  </div>
</section>

<section class="sec">
  <div class="in">
    <div class="sh"><h2>Where Armenia&rsquo;s strong exports sit</h2></div>
    <p class="ed-lede">Each circle is a product Armenia exports more of than its size in world trade would suggest. Its size shows the value of Armenia&rsquo;s exports. Products in the shaded corner are complex and in growing demand; dark circles are also made by 20 countries or fewer.</p>
    <figure class="ed-fig">{"".join(svg)}
      <figcaption>Source: Productica calculation from UN Comtrade, exports and imports of {S["n_countries_pci"]} countries, {len(base)} products. Complexity follows the method of the Atlas of Economic Complexity, at the 4-digit product level.</figcaption>
    </figure>
  </div>
</section>

<section class="sec">
  <div class="in">
    <div class="sh"><h2>Products with an edge</h2></div>
    <div class="ed-tw"><table class="tbl ed-t"><thead>{head}</tr></thead><tbody>
{rows(edge)}
    </tbody></table></div>
    <div class="sh"><h2>One test away</h2></div>
    <div class="ed-tw"><table class="tbl ed-t"><thead>{head}<th>Test missed</th></tr></thead><tbody>
{rows(near)}
    </tbody></table></div>
    <p><a class="btn-sq line" href="armenia-export-edge.csv" download>Download all products (CSV)</a></p>
  </div>
</section>

<section class="sec">
  <div class="in ed-m">
    <div class="sh"><h2>How we measure it</h2></div>
    <p>We look at every 6-digit product in world trade and keep those Armenia makes itself and sells abroad for at least $1 million a year. A product has an edge when it passes four tests.</p>
    <dl class="ed-dl">
      <dt>Armenia specialises in it</dt><dd>The product&rsquo;s share in Armenia&rsquo;s exports is larger than its share in world exports (revealed comparative advantage of 1 or more).</dd>
      <dt>It is complex</dt><dd>Its complexity index is above the world average. The index is high for goods made by few countries, and by countries that make many other complex goods. We compute it from the same trade data, with the method of Hidalgo and Hausmann used by the Atlas of Economic Complexity.</dd>
      <dt>World demand is growing</dt><dd>World imports of the product were higher in 2024 than in 2022, measured over the {S["n_balanced_importers"]} countries that reported both years.</dd>
      <dt>Few countries compete</dt><dd>No more than 20 countries specialise in it.</dd>
    </dl>
    <p>Goods that Armenia also imports in amounts of half its exports or more are treated as re-exports and left out, because most of their value is made elsewhere. This removes gold bullion, diamonds, phones, cars and television sets.</p>
    <p class="note">Source: UN Comtrade, annual trade by product (HS) of all reporting countries, 2022 to 2024, as reported by exporters. Countries with total exports under $1 billion are left out of the complexity calculation.</p>
  </div>
</section>
'''
open(PAGE, "w", encoding="utf-8").write(page)
cols = ["hs6", "name", "arm_export", "arm_rank", "arm_share", "rca", "n_rca", "pci", "demand_growth", "arm_import",
        "strong", "complex", "growing", "few_rivals", "own_product", "material", "edge"]
df[cols].to_csv(CSVOUT, index=False, float_format="%.6g")
print(len(edge), len(near), own_total, all_total)
