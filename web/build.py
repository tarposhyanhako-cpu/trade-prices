"""Build the institute website into site/, around the tools.

Run from the repository root, AFTER every tool step and right before the
publish step:   python3 web/build.py

What it does
1. Moves the trade prices tool from the site root to site/trade/ (a copy of
   site/index.html with <base href="../"> so it still reads site/data and
   site/vendor). site/index.html stays the trade tool's source file in git,
   so R/build.R and R/check.R need no change. Every tool page also gets a
   thin bar at the top that links back to the institute site.
2. Writes the institute pages (web/pages/**) into site/, with the shared
   header (with the Tools menu) and footer, and the name from web/config.json.
   Charts, figures and the list of data releases are computed here from the
   checked data in the repository (data/qc/last_good.json,
   data/productivity/productivity.csv, data/city/published/). If some data is
   missing, the blocks that need it are left out.
3. Copies web/assets/ to site/assets/ and puts a version made from the content
   on the address of every style, script and picture (site.css?v=1a2b3c4d).
   Also writes what search engines and AI assistants read: sitemap.xml,
   robots.txt, llms.txt, canonical links, link previews and structured data.
4. Checks the result and stops with an error if something is missing, so a
   broken site is never published (the live site then stays as it was).

Tools that a run did not build (for example city prices before its first
checked month) are left out of the Tools menu automatically.
"""
import csv, datetime, hashlib, html, json, os, re, shutil, sys, urllib.parse

ROOT = os.getcwd()
WEB = os.path.join(ROOT, "web")
SITE = os.path.join(ROOT, "site")
DATA = os.path.join(ROOT, "data")
CFG = json.load(open(os.path.join(WEB, "config.json"), encoding="utf-8"))
E = html.escape
# Names, all from web/config.json. "name" is the short name people say (Productica); "descriptor" is the line
# under it in the logo. "short" is used in phrases such as "Support ..."; left empty, the site says "the Institute".
NAME = CFG["name"]
DESC = CFG.get("descriptor", "").strip()
FULL = f"{NAME}, {DESC}" if DESC else NAME
ABBR = CFG.get("short", "").strip()
SHORT = ABBR or "the Institute"                                   # Support ...
ADJ = ABBR or "Institute"                                         # ... chart, ... home
# ... productivity dataset: "the ITP" for letters, "Productica's" for a name
OWN = (f"the {ABBR}" if ABBR.isupper() else f"{ABBR}'s") if ABBR else "the Institute's"
# Public address, for canonical links, the sitemap, robots.txt, llms.txt and structured data (search engines and AI assistants).
SITE_URL = CFG.get("url", "https://productica.org/").rstrip("/") + "/"
MONTHS = "January February March April May June July August September October November December".split()


def fail(msg):
    print("web/build.py: " + msg, file=sys.stderr)
    sys.exit(1)


def note(msg):
    print("web/build.py: " + msg)


# ---------- 1. trade tool to site/trade/ ----------
src = os.path.join(SITE, "index.html")
if not os.path.exists(src):
    fail("site/index.html (the trade prices tool) is missing.")
trade = open(src, encoding="utf-8").read()
if 'name="x-site-page"' in trade:
    fail("site/index.html is already the institute home page; run this script on a fresh build only.")
if trade.count("<head>") != 1:
    fail("site/index.html: expected exactly one <head> tag.")
trade = trade.replace("<head>", '<head>\n<base href="../">', 1)


# Motion (motion.css, motion.js): 'flow' = the visitor has not switched motion off. The rest is the arriving half of a page change:
# it runs before the first paint, so it stands in the head. .vt-back: Back was pressed. .vt-pic / .vt-shot: a card's picture came along.
FLOW_JS = ("<script>(function(){var h=document.documentElement,c=h.classList;if(matchMedia('(prefers-reduced-motion:reduce)').matches)return;c.add('flow');"
           "addEventListener('pagereveal',function(e){var t=e.viewTransition,n=window.navigation,a=n&&n.activation;if(!t)return;c.remove('fv');c.add('vt');"
           "var back=a&&a.navigationType==='traverse'&&a.from&&a.entry.index<a.from.index,p=back?null:document.querySelector('.ph-art');"
           "if(back)c.add('vt-back');if(p)p.style.viewTransitionName='pq-pic';"
           "t.ready.then(function(){document.getAnimations().forEach(function(m){var s=m.effect&&m.effect.pseudoElement||'';"
           "if(s==='::view-transition-old(pq-pic)')c.add('vt-pic');if(s==='::view-transition-old(pq-shot)')c.add('vt-shot')})}).catch(function(){});"
           "t.finished.then(function(){c.remove('vt','vt-back','vt-pic','vt-shot');if(p)p.style.viewTransitionName=''})})})()</script>\n")


# Pages open at once: while the pointer rests on a link, Chrome and Edge build that page in the background, pictures included.
# Files to download are left out. The page before a tool builds the tool at once: its Open button is the next step. Other browsers and the pages of the menu: web/assets/fast.js.
FAST = ('<script type="speculationrules">' + json.dumps({"prerender": [{"eagerness": "moderate", "where": {"and": [
    {"href_matches": "/*"}, {"not": {"href_matches": "/*.*"}}, {"not": {"selector_matches": "[download]"}}]}},
    {"eagerness": "immediate", "where": {"selector_matches": "main>:first-child a.zb[target]"}}]}, separators=(",", ":")) + "</script>\n")


def fast(root):
    return FAST + f'<script src="{root}assets/fast.js" defer></script>\n'


def shadow(root, inner, extra=""):
    """A piece of the site (header or footer) inside a tool page. It sits in a shadow root, so the site's CSS and the
    tool's CSS do not touch each other. Its colours and sizes are the first :root block of site.css."""
    css = open(os.path.join(WEB, "assets", "site.css"), encoding="utf-8").read()
    host_vars = re.search(r":root\s*\{[^}]*\}", css).group(0).replace(":root", ":host", 1)
    # The page's own font size does not reach in, and what site.css gives the body is set on the host.
    base = ":host{display:block;font:400 18px/1.6 var(--sans);color:var(--ink);-webkit-font-smoothing:antialiased}"
    return (f'<template shadowrootmode="open"><link rel="stylesheet" href="{root}assets/site.css">'
            f'<style>{host_vars}{base}{extra}</style><div class="js">{inner}</div></template>')


def icons(root):
    """The browser tab and phone icons, the same on every page."""
    return (f'<link rel="icon" href="{root}assets/icon.svg" type="image/svg+xml">\n<link rel="icon" href="{root}assets/icon-48.png" sizes="48x48" type="image/png">\n'
            f'<link rel="apple-touch-icon" href="{root}assets/icon-180.png">\n')


def with_bar(page, root, home, here="tools/", after="", menu=True):
    """Put the site header on top of a tool page and the site footer under it.
    menu=False leaves the logo only. A tool page that uses site.css (productivity, rates, trade) gets them as they are on every other page. A tool with
    its own CSS (the Navigator) gets them in shadow roots."""
    if 'rel="icon"' not in page:
        page = page.replace("</head>", icons(root) + "</head>", 1)
    if "assets/site.css" in page:
        if '<header class="hd"' in page:
            return page
        out, n = re.subn(r"<body[^>]*>", lambda m: m.group(0) + "\n" + f'<div lang="en">{header(root, here, menu)}</div>', page, count=1)
        if n != 1 or "</body>" not in out:
            fail("a tool page has no place to put the site header or footer in.")
        early = "".join(f'<link rel="preload" href="{root}assets/fonts/{f}.woff2" as="font" type="font/woff2" crossorigin>\n' for f in ("inter-latin-wght-normal", "newsreader-display-latin"))
        if '<html lang="hy"' in page:   # opens in Armenian unless the address says ?lang=en
            early += ('<script>if(!/[?&]lang=en/.test(location.search))["noto-sans-armenian-wght","noto-serif-armenian-wght"].forEach(function(f){var l=document.createElement("link");'
                      f'l.rel="preload";l.as="font";l.type="font/woff2";l.crossOrigin="";l.href="{root}assets/fonts/"+f+".woff2";document.head.appendChild(l)}})</script>\n')
        out = out.replace('<link rel="stylesheet"', early + '<link rel="stylesheet"', 1)
        out = out.replace("</head>", f'<link rel="stylesheet" href="{root}assets/motion.css">\n<script>document.documentElement.classList.add("js")</script>\n{FLOW_JS}'
                          f'<script src="{root}assets/site.js" defer></script>\n<script src="{root}assets/motion.js" defer></script>\n{fast(root)}</head>', 1)
        i = out.rindex("</main>")
        return out[:i] + after + "</main>" + f'\n<div lang="en">{footer(root)}</div>' + out[i + len("</main>"):]
    if 'id="pq-hd"' in page:
        return page
    bar = (f'<div id="pq-hd" lang="en">'
           + shadow(root, header(root, here, menu), ":host{position:relative;z-index:100}.hd{position:relative;background:var(--navy)}.hd-small>.in{height:var(--hh)}")
           + f'</div><script src="{root}assets/site.js" defer></script>')
    spot = r'<div class="dark">' if '<div class="dark">' in page else r"<body[^>]*>"
    out, n = re.subn(spot, lambda m: m.group(0) + "\n" + bar, page, count=1)
    if n != 1 or "</body>" not in out:
        fail("a tool page has no place to put the site header or footer in.")
    out = out.replace("</head>", f'<link rel="stylesheet" href="{root}assets/fonts.css">\n{fast(root)}</head>', 1)
    foot = f'<div id="pq-ft" lang="en">{shadow(root, footer(root))}</div>\n</body>'
    i = out.rindex("</body>")
    return out[:i] + foot + out[i + len("</body>"):]


os.makedirs(os.path.join(SITE, "trade"), exist_ok=True)
# Go-to-Market Navigator (formerly MyMarket): one static page, kept in web/navigator/. Since 20 Dec 2026 the tool opens at
# tools/navigator/start/; tools/navigator/ is its landing page (web/pages/tools/navigator/, "page": true in web/config.json).
NAV_TOOL = os.path.join(SITE, "tools", "navigator", "start", "index.html")
if os.path.exists(os.path.join(WEB, "navigator", "index.html")):
    os.makedirs(os.path.dirname(NAV_TOOL), exist_ok=True)
    nav = open(os.path.join(WEB, "navigator", "index.html"), encoding="utf-8").read().replace('href="../../assets/', 'href="../../../assets/').replace("url(../../assets/", "url(../../../assets/")
    open(NAV_TOOL, "w", encoding="utf-8").write(nav)
open(os.path.join(SITE, "trade", "index.html"), "w", encoding="utf-8").write(trade)

tools = [t for t in CFG["tools"] if t.get("page") or os.path.exists(os.path.join(SITE, t["href"], "index.html"))]
# "page": true = a tool that is an institute page (web/pages/<href>), built below with the site header already in it.
left_out = [t["label"] for t in CFG["tools"] if t not in tools]
if left_out:
    note("not built in this run, left out of the Tools menu: " + ", ".join(left_out))
