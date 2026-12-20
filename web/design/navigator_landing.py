"""Builds web/pages/tools/navigator/index.html: the Navigator landing on the Lowy Asia Power Index layout.

Inputs (made from the tool's built-in example run, see the thread notes): run.json, run2.json
(steps, shortlist values, where each country dropped out, a population-threshold sensitivity)
and map.json (world-atlas 110m countries projected with d3-geo Equal Earth). Paths are arguments.
"""
import json, sys, html
run, run2, mp, out = sys.argv[1:5]
R = json.load(open(run)); R2 = json.load(open(run2)); M = json.load(open(mp))
e = html.escape
steps, pool, exit_, sens = R["st"], R["pool"], R2["exit"], R2["sens"]
NAVY, BLUE, RED = "#00053D", "#0B5CFF", "#B1252E"

# ---- backdrop map: every market shaded by where it left the list, the shortlist in blue
fill = {"keep": BLUE}
for k in range(6):
    fill[f"cut{k}"] = "#C6D6F2"; fill[f"nd{k}"] = "#DDE6F4"
paths, labels = [], []
for c in M["out"]:
    st = exit_.get(c["a3"], "")
    f = fill.get(st, "#E6ECF6")
    paths.append(f'<path d="{c["d"]}" fill="{f}"/>')
    if st == "keep":
        nm = next(p["name"] for p in pool if p["name"].startswith(c["name"][:5]) or c["name"].startswith(p["name"][:5]))
        labels.append(f'<text x="{c["cx"]:.0f}" y="{c["cy"]-14:.0f}" text-anchor="middle">{e(nm)}</text>')
mapsvg = (f'<svg class="nvx-map" viewBox="0 0 {M["W"]} {M["H"]}" preserveAspectRatio="xMidYMid slice" aria-hidden="true">'
          f'<g stroke="#F3F8FF" stroke-width=".8">{"".join(paths)}</g><g class="nvx-ml">{"".join(labels)}</g></svg>')

# ---- Focus: the funnel in the tool's own shape (blue bands narrowing, count inside, criterion and red cut beside,
# alternating sides). Bands are clipped divs so the labels stay real text at full size.
n = len(steps)
def wid(k): return 1 - k * (1 - 0.3) / n
rows = []
for k, s_ in enumerate(steps):
    a_, b_ = wid(k), wid(k + 1)
    t = k / (n - 1); col = "#%02X%02X%02X" % tuple(round(x + (y - x) * t) for x, y in zip((74, 140, 240), (11, 46, 120)))
    clip = f"polygon({(1-a_)*50:.1f}% 0,{(1+a_)*50:.1f}% 0,{(1+b_)*50:.1f}% 100%,{(1-b_)*50:.1f}% 100%)"
    nm = s_["name"].replace(", overall score", "")
    lab = f'<span class="fu-r">−{s_["cut"]}</span> {e(nm)}'
    l, r = (lab, "") if k % 2 == 0 else ("", lab)
    rows.append(f'<div class="fu-l">{l}</div><div class="fu-b" style="background:{col};clip-path:{clip}">{s_["after"]}</div><div class="fu-rr">{r}</div>')
funsvg = ('<div class="nvx-c nvx-fun" role="img" aria-label="Six criteria take 217 markets down to 5">'
          '<p class="fu-t">217 markets</p><div class="fu-g">' + "".join(rows) + '</div><p class="fu-t fu-e">5 markets</p></div>')

# ---- Fit: the six criteria the example exporter's answers chose, each with its source
fit = "".join(f'<li><b>{e(s["name"].replace(", overall score",""))}</b><span>{e(s["src"])}</span></li>' for s in steps)
fitblk = f'<div class="nvx-c nvx-fit"><p class="nvx-cap">Chosen from 105 published indicators for the example exporter</p><ol>{fit}</ol></div>'

# ---- Defend: the shortlist and the published figure behind each criterion
short = ["Ownership %", "Services jobs %", "Population m", "AI index", "Stability", "Median age"]
th = "".join(f"<th>{e(h)}</th>" for h in short)
thr = "".join(f'<td>{"≥" if s["dir"]=="min" else "≤"} {e(s["thr"])}</td>' for s in steps)
rows = "".join("<tr><th>" + e(p["name"]) + "</th>" + "".join(f"<td>{e(v)}</td>" for v in p["vals"]) + "</tr>" for p in pool)
defblk = f'<div class="nvx-c nvx-def"><table><thead><tr><th></th>{th}</tr></thead><tbody><tr class="nvx-thr"><th>Threshold</th>{thr}</tr>{rows}</tbody></table></div>'

# ---- Test: markets on the shortlist as the population threshold moves, the other five held
cw, chh, pl, pb = 900, 520, 80, 90
xs = [i for i in range(len(sens))]
mx = max(v for _, v in sens) + 1
def X(i): return pl + i * (cw - pl - 20) / (len(sens) - 1)
def Y(v): return 20 + (chh - pb - 20) * (1 - v / mx)
g = []
for v in range(0, mx + 1):
    g.append(f'<line x1="{pl}" x2="{cw-20}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#DCE3EF"/><text class="tx-a" x="{pl-14}" y="{Y(v)+6:.1f}" text-anchor="end">{v}</text>')
pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, (_, v) in enumerate(sens))
g.append(f'<polyline points="{pts}" fill="none" stroke="{BLUE}" stroke-width="4"/>')
for i, (t, v) in enumerate(sens):
    cur = t == 10
    g.append(f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="{9 if cur else 6}" fill="{NAVY if cur else BLUE}"/>')
    g.append(f'<text class="tx-a" x="{X(i):.1f}" y="{chh-pb+32}" text-anchor="middle">{t}</text>')
ci = [t for t, _ in sens].index(10)
g.append(f'<text class="tx-k" x="{X(ci)+14:.1f}" y="{Y(5)-18:.1f}">10 million, as chosen: 5 markets</text>')
g.append(f'<text class="tx-a" x="{(pl+cw)/2}" y="{chh-4}" text-anchor="middle">Population threshold, millions</text>')
testsvg = f'<svg class="nvx-c" viewBox="0 0 {cw} {chh}" role="img" aria-label="Markets on the shortlist as the population threshold moves">{"".join(g)}</svg>'

logo = '<svg class="mk" viewBox="0 0 60 60" aria-hidden="true"><path class="mk-r" d="M50.57,18.64 A24,24 0 1 1 28.95,7.02" fill="none" stroke-width="5.5"/><path class="mk-w" d="M30.74,29.58 L32.41,2.28 A27.35,27.35 0 0 1 52.14,12.56 Z"/></svg>'
def sec(i, inner, cls=""):
    nxt = f'<a class="nvx-next" href="#s{i+1}" aria-label="Next screen"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2"/></svg></a>' if i < 4 else ""
    return f'<section class="nvx-s{cls}" id="s{i}"><div class="nvx-in">{inner}</div>{nxt}</section>\n'
start = '<a class="zb" href="{{root}}tools/navigator/start/">Start the Navigator</a>'
page = f'''<!-- title: Go-to-Market Navigator
description: An interactive market screening tool that helps businesses identify countries suited to their products, services and business models using publicly available data. -->
<div class="nvx">
<header class="nvx-hd"><a class="nvx-logo" href="{{{{root}}}}">{logo}<span>Productica</span></a>{start}</header>
<div class="nvx-bg">{mapsvg}</div>
''' + sec(1, f'''<div class="nvx-t"><p class="nvx-org">Productica</p><h1>Go-to-Market Navigator</h1>
<p class="nvx-lead">Making market intelligence accessible to businesses of all sizes.</p>
<p>An interactive market screening tool that helps businesses identify countries suited to their products, services and business models using publicly available data.</p>
<p class="nvx-act">{start} <a class="zb zb-2" href="#s2">Why it matters</a></p></div>''', " nvx-open") + sec(2, '''<div class="nvx-t"><h2><span class="nvx-n">1</span>Why it matters</h2>
<p>Identifying suitable international markets requires analysing economic, regulatory and commercial conditions across countries. Many businesses lack the resources to conduct such research.</p>
<p>Productica addresses part of this information gap by making economic intelligence more accessible to businesses.</p></div>''') + sec(3, '''<div class="nvx-t"><h2><span class="nvx-n">2</span>What it does</h2>
<p>The Navigator translates business requirements into measurable market selection criteria and generates a shortlist of countries that meet them.</p></div><figure class="nvx-fig"><figcaption>The shortlisting funnel, from an example run</figcaption><img src="{{root}}assets/navigator/funnel.jpg" width="1600" height="1029" alt="The Navigator's funnel: six criteria applied in turn narrow 217 markets to 5"></figure>''') + sec(4, f'''<div class="nvx-t"><h2><span class="nvx-n">3</span>What it helps with</h2><ul class="nvx-ul">
<li>Identifying potential markets for new products and services.</li><li>Exploring export and international expansion opportunities.</li><li>Narrowing the scope of further market research.</li><li>Making market selection more systematic and evidence-based.</li></ul>
<p class="nvx-act">{start} <a class="zb zb-2" href="mailto:{{{{email}}}}?subject=Go-to-Market%20Navigator">Write to {{{{short}}}}</a></p></div><figure class="nvx-fig"><figcaption>Setting how selective each criterion should be</figcaption><img src="{{{{root}}}}assets/navigator/step3.jpg" width="1400" height="964" alt="The Navigator's threshold screen, with a slider and the distribution across countries for each criterion"></figure>''') + '''<nav class="nvx-dots" aria-label="Sections"><a href="#s1" aria-label="Go-to-Market Navigator" class="on"></a><a href="#s2" aria-label="Why it matters"></a><a href="#s3" aria-label="What it does"></a><a href="#s4" aria-label="What it helps with"></a></nav>
<script>(function(){var d=document.querySelectorAll('.nvx-dots a');if(!('IntersectionObserver' in window))return;var o=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){document.querySelector('.nvx').setAttribute('data-slide',e.target.id);d.forEach(function(a){a.classList.toggle('on',a.getAttribute('href')==='#'+e.target.id)})}})},{threshold:.55});document.querySelectorAll('.nvx-s').forEach(function(s){o.observe(s)})})();</script>
</div>
'''
open(out, "w").write(page)
