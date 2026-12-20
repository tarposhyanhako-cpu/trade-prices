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
    return f'<section class="nvx-s{cls}" id="s{i}"><div class="nvx-in">{inner}</div></section>\n'
start = '<a class="zb" href="{{root}}tools/navigator/start/">Start the Navigator</a>'
page = f'''<!-- title: Go-to-Market Navigator
description: A free Productica tool that narrows 217 countries to the export markets worth a closer look, using published figures you can check. -->
<div class="nvx">
<header class="nvx-hd"><a class="nvx-logo" href="{{{{root}}}}">{logo}<span>Productica</span></a>{start}</header>
<div class="nvx-bg">{mapsvg}</div>
''' + sec(1, f'''<div class="nvx-t"><p class="nvx-org">Productica</p><h1>Go-to-Market Navigator</h1>
<p>Narrow 217 countries to the few export markets worth your team&rsquo;s time, and see the published figures that put each one in or out.</p>
<p class="nvx-act">{start} <a class="zb zb-2" href="#s2">What it does for your team</a></p></div>''', " nvx-open") \
 + sec(2, f'<div class="nvx-t"><h2>Focus</h2><p>Put your market-entry budget into a short list of countries, not a long one. In this example, six criteria take 217 markets down to 5.</p></div>{funsvg}') \
 + sec(3, f'<div class="nvx-t"><h2>Fit</h2><p>Your answers about what you sell and who buys it choose the criteria, so the list fits your business.</p></div>{fitblk}') \
 + sec(4, f'<div class="nvx-t"><h2>Defend</h2><p>Every market is in or out on a published figure you can show your board, not on a hidden score.</p></div>{defblk}') \
 + sec(5, f'<div class="nvx-t"><h2>Test</h2><p>Move a threshold and see at once which markets drop out. Here, the population threshold moves while the other five criteria stay as chosen.</p></div>{testsvg}') \
 + sec(6, f'''<div class="nvx-t"><h2>Act</h2><p>Take the shortlist and its figures to Excel for your plan. Free to use, no sign-up, and your answers never leave your browser.</p>
<p class="nvx-act">{start} <a class="zb zb-2" href="mailto:{{{{email}}}}?subject=Go-to-Market%20Navigator">Write to {{{{short}}}}</a></p>
<p class="nvx-src">Built on published data from the World Bank, IMF, ILO, United Nations, OECD, World Economic Forum and Numbeo. Numbeo figures are used with its permission. Map: Natural Earth.</p></div>''', " nvx-open") + '''<nav class="nvx-dots" aria-label="Sections"><a href="#s1" aria-label="Start"></a><a href="#s2" aria-label="Focus"></a><a href="#s3" aria-label="Fit"></a><a href="#s4" aria-label="Defend"></a><a href="#s5" aria-label="Test"></a><a href="#s6" aria-label="Act"></a></nav>
</div>
<script>
(function(){var d=document.querySelectorAll('.nvx-dots a');if(!('IntersectionObserver' in window)||!d.length)return;
var io=new IntersectionObserver(function(es){es.forEach(function(x){if(x.isIntersecting){d.forEach(function(a){a.classList.toggle('on',a.getAttribute('href')==='#'+x.target.id)})}})},{threshold:.55});
document.querySelectorAll('.nvx-s').forEach(function(s){io.observe(s)});})();
</script>
'''
open(out, "w").write(page)