has = {t["href"] for t in tools}
# Jigyar, 14 Dec 2026: only Export and import prices is a tool. Productivity and dram rates are datasets: they sit under Data,
# not in the Tools menu, the Tools page or the footer's Tools list ("kind": "dataset" in web/config.json).
menu_tools = [t for t in tools if t.get("kind", "tool") == "tool"]

def tool_url(root, t):
    """The institute pages are in English, so their links open the tools in English.
    A tool with a "landing" page in web/config.json opens there first."""
    if t.get("landing"):
        return f'{root}{t["landing"]}'
    return f'{root}{t["href"]}' if t.get("page") else f'{root}{t["href"]}?lang=en'


# ---------- data (never stops the site) ----------
def fmt_date(s):
    try:
        d = datetime.date.fromisoformat(s[:10])
        return f"{d.day} {MONTHS[d.month - 1]} {d.year}"
    except Exception:
        return ""


def fmt_month(ym):  # "202608" or "2026-08"
    ym = ym.replace("-", "")
    return f"{MONTHS[int(ym[4:6]) - 1]} {ym[:4]}"


def load_trade():
    try:
        q = json.load(open(os.path.join(DATA, "qc", "last_good.json"), encoding="utf-8"))
        months = sorted(q["months"])
        day = json.load(open(os.path.join(DATA, "qc", "data_date.json"), encoding="utf-8"))["updated"]   # the day the data last changed
        return {"updated": day, "latest": q["latest"], "first": q["first"], "n": q["n_products"],
                "x": [(m, q["months"][m]["X"] / 1e6) for m in months if q["months"][m].get("X")],
                "m": [(m, q["months"][m]["M"] / 1e6) for m in months if q["months"][m].get("M")]}
    except Exception as e:
        note("trade figures skipped: " + str(e))
        return None


def load_prod():
    p = os.path.join(DATA, "productivity", "productivity.csv")
    try:
        rows = list(csv.DictReader(open(p, encoding="utf-8")))
        names = {r["iso3"]: r["country"] for r in rows}

        def series(iso, var):
            return {int(r["year"]): float(r["value"]) for r in rows
                    if r["iso3"] == iso and r["variable"] == var and r["value"] not in ("", "NA")}
        ph = {c: series(c, "gdp_per_hour_ppp") for c in ("ARM", "USA", "GEO", "POL", "TUR")}
        yrs = sorted(y for y in ph["ARM"] if y in ph["USA"])
        if len(yrs) < 5:
            return None
        return {"ph": ph, "names": names, "ratio": [(y, 100 * ph["ARM"][y] / ph["USA"][y]) for y in yrs],
                "countries": len(names), "first": min(int(r["year"]) for r in rows), "last": max(int(r["year"]) for r in rows)}
    except Exception as e:
        note("productivity figures skipped: " + str(e))
        return None


def load_city():
    p = os.path.join(DATA, "city", "published")
    try:
        meta = json.load(open(os.path.join(p, "meta.json"), encoding="utf-8"))
        cities = {c[0]: c[1] for c in json.load(open(os.path.join(p, "cities.json"), encoding="utf-8"))}
        item = meta["default_item"]
        vals = json.load(open(os.path.join(p, "p", item + ".json"), encoding="utf-8"))
        label = next(i["en"] for i in meta["items"] if i["id"] == item)
        pts = sorted((v[0], int(k)) for k, v in vals.items() if v and v[0])
        return {"updated": meta["built"], "month": meta["month"], "n": len(cities), "home": meta["home"], "items": len(meta["items"]),
                "cities": cities, "label": label, "pts": pts}
    except Exception as e:
        note("city figures skipped: " + str(e))
        return None


def load_rates():
    p = os.path.join(SITE, "rates", "data", "rates.json")   # written by R/rates_build.R in this run
    try:
        r = json.load(open(p, encoding="utf-8"))
        usd = {k.split("|")[0]: {row[0]: row[2] for row in v} for k, v in r["m"].items() if k.endswith("|USD")}
        return {"updated": r["updated"], "first": r["first"], "last": r["last"], "days": r["days"], "usd": usd}
    except Exception as e:
        note("rates figures skipped: " + str(e))
        return None


TR = load_trade() if "trade/" in has else None
PF = load_prod() if "productivity/" in has else None
CT = load_city() if "city/" in has else None
RT = load_rates() if "rates/" in has else None

# ---------- charts (flat SVG) ----------
INK, MUTE, RULE, RED, BLUE, GREY = "#161616", "#161616", "#D5D9E6", "#8A2BE2", "#161616", "#A4A4A8"


def nice_top(v, step):
    return (int(v / step) + 1) * step


def line_chart(series, w, h, ymax, ystep, yfmt, xlabels, end_labels=True, pad_r=None, label="", cls=""):
    """series: list of (label, colour, width, [y values]) all of equal length."""
    L, R, T, B = 52, (pad_r if pad_r is not None else 84), 10, 26
    n = len(series[0][3])
    x = lambda i: L + (w - L - R) * i / (n - 1)
    y = lambda v: T + (h - T - B) * (1 - v / ymax)
    out = [f'<svg viewBox="0 0 {w} {h}" class="ch{" " + cls if cls else ""}" role="img" aria-label="{E(label)}">']
    for g in range(0, int(ymax) + 1, ystep):
        out.append(f'<line x1="{L}" x2="{w - R + 4}" y1="{y(g):.1f}" y2="{y(g):.1f}" stroke="{RULE}" stroke-width="{1.2 if g == 0 else 0.8}"/>'
                   f'<text x="{L - 8}" y="{y(g) + 4:.1f}" class="t-ax" text-anchor="end">{yfmt(g)}</text>')
    for i, lab in xlabels:
        out.append(f'<text x="{x(i):.1f}" y="{h - 6}" class="t-ax" text-anchor="{"start" if i == 0 else "end" if i == n - 1 else "middle"}">{lab}</text>')
    for lab, col, sw, vals in series:
        pts = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(vals) if v is not None)
        out.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linejoin="round"/>')
        if end_labels:
            last = max(i for i, v in enumerate(vals) if v is not None)
            out.append(f'<text x="{x(last) + 6:.1f}" y="{y(vals[last]) + 4:.1f}" class="t-lab" fill="{col}">{E(lab)}</text>')
    out.append("</svg>")
    return "".join(out)


def chart_ratio(w=640, h=300, cls=""):
    d = PF["ratio"]
    top = nice_top(max(v for _, v in d), 10)
    (y0, v0), (y1, v1) = d[0], d[-1]
    label = (f"Line chart of Armenia's output per hour worked as a share of the United States level: "
             f"{v0:.0f}% in {y0} and {v1:.0f}% in {y1}.")
    svg = line_chart([("Armenia", RED, 2.6, [v for _, v in d])], w, h, top, 10, lambda g: f"{g}%",
                     [(0, y0), (len(d) - 1, y1)], end_labels=False, pad_r=20, label=label, cls=cls)
    cy = 10 + (h - 36) * (1 - v1 / top)
    return svg.replace("</svg>", f'<circle cx="{w - 20:.1f}" cy="{cy:.1f}" r="4" fill="{RED}"/>'
                       f'<text x="{w - 26:.1f}" y="{cy - 10:.1f}" class="t-lab" fill="{RED}" text-anchor="end">{v1:.0f}%</text></svg>')


def chart_prod_thumb():
    ph, nm = PF["ph"], PF["names"]
    yrs = [y for y in range(2000, PF["last"] + 1) if y in ph["ARM"]]
    if len(yrs) < 5:
        return ""
    cs = [("ARM", RED, 2.4), ("POL", BLUE, 1.6), ("TUR", GREY, 1.4), ("GEO", "#7D7D81", 1.4)]
    top = nice_top(max(ph[c].get(y, 0) for c, _, _ in cs for y in yrs), 20)
    return line_chart([(nm.get(c, c), col, sw, [ph[c].get(y) for y in yrs]) for c, col, sw in cs],
                      400, 230, top, 20, lambda g: f"${g}", [(0, yrs[0]), (len(yrs) - 1, yrs[-1])])


def chart_trade(w=400, h=230, months=48):
    x, m = dict(TR["x"]), dict(TR["m"])
    ks = sorted(set(x) & set(m))[-months:]
    top = nice_top(max(max(x[k], m[k]) for k in ks), 500)
    return line_chart([("Imports", BLUE, 1.8, [m[k] for k in ks]), ("Exports", RED, 1.8, [x[k] for k in ks])],
                      w, h, top, 500, lambda g: f"${g:,}m", [(0, fmt_month(ks[0])[:3] + " " + ks[0][:4]), (len(ks) - 1, fmt_month(ks[-1])[:3] + " " + ks[-1][:4])])


def chart_trade_years(w=400, h=230):
    x, m = dict(TR["x"]), dict(TR["m"])
    yrs = sorted({k[:4] for k in x if sum(1 for q in x if q[:4] == k[:4]) == 12 and sum(1 for q in m if q[:4] == k[:4]) == 12})
    if len(yrs) < 3:
        return ""
    X = [sum(v for k, v in x.items() if k[:4] == y) / 1000 for y in yrs]
    M = [sum(v for k, v in m.items() if k[:4] == y) / 1000 for y in yrs]
    top = nice_top(max(M + X), 5)
    L, T, B = 40, 10, 26
    y_ = lambda v: T + (h - T - B) * (1 - v / top)
    gw = (w - L) / len(yrs)
    label = (f"Bar chart of Armenia's exports and imports of goods by year, {yrs[0]} to {yrs[-1]}. "
             f"In {yrs[-1]} exports were ${X[-1]:.1f} billion and imports ${M[-1]:.1f} billion.")
    out = [f'<svg viewBox="0 0 {w} {h}" class="ch" role="img" aria-label="{E(label)}">']
    for g in range(0, int(top) + 1, 5):
        out.append(f'<line x1="{L}" x2="{w}" y1="{y_(g):.1f}" y2="{y_(g):.1f}" stroke="{RULE}" stroke-width="{1.2 if g == 0 else 0.8}"/>'
                   f'<text x="{L - 8}" y="{y_(g) + 4:.1f}" class="t-ax" text-anchor="end">${g}bn</text>')
    for i, yr in enumerate(yrs):
        x0 = L + i * gw + gw * .14
        bw = gw * .34
        out.append(f'<rect x="{x0:.1f}" y="{y_(X[i]):.1f}" width="{bw:.1f}" height="{y_(0) - y_(X[i]):.1f}" fill="{RED}"/>'
                   f'<rect x="{x0 + bw:.1f}" y="{y_(M[i]):.1f}" width="{bw:.1f}" height="{y_(0) - y_(M[i]):.1f}" fill="{BLUE}"/>')
        if i % 2 == 0 or i == len(yrs) - 1:
            out.append(f'<text x="{x0 + bw:.1f}" y="{h - 6}" class="t-ax" text-anchor="middle">{yr}</text>')
    out.append("</svg>")
    return "".join(out)


