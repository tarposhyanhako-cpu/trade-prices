"""Write web/pages/tools/edge/index.html (Armenia’s Export Edge).

  python3 edge/make_page.py             draw the page again from the published CSV and edge/summary.json
  python3 edge/make_page.py <out dir>   first take over a new calculation of edge/compute.py, then draw the page

The chart is drawn twice, for a wide screen and for a phone: labels keep one size and never run into each other.
Labels are placed by hand below (WIDE, PHONE). After new data, look at the page and move the ones that collide.
"""
import csv, html, json, math, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(os.path.dirname(HERE), "web", "pages", "tools", "edge")
PAGE, CSV = os.path.join(DIR, "index.html"), os.path.join(DIR, "armenia-export-edge.csv")
SUM = os.path.join(HERE, "summary.json")
COLS = ["hs6", "name", "arm_export", "arm_rank", "arm_share", "rca", "n_rca", "pci", "demand_growth", "arm_import",
        "strong", "complex", "growing", "few_rivals", "own_product", "material", "edge"]
if len(sys.argv) > 1:
    new = list(csv.DictReader(open(os.path.join(sys.argv[1], "armenia_products.csv"), encoding="utf-8")))
    with open(CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, COLS, extrasaction="ignore"); w.writeheader(); w.writerows(new)
    s = json.load(open(os.path.join(sys.argv[1], "summary.json")))
    json.dump({k: s[k] for k in ("years", "n_countries_pci", "n_balanced_importers")}, open(SUM, "w"), indent=1)
S = json.load(open(SUM))
E = html.escape

# Short names for the goods on the chart (the CSV keeps the official descriptions of the Harmonized System).
SHORT = {
 "711319": "Gold jewellery", "240411": "Heated tobacco sticks", "711590": "Other articles of precious metal", "842191": "Parts of centrifuges",
 "900140": "Glass spectacle lenses", "261390": "Molybdenum ore", "760711": "Aluminium foil", "261310": "Roasted molybdenum ore", "030211": "Fresh trout",
 "060311": "Cut roses", "081010": "Fresh strawberries", "740319": "Refined copper", "854149": "Photosensitive semiconductors",
 "844339": "Printers and copiers", "040640": "Blue cheese", "060319": "Other cut flowers", "020410": "Fresh lamb", "850239": "Electric generating sets",
 "080929": "Fresh sweet cherries", "030199": "Live fish", "282570": "Molybdenum oxides", "200860": "Preserved cherries", "911120": "Watch cases",
 "200210": "Preserved tomatoes", "940561": "LED signs and name-plates", "853910": "Sealed-beam lamps", "260300": "Copper ore", "240220": "Cigarettes",
 "220820": "Brandy", "720270": "Ferro-molybdenum", "261690": "Precious-metal ore", "030314": "Frozen trout", "710229": "Industrial diamonds",
 "271600": "Electricity", "710813": "Semi-manufactured gold", "710692": "Semi-manufactured silver", "620240": "Women’s coats of man-made fibres",
 "070200": "Fresh tomatoes", "620140": "Men’s coats of man-made fibres", "621040": "Men’s garments of coated fabrics", "070960": "Fresh peppers",
 "260800": "Zinc ore", "220600": "Cider and other fermented drinks", "620343": "Men’s trousers of synthetic fibres", "220421": "Bottled wine",
 "220110": "Mineral and sparkling water", "200819": "Prepared nuts and seeds", "090121": "Roasted coffee", "720711": "Semi-finished steel",
 "010410": "Live sheep", "010229": "Live cattle", "220830": "Whisky", "200599": "Preserved vegetables", "611120": "Babies’ clothes of cotton",
 "940430": "Sleeping bags", "080910": "Fresh apricots", "080610": "Fresh grapes", "200799": "Jams and fruit purees", "740321": "Brass",
 "200899": "Other preserved fruit", "710221": "Industrial diamonds, unworked", "611610": "Coated knitted gloves", "710310": "Unworked precious stones",
 "253010": "Perlite and vermiculite", "780199": "Unrefined lead", "620333": "Men’s jackets of synthetic fibres", "070999": "Other fresh vegetables",
 "080930": "Fresh peaches", "611692": "Cotton gloves", "030442": "Fresh trout fillets", "903210": "Thermostats", "220190": "Other waters, ice and snow",
 "620332": "Men’s jackets of cotton", "080810": "Fresh apples", "620323": "Men’s ensembles of synthetic fibres", "160432": "Caviar substitutes",
 "250810": "Bentonite", "081340": "Dried fruit", "030291": "Fish roe and livers", "200190": "Pickled vegetables and fruit",
 "121190": "Medicinal and aromatic plants", "160420": "Minced and prepared fish", "440290": "Wood charcoal", "630622": "Tents of synthetic fibres",
 "220840": "Rum", "620930": "Babies’ clothes of synthetic fibres", "080940": "Fresh plums", "640520": "Textile footwear", "740329": "Other copper alloys",
}
P = []
for r in csv.DictReader(open(CSV, encoding="utf-8")):
    yes = lambda k: r[k] == "True"
    if not (yes("material") and yes("own_product") and yes("strong")):
        continue
    d = {"hs": r["hs6"], "name": SHORT.get(r["hs6"]) or r["name"].split(";")[0], "complex": yes("complex"), "growing": yes("growing"), "few": yes("few_rivals")}
    d.update(x=float(r["pci"]), y=float(r["demand_growth"]), v=float(r["arm_export"]), rank=int(float(r["arm_rank"])), share=float(r["arm_share"]), n=int(float(r["n_rca"])))
    d["tests"] = 1 + d["complex"] + d["growing"] + d["few"]
    P.append(d)
