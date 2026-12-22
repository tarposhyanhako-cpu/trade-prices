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
3. Copies web/assets/ to site/assets/.
   Also writes what search engines and AI assistants read: sitemap.xml,
   robots.txt, llms.txt, canonical links, link previews and structured data.
4. Checks the result and stops with an error if something is missing, so a
   broken site is never published (the live site then stays as it was).

Tools that a run did not build (for example city prices before its first
checked month) are left out of the Tools menu automatically.
"""
import csv, datetime, html, json, os, re, shutil, sys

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


def with_bar(page, root, home, dark=False, here="tools/"):
    """Put the site header (logo and menu) at the top of a tool page. The tool keeps its own look:
    the header sits in a shadow root, so the site's CSS and the tool's CSS do not touch each other.
    On the tools with a black top block (productivity, rates) the header is black too, as on Bruegel's dataset pages."""
    if 'id="pq-hd"' in page:
        return page
    css = open(os.path.join(WEB, "assets", "site.css"), encoding="utf-8").read()
    host_vars = re.search(r":root\s*\{[^}]*\}", css).group(0).replace(":root", ":host", 1)
    extra = (":host{display:block;position:relative;z-index:100;font-family:var(--sans)}"
             ".dd-link{display:none}")
    if dark:
        extra += (".hd{background:#000;border-bottom:0}.logo,.wm-n{color:#fff}.wm2 .wm-d{color:#C7CCD3}.mk-r{stroke:#fff}"
                  ".menu-btn{background:#000;color:#fff;border-color:#fff}"
                  "@media (min-width:981px){#nav>ul>li>a,.dd-btn,#nav>ul>li>a[aria-current=page]{color:#fff}#nav>ul>li>a:hover,.dd-btn:hover,.dd-btn.cur,.dd.open .dd-btn{color:#fff}"
                  "#nav .nav-sup a{color:#fff;border-left-color:#3A3F47}}")
    hdr = header(root, here).split('<header', 1)[1]
    fonts = (f'<style>@font-face{{font-family:"Source Sans 3";font-style:normal;font-weight:200 900;font-display:swap;'
             f'src:url({root}assets/fonts/source-sans-3-latin-wght-normal.woff2) format("woff2")}}'
             f'@font-face{{font-family:"Source Serif 4";font-style:normal;font-weight:200 900;font-display:swap;'
             f'src:url({root}assets/fonts/source-serif-4-latin-opsz-normal.woff2) format("woff2")}}'
             f'@font-face{{font-family:"Inter";font-style:normal;font-weight:100 900;font-display:swap;'
             f'src:url({root}assets/fonts/inter-latin-wght-normal.woff2) format("woff2")}}'
             f'@font-face{{font-family:"Newsreader";font-style:normal;font-weight:200 800;font-display:swap;'
             f'src:url({root}assets/fonts/newsreader-latin-wght-normal.woff2) format("woff2")}}</style>')
    bar = (f'{fonts}<div id="pq-hd" lang="en"><template shadowrootmode="open">'
           f'<link rel="stylesheet" href="{root}assets/site.css"><style>{host_vars}{extra}</style>'
           f'<div class="js"><header{hdr}</div></template></div>'
           f'<script src="{root}assets/site.js" defer></script>')
    if dark:
        out, n = re.subn(r'<div class="dark">', lambda m: m.group(0) + "\n" + bar, page, count=1)
    else:
        out, n = re.subn(r"<body[^>]*>", lambda m: m.group(0) + "\n" + bar, page, count=1)
    if n != 1:
        fail("a tool page has no place to put the site header in.")
    return out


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
        return {"built": q["built"], "latest": q["latest"], "first": q["first"], "n": q["n_products"],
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
        return {"built": meta["built"], "month": meta["month"], "n": len(cities), "home": meta["home"], "items": len(meta["items"]),
                "cities": cities, "label": label, "pts": pts}
    except Exception as e:
        note("city figures skipped: " + str(e))
        return None


def load_rates():
    p = os.path.join(SITE, "rates", "data", "rates.json")   # written by R/rates_build.R in this run
    try:
        r = json.load(open(p, encoding="utf-8"))
        usd = {k.split("|")[0]: {row[0]: row[2] for row in v} for k, v in r["m"].items() if k.endswith("|USD")}
        return {"built": r["built"], "first": r["first"], "last": r["last"], "days": r["days"], "usd": usd}
    except Exception as e:
        note("rates figures skipped: " + str(e))
        return None


TR = load_trade() if "trade/" in has else None
PF = load_prod() if "productivity/" in has else None
CT = load_city() if "city/" in has else None
RT = load_rates() if "rates/" in has else None

# ---------- charts (flat SVG) ----------
INK, MUTE, RULE, RED, BLUE, GREY = "#1D2733", "#5B6573", "#D6DADF", "#B1252E", "#1F4E8C", "#9AA3AF"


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
    cs = [("ARM", RED, 2.4), ("POL", BLUE, 1.6), ("TUR", GREY, 1.4), ("GEO", "#6B7A8F", 1.4)]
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
        col = RED if c == home else "#B8C2CF"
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
    mark = ('<svg class="mk" viewBox="0 0 60 60" aria-hidden="true"><path class="mk-r" d="M50.57,18.64 A24,24 0 1 1 28.95,7.02" fill="none" stroke-width="5.5"/>'
            '<path class="mk-w" d="M30.74,29.58 L32.41,2.28 A27.35,27.35 0 0 1 52.14,12.56 Z"/></svg>')
    if DESC:   # name on the first line, what it is on the second
        return (f'<a class="logo {cls}" href="{{root}}">{mark}<span class="wm wm2"><span class="wm-n">{E(NAME)}</span>'
                f'<span class="wm-d">{E(DESC)}</span></span></a>')
    if NAME.lower().startswith("institute for "):
        return f'<a class="logo {cls}" href="{{root}}">{mark}<span class="wm"><span>{E(NAME[:13])}</span><span>{E(NAME[14:])}</span></span></a>'
    return f'<a class="logo {cls}" href="{{root}}">{mark}<span class="wm"><span>{E(NAME)}</span></span></a>'


def prod_chart(root):
    # Data page: the chart that draws itself (motion.js). Real series from the productivity dataset.
    if not PF:
        return ""
    ph, nm = PF["ph"], PF["names"]
    yrs = [y for y in sorted(ph["ARM"]) if y >= 2008 and y in ph["GEO"] and y in ph["POL"]]
    if len(yrs) < 5:
        return ""
    data = {c: [[y, round(ph[c][y], 2)] for y in yrs] for c in ("ARM", "GEO", "POL")}
    names = {c: nm.get(c, c) for c in data}
    return (f'<section class="sec pc-sec"><div class="in"><div class="sh"><h2>Output per hour worked, {yrs[0]} to {yrs[-1]}</h2></div>'
            f'<p class="pc-sub">GDP per hour worked, US$ at PPP. Armenia compared with Georgia and Poland. Move the pointer over the chart to read each year.</p>'
            f'<figure class="pchart" data-series="{E(json.dumps(data))}" data-names="{E(json.dumps(names))}">'
            f'<svg role="img" aria-label="Line chart of GDP per hour worked in Armenia, Georgia and Poland, {yrs[0]} to {yrs[-1]}"></svg>'
            f'<span class="pc-tip" aria-hidden="true"></span>'
            f'<figcaption>Source: Productica productivity dataset (Armstat for Armenia). <a href="{tool_url(root, next(t for t in CFG["tools"] if t["href"] == "productivity/"))}">Explore the full dataset</a></figcaption></figure></div></section>')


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


def header(root, here):
    def col(t):
        u = tool_updated(t)
        return (f'<a class="mm-col" href="{tool_url(root, t)}"><span class="mm-t">{E(t["label"])}</span>'
                f'<span class="mm-d">{E(t["text"])}</span>{f"<span class=mm-u>{E(u)}</span>" if u else ""}</a>')
    def soon(t):
        # A tool that is announced but not built yet (Jigyar, 19 Dec 2026): it links to its card on the Tools page.
        return (f'<a class="mm-col" href="{root}{t["href"]}"><span class="mm-t">{E(t["label"])}</span>'
                f'<span class="mm-d">{E(t["text"])}</span><span class="mm-u">{E(t["note"])}</span></a>')
    nav = []
    for n in CFG["nav"]:
        cur = ' aria-current="page"' if here == n["href"] else ""
        if n.get("menu") == "tools" and len(menu_tools) > 1:
            # Without JavaScript the plain link shows; with it, the button that opens the panel.
            nav.append(f'<li class="dd"><a class="dd-link" href="{root}{n["href"]}"{cur}>{E(n["label"])}</a>'
                       f'<button type="button" class="dd-btn{" cur" if cur else ""}" aria-expanded="false" aria-controls="tools-menu">{E(n["label"])}</button>'
                       f'<div class="mm" id="tools-menu"><div class="in"><div class="mm-intro"><p class="mm-h">Tools</p>'
                       f'<p>Interactive data on Armenia\'s economy.</p>'
                       f'<a class="btn-sq" href="{root}{n["href"]}">All tools</a></div>{"".join(col(t) for t in menu_tools)}{"".join(soon(t) for t in CFG.get("tools_soon", []))}</div></div></li>')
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
    return (
        f'<footer class="ft"><div class="in ft-top">'
        f'<div class="ft-brand">{wordmark("logo-inv").replace("{root}", root or "./")}'
        f'<p class="ft-m">{E(SHORT)} helps Armenia raise its productivity and compete in world markets, through open, fact-based research, data and debate.</p>'
        f'<a class="btn-sq ft-btn" href="{root}support/">Support {E(SHORT)}</a></div>'
        + lst("Our work", work) + lst("Events and media", media) + lst("Institute", inst) +
        f'<div><p class="ft-h">Contact</p><address class="ft-ad">{mail}<span>Azatutyan Street, 2nd Line</span>'
        f'<span>Jrvezh 2227, Kotayk Province</span><span>Armenia</span></address></div>'
        f'</div><div class="in ft-base"><span>© {datetime.date.today().year} {E(FULL)}</span>'
        f'<span class="ft-legal"><a href="{root}imprint/">Imprint</a><a href="{root}privacy/">Privacy</a></span></div></footer>')


# ---------- the site header on every tool page ----------
for t in [t for t in tools if not t.get("page")]:   # the tool pages were copied into site/ by their own build steps (trade above)
    tp = os.path.join(SITE, t["href"], "index.html")
    page = open(tp, encoding="utf-8").read()   # read before the file is opened for writing
    root = "" if t["href"] == "trade/" else "../" * t["href"].count("/")   # the trade page has <base href="../">
    open(tp, "w", encoding="utf-8").write(with_bar(page, root, root or "./", dark='<div class="dark">' in page,
                                                                 here="data/" if t.get("kind") == "dataset" else "tools/"))
if os.path.exists(NAV_TOOL):   # the Navigator tool itself, one level below its landing page
    page = open(NAV_TOOL, encoding="utf-8").read()
    open(NAV_TOOL, "w", encoding="utf-8").write(with_bar(page, "../../../", "../../../"))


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
        items.append((TR["built"], "Data update", "trade/",
                      f"Export and Import Price Monitor: UN Comtrade data to {fmt_month(TR['latest'])}",
                      f"Average prices for {TR['n']:,} products, by partner country, monthly from {fmt_month(TR['first'])}."))
    if CT:
        items.append((CT["built"], "Data update", "city/",
                      f"City prices for {fmt_month(CT['month'])}: Yerevan and {CT['n'] - 1} other cities",
                      "Restaurants, shops, transport, home and bills, sport and leisure, children, clothes and salaries, item by item."))
    if PF:
        items.append(("", "Dataset", "productivity/",
                      f"Productivity Monitor, {PF['first']} to {PF['last']}",
                      "Output per hour, per worker and per person, capital per hour and total factor productivity."))
    if RT:
        items.append((RT["built"], "Dataset", "rates/",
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
    """Organization: only facts that are on the site already (name, address from the footer, logo)."""
    return {"@type": "Organization", "@id": SITE_URL + "#org", "name": NAME, "alternateName": FULL, "url": SITE_URL,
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


def ld_script(*items):
    items = [i for i in items if i]
    if not items:
        return ""
    data = {"@context": "https://schema.org", "@graph": items}
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"


def seo_head(here, title, desc, body):
    """Canonical link, link previews (Open Graph) and structured data for an institute page."""
    url = SITE_URL + here
    moved = "This page has moved" in body
    canon = SITE_URL + "tools/edge/" if (moved and here == "data/edge/") else url
    out = [f'<link rel="canonical" href="{canon}">\n']
    out.append(f'<meta property="og:type" content="website">\n<meta property="og:site_name" content="{E(NAME)}">\n'
               f'<meta property="og:title" content="{E(title)}">\n<meta property="og:description" content="{E(desc)}">\n'
               f'<meta property="og:url" content="{canon}">\n<meta property="og:image" content="{SITE_URL}assets/art/mountain-1200.jpg">\n'
               '<meta name="twitter:card" content="summary_large_image">\n')
    if here == "":
        out.append(ld_script(org_ld(), {"@type": "WebSite", "@id": SITE_URL + "#site", "name": NAME, "alternateName": FULL,
                                        "url": SITE_URL, "inLanguage": "en", "publisher": {"@id": SITE_URL + "#org"}}))
    elif here == "data/":
        out.append(ld_script(org_ld(), prod_dataset_ld()))
    elif here == "about/":
        out.append(ld_script(org_ld(), {"@type": "AboutPage", "url": url, "about": {"@id": SITE_URL + "#org"}}))
    return "".join(out)
# Armenia's Economy (data/armenia/). While its workbook still holds sample numbers ("sample": true in web/assets/armenia/data.js)
# the page and its card are left out, so invented numbers can never be published. PREVIEW=1 builds it anyway, for a preview.
ARM_JS = os.path.join(WEB, "assets", "armenia", "data.js")
ARM_SAMPLE = os.path.exists(ARM_JS) and '"sample":true' in open(ARM_JS, encoding="utf-8").read()
ARM_ON = os.path.exists(ARM_JS) and (not ARM_SAMPLE or os.environ.get("PREVIEW") == "1")
if not ARM_ON:
    note("Armenia's Economy left out: its data is still sample data.")
for dirpath, _, files in os.walk(PAGES):
    if not ARM_ON and os.path.relpath(dirpath, PAGES).replace(os.sep, "/") == "data/armenia":
        continue
    for f in files:
        if not f.endswith(".html"):   # files beside a page (for example a CSV download) are copied as they are
            rel_f = os.path.relpath(os.path.join(dirpath, f), PAGES)
            os.makedirs(os.path.dirname(os.path.join(SITE, rel_f)), exist_ok=True)
            shutil.copyfile(os.path.join(dirpath, f), os.path.join(SITE, rel_f))
            continue
        rel = os.path.relpath(os.path.join(dirpath, f), PAGES).replace(os.sep, "/")
        here = rel[:-len("index.html")] if rel.endswith("index.html") else rel
        root = "../" * rel.count("/")
        raw = open(os.path.join(dirpath, f), encoding="utf-8").read()
        m = re.match(r"\s*<!--\s*title:\s*(.*?)\s*\n\s*description:\s*(.*?)\s*-->\s*\n", raw, re.S)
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
        if "{{prod_chart}}" in body:
            body = body.replace("{{prod_chart}}", prod_chart(root))
        if "{{about_tools}}" in body:
            body = body.replace("{{about_tools}}", about_tools(root))
        body = re.sub(r"\{\{#armenia\}\}(.*?)\{\{/armenia\}\}", (lambda m: m.group(1)) if ARM_ON else "", body, flags=re.S).replace("{{armenia_tag}}", " (mockup)" if ARM_SAMPLE else "")
        for t in CFG["tools"]:   # {{tool:trade/}} in a page becomes the link to that tool
            body = body.replace("{{tool:" + t["href"] + "}}", tool_url(root, t))
        body = (body.replace("{{name}}", E(NAME)).replace("{{full}}", E(FULL)).replace("{{short}}", E(SHORT)).replace("{{adj}}", E(ADJ))
                    .replace("{{email}}", E(CFG["email"])).replace("{{root}}", root))
        page = (
            '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<meta name="x-site-page" content="institute">\n'
            f'<title>{E(full_title)}</title>\n<meta name="description" content="{E(desc)}">\n'
            f'{seo_head(here, full_title, desc, body)}'
            f'<link rel="icon" href="{root}assets/icon.svg" type="image/svg+xml">\n'
            '<meta name="theme-color" content="#14294A">\n'
            # Bing Webmaster Tools ownership check for productica.org (20-21 Dec 2026). Keep it, or Bing drops the site.
            '<meta name="msvalidate.01" content="8C9B84EAB437DB916AF57A5BB335EF08">\n'
            # 'fv' marks the first page of a visit: the logo sets itself once (motion.css).
            "<script>document.documentElement.className='js';try{if(!sessionStorage.getItem('pq-v')){document.documentElement.className='js fv';sessionStorage.setItem('pq-v','1')}}catch(e){}</script>\n"
            f'<link rel="preload" href="{root}assets/fonts/inter-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>\n'
            f'<link rel="preload" href="{root}assets/fonts/newsreader-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>\n'
            f'<link rel="stylesheet" href="{root}assets/site.css">\n'
            f'<link rel="stylesheet" href="{root}assets/motion.css">\n'
            f'<script src="{root}assets/site.js" defer></script>\n<script src="{root}assets/motion.js" defer></script>\n{hl_js(root, body)}</head>\n<body>\n'
            f'{header(root, here)}\n<main id="main">\n{body}</main>\n{footer(root)}\n</body>\n</html>\n')
        out = os.path.join(SITE, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, "w", encoding="utf-8").write(page)
        written.append(rel)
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
            f'<meta property="og:url" content="{url}">\n<meta property="og:image" content="{SITE_URL}assets/art/mountain-1200.jpg">\n'
            '<meta name="twitter:card" content="summary_large_image">\n')


def data_day(t):
    """The day the tool's data was last built, for the sitemap; empty if it is not known."""
    d = {"trade/": TR, "rates/": RT, "city/": CT}.get(t["href"])
    return str(d["built"])[:10] if d and re.match(r"\d{4}-\d\d-\d\d", str(d["built"])) else ""


two_lang = [t for t in tools if not t.get("page")]
for t in two_lang:
    # These pages open in Armenian; ?lang=en shows the same page in English. Tell search engines both exist.
    # One static file serves both, so the canonical link is set in the browser, without filters and other parameters.
    u = SITE_URL + t["href"]
    tags = (f'<link rel="alternate" hreflang="hy" href="{u}">\n<link rel="alternate" hreflang="en" href="{u}?lang=en">\n'
            f'<link rel="alternate" hreflang="x-default" href="{u}">\n'
            "<script>(function(){var l=document.createElement('link');l.rel='canonical';"
            f"l.href='{u}'+(new URLSearchParams(location.search).get('lang')==='en'?'?lang=en':'');document.head.appendChild(l)}})()</script>\n"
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
if CFG.get("data_license"):
    lines += [f"Data licence: {CFG['data_license']}", ""]
lines += ["## About", ""]
for h in ("about/", "data/", "reports/", "tools/"):
    if h in pages_meta:
        lines.append(f"- [{_md(pages_meta[h][0]).split(' | ')[0]}]({SITE_URL}{h}): {_md(pages_meta[h][1])}")
open(os.path.join(SITE, "llms.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

# ---------- 3. assets ----------
shutil.copytree(os.path.join(WEB, "assets"), os.path.join(SITE, "assets"), dirs_exist_ok=True)
if not ARM_ON:
    shutil.rmtree(os.path.join(SITE, "assets", "armenia"), ignore_errors=True)
    if os.path.exists(os.path.join(SITE, "assets", "tools", "armenia.jpg")):
        os.remove(os.path.join(SITE, "assets", "tools", "armenia.jpg"))

# ---------- 4. checks ----------
need = (["index.html", "trade/index.html", "support/index.html", "assets/site.css", "assets/site.js",
         "sitemap.xml", "robots.txt", "llms.txt", "assets/logo-1024.png", "assets/fonts/source-sans-3-latin-wght-normal.woff2", "assets/fonts/source-serif-4-latin-opsz-normal.woff2"]
        + [n["href"] + "index.html" for n in CFG["nav"]])
missing = [p for p in need if not os.path.exists(os.path.join(SITE, p))]
if missing:
    fail("missing after build: " + ", ".join(missing))
for rel in written:
    s = open(os.path.join(SITE, rel), encoding="utf-8").read()
    if "{{" in s:
        fail(f"{rel}: a {{{{...}}}} placeholder was not filled in.")
for t in [t for t in tools if not t.get("page")]:
    if 'id="pq-hd"' not in open(os.path.join(SITE, t["href"], "index.html"), encoding="utf-8").read():
        fail(f'{t["href"]}: the site header is missing.')
note(f"institute site built ({len(written)} pages; tools in menu: {', '.join(t['label'] for t in tools)}; "
     f"data: trade {'yes' if TR else 'no'}, productivity {'yes' if PF else 'no'}, city {'yes' if CT else 'no'}, rates {'yes' if RT else 'no'}).")