def chart_city(w=400, h=230):
    pts, home, cities = CT["pts"], CT["home"], CT["cities"]
    others = [p for p in pts if p[1] != home]
    pick = sorted({others[round(i * (len(others) - 1) / 6)] for i in range(7)} | {p for p in pts if p[1] == home})
    top = max(v for v, _ in pick)
    bh = (h - 10) / len(pick)
    out = [f'<svg viewBox="0 0 {w} {h}" class="ch" aria-hidden="true">']
    for i, (v, c) in enumerate(pick):
        yy = 4 + i * bh
        col = RED if c == home else "#C3C3C7"
        bw = (w - 190) * v / top
        out.append(f'<text x="0" y="{yy + bh * .62:.1f}" class="t-lab" fill="{INK if c == home else MUTE}"{" font-weight=\"700\"" if c == home else ""}>{E(cities[c])}</text>'
                   f'<rect x="92" y="{yy + bh * .18:.1f}" width="{bw:.1f}" height="{bh * .64:.1f}" fill="{col}"/>'
                   f'<text x="{96 + bw:.1f}" y="{yy + bh * .62:.1f}" class="t-ax">{v / 1000:,.0f}k</text>')
    out.append("</svg>")
    return "".join(out)


def chart_rates(w=400, h=230):
    """US dollar sell rate at banks (cash), monthly."""
    u = RT["usd"]
    months = sorted(set(u.get("bank_cash", {})) | set(u.get("point_cash", {})))
    if len(months) < 24:
        return ""
    y0, y1 = int(months[0][:4]), int(months[-1][:4])
    grid = [f"{y}-{m:02d}" for y in range(y0, y1 + 1) for m in range(1, 13) if months[0] <= f"{y}-{m:02d}" <= months[-1]]
    if "bank_cash" not in u:
        return ""
    vals = [u["bank_cash"].get(m) for m in grid]
    base = int(min(v for v in vals if v is not None) / 50) * 50   # the axis starts near the lowest rate, not at 0
    top = nice_top(max(v for v in vals if v is not None) - base, 50)
    return line_chart([("Banks", RED, 2.0, [None if v is None else v - base for v in vals])],
                      w, h, top, 50, lambda g: f"{g + base}", [(0, y0), (len(grid) - 1, y1)], end_labels=False, pad_r=20)


# ---------- shared parts ----------
def wordmark(cls=""):
    # The logo: an open ring with a separate blue wedge in the gap (Jigyar's image, 15 Dec 2026). Colours come from the CSS.
    mark = MARK
    if DESC:   # name on the first line, what it is on the second
        return (f'<a class="logo {cls}" href="{{root}}">{mark}<span class="wm wm2"><span class="wm-n">{E(NAME)}</span>'
                f'<span class="wm-d">{E(DESC)}</span></span></a>')
    if NAME.lower().startswith("institute for "):
        return f'<a class="logo {cls}" href="{{root}}">{mark}<span class="wm"><span>{E(NAME[:13])}</span><span>{E(NAME[14:])}</span></span></a>'
    return f'<a class="logo {cls}" href="{{root}}">{mark}<span class="wm"><span>{E(NAME)}</span></span></a>'


MARK = ('<svg class="mk" viewBox="0 0 60 60" aria-hidden="true"><path class="mk-r" d="M50.57,18.64 A24,24 0 1 1 28.95,7.02" fill="none" stroke-width="5.5"/>'
        '<path class="mk-w" d="M30.74,29.58 L32.41,2.28 A27.35,27.35 0 0 1 52.14,12.56 Z"/></svg>')


def art_band(root, name):
    """The picture of a page's title band: one wide scene with the page's object on the right. Phones get the square-cut version.
    All of them come from web/art-src (one landscape, one light, one colour ramp)."""
    a = f"{root}assets/art/{name}"
    return (f'<picture class="ph-art"><source media="(max-width:620px)" srcset="{a}-tile-1200.webp" width="1200" height="900">'
            f'<img src="{a}-band-1920.webp" srcset="{a}-band-1920.webp 1920w, {a}-band-2880.webp 2880w" sizes="1920px" '
            f'width="2880" height="840" alt="" fetchpriority="high"></picture>')


# ---------- the page of a report: what it finds, then Download, Cite and Share ----------
# A new report: its PDF (and SLUG-data.zip) in web/pages/reports/, an entry in web/reports.json, and a page
# web/pages/reports/SLUG/index.html that holds the title, the description and {{report:SLUG}}. The rest is made here.
REPORTS = json.load(open(os.path.join(WEB, "reports.json"), encoding="utf-8"))


def report_url(r):
    return f"{SITE_URL}reports/{r['slug']}/"


def report_page(root, slug):
    r = next((r for r in REPORTS if r["slug"] == slug), None)
    if not r:
        fail(f"web/reports.json has no report {slug}.")
    beside = lambda end: os.path.exists(os.path.join(WEB, "pages", "reports", slug + end))
    if not beside(".pdf"):
        fail(f"web/pages/reports/{slug}.pdf is missing.")
    t, url, pdf = E(r["title"]), report_url(r), f"{root}reports/{slug}.pdf"
    q = lambda s: urllib.parse.quote(s, safe="")
    u, tt = q(url), q(r["title"])
    places = [("LinkedIn", f"https://www.linkedin.com/sharing/share-offsite/?url={u}"), ("Facebook", f"https://www.facebook.com/sharer/sharer.php?u={u}"),
              ("X", f"https://x.com/intent/post?text={tt}&url={u}"), ("WhatsApp", f"https://wa.me/?text={tt}%20{u}"),
              ("Telegram", f"https://t.me/share/url?url={u}&text={tt}"), ("Gmail", f"https://mail.google.com/mail/?view=cm&fs=1&su={tt}&body={u}")]
    to = "".join(f'<a class="zb zb-2" href="{E(h)}" target="_blank" rel="noopener noreferrer">{n}</a>' for n, h in places)
    y, m, _ = r["date"].split("-")
    brk = url.replace("://", "\0").replace("/", "/<wbr>").replace("\0", "://")   # a long address breaks after a slash
    data = f'<a class="zb zb-2" href="{root}reports/{slug}-data.zip" download="productica-{slug}-data.zip">Data and code</a>' if beside("-data.zip") else ""
    top = lambda i, h: (f'<div class="win-t"><h2 id="{i}-h">{h}</h2><form method="dialog"><button class="zb zb-2">Close</button></form></div>')
    return (
        f'<section class="ph">\n  {art_band(root, "report")}\n  <div class="in">'
        f'<nav class="crumb" aria-label="Breadcrumb"><a href="{root}">Home</a> <span aria-hidden="true">›</span> <a href="{root}reports/">Reports</a></nav>'
        f'<h1>{t}</h1><p class="intro">{E(r["lead"])}</p>'
        f'<p class="acts"><a class="zb" href="{pdf}" download="productica-{slug}.pdf">Download</a>'
        '<button type="button" class="zb zb-2" data-win="win-cite" aria-haspopup="dialog">Cite</button>'
        f'<button type="button" class="zb zb-2" data-win="win-send" data-title="{t}" data-url="{url}" aria-haspopup="dialog">Share</button></p>'
        '</div>\n</section>\n'
        '<section class="sec paper"><div class="in"><article class="row">'
        f'<a class="shot" href="{pdf}" tabindex="-1" aria-hidden="true">{shot(root, r["shot"])}<span class="shot-go">Read online</span></a>'
        f'<div class="rx"><h2>Main findings</h2><ul class="wl">{"".join(f"<li>{E(x)}</li>" for x in r["findings"])}</ul>'
        f'<dl class="facts"><dt>Published</dt><dd>{datetime.date(int(y), int(m), 1):%B %Y}</dd><dt>Covers</dt><dd>{E(r["covers"])}</dd><dt>Length</dt><dd>{E(r["length"])}</dd></dl>'
        f'<p class="acts"><a class="zb zb-2" href="{pdf}">Read online</a>{data}</p></div></article></div></section>\n'
        f'<dialog class="win" id="win-cite" aria-labelledby="win-cite-h">{top("win-cite", "Cite")}<p>Recommended citation</p>'
        f'<p class="win-x">Productica ({y}). {t}. {brk}</p><p class="acts"><button type="button" class="zb" data-copy aria-live="polite">Copy the citation</button></p></dialog>\n'
        f'<dialog class="win" id="win-send" aria-labelledby="win-send-h">{top("win-send", "Share")}<p>Link to this report</p>'
        f'<p class="win-x">{brk}</p><p class="acts"><button type="button" class="zb" data-copy aria-live="polite">Copy the link</button></p>'
        f'<p>Or share it on</p><div class="win-g">{to}</div></dialog>\n')


def art_tile(root, name):
    a = f"{root}assets/art/{name}-tile"
    return (f'<span class="pic"><img src="{a}-640.webp" srcset="{a}-640.webp 640w, {a}-1200.webp 1200w" '
            f'sizes="(max-width:860px) 100vw, 400px" width="1200" height="900" alt="" loading="lazy"></span>')


def shot(root, name):
    """The picture of a tool on its card (web/screenshots.py). The first card of the Tools page is on the first screen, so it is not lazy."""
    a = f"{root}assets/tools/{name}"
    return (f'<img src="{a}-1080.webp" srcset="{a}-1080.webp 1080w, {a}.webp 1920w" sizes="(max-width:860px) calc(100vw - 40px), 816px" '
            f'width="1920" height="1440" alt=""' + ("" if name == "price-monitor" else ' loading="lazy"') + ">")


def who_pic(root, name):
    a = f"{root}assets/art/audience-{name}"
    return f'<img src="{a}.webp" width="1200" height="1200" alt="" loading="lazy">'


def board():
    """Four places, to be named (Jigyar, Dec 2026: no faces or names yet, light cards with the logo mark)."""
    li = f'<li>{MARK}<div><p class="bd-n">Board member</p><p>To be announced</p></div></li>'
    return f'<ul class="bd" aria-label="Board members, to be named">{li * 4}</ul>'


def strip(root, hrefs, more=()):
    """Three tools or datasets side by side: a small picture ("art"), the name and one line, all from config.json. more: other pages, described alike."""
    by = {t["href"]: t for t in [*tools, *more]}
    items = "".join(f'<a class="do" href="{tool_url(root, by[h])}">{art_tile(root, by[h]["art"])}<span class="do-h">{E(by[h]["label"]).replace("Go-to-Market", '<span class="nw">Go-to-Market</span>')}</span>'
                    f'<span class="do-d">{E(by[h]["text"])}</span></a>' for h in hrefs if h in by)
    return f'<div class="three mini">{items}</div>' if items else ""


def open_now(root, arg=""):
    """For pages that have nothing of their own yet: what a visitor can use today. {{open_now:Heading|href,href,href}}, with |paper for a white ground."""
    head, hrefs, ground = (arg.split("|") + ["", ""])[:3]
    items = strip(root, hrefs.split(",") if hrefs else ["productivity/", "trade/", "tools/navigator/"])
    return (f'<section class="sec{" paper" if ground else ""}"><div class="in"><div class="sh"><h2>{E(head or "Open to use today")}</h2></div>'
            f'{items}</div></section>')


# ---------- events: the list on the Events page and a page for each ----------
# A new event: an entry in web/events.json and a page web/pages/events/SLUG/index.html that holds the title, the description and
# {{event:SLUG}}. The rest is made here. Nothing is invented: a speaker without a name is shown as "To be announced".
# "tools" names the one page that is about the event's own topic: a dataset, or a report described in "report". If none fits, it is empty and
# the part "Facts for the debate" is left out (Jigyar, 2 Jan 2027).
# On the day after an event the next build moves it from "Upcoming events" to "Past events" by itself.
EVENTS = sorted(json.load(open(os.path.join(WEB, "events.json"), encoding="utf-8")), key=lambda e: e["date"])
# the date in Yerevan; BUILD_DATE=2027-05-04 shows how the page will look on another day
TODAY = os.environ.get("BUILD_DATE") or (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=4)).date().isoformat()
coming = lambda e: e["date"] >= TODAY