P.sort(key=lambda d: -d["v"])
edge, near = [d for d in P if d["tests"] == 4], [d for d in P if d["tests"] == 3]
NUM = {d["hs"]: i + 1 for i, d in enumerate(edge)}
WORDS = "zero one two three four five six seven eight nine ten eleven twelve".split()
word = lambda n: WORDS[n] if n < len(WORDS) else str(n)

mio = lambda v: f"{v / 1e6:,.1f}"                                                        # $ million, one decimal in every row
sg = lambda v, d: f"{v:+.{d}f}".replace("-", "−")                                       # +0.14, −0.72
pct = lambda v: sg(v * 100, 1 if abs(v) < .005 else 0) + "%"

# ---------- the chart: complexity across, world demand upwards; the upper right corner is where an edge can be ----------
X0, X1, Y0, Y1 = -2.5, 1.6, -.6, .6
for d in P:
    assert X0 < d["x"] < X1 and Y0 < d["y"] < Y1, f"{d['name']} is outside the chart: widen X0..Y1"
MAX = P[0]["v"]
# hs code: (dx, dy, text-anchor, line 1, line 2), counted from the centre of the circle
WIDE = {
 "711319": (-34, 6, "end", "Gold jewellery"), "240411": (-22, 27, "start", "Heated tobacco sticks"), "711590": (2, -46, "start", "Other articles of", "precious metal"),
 "842191": (12, -29, "start", "Parts of", "centrifuges"), "900140": (88, -12, "end", "Glass spectacle lenses"), "260300": (31, 9, "start", "Copper", "ore"),
 "240220": (-28, -8, "end", "Cigarettes"), "220820": (29, 6, "start", "Brandy"), "720270": (-28, 6, "end", "Ferro-molybdenum"), "261390": (0, -24, "middle", "Molybdenum ore"),
 "261690": (20, 6, "start", "Precious-metal ore"), "760711": (-21, 6, "end", "Aluminium foil"), "271600": (-20, 6, "end", "Electricity"),
}
PHONE = {
 "711319": (0, 6, "middle", "1"), "240411": (10, 9, "start", "2"), "711590": (10, 1, "start", "3"), "842191": (9, 6, "start", "4"), "900140": (6, -7, "start", "5"),
 "260300": (-24, 51, "start", "Copper ore"), "240220": (0, -25, "middle", "Cigarettes"), "220820": (0, 37, "middle", "Brandy"), "261390": (-14, -21, "middle", "Molybdenum ore"),
 "760711": (0, 30, "middle", "Aluminium", "foil"), "271600": (-15, 6, "end", "Electricity"),
}


def chart(cls, W, H, L, R, T, B, rmax, labels, wide):
    X = lambda v: L + (v - X0) / (X1 - X0) * (W - L - R)
    Y = lambda v: T + (Y1 - v) / (Y1 - Y0) * (H - T - B)
    rad = lambda v: max(4, rmax * math.sqrt(v / MAX))
    g = [f'<svg class="ed-ch {cls}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="{cls}-t {cls}-d"><title id="{cls}-t">Armenia’s strong exports by complexity and world demand</title>'
         f'<desc id="{cls}-d">{len(P)} products. {word(len(edge)).capitalize()} pass all four tests: {E(", ".join(d["name"] for d in edge))}. The two tables below give the values.</desc>',
         f'<rect class="ed-q" x="{X(0):.0f}" y="{Y(Y1):.0f}" width="{X(X1) - X(0):.0f}" height="{Y(0) - Y(Y1):.0f}"/>']
    for k in range(-3, 4):
        v = k * .2
        g.append(f'<line class="{"ed-z" if k == 0 else "ed-g"}" x1="{L}" x2="{W - R}" y1="{Y(v):.0f}" y2="{Y(v):.0f}"/><text x="{L - 8}" y="{Y(v) + 6:.0f}" text-anchor="end">{sg(v * 100, 0) + "%" if k else "0%"}</text>')
    g.append(f'<line class="ed-z" x1="{X(0):.0f}" x2="{X(0):.0f}" y1="{T}" y2="{H - B}"/>')
    for v in (-2, -1, 0, 1):
        g.append(f'<text x="{X(v):.0f}" y="{H - B + 24}" text-anchor="middle">{sg(v, 0) if v else "0"}</text>')
    g.append(f'<text class="b" x="0" y="16">Change in world imports, 2022 to 2024</text>')
    g.append(f'<text class="b" x="{L}" y="{H - 6}">Less complex</text><text class="b" x="{W - R}" y="{H - 6}" text-anchor="end">More complex</text>')
    if wide:
        g.append(f'<text class="b" x="{X(0) + 14:.0f}" y="{T + 26}">Complex, in growing demand</text>')
        # how large a circle is
        bx, by = X(-2.42) + rmax, Y(-.56)
        for v in (500e6, 50e6):
            r = rad(v)
            g.append(f'<circle class="ed-k" cx="{bx:.0f}" cy="{by - r:.1f}" r="{r:.1f}"/><line class="ed-kl" x1="{bx:.0f}" x2="{bx + rmax + 14:.0f}" y1="{by - 2 * r:.1f}" y2="{by - 2 * r:.1f}"/>'
                     f'<text x="{bx + rmax + 20:.0f}" y="{by - 2 * r + 6:.1f}">${v / 1e6:.0f} million</text>')
    for i, d in enumerate(P):
        g.append(f'<circle class="{"ed-e" if d["tests"] == 4 else "ed-o"}" data-i="{i}" cx="{X(d["x"]):.1f}" cy="{Y(d["y"]):.1f}" r="{rad(d["v"]):.1f}"/>')
    for d in P:
        if d["hs"] in labels:
            dx, dy, anchor, *lines = labels[d["hs"]]
            c = ("on" if d["hs"] == "711319" and not wide else "e") if d["tests"] == 4 else "l"
            g.append(f'<text class="{c}" text-anchor="{anchor}">' + "".join(
                f'<tspan x="{X(d["x"]) + dx:.0f}" y="{Y(d["y"]) + dy + 20 * j:.0f}">{E(t)}</tspan>' for j, t in enumerate(lines)) + "</text>")
    return "".join(g) + "</svg>"


missed = lambda d: "" if d["tests"] == 4 else "Not complex" if not d["complex"] else "World demand fell" if not d["growing"] else "Many rivals"


def rows(ds, last=False):
    out = []
    for d in ds:
        b = lambda ok, t: f'<td class="n">{t if ok else "<b>" + t + "</b>"}</td>'
        out.append(f'<tr><th scope="row">{E(d["name"])}<span>HS {d["hs"][:4]}.{d["hs"][4:]}</span></th>' + (f"<td>{missed(d)}</td>" if last else "")
                   + f'<td class="n">{mio(d["v"])}</td><td class="n">{d["rank"]}</td><td class="n">{d["share"] * 100:.1f}%</td>'
                   + b(d["few"], str(d["n"])) + b(d["complex"], sg(d["x"], 2)) + b(d["growing"], pct(d["y"])) + "</tr>")
    return "\n".join(out)