def event_kind(e):
    return e["type"] + ", " + " and ".join([e["city"]] * bool(e["city"]) + ["online"] * e["online"])


def event_rows(root, evs):
    """Plain rows, as on the IMF's page of seminars: date, title, type and place (Jigyar, 2 Jan 2027: no pictures)."""
    return '<div class="evs">' + "".join(
        f'<a class="ev" href="{root}events/{e["slug"]}/"><time datetime="{e["date"]}">{fmt_date(e["date"])}</time>'
        f'<h3>{E(e["title"])}</h3><p>{E(event_kind(e))}</p></a>' for e in evs) + "</div>"


def events_list(root):
    up, past = [e for e in EVENTS if coming(e)], [e for e in EVENTS if not coming(e)][::-1]
    fig = '<figure class="fig" data-hl="hall"><div class="fig-stage"></div></figure>'
    if up:
        top = f'<div class="mv mv-h"><h2>Upcoming events</h2>{fig}</div>{event_rows(root, up)}'
    else:
        top = (f'<div class="mv"><h2>Upcoming events</h2><div><p class="mv-t">New dates will be announced on this page.</p></div>{fig}</div>')
    out = f'<section class="sec paper" id="upcoming"><div class="in">{top}</div></section>\n'
    if past:
        out += f'<section class="sec" id="past"><div class="in"><div class="sh"><h2>Past events</h2></div>{event_rows(root, past)}</div></section>\n'
    return out


def event_page(root, slug):
    """In the order think tanks use: title, date and place, speakers, agenda, description, partners."""
    e = next((e for e in EVENTS if e["slug"] == slug), None)
    if not e:
        fail(f"web/events.json has no event {slug}.")
    day = datetime.date.fromisoformat(e["date"])
    clock = lambda t: t.lstrip("0")
    when = e["time"] or f'{clock(e["start"])}-{clock(e["end"])}, Yerevan time'
    tba = "To be announced"
    row = lambda a, b: f'<li><span class="ev-l">{a}</span><div>{b}</div></li>'
    ppl = "".join(row(E(r), f'<p class="ev-n">{E(n or tba)}</p>') for r, n in e["speakers"])
    age = "".join(row(f'<span class="nw">{E(t)}</span>', f'<h3>{E(what)}</h3>' + (f"<p>{E(who)}</p>" if who else "")) for t, what, who in e["agenda"])
    own = [e["report"]] if e.get("report") else []
    by = {t["href"]: t for t in [*tools, *own]}
    def link(m):
        t = by.get(m.group(1)) or next(t for t in CFG["tools"] if t["href"] == m.group(1))
        return f'<a href="{tool_url(root, t)}">{E(t["label"])}</a>' if t["href"] in by else E(t["label"])
    about = "".join(f'<p{" class=lede" if i == 0 else ""}>{re.sub(r"{{link:([a-z0-9/-]+)}}", link, E(p))}</p>' for i, p in enumerate(e["about"]))
    sec = lambda paper, i, head, body: (f'<section class="sec{" paper" if paper else ""}" id="{i}"><div class="in two"><div class="sh"><h2>{head}</h2></div><div class="two-b">{body}</div></div></section>\n')
    ask = (f'<p class="acts"><a class="zb" href="mailto:{E(CFG["email"])}?subject={urllib.parse.quote(("Invitation: " if e.get("ask") else "Register: ") + e["title"])}">{E(e.get("ask") or "Register your interest")}</a></p>' if coming(e) else "")
    crumb = f'<nav class="crumb" aria-label="Breadcrumb"><a href="{root}">Home</a> <span aria-hidden="true">›</span> <a href="{root}events/">Events</a></nav>'
    facts = f'<dt>Time</dt><dd>{E(when)}</dd><dt>Place</dt><dd>{E(e["place"])}</dd><dt>Type</dt><dd>{E(e["type"])}</dd></dl>'
    date = f'<time datetime="{e["date"]}">{day:%A}, {fmt_date(e["date"])}</time>'
    if e.get("art"):   # a finished picture with the title in it (web/art-src/event_picture.py): wide on top, as a card on phones; once on the page, never in the list (Jigyar, 2 Jan 2027)
        a = f"{root}assets/art/evp-{e['art']}"
        top = (f'<section class="evp"><picture><source media="(max-width:620px)" srcset="{a}-card-1200.webp" width="1200" height="630">'
               f'<img src="{a}-1600.webp" srcset="{a}-1600.webp 1600w, {a}-3000.webp 3000w" sizes="100vw" width="2000" height="512" alt="" fetchpriority="high"></picture></section>\n'
               f'<section class="sec paper evp-t" id="when"><div class="in">{crumb}<h1>{E(e["title"])}</h1><p class="lede">{E(e["line"])}</p>{ask}</div>'
               f'<div class="in two"><div class="sh"><h2>Date and place</h2></div><div class="two-b"><p class="big">{date}</p><dl class="facts">{facts}</div></div></section>\n')
    else:
        top = (f'<section class="ph ph-plain ph-ev">\n  <div class="in">{crumb}<h1>{E(e["title"])}</h1><p class="intro">{E(e["line"])}</p>{ask}</div>\n</section>\n'
               + sec(True, "when", "Date and place", f'<p class="big">{date}</p><dl class="facts">{facts}'))
    return (
        top
        + sec(False, "speakers", "Speakers", f'<ul class="ev-r">{ppl}</ul>')
        + sec(True, "agenda", "Agenda", f'<ol class="ev-r">{age}</ol>')
        + sec(False, "about", "About the event", about)
        + sec(True, "partners", "Partners", f'<p class="lede">Organised by {E(FULL)}. Partners will be announced here.</p>')
        + (sec(False, "facts", "Facts for the debate", strip(root, [e["tools"]], own).replace("three mini", "three mini one")) if e["tools"] else ""))


def event_ld(e):
    url = f"{SITE_URL}events/{e['slug']}/"
    at = lambda t: f"{e['date']}T{t}:00+04:00" if t else e["date"]
    here, web = {"@type": "Place", "name": e["city"], "address": {"@type": "PostalAddress", "addressLocality": e["city"], "addressCountry": "AM"}}, {"@type": "VirtualLocation", "url": url}
    d = {"@type": "Event", "@id": url + "#event", "name": e["title"], "description": e["line"], "url": url, "startDate": at(e["start"]),
         "eventStatus": "https://schema.org/EventScheduled", "image": f"{SITE_URL}assets/share/{'event-' + e['art'] if e.get('art') else 'events'}.jpg", "inLanguage": "en",
         "eventAttendanceMode": "https://schema.org/" + ("MixedEventAttendanceMode" if e["city"] and e["online"] else "OnlineEventAttendanceMode" if e["online"] else "OfflineEventAttendanceMode"),
         "location": [here] * bool(e["city"]) + [web] * e["online"], "organizer": {"@id": SITE_URL + "#org"}}
    if e["end"]:
        d["endDate"] = at(e["end"])
    return d


# At the end of a tool or a dataset: the three others that its reader needs next.
SEE_ALSO = {
    "trade/": ["tools/navigator/", "tools/edge/", "rates/"],
    "tools/edge/": ["trade/", "tools/navigator/", "productivity/"],
    "productivity/": ["tools/edge/", "trade/", "rates/"],
    "rates/": ["trade/", "productivity/", "tools/navigator/"],
}


def see_also(root, href, paper=True):
    """In English only, as the names and lines in config.json: an Armenian page leaves it out (.next in site.css)."""
    items = strip(root, SEE_ALSO.get(href, []))
    if not items:
        return ""
    return (f'<section class="sec next{" paper" if paper else ""}" lang="en"><div class="in"><div class="sh"><h2>See also</h2></div>'
            f'{items}</div></section>\n')


def closing(root):
    return (f'<section class="close"><img class="close-art" src="{root}assets/art/close.webp" width="1800" height="560" alt="" loading="lazy">'
            f'<div class="in"><h2>Our research, data and tools are free to read and use</h2>'
            f'<p class="acts"><a class="zb" href="{root}data/">Explore the data</a><a class="zb zb-2" href="{root}tools/">See the tools</a></p></div></section>')


def years(href):
    """", 1990-2025" after a dataset's name, read from the data so that it never goes out of date."""
    d = PF if href == "productivity/" else RT
    return f', <span class="nw">{str(d["first"])[:4]}-{str(d["last"])[:4]}</span>' if d else ""


def facts(root, href):
    """Data page: what a dataset covers, where it comes from and its files. All from the checked data."""
    t = next(t for t in CFG["tools"] if t["href"] == href)
    rows, files = [], []
    if href == "productivity/" and PF:
        rows = [("Covers", f"Armenia and {PF['countries'] - 1} other countries, {PF['first']} to {PF['last']}"),
                ("Sources", "Armstat, ILO, World Bank, Penn World Table and Maddison Project")]
        files = [("productivity.xlsx", "Excel", "productica-productivity.xlsx")]
    elif href == "rates/" and RT:
        rows = [("Covers", f"{fmt_date(RT['first'])} to {fmt_date(RT['last'])}, about one day a week"),
                ("Sources", "Copies of rate.am in the Internet Archive and the Central Bank of Armenia")]
        files = [("data/rates.xlsx", "Excel", "productica-dram-rates.xlsx")]
    files = [(f, lab, name) for f, lab, name in files if os.path.exists(os.path.join(SITE, href, f)) or os.path.exists(os.path.join(DATA, href, f))]
    dl = "".join(f'<a class="zb zb-2" href="{root}{href}{f}" download="{name}">{lab}<span class="vh">: {E(t["label"])}</span></a>' for f, lab, name in files)
    keep = lambda v: re.sub(r"\d{4} to \d{4}", r'<span class="nw">\g<0></span>', E(v))   # a range of years stays on one line
    dd = "".join(f"<dt>{k}</dt><dd>{keep(v)}</dd>" for k, v in rows)
    return (f'<dl class="facts">{dd}</dl>' if dd else "") + (
        f'<p class="acts"><a class="zb" href="{tool_url(root, t)}">Open the data<span class="vh">: {E(t["label"])}</span></a>{dl}</p>')


def hl_js(root, body):
    # Hairline line figures (lucasmarkes/hairline): only pages that show one load the kernel, the host and that figure.
    figs = sorted(set(re.findall(r'data-hl="([a-z-]+)"', body)))
    if not figs:
        return ""
    return ("".join(f'<script src="{root}assets/hairline/{n}.js" defer></script>\n' for n in ("kernel", "host"))
            + "".join(f'<script type="module" src="{root}assets/hairline/{n}.js"></script>\n' for n in figs))


def tool_updated(t):
    if t["href"] == "trade/" and TR:
        return f"Data to {fmt_month(TR['latest'])}"
    if t["href"] == "city/" and CT:
        return f"Prices for {fmt_month(CT['month'])}"
    if t["href"] == "productivity/" and PF:
        return f"{PF['first']} to {PF['last']}"
    if t["href"] == "rates/" and RT:
        return f"{RT['first'][:4]} to {fmt_date(RT['last'])}"
    return ""


def header(root, here, menu=True):
    if not menu:   # a tool itself: the logo alone leads back (Jigyar, 2 Jan 2027). The page that explains the tool has the full menu.
        return ('<a class="skip" href="#main">Skip to content</a><header class="hd"><div class="in">'
                + wordmark().replace("{root}", root or "./") + '</div></header>')

    def col(t):
        u = tool_updated(t)
        pic = (f'<span class="mm-i"><img src="{root}assets/art/{t["art"]}-tile-640.webp" width="640" height="480" alt="" loading="lazy"></span>'
               if t.get("art") else "")
        return (f'<a class="mm-col" href="{tool_url(root, t)}">{pic}<span class="mm-t">{E(t["label"])}</span>'
                f'<span class="mm-d">{E(t["text"])}</span>{f"<span class=mm-u>{E(u)}</span>" if u else ""}</a>')
    def soon(t):
        # A tool that is announced but not built yet (Jigyar, 19 Dec 2026): it links to its card on the Tools page.
        return (f'<a class="mm-col" href="{root}{t["href"]}"><span class="mm-t">{E(t["label"])}</span>'
                f'<span class="mm-d">{E(t["text"])}</span><span class="mm-u">{E(t["note"])}</span></a>')
    nav = []
    for n in CFG["nav"]:
        # the page itself, or the section it belongs to
        cur = (' aria-current="page"' if here == n["href"] else
               ' aria-current="true"' if n["href"] and here.startswith(n["href"]) or (here, n["href"]) == ("careers/", "about/") else "")
        if n.get("menu") == "tools" and len(menu_tools) > 1:
            # Without JavaScript the plain link shows; with it, the button that opens the panel.
            nav.append(f'<li class="dd"><a class="dd-link" href="{root}{n["href"]}"{cur}>{E(n["label"])}</a>'
                       f'<button type="button" class="dd-btn{" cur" if cur else ""}" aria-expanded="false" aria-controls="tools-menu">{E(n["label"])}</button>'
                       f'<div class="mm" id="tools-menu"><div class="in">{"".join(col(t) for t in menu_tools)}{"".join(soon(t) for t in CFG.get("tools_soon", []))}'
                       f'<p class="mm-all"><a href="{root}{n["href"]}">All tools</a></p></div></div></li>')
            continue
        nav.append(f'<li><a href="{root}{n["href"]}"{cur}>{E(n["label"])}</a></li>')
    return (
        '<a class="skip" href="#main">Skip to content</a>'
        '<header class="hd"><div class="in">' + wordmark().replace("{root}", root or "./") +
        '<button type="button" class="menu-btn" aria-expanded="false" aria-controls="nav">Menu</button>'
        f'<nav id="nav" aria-label="Main"><ul>{"".join(nav)}<li class="nav-sup"><a href="{root}support/"{" aria-current=page" if here == "support/" else ""}>Support {E(SHORT)}</a></li></ul></nav>'
        '</div></header>')


def footer(root):
    # Brand and mission on the left, then three short link lists and the contact details (as Bruegel and PIIE do).
    href = {n["href"]: n["label"] for n in CFG["nav"]}
    def lst(title, items):
        li = "".join(f'<li><a href="{root}{h}">{E(l)}</a></li>' for h, l in items)
        return f'<div><p class="ft-h">{title}</p><ul>{li}</ul></div>'
    work = [(h, href[h]) for h in ("reports/", "data/", "tools/") if h in href]
    media = [(h, href[h]) for h in ("events/", "podcasts/", "blog/") if h in href]
    known = {h for h, _ in work + media} | {"about/"}
    inst = ([("about/", href.get("about/", "About")), ("about/#board", "Board"), ("about/#funding", "Funding"), ("careers/", "Careers")]
            + [(h, l) for h, l in href.items() if h not in known])
    mail = f'<a href="mailto:{E(CFG["email"])}">{E(CFG["email"])}</a>' if CFG.get("email") else ""
    contact = f'<a href="mailto:{E(CFG["email"])}">Contact</a>' if mail else "Contact"
    return (
        f'<footer class="ft"><div class="in ft-top">'
        f'<div class="ft-brand">{wordmark("logo-inv").replace("{root}", root or "./")}'
        f'<p class="ft-m">{E(SHORT)} helps Armenia raise its productivity and compete in world markets, through open, <span class="nw">fact-based</span> research, data and debate.</p>'
        f'<a class="zb zb-2 ft-btn" href="{root}support/">Support {E(SHORT)}</a></div>'
        + lst("Our work", work) + lst("Events and media", media) + lst("Institute", inst) +
        # Never name a class "ad": ad blockers hide it (".ft-ad" is on their lists, and the address was gone for those visitors).
        f'<div><p class="ft-h">{contact}</p><address class="ft-where">{mail}<span>Azatutyan Street, 2nd Line</span>'
        f'<span>Jrvezh 2227, Kotayk Province</span><span>Armenia</span></address></div>'
        f'</div><div class="in ft-base"><span>© {datetime.date.today().year} {E(FULL)}</span>'
        f'<span class="ft-legal"><a href="{root}imprint/">Imprint</a><a href="{root}privacy/">Privacy</a></span></div></footer>')


# ---------- the site header on every tool page ----------
for t in [t for t in tools if not t.get("page")]:   # the tool pages were copied into site/ by their own build steps (trade above)
    tp = os.path.join(SITE, t["href"], "index.html")
    page = open(tp, encoding="utf-8").read()   # read before the file is opened for writing
    root = "" if t["href"] == "trade/" else "../" * t["href"].count("/")   # the trade page has <base href="../">
    open(tp, "w", encoding="utf-8").write(with_bar(page, root, root or "./", here="data/" if t.get("kind") == "dataset" else "tools/",
                                                          after=see_also(root, t["href"], paper=t["href"] != "productivity/"),
                                                          menu=not t.get("landing")))   # the section above it there is white
if os.path.exists(NAV_TOOL):   # the Navigator tool itself, one level below its landing page
    page = open(NAV_TOOL, encoding="utf-8").read()
    open(NAV_TOOL, "w", encoding="utf-8").write(with_bar(page, "../../../", "../../../", menu=False))


# ---------- home page blocks ----------
def lead(root):
    if not PF:
        return ""
    d = PF["ratio"]
    (y0, v0), (y1, v1) = d[0], d[-1]
    prod = f"{root}productivity/?lang=en"
    return (
        '<section class="lead"><div class="in lead-g">'
        f'<figure class="lead-fig"><figcaption><b>Armenia\'s output per hour worked, % of the United States level</b>'
        f'<span>GDP per hour at purchasing power parity, {y0} to {y1}</span></figcaption>'
        f'{chart_ratio(640, 300, "ch-wide")}{chart_ratio(360, 250, "ch-narrow")}'
        f'<p class="src">Source: {E(OWN)} productivity dataset, built from Armstat, ILO, World Bank, Penn World Table and Maddison Project data.</p></figure>'
        f'<div class="lead-txt">'
        f'<h1><a href="{prod}">Armenia\'s output per hour has reached {v1:.0f}% of the US level</a></h1>'
        '<p>Productivity is the value an economy produces for each hour of work. Over the long run it decides how much wages and living standards can grow.</p>'
        f'<p>In {y0} an hour of work in Armenia produced {v0:.0f}% of what it produced in the United States, adjusted for prices. '
        f'By {y1} the figure was {v1:.0f}%. Our productivity dataset covers Armenia and {PF["countries"] - 1} other economies, '
        f'and every number can be downloaded.</p>'
        f'<a class="lead-more" href="{prod}">Explore the productivity data</a></div>'
        '</div></section>')


def home_why(root):
    """Home page: the one productivity finding, in words and a chart. All numbers come from the productivity data."""
    if not PF:
        return ""
    (y0, v0), (y1, v1) = PF["ratio"][0], PF["ratio"][-1]
    return (
        '<section class="hw"><div class="in hw-g"><div class="hw-t">'
        '<h2>Why productivity</h2>'
        '<p>Productivity measures how well an economy turns work and capital into goods and services. Over the long run it decides how fast wages and living standards can rise.</p>'
        f'<p>In {y0} an hour of work in Armenia produced {v0:.0f}% of what it produced in the United States, adjusted for prices. '
        f'By {y1} the figure was {v1:.0f}%.</p>'
        f'<p><a href="{root}data/">Productivity data for Armenia and {PF["countries"] - 1} other countries</a></p></div>'
        '<figure class="hw-fig"><figcaption><b>Armenia\'s output per hour worked, % of the United States level</b>'
        f'<span>GDP per hour at purchasing power parity, {y0} to {y1}</span></figcaption>'
        f'{chart_ratio(640, 280, "ch-wide")}{chart_ratio(360, 240, "ch-narrow")}'
        f'<p class="src">Source: {E(OWN)} productivity dataset, built from Armstat, ILO, World Bank, Penn World Table and Maddison Project data.</p></figure>'
        '</div></section>')


def tool_links(root):
    return ", ".join(f'<a href="{tool_url(root, t)}">{E(t["label"])}</a>' for t in menu_tools)


def releases(root):
    items = []
    if TR:
        items.append((TR["updated"], "Data update", "trade/",
                      f"Export and Import Price Monitor: UN Comtrade data to {fmt_month(TR['latest'])}",
                      f"Average prices for {TR['n']:,} products, by partner country, monthly from {fmt_month(TR['first'])}."))
    if CT:
        items.append((CT["updated"], "Data update", "city/",
                      f"City prices for {fmt_month(CT['month'])}: Yerevan and {CT['n'] - 1} other cities",
                      "Restaurants, shops, transport, home and bills, sport and leisure, children, clothes and salaries, item by item."))
    if PF:
        items.append(("", "Dataset", "productivity/",
                      f"Productivity Monitor, {PF['first']} to {PF['last']}",
                      "Output per hour, per worker and per person, capital per hour and total factor productivity."))
    if RT:
        items.append((RT["updated"], "Dataset", "rates/",
                      f"Dram Strength Monitor, {RT['first'][:4]} to {RT['last'][:4]}",
                      f"Buy and sell rates for {RT['days']:,} days, rebuilt from copies of rate.am saved by the Internet Archive."))
    items.sort(key=lambda r: r[0], reverse=True)
    return "".join(
        f'<li><p class="meta">{E(k)}{f", <time>{fmt_date(d)}</time>" if d else ""}</p>'
        f'<h3><a href="{root}{h}?lang=en">{E(t)}</a></h3><p>{E(s)}</p></li>' for d, k, h, t, s in items)


def charts_side():
    out = []
    if TR:
        c = chart_trade_years(400, 240)
        if c:
            out.append(f'<figure class="mini"><figcaption><b>Armenia\'s exports and imports of goods, by year</b><span>US$ billion; '
                       f'<i class="key" style="background:{RED}"></i>exports <i class="key" style="background:{BLUE}"></i>imports</span></figcaption>'
                       f'{c}<p class="src">Source: UN Comtrade, via {E(OWN)} trade prices tool.</p></figure>')
    return "".join(out)