def table(ds, caption, last=False):
    return (f'<div class="tw ed-tw" tabindex="0" role="region" aria-label="{caption}"><table class="tbl ed-t"><thead><tr><th scope="col">Product</th>' + ('<th scope="col">Test missed</th>' if last else "")
            + '<th class="n" scope="col">Exports, $ million a year</th><th class="n" scope="col">World rank</th><th class="n" scope="col">Share of world exports</th>'
              '<th class="n" scope="col">Countries that specialise</th><th class="n" scope="col">Complexity</th><th class="n" scope="col">World imports, 2022 to 2024</th></tr></thead>'
            + f"<tbody>\n{rows(ds, last)}\n</tbody></table></div>")


data = [[d["name"], mio(d["v"]), pct(d["y"]), sg(d["x"], 2), d["n"]] for d in P]
total = sum(d["v"] for d in edge) / 1e6
page = f'''<!-- title: Armenia’s Export Edge
description: The products Armenia makes that are complex, in growing world demand and made by few countries. Productica’s calculation from UN Comtrade data, 2022–2024.
css: tool -->
<section class="ph">
  {{{{art:edge}}}}
  <div class="in">
    <nav class="crumb" aria-label="Breadcrumb"><a href="{{{{root}}}}">Home</a> <span aria-hidden="true">›</span> <a href="{{{{root}}}}tools/">Tools</a> <span aria-hidden="true">›</span> <span aria-current="page">Armenia&rsquo;s Export Edge</span></nav>
    <h1>Armenia&rsquo;s Export Edge</h1>
    <p class="intro">A country competes best where it makes what few others can, in products the world wants more of. This indicator finds the goods where Armenia already holds that position, and those one step away from it.</p>
  </div>
</section>

<section class="sec">
  <div class="in">
    <div class="sh"><h2>Where Armenia&rsquo;s strong exports sit</h2></div>
    <div class="xp">
      <div class="xp-l">
        <p>Each circle is a product Armenia exports more of than its size in world trade would suggest. Its size shows the value of Armenia&rsquo;s exports. Products in the shaded corner are complex and in growing demand; violet circles are also made by 20 countries or fewer.</p>
        <div>
          <h3>{word(len(edge)).capitalize()} of {len(P)} products have an edge</h3>
          <ol class="ed-l" id="edl">
{"".join(f'            <li data-i="{P.index(d)}"><i>{NUM[d["hs"]]}</i><span>{E(d["name"])}</span><b>${mio(d["v"])}m</b></li>' + chr(10) for d in edge)}          </ol>
          <p class="src">Armenia&rsquo;s exports in an average year, {S["years"][0]} to {S["years"][-1]}: ${total:,.0f} million together.</p>
        </div>
      </div>
      <figure class="xp-r ed-fig">
        <div class="ch" id="edc">{chart("ed-w", 820, 640, 58, 6, 34, 66, 27, WIDE, True)}{chart("ed-m", 360, 560, 51, 4, 34, 62, 20, PHONE, False)}</div>
        <figcaption class="src">Source: Productica calculation from UN Comtrade, exports and imports of {S["n_countries_pci"]} countries, {len(P)} products. Complexity follows the method of the Atlas of Economic Complexity, at the 4-digit product level; 0 is the world average.</figcaption>
      </figure>
    </div>
  </div>
</section>

<section class="sec paper">
  <div class="in">
    <div class="sh"><h2>Products with an edge</h2><p>They pass all four tests.</p></div>
    {table(edge, "Products with an edge")}
  </div>
</section>

<section class="sec">
  <div class="in">
    <div class="sh"><h2>One test away</h2><p>They pass three of the four tests. The value that falls short is in bold.</p></div>
    {table(near, "Products one test away", True)}
    <p class="acts"><a class="btn-sq" href="armenia-export-edge.csv" download>Download all products (CSV)</a></p>
  </div>
</section>

<section class="sec paper">
  <div class="in two">
    <div class="sh"><h2>How we measure it</h2></div>
    <div class="two-b">
    <p>We look at every 6-digit product in world trade and keep those Armenia makes itself and sells abroad for at least $1 million a year. A product has an edge when it passes four tests.</p>
    <dl class="ed-dl">
      <dt>Armenia specialises in it</dt><dd>The product&rsquo;s share in Armenia&rsquo;s exports is larger than its share in world exports (revealed comparative advantage of 1 or more).</dd>
      <dt>It is complex</dt><dd>Its complexity index is above the world average. The index is high for goods made by few countries, and by countries that make many other complex goods. We compute it from the same trade data, with the method of Hidalgo and Hausmann used by the Atlas of Economic Complexity.</dd>
      <dt>World demand is growing</dt><dd>World imports of the product were higher in 2024 than in 2022, measured over the {S["n_balanced_importers"]} countries that reported both years. For products whose code started in 2022, such as heated tobacco sticks, only the countries that reported that product in both years are counted, so that countries starting to use the new code do not look like new demand.</dd>
      <dt>Few countries compete</dt><dd>No more than 20 countries specialise in it.</dd>
    </dl>
    <p>Goods that Armenia also imports in amounts of half its exports or more are treated as re-exports and left out, because most of their value is made elsewhere. This removes gold bullion, diamonds, phones, cars and television sets.</p>
    <p class="note">Source: UN Comtrade, annual trade by product (HS) of all reporting countries, 2022 to 2024, as reported by exporters. Countries with total exports under $1 billion are left out of the complexity calculation.</p>
    </div>
  </div>
</section>
<script>
(function(){{   // the name and values of the circle under the pointer
  var D={json.dumps(data, ensure_ascii=False, separators=(",", ":"))};
  var box=document.getElementById('edc'),list=document.getElementById('edl'),tip=document.createElement('div'),cur=null;tip.className='tip';box.appendChild(tip);
  function off(){{tip.style.display='none';box.querySelectorAll('.at').forEach(function(c){{c.classList.remove('at')}});cur=null}}
  function show(i){{
    if(i===cur)return;off();cur=i;var d=D[i],svg=[].filter.call(box.querySelectorAll('svg'),function(s){{return s.getClientRects().length}})[0],c=svg.querySelector('[data-i="'+i+'"]');
    c.classList.add('at');tip.innerHTML='<b></b>'+[['Armenia’s exports','$'+d[1]+' million a year'],['World imports, 2022 to 2024',d[2]],['Complexity',d[3]],['Countries that specialise',d[4]]].map(function(r){{return '<div><span>'+r[0]+'</span><span>'+r[1]+'</span></div>'}}).join('');
    tip.firstChild.textContent=d[0];tip.style.display='block';
    var b=box.getBoundingClientRect(),r=c.getBoundingClientRect(),x=r.left-b.left,y=r.top-b.top,w=tip.offsetWidth,h=tip.offsetHeight,l=x+r.width+12;
    if(l+w>b.width)l=x-w-12;if(l<0){{l=Math.max(0,Math.min(b.width-w,x+r.width/2-w/2));y=y>h+12?y-h-12:y+r.height+12}}else y=Math.max(0,Math.min(b.height-h,y+r.height/2-h/2));
    tip.style.left=l+'px';tip.style.top=y+'px'}}
  function at(e){{var best=null,bd=18;box.querySelectorAll('svg').forEach(function(s){{if(!s.getClientRects().length)return;s.querySelectorAll('[data-i]').forEach(function(c){{
    var r=c.getBoundingClientRect(),q=Math.hypot(e.clientX-r.left-r.width/2,e.clientY-r.top-r.height/2)-r.width/2;if(q<bd||(q<=0&&bd<=0&&r.width<best[1])){{bd=q;best=[+c.dataset.i,r.width]}}}})}});best?show(best[0]):off()}}
  box.addEventListener('pointermove',at);box.addEventListener('pointerdown',at);box.addEventListener('pointerleave',function(e){{if(e.pointerType==='mouse')off()}});
  document.addEventListener('pointerdown',function(e){{if(!box.contains(e.target)&&!list.contains(e.target))off()}});
  list.addEventListener('pointerover',function(e){{var l=e.target.closest('li');if(l)show(+l.dataset.i)}});list.addEventListener('pointerleave',off);
}})();
</script>
'''
open(PAGE, "w", encoding="utf-8").write(page)
print(f"{len(edge)} with an edge, {len(near)} one test away, {len(P)} on the chart")