def tool_list(root, hn="h3"):
    thumbs = {"productivity/": chart_prod_thumb() if PF else "", "trade/": chart_trade() if TR else "", "city/": chart_city() if CT else "",
              "rates/": chart_rates() if RT else ""}
    caps = {"productivity/": "GDP per hour, US$ at PPP", "trade/": "Monthly exports and imports, US$ million",
            "city/": (CT["label"] + ", thousand dram a month") if CT else "", "rates/": "US dollar sell rate at banks, cash, dram, monthly"}
    tags = {"trade/": ["trade", "prices", "monthly"], "productivity/": ["productivity", "international comparison"], "city/": ["prices", "cost of living"],
            "rates/": ["exchange rates", "banks", "weekly"]}
    out = []
    for t in menu_tools:
        th = thumbs.get(t["href"], "")
        u = tool_updated(t)
        cap_html = f'<span class="ds-cap">{E(caps.get(t["href"], ""))}</span>'
        url = tool_url(root, t)
        out.append(
            f'<article class="ds"><a class="ds-img" href="{url}" tabindex="-1" aria-hidden="true">'
            f'{cap_html + th if th else ""}</a><div class="ds-t">'
            f'<{hn}><a href="{url}">{E(t["label"])}</a></{hn}><p>{E(t["text"])}</p>'
            f'{f"<p class=meta>{E(u)}</p>" if u else ""}'
            f'<p class="kw"><span class="vh">Topics: </span>{E(", ".join(tags.get(t["href"], [])))}</p></div></article>')
    return "".join(out)


def data_table(root):
    """One row per dataset: what it covers, its source and the latest data. All from the checked data."""
    rows = []
    if PF:
        dl = "".join(f' <a href="{root}productivity/{f}">{lab}</a>' for f, lab in (("productivity.xlsx", "Excel"), ("productivity.csv", "CSV"))
                     if os.path.exists(os.path.join(SITE, "productivity", f)) or os.path.exists(os.path.join(DATA, "productivity", f)))
        rows.append((f"{root}productivity/?lang=en", "Productivity Monitor",
                     f"GDP per person, per worker and per hour, hours worked, capital per hour and total factor productivity "
                     f"for Armenia and {PF['countries'] - 1} other countries, yearly.{f'<br>Download:{dl}' if dl else ''}",
                     "Armstat, ILO, World Bank, Penn World Table and Maddison Project", f"{PF['first']} to {PF['last']}"))
    if TR and False:   # Jigyar, 13 Dec 2026: the Data page lists only the productivity data for now
        rows.append((f"{root}trade/?lang=en", "Export and Import Price Monitor",
                     f"Average prices (value divided by quantity) for {TR['n']:,} six-digit products that Armenia exports or imports, "
                     f"by partner country, monthly from {fmt_month(TR['first'])}.<br>Excel and CSV downloads are in the tool.",
                     "UN Comtrade", f"{fmt_month(TR['latest'])}"))
    if CT and False:
        rows.append((f"{root}city/?lang=en", "City prices",
                     f"Prices of {CT['items']} everyday products and services in Yerevan and {CT['n'] - 1} other cities, in drams.",
                     "Numbeo, converted at the official rate of the Central Bank of Armenia", fmt_month(CT["month"])))
    if RT and False:
        dl = "".join(f' <a href="{root}rates/data/{f}">{lab}</a>' for f, lab in (("rates.xlsx", "Excel"), ("months.csv", "CSV, monthly"), ("days.csv", "CSV, daily"))
                     if os.path.exists(os.path.join(SITE, "rates", "data", f)))
        rows.append((f"{root}rates/?lang=en", "Dram Strength Monitor",
                     f"Buy and sell rates of the dram for the US dollar, euro, rouble, lari and pound at banks (cash and non-cash) "
                     f"and exchange points, {RT['days']:,} days from {fmt_date(RT['first'])}, about one day a week, with monthly averages."
                     f"{f'<br>Download:{dl}' if dl else ''}",
                     "rate.am copies in the Internet Archive; Central Bank of Armenia", fmt_date(RT["last"])))
    if not rows:
        return '<p class="empty">The datasets will be listed here soon.</p>'
    return ('<table class="prog prog4"><thead><tr><th>Dataset</th><th>What it covers</th><th>Source</th><th>Latest data</th></tr></thead><tbody>'
            + "".join(f'<tr><td><a href="{u}">{E(n)}</a></td><td>{c}</td><td>{E(src)}</td><td>{E(lat)}</td></tr>' for u, n, c, src, lat in rows)
            + "</tbody></table>")


def about_tools(root):
    return "<ul>" + "".join(f'<li><a href="{tool_url(root, t)}">{E(t["label"])}</a>. {E(t["text"])}</li>' for t in menu_tools) + "</ul>"


# ---------- 2. pages ----------
PAGES = os.path.join(WEB, "pages")
written = []
pages_meta = {}   # here -> (title, description, moved): for the sitemap and llms.txt


def org_ld():
    """Organization: only facts that are on the site already (name, founding date from About, address from the footer, logo)."""
    return {"@type": "Organization", "@id": SITE_URL + "#org", "name": NAME, "alternateName": FULL, "foundingDate": "2025-12", "url": SITE_URL,
            "logo": SITE_URL + "assets/logo-1024.png",
            "address": {"@type": "PostalAddress", "streetAddress": "Azatutyan Street, 2nd Line", "addressLocality": "Jrvezh",
                        "postalCode": "2227", "addressRegion": "Kotayk Province", "addressCountry": "AM"}}


def prod_dataset_ld():
    """Dataset record for the Productivity Monitor (read by Google Dataset Search). Text from web/config.json and the Data page."""
    t = next((t for t in CFG["tools"] if t["href"] == "productivity/"), None)
    if not (PF and t):
        return None
    files = [(f, enc) for f, enc in (("productivity.csv", "text/csv"),
                                       ("productivity.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"))
             if os.path.exists(os.path.join(SITE, "productivity", f)) or os.path.exists(os.path.join(DATA, "productivity", f))]
    d = {"@type": "Dataset", "name": f"{t['label']}, {PF['first']}-{PF['last']}", "description": t["text"],
         "url": SITE_URL + "productivity/", "creator": {"@id": SITE_URL + "#org"}, "publisher": {"@id": SITE_URL + "#org"},
         "isAccessibleForFree": True, "temporalCoverage": f"{PF['first']}/{PF['last']}",
         "keywords": ["productivity", "labour productivity", "competitiveness", "Armenia", "GDP per hour worked"],
         "isBasedOn": ["Armstat", "ILO, ILOSTAT", "World Bank, World Development Indicators", "Penn World Table 11.0",
                       "Maddison Project Database 2023"]}
    if CFG.get("data_license"):   # set in web/config.json once chosen; Google Dataset Search asks for it
        d["license"] = CFG["data_license"]
    if files:
        d["distribution"] = [{"@type": "DataDownload", "encodingFormat": enc, "contentUrl": SITE_URL + "productivity/" + f} for f, enc in files]
    return d


def armenia_ld(here, title, desc):
    """Armenia's Economy: the path to the page and to its data page, and for both a Dataset record with the two files."""
    name = title.split(" | ")[0].split(":")[0]
    steps = [("Data", "data/"), ("Armenia\u2019s economy", "data/armenia/")] + ([] if here == "data/armenia/" else [(name, here)])
    out = [{"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i, "name": n, "item": SITE_URL + h} for i, (n, h) in enumerate(steps, 1)]}]
    if here in ("data/armenia/", "data/armenia/data/"):
        f = SITE_URL + "data/armenia/files/productica-armenia-economy"
        out.append({"@type": "Dataset", "name": "Armenia\u2019s economy: official figures", "description": desc, "url": SITE_URL + "data/armenia/",
                    "creator": {"@id": SITE_URL + "#org"}, "publisher": {"@id": SITE_URL + "#org"}, "isAccessibleForFree": True, "spatialCoverage": "Armenia",
                    "keywords": ["Armenia", "GDP growth", "inflation", "exchange rate", "public debt", "unemployment", "foreign trade"],
                    "isBasedOn": ["Armstat", "Central Bank of Armenia", "IMF, World Economic Outlook", "World Bank, World Development Indicators"],
                    "distribution": [{"@type": "DataDownload", "encodingFormat": e, "contentUrl": f + x} for x, e in
                                     ((".csv", "text/csv"), (".xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"))]})
    return out


def ld_script(*items):
    items = [i for i in items if i]
    if not items:
        return ""
    data = {"@context": "https://schema.org", "@graph": items}
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"


# the picture shown when the link of a page is shared; pages that are not listed show Mount Ararat (web/art-src/share.py makes them)
SHARE = {"tools/": "tools", "reports/": "reports", "data/": "data", "events/": "events", "podcasts/": "podcasts", "blog/": "blog",
         "about/": "about", "careers/": "careers", "support/": "support", "trade/": "price-monitor", "tools/trade/": "price-monitor",
         "tools/navigator/": "navigator", "tools/navigator/start/": "navigator", "tools/edge/": "export-edge",
         "productivity/": "productivity", "rates/": "dram"}

# pages that moved: old address -> new one. A renamed report lists its old slugs under "was" in web/reports.json
MOVED = {"data/edge/": "tools/edge/", **{f"reports/{o}/": f"reports/{r['slug']}/" for r in REPORTS for o in r.get("was", [])}}
SHARE.update({f"reports/{r['slug']}/": r["share"] for r in REPORTS})
SHARE.update({f"events/{e['slug']}/": f"event-{e['art']}" if e.get("art") else "events" for e in EVENTS})


def share_tags(url):
    here = url[len(SITE_URL):].split("?")[0]
    name = "armenia" if here.startswith("data/armenia/") else SHARE.get(here)      # the pages of Armenia's Economy have one picture
    pic = f"assets/share/{name}.jpg" if name else "assets/share.jpg"
    if not os.path.exists(os.path.join(WEB, pic)):
        fail(f"{here or 'home page'}: the link picture web/{pic} is missing. Run web/art-src/share.py.")
    return (f'<meta property="og:image" content="{SITE_URL}{pic}">\n<meta property="og:image:width" content="1200">\n'
            '<meta property="og:image:height" content="630">\n')


def seo_head(here, title, desc, body):
    """Canonical link, link previews (Open Graph) and structured data for an institute page."""
    url = SITE_URL + here
    if here == "404.html":
        return '<meta name="robots" content="noindex">\n'
    moved = "This page has moved" in body
    canon = SITE_URL + MOVED[here] if (moved and here in MOVED) else url
    out = [f'<link rel="canonical" href="{canon}">\n']
    out.append(f'<meta property="og:type" content="website">\n<meta property="og:site_name" content="{E(NAME)}">\n'
               f'<meta property="og:title" content="{E(title)}">\n<meta property="og:description" content="{E(desc)}">\n'
               f'<meta property="og:url" content="{canon}">\n' + share_tags(canon) +
               '<meta name="twitter:card" content="summary_large_image">\n')
    if here == "":
        out.append(ld_script(org_ld(), {"@type": "WebSite", "@id": SITE_URL + "#site", "name": NAME, "alternateName": FULL,
                                        "url": SITE_URL, "inLanguage": "en", "publisher": {"@id": SITE_URL + "#org"}}))
    elif here == "data/":
        out.append(ld_script(org_ld(), prod_dataset_ld()))
    elif here.startswith("data/armenia/"):
        out.append(ld_script(org_ld(), *armenia_ld(here, title, desc)))
    elif here.startswith("reports/") and here != "reports/" and not moved:
        r = next(r for r in REPORTS if report_url(r) == url)
        out.append(ld_script(org_ld(), {"@type": "Report", "@id": url + "#report", "name": r["title"], "description": desc, "datePublished": r["date"], "inLanguage": "en", "url": url,
                                        "encoding": {"@type": "MediaObject", "encodingFormat": "application/pdf", "contentUrl": f"{SITE_URL}reports/{r['slug']}.pdf"},
                                        "author": {"@id": SITE_URL + "#org"}, "publisher": {"@id": SITE_URL + "#org"}}))
    elif here.startswith("events/") and here != "events/":
        out.append(ld_script(org_ld(), event_ld(next(e for e in EVENTS if here == f"events/{e['slug']}/"))))
    elif here == "about/":
        out.append(ld_script(org_ld(), {"@type": "AboutPage", "url": url, "about": {"@id": SITE_URL + "#org"}}))
    return "".join(out)
# Armenia's Economy (one page, data/armenia/, and its data page, written by web/armenia/make.py). It stays out of the public site
# until "armenia_live" in web/config.json is true. PREVIEW=1 builds it anyway, for a private preview.
ARM_ON = CFG.get("armenia_live") is True or os.environ.get("PREVIEW") == "1"
if not ARM_ON:
    note('Armenia\'s Economy left out: "armenia_live" in web/config.json is not true.')
for dirpath, _, files in os.walk(PAGES):
    if not ARM_ON and (os.path.relpath(dirpath, PAGES).replace(os.sep, "/") + "/").startswith("data/armenia/"):
        continue
    for f in files:
        if not f.endswith(".html"):   # files beside a page (for example a CSV download) are copied as they are
            rel_f = os.path.relpath(os.path.join(dirpath, f), PAGES)
            os.makedirs(os.path.dirname(os.path.join(SITE, rel_f)), exist_ok=True)
            shutil.copyfile(os.path.join(dirpath, f), os.path.join(SITE, rel_f))
            continue
        rel = os.path.relpath(os.path.join(dirpath, f), PAGES).replace(os.sep, "/")
        here = rel[:-len("index.html")] if rel.endswith("index.html") else rel
        # GitHub Pages shows 404.html at whatever address was asked for, so its links start from the site root.
        root = "/" if rel == "404.html" else "../" * rel.count("/")
        raw = open(os.path.join(dirpath, f), encoding="utf-8").read()
        # optional third line "css: tool": the page also needs assets/tool.css (charts, switches, tables of values)
        m = re.match(r"\s*<!--\s*title:\s*(.*?)\s*\n\s*description:\s*(.*?)\s*(?:\n\s*css:\s*(\w+)\s*)?-->\s*\n", raw, re.S)
        if not m:
            fail(f"web/pages/{rel}: first lines must be <!-- title: ... / description: ... -->")
        title, desc, body = m.group(1), m.group(2), raw[m.end():]
        title = title.replace("{{short}}", SHORT)
        full_title = FULL if title == "{{name}}" else f"{title} | {NAME}"
        if rel == "index.html":
            body = (body.replace("{{lead}}", lead(root) or f'<h1 class="vh">{E(FULL)}</h1>').replace("{{releases}}", releases(root))
                        .replace("{{charts_side}}", charts_side()).replace("{{tool_list}}", tool_list(root))
                        .replace("{{home_why}}", home_why(root)).replace("{{tool_links}}", tool_links(root)))
        body = body.replace("{{tool_list_h2}}", tool_list(root, "h2"))
        if "{{data_table}}" in body:
            body = body.replace("{{data_table}}", data_table(root))
        if PF:
            (ry0, rv0), (ry1, rv1) = PF["ratio"][0], PF["ratio"][-1]
            body = (body.replace("{{prod_others}}", str(PF["countries"] - 1)).replace("{{prod_first}}", str(PF["first"]))
                        .replace("{{about_prod}}", f"<p>In {ry0} an hour of work in Armenia produced {rv0:.0f}% of what it produced in the United States, "
                                 f"adjusted for prices. By {ry1} the figure was {rv1:.0f}%.</p>"))
        else:
            body = body.replace("{{prod_others}}", "other").replace("{{prod_first}}", "1990").replace("{{about_prod}}", "")
        if "{{about_tools}}" in body:
            body = body.replace("{{about_tools}}", about_tools(root))
        body = re.sub(r"\{\{#armenia\}\}(.*?)\{\{/armenia\}\}", (lambda m: m.group(1)) if ARM_ON else "", body, flags=re.S)
        body = re.sub(r"\{\{report:([a-z0-9-]+)\}\}", lambda m: report_page(root, m.group(1)), body)
        body = re.sub(r"\{\{event:([a-z0-9-]+)\}\}", lambda m: event_page(root, m.group(1)), body)
        if "{{events_list}}" in body:
            body = body.replace("{{events_list}}", events_list(root))
        body = re.sub(r"\{\{art:([a-z0-9]+)\}\}", lambda m: art_band(root, m.group(1)), body)       # picture of the title band
        body = re.sub(r"\{\{tile:([a-z0-9]+)\}\}", lambda m: art_tile(root, m.group(1)), body)      # the same object, cut for a card
        body = re.sub(r"\{\{who:([a-z]+)\}\}", lambda m: who_pic(root, m.group(1)), body)
        body = re.sub(r"\{\{facts:([a-z/]+)\}\}", lambda m: facts(root, m.group(1)), body)
        body = re.sub(r"\{\{years:([a-z/]+)\}\}", lambda m: years(m.group(1)), body)
        body = re.sub(r"\{\{shot:([a-z-]+)\}\}", lambda m: shot(root, m.group(1)), body)
        body = re.sub(r"\{\{see_also:([^}]*)\}\}", lambda m: see_also(root, m.group(1), paper=False), body)
        body = re.sub(r"\{\{open_now(?::([^}]*))?\}\}", lambda m: open_now(root, m.group(1) or ""), body)
        body = body.replace("{{board}}", board()).replace("{{closing}}", closing(root) if "{{closing}}" in body else "")
        for t in CFG["tools"]:   # {{tool:trade/}} in a page becomes the link to that tool
            body = body.replace("{{tool:" + t["href"] + "}}", tool_url(root, t))
        body = (body.replace("{{name}}", E(NAME)).replace("{{full}}", E(FULL)).replace("{{short}}", E(SHORT)).replace("{{adj}}", E(ADJ))
                    .replace("{{email}}", E(CFG["email"])).replace("{{join}}", E(CFG["membership"]["url"])).replace("{{root}}", root))
        page = (
            '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<meta name="x-site-page" content="institute">\n'
            f'<title>{E(full_title)}</title>\n<meta name="description" content="{E(desc)}">\n'
            f'{seo_head(here, full_title, desc, body)}'
            f'{icons(root)}'
            '<meta name="theme-color" content="#161616">\n'
            # Bing Webmaster Tools ownership check for productica.org (20-21 Dec 2026). Keep it, or Bing drops the site.
            '<meta name="msvalidate.01" content="8C9B84EAB437DB916AF57A5BB335EF08">\n'
            # 'fv' marks the first page of a visit, reached from outside this site: the logo sets itself once (motion.css).
            # Read from the referrer, so nothing is stored in the visitor's browser.
            "<script>document.documentElement.className=document.referrer.indexOf(location.origin+'/')===0?'js':'js fv'</script>\n" + FLOW_JS +
            f'<link rel="preload" href="{root}assets/fonts/inter-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>\n'
            f'<link rel="preload" href="{root}assets/fonts/newsreader-display-latin.woff2" as="font" type="font/woff2" crossorigin>\n'
            f'<link rel="stylesheet" href="{root}assets/site.css">\n'
            + (f'<link rel="stylesheet" href="{root}assets/{m.group(3)}.css">\n' if m.group(3) else "") +
            f'<link rel="stylesheet" href="{root}assets/motion.css">\n'
            f'<script src="{root}assets/site.js" defer></script>\n<script src="{root}assets/motion.js" defer></script>\n{fast(root)}{hl_js(root, body)}</head>\n<body>\n'
            f'{header(root, here)}\n<main id="main">\n{body}</main>\n{footer(root)}\n</body>\n</html>\n')
        out = os.path.join(SITE, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, "w", encoding="utf-8").write(page)
        written.append(rel)
        if here != "404.html":
            pages_meta[here] = (full_title, desc, "This page has moved" in body)

# ---------- 3a. search engines and AI assistants ----------
# Tool pages: language versions, one canonical address per language and link previews.
def add_head(path, tags):
    page = open(path, encoding="utf-8").read()
    if "</head>" not in page:
        fail(f"{os.path.relpath(path, SITE)}: no </head> to put the search tags in.")
    open(path, "w", encoding="utf-8").write(page.replace("</head>", tags + "</head>", 1))


def og_tags(url, title, desc):
    return (f'<meta property="og:type" content="website">\n<meta property="og:site_name" content="{E(NAME)}">\n'
            f'<meta property="og:title" content="{E(title)}">\n<meta property="og:description" content="{E(desc)}">\n'
            f'<meta property="og:url" content="{url}">\n' + share_tags(url) +
            '<meta name="twitter:card" content="summary_large_image">\n')


def data_day(t):
    """The day the tool's data last changed, for the sitemap; empty if it is not known."""
    d = {"trade/": TR, "rates/": RT, "city/": CT}.get(t["href"])
    return str(d["updated"])[:10] if d and re.match(r"\d{4}-\d\d-\d\d", str(d["updated"])) else ""


def page_leads(path):
    """The page's own opening sentence in Armenian and in English: it is also what search engines show under the title."""
    s = open(path, encoding="utf-8").read()
    found = [re.sub(r"<[^>]+>|\\u00ad|&shy;", "", m[1]) for m in re.findall(r"\b(?:lead|stand):\s*([\"'`])(.*?)\1", s)]
    hy = next((x for x in found if re.search("[\u0561-\u0587]", x)), "")
    en = next((x for x in found if x and x != hy), "")
    if not hy or not en:
        fail(f"{path}: opening sentence (lead or stand) not found in both languages")
    return hy, en


two_lang = [t for t in tools if not t.get("page")]
for t in two_lang:
    # These pages open in Armenian; ?lang=en shows the same page in English. Tell search engines both exist.
    # One static file serves both, so the canonical link is set in the browser, without filters and other parameters.
    u = SITE_URL + t["href"]
    hy, en = page_leads(os.path.join(SITE, t["href"], "index.html"))
    tags = (f'<link rel="alternate" hreflang="hy" href="{u}">\n<link rel="alternate" hreflang="en" href="{u}?lang=en">\n'
            f'<link rel="alternate" hreflang="x-default" href="{u}">\n'
            f'<meta name="description" content="{E(hy)}">\n'
            "<script>(function(){var l=document.createElement('link'),en=new URLSearchParams(location.search).get('lang')==='en';l.rel='canonical';"
            f"l.href='{u}'+(en?'?lang=en':'');document.head.appendChild(l);"
            f"if(en)document.querySelector('meta[name=description]').content={json.dumps(en, ensure_ascii=False)}}})()</script>\n"
            + og_tags(u, f"{t['label']} | {NAME}", t["text"]))
    if t["href"] == "productivity/":
        tags += ld_script(org_ld(), prod_dataset_ld())
    add_head(os.path.join(SITE, t["href"], "index.html"), tags)
extra_urls = []   # pages that are neither in web/pages nor in the tools list
if os.path.exists(NAV_TOOL):   # the Navigator tool itself, behind its landing page
    nav_t = next(t for t in CFG["tools"] if t["href"] == "tools/navigator/")
    u = SITE_URL + "tools/navigator/start/"
    add_head(NAV_TOOL, f'<link rel="canonical" href="{u}">\n' + og_tags(u, f"{nav_t['label']} | {NAME}", nav_t["text"]))
    extra_urls.append("tools/navigator/start/")

# sitemap.xml. A date is given only where the real date of the data is known: search engines ignore dates that change every day.
sm = ['<?xml version="1.0" encoding="UTF-8"?>',
      '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
for h in sorted([h for h, (_, _, moved) in pages_meta.items() if not moved] + extra_urls):
    sm.append(f"<url><loc>{SITE_URL}{h}</loc></url>")
for t in two_lang:
    u, d = SITE_URL + t["href"], data_day(t)
    more = ((f"<lastmod>{d}</lastmod>" if d else "") + f'<xhtml:link rel="alternate" hreflang="hy" href="{u}"/>'
            f'<xhtml:link rel="alternate" hreflang="en" href="{u}?lang=en"/>')
    sm += [f"<url><loc>{u}</loc>{more}</url>", f"<url><loc>{u}?lang=en</loc>{more}</url>"]
sm.append("</urlset>")
open(os.path.join(SITE, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(sm) + "\n")

# robots.txt: every crawler is welcome, AI assistants and their search tools included (Jigyar, 19 Dec 2026: AI should use our data).
AI_BOTS = ["Googlebot", "Bingbot", "Google-Extended", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot",
           "Claude-User", "PerplexityBot", "Perplexity-User", "Applebot", "Applebot-Extended", "CCBot", "meta-externalagent",
           "MistralAI-User", "DuckAssistBot", "YandexBot"]
open(os.path.join(SITE, "robots.txt"), "w", encoding="utf-8").write(
    "# All crawlers, including AI assistants, may read and cite this site.\n"
    + "".join(f"User-agent: {b}\n" for b in AI_BOTS) + "Allow: /\n\nUser-agent: *\nAllow: /\n\n"
    + f"Sitemap: {SITE_URL}sitemap.xml\n")

# llms.txt (llmstxt.org): a short map of the site for AI assistants, made only from text already on the site.
def _md(t):
    return html.unescape(re.sub(r"<[^>]+>", "", t))
home_desc = pages_meta.get("", ("", "", False))[1]
lines = [f"# {FULL}", "", f"> {_md(home_desc)}", "", f"Website: {SITE_URL}", ""]
lines += ["## Tools", ""] + [f"- [{t['label']}]({tool_url(SITE_URL, t)}): {t['text']}" for t in menu_tools] + [""]
data_t = [t for t in tools if t.get("kind") == "dataset"]
if data_t:
    lines += ["## Data", ""] + [f"- [{t['label']}]({SITE_URL}{t['href']}?lang=en): {t['text']}" for t in data_t]
    if os.path.exists(os.path.join(SITE, "productivity", "productivity.csv")) or os.path.exists(os.path.join(DATA, "productivity", "productivity.csv")):
        lines.append(f"- [Productivity Monitor, CSV download]({SITE_URL}productivity/productivity.csv)")
    lines.append("")
lines += ["## Reports", "", *(f"- [{r['title']}]({report_url(r)}): {r['llms']} PDF: {SITE_URL}reports/{r['slug']}.pdf" for r in REPORTS), ""]
if any(map(coming, EVENTS)):
    lines += ["## Upcoming events", "", *(f"- [{e['title']}]({SITE_URL}events/{e['slug']}/): {fmt_date(e['date'])}, {event_kind(e)}. {e['line']}" for e in EVENTS if coming(e)), ""]
if CFG.get("data_license"):
    lines += [f"Data licence: {CFG['data_license']}", ""]
lines += ["## About", ""]
for h in ("about/", "data/", "data/armenia/", "reports/", "tools/"):
    if h in pages_meta:
        lines.append(f"- [{_md(pages_meta[h][0]).split(' | ')[0]}]({SITE_URL}{h}): {_md(pages_meta[h][1])}")
open(os.path.join(SITE, "llms.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

# ---------- 3. assets ----------
shutil.copytree(os.path.join(WEB, "assets"), os.path.join(SITE, "assets"), dirs_exist_ok=True)
for r in REPORTS:   # links to the files of a renamed report keep working: the old names give the new files
    for o in r.get("was", []):
        for end in (".pdf", "-data.zip"):
            if os.path.exists(os.path.join(SITE, "reports", r["slug"] + end)):
                shutil.copyfile(os.path.join(SITE, "reports", r["slug"] + end), os.path.join(SITE, "reports", o + end))
if not ARM_ON:
    shutil.rmtree(os.path.join(SITE, "assets", "armenia"), ignore_errors=True)
    for f in ("tools/armenia.webp", "tools/armenia-1080.webp", "share/armenia.jpg"):
        if os.path.exists(os.path.join(SITE, "assets", f)):
            os.remove(os.path.join(SITE, "assets", f))

# ---------- 3b. fresh files ----------
# Browsers may keep a file for ten minutes. So every style, script and picture carries a version made from its content
# (site.css?v=1a2b3c4d): a changed file has a new address, and a new page can never be shown with an old style or picture.
# Fonts stay as they are: they do not change, and a preload must have the same address as the one in the style.
FRESH = re.compile(r'(?<![\w./:-])((?:' + re.escape(SITE_URL) + r'|/|(?:\.\./)+)?(?:assets|vendor)/[\w./-]+?\.(?:css|js|webp|png|jpe?g|svg|json))(?![\w.?])')
versions = {}


def fresh(path):
    """The page with a version on the address of each of our own files."""
    page = open(path, encoding="utf-8").read()
    base = re.search(r'<base href="([^"]*)"', page)                    # the trade tool has one
    here = os.path.join(os.path.dirname(path), base.group(1) if base else "")

    def one(m):
        u = m.group(1)
        f = (os.path.join(SITE, u[len(SITE_URL):]) if u.startswith(SITE_URL) else os.path.join(SITE, u[1:]) if u.startswith("/") else os.path.join(here, u))
        f = os.path.normpath(f)
        if f not in versions:
            versions[f] = hashlib.sha256(open(f, "rb").read()).hexdigest()[:8] if os.path.isfile(f) else ""
        return f"{u}?v={versions[f]}" if versions[f] else u
    new = FRESH.sub(one, page)
    if new != page:
        open(path, "w", encoding="utf-8").write(new)


for folder, _, files in os.walk(SITE):
    for f in files:
        if f.endswith(".html"):
            fresh(os.path.join(folder, f))
            m = re.search(r'(?:assets|vendor)/[\w./-]+\.(?:css|js|webp|png|jpg|svg)["\s\']', open(os.path.join(folder, f), encoding="utf-8").read())
            if m:
                fail(f"{os.path.join(folder, f)}: {m.group(0)} has no version, so browsers could show an old one.")

# ---------- 3c. a tool or an event opens in a new tab ----------
# Jigyar, 2 Jan 2027: the page a visitor comes from stays open behind the tool. So every link to a tool or its landing page,
# the Start button on a landing page included, opens a new tab. Datasets, reports and the other pages open in the same tab.
# The page of an event opens in a new tab too, and the list of events stays open (Jigyar, 2 Jan 2027).
TOOL_PAGES = {p for t in menu_tools for p in (t["href"], t.get("landing")) if p} | {"tools/navigator/start/"}
EVENT_PAGES = {f"events/{e['slug']}/" for e in EVENTS}
SCRIPT_OR_A = re.compile(r"<script\b.*?</script>|<a\b[^>]*>", re.S)


def new_tabs(path):
    """Mark the links to a tool or an event so that they open in a new tab. Links inside scripts are left alone."""
    page = open(path, encoding="utf-8").read()
    if "This page has moved" in page:
        return 0
    rel = os.path.relpath(path, SITE).replace(os.sep, "/")
    me = SITE_URL + re.sub(r"index\.html$", "", rel)
    base = re.search(r'<base href="([^"]*)"', page)                    # the trade tool has one
    at = urllib.parse.urljoin(me, base.group(1)) if base else me
    count = 0

    def one(m):
        nonlocal count
        tag = m.group(0)
        h = None if tag.startswith("<script") else re.search(r'\shref="([^"]*)"', tag)
        if not h or " target=" in tag:
            return tag
        u = re.split(r"[?#]", urllib.parse.urljoin(at, html.unescape(h.group(1))))[0]
        if u == me or not u.startswith(SITE_URL) or u[len(SITE_URL):] not in TOOL_PAGES | EVENT_PAGES:
            return tag
        count += 1
        return tag[:-1] + ' target="_blank" rel="noopener">'
    new = SCRIPT_OR_A.sub(one, page)
    if count:
        open(path, "w", encoding="utf-8").write(new)
    return count


tabs = sum(new_tabs(os.path.join(folder, f)) for folder, _, files in os.walk(SITE) for f in files if f.endswith(".html"))
if not tabs:
    fail("no link to a tool opens in a new tab: the links or the addresses of the tools have changed.")

# ---------- 4. checks ----------
need = (["index.html", "trade/index.html", "support/index.html", "assets/site.css", "assets/site.js", "assets/motion.js", "assets/fast.js",
         "sitemap.xml", "robots.txt", "llms.txt", "404.html", "assets/logo-1024.png", "assets/share.jpg", "assets/fonts.css",
         "assets/fonts/inter-latin-wght-normal.woff2", "assets/fonts/newsreader-display-latin.woff2"]
        + [n["href"] + "index.html" for n in CFG["nav"]])
missing = [p for p in need if not os.path.exists(os.path.join(SITE, p))]
if missing:
    fail("missing after build: " + ", ".join(missing))
for rel in written:
    s = open(os.path.join(SITE, rel), encoding="utf-8").read()
    if "{{" in s:
        fail(f"{rel}: a {{{{...}}}} placeholder was not filled in.")
for t in [t for t in tools if not t.get("page")]:
    if not re.search(r'id="pq-hd"|<header class="hd"', open(os.path.join(SITE, t["href"], "index.html"), encoding="utf-8").read()):
        fail(f'{t["href"]}: the site header is missing.')
note(f"institute site built ({len(written)} pages; tools in menu: {', '.join(t['label'] for t in tools)}; "
     f"data: trade {'yes' if TR else 'no'}, productivity {'yes' if PF else 'no'}, city {'yes' if CT else 'no'}, rates {'yes' if RT else 'no'}).")
