"""Build the institute website into site/, around the three tools.

Run from the repository root, AFTER every tool step and right before the
publish step:   python3 web/build.py

What it does
1. Moves the trade prices tool from the site root to site/trade/ (a copy of
   site/index.html with <base href="../"> so it still reads site/data and
   site/vendor). site/index.html stays the trade tool's source file in git,
   so R/build.R and R/check.R need no change.
2. Writes the institute pages (web/pages/**) into site/, with the shared
   header (with the Tools menu) and footer, and the name from web/config.json.
   Key figures and the home page chart are computed here from the checked
   data in the repository (data/productivity, data/city/published). If that
   data is missing, those blocks are simply left out.
3. Copies web/assets/ to site/assets/.
4. Checks the result and stops with an error if something is missing, so a
   broken site is never published (the live site then stays as it was).

Tools that a run did not build (for example city prices before its first
checked month) are left out of the Tools menu automatically.
"""
import csv, html, json, os, re, shutil, sys

ROOT = os.getcwd()
WEB = os.path.join(ROOT, "web")
SITE = os.path.join(ROOT, "site")
CFG = json.load(open(os.path.join(WEB, "config.json"), encoding="utf-8"))
E = html.escape


def fail(msg):
    print("web/build.py: " + msg, file=sys.stderr)
    sys.exit(1)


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
os.makedirs(os.path.join(SITE, "trade"), exist_ok=True)
open(os.path.join(SITE, "trade", "index.html"), "w", encoding="utf-8").write(trade)

# Only list the tools this run actually built.
tools = [t for t in CFG["tools"] if os.path.exists(os.path.join(SITE, t["href"], "index.html"))]
left_out = [t["label"] for t in CFG["tools"] if t not in tools]
if left_out:
    print("web/build.py: not built in this run, left out of the Tools menu: " + ", ".join(left_out))
has = {t["href"] for t in tools}

# ---------- icons ----------
ICON = {
    "trade": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 8h13l-3-3M20 16H7l3 3" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "productivity": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20V14M10 20V10M16 20V6M3 20h18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/><path d="M15 3h5v5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "city": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 21h18M5 21V9l5-3v15M10 21V4l9 4v13M13 10h3M13 14h3M7 12h1M7 16h1" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
}
ARROW = '<svg class="arr" viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8h10M9 4l4 4-4 4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'
MARK = ('<svg class="mk" viewBox="0 0 40 40" aria-hidden="true"><rect width="40" height="40" rx="6" fill="var(--navy)"/>'
        '<rect x="9" y="22" width="5" height="9" rx="1" fill="#fff" opacity=".55"/><rect x="17.5" y="16" width="5" height="15" rx="1" fill="#fff" opacity=".8"/>'
        '<rect x="26" y="9" width="5" height="22" rx="1" fill="var(--accent)"/></svg>')


def wordmark():
    n = CFG["name"]
    if n.lower().startswith("institute for "):
        return f'<span class="wm"><small>{E(n[:13])}</small><b>{E(n[14:])}</b></span>'
    return f'<span class="wm"><b>{E(n)}</b></span>'


# ---------- figures from checked data ----------
def productivity_figures():
    p = os.path.join(ROOT, "data", "productivity", "productivity.csv")
    if not os.path.exists(p):
        return None
    try:
        rows = list(csv.DictReader(open(p, encoding="utf-8")))

        def series(iso, var):
            out = {}
            for r in rows:
                if r["iso3"] == iso and r["variable"] == var and r["value"] not in ("", "NA"):
                    out[int(r["year"])] = float(r["value"])
            return out
        arm, usa = series("ARM", "gdp_per_hour_ppp"), series("USA", "gdp_per_hour_ppp")
        yrs = sorted(y for y in arm if y in usa)
        if len(yrs) < 5:
            return None
        ratio = [(y, 100 * arm[y] / usa[y]) for y in yrs]
        countries = len({r["iso3"] for r in rows})
        first = min(int(r["year"]) for r in rows)
        return {"ratio": ratio, "countries": countries, "first": first, "arm": arm[yrs[-1]], "year": yrs[-1]}
    except Exception as e:  # never stop the site for a figure
        print("web/build.py: productivity figures skipped: " + str(e))
        return None


def city_figures():
    p = os.path.join(ROOT, "data", "city", "published")
    try:
        meta = json.load(open(os.path.join(p, "meta.json"), encoding="utf-8"))
        cities = json.load(open(os.path.join(p, "cities.json"), encoding="utf-8"))
        return {"cities": len(cities), "month": meta["month"]}
    except Exception:
        return None


PF, CF = productivity_figures(), city_figures()
MONTHS = "January February March April May June July August September October November December".split()


def hero_chart(root):
    if not PF or "productivity/" not in has:
        return ""
    data = PF["ratio"]
    W, H, L, R, T, B = 560, 300, 8, 64, 24, 36
    y0, y1 = 0, max(40, (int(max(v for _, v in data)) // 10 + 1) * 10)
    x = lambda i: L + (W - L - R) * i / (len(data) - 1)
    y = lambda v: T + (H - T - B) * (1 - (v - y0) / (y1 - y0))
    pts = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, (_, v) in enumerate(data))
    area = f"M{x(0):.1f},{y(y0):.1f} L" + pts.replace(" ", " L") + f" L{x(len(data) - 1):.1f},{y(y0):.1f} Z"
    grid = "".join(f'<line x1="{L}" x2="{W - R}" y1="{y(g):.1f}" y2="{y(g):.1f}"/><text x="{W - R + 10}" y="{y(g) + 4:.1f}">{g}%</text>'
                   for g in range(y0, y1 + 1, 10))
    ly, lv = data[-1]
    return (
        f'<a class="fc" href="{root}productivity/">'
        '<div class="fc-top"><span class="kicker">From our data</span><span class="fc-tag">Productivity tool</span></div>'
        f'<p class="fc-big"><span class="count" data-to="{lv:.0f}">{lv:.0f}</span><span>%</span></p>'
        f'<p class="fc-cap">Armenia\'s output per hour worked, as a share of the United States, {ly} (at purchasing power parity)</p>'
        f'<svg class="fc-chart" viewBox="0 0 {W} {H}" role="img" aria-label="Armenia output per hour as a share of the United States, {data[0][0]} to {ly}: from {data[0][1]:.0f}% to {lv:.0f}%">'
        '<defs><linearGradient id="fcg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F08A4B" stop-opacity=".45"/><stop offset="1" stop-color="#F08A4B" stop-opacity="0"/></linearGradient></defs>'
        f'<g class="fc-grid">{grid}</g><path class="fc-area" d="{area}" fill="url(#fcg)"/>'
        f'<polyline class="fc-line" points="{pts}" pathLength="1"/>'
        f'<circle cx="{x(len(data) - 1):.1f}" cy="{y(lv):.1f}" r="5.5" class="fc-dot"/>'
        f'<text class="fc-yr" x="{L}" y="{H - 8}">{data[0][0]}</text><text class="fc-yr" x="{W - R}" y="{H - 8}" text-anchor="end">{ly}</text></svg>'
        f'<span class="fc-go">Explore 27 economies {ARROW}</span></a>')


def stats():
    items = []
    if PF and "productivity/" in has:
        items.append((f'{PF["ratio"][-1][1]:.0f}%', f'Armenia\'s output per hour relative to the US, {PF["year"]}'))
        items.append((str(PF["countries"]), f'Economies compared on productivity since {PF["first"]}'))
    if "trade/" in has:
        items.append(("6-digit", "Every product Armenia trades, priced by partner country"))
    if CF and "city/" in has:
        y, m = CF["month"].split("-")
        items.append((str(CF["cities"]), f'Cities compared with Yerevan, {MONTHS[int(m) - 1]} {y}'))
    if len(items) < 2:
        return ""
    cells = "".join(f'<div class="st"><b>{E(v)}</b><span>{E(t)}</span></div>' for v, t in items)
    return f'<section class="stats" aria-label="Key figures"><div class="in">{cells}</div></section>'


# ---------- shared header and footer ----------
def header(root, here):
    tool_items = "".join(
        f'<li><a href="{root}{t["href"]}"><i class="ic">{ICON.get(t.get("icon"), "")}</i>'
        f'<span><b>{E(t["label"])}</b><small>{E(t["text"])}</small></span></a></li>' for t in tools)
    nav = [
        '<li class="dd"><button type="button" class="dd-btn" aria-expanded="false" aria-controls="tools-menu">'
        'Tools<svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M2 4l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.8"/></svg></button>'
        f'<div class="dd-menu" id="tools-menu"><div class="dd-head"><span class="kicker">Live data tools</span>'
        f'<p>Free, interactive, updated automatically. Every chart downloads as Excel or CSV.</p>'
        f'<a href="{root}#tools">See all tools {ARROW}</a></div><ul>{tool_items}</ul></div></li>']
    for n in CFG["nav"]:
        cur = ' aria-current="page"' if here == n["href"] else ""
        cls = ' class="nav-cta"' if n["href"] == "support/" else ""
        nav.append(f'<li{cls}><a href="{root}{n["href"]}"{cur}>{E(n["label"])}</a></li>')
    return (
        '<a class="skip" href="#main">Skip to content</a>'
        f'<div class="util"><div class="in"><span>{E(CFG["city"])} · Independent · Open data</span>'
        f'<a href="mailto:{E(CFG["email"])}?subject=Newsletter">Get our newsletter</a></div></div>'
        '<header class="hd"><div class="in">'
        f'<a class="logo" href="{root}" aria-label="{E(CFG["name"])}, home">{MARK}{wordmark()}</a>'
        '<button type="button" class="menu-btn" aria-expanded="false" aria-controls="nav"><span></span><span></span><span></span><em>Menu</em></button>'
        f'<nav id="nav" aria-label="Main"><ul>{"".join(nav)}</ul></nav>'
        '</div></header>')


def footer(root):
    tl = "".join(f'<li><a href="{root}{t["href"]}">{E(t["label"])}</a></li>' for t in tools)
    nl = "".join(f'<li><a href="{root}{n["href"]}">{E(n["label"])}</a></li>' for n in CFG["nav"])
    return (
        '<footer class="ft"><div class="in ft-top">'
        f'<div class="ft-brand"><a class="logo logo-inv" href="{root}">{MARK}{wordmark()}</a>'
        f'<p>{E(CFG["tagline"])}.</p><p class="ft-mail"><a href="mailto:{E(CFG["email"])}">{E(CFG["email"])}</a></p></div>'
        f'<div><p class="ft-h">Tools</p><ul>{tl}</ul></div>'
        f'<div><p class="ft-h">Institute</p><ul>{nl}</ul></div>'
        f'<div><p class="ft-h">Open by default</p><p>All data, code and models behind our work are public.</p>'
        f'<p><a class="ft-gh" href="https://github.com/tarposhyanhako-cpu/trade-prices">Source on GitHub {ARROW}</a></p></div>'
        f'</div><div class="in ft-base"><span>© {E(CFG["name"])} ({E(CFG["short"])})</span><span>{E(CFG["city"])}</span></div></footer>')


def tool_cards(root):
    out = []
    for i, t in enumerate(tools):
        out.append(
            f'<a class="tool reveal" style="--d:{i * 80}ms" href="{root}{t["href"]}">'
            f'<span class="tool-ic">{ICON.get(t.get("icon"), "")}</span>'
            f'<span class="tool-k">Live tool</span><h3>{E(t["label"])}</h3><p>{E(t["text"])}</p>'
            f'<span class="go">Open the tool {ARROW}</span></a>')
    return "".join(out)


# ---------- 2. pages ----------
PAGES = os.path.join(WEB, "pages")
written = []
for dirpath, _, files in os.walk(PAGES):
    for f in files:
        if not f.endswith(".html"):
            continue
        rel = os.path.relpath(os.path.join(dirpath, f), PAGES).replace(os.sep, "/")
        here = rel[:-len("index.html")] if rel.endswith("index.html") else rel
        root = "../" * rel.count("/")
        raw = open(os.path.join(dirpath, f), encoding="utf-8").read()
        m = re.match(r"\s*<!--\s*title:\s*(.*?)\s*\n\s*description:\s*(.*?)\s*-->\s*\n", raw, re.S)
        if not m:
            fail(f"web/pages/{rel}: first lines must be <!-- title: ... / description: ... -->")
        title, desc, body = m.group(1), m.group(2), raw[m.end():]
        full_title = f"{CFG['name']} ({CFG['short']})" if title == "{{name}}" else f"{title} · {CFG['short']}"
        body = (body.replace("{{tool_cards}}", tool_cards(root))
                    .replace("{{hero_chart}}", hero_chart(root))
                    .replace("{{stats}}", stats())
                    .replace("{{arrow}}", ARROW)
                    .replace("{{name}}", E(CFG["name"]))
                    .replace("{{short}}", E(CFG["short"]))
                    .replace("{{email}}", E(CFG["email"]))
                    .replace("{{root}}", root))
        page = (
            '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<meta name="x-site-page" content="institute">\n<meta name="theme-color" content="#0B1E3A">\n'
            f'<title>{E(full_title)}</title>\n<meta name="description" content="{E(desc)}">\n'
            f'<meta property="og:title" content="{E(full_title)}"><meta property="og:description" content="{E(desc)}">\n'
            f'<link rel="icon" href="{root}assets/icon.svg" type="image/svg+xml">\n'
            '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
            '<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600;9..144,700&family=Inter:wght@400;500;600;700&family=Noto+Sans+Armenian:wght@400;600&display=swap" rel="stylesheet">\n'
            f'<link rel="stylesheet" href="{root}assets/site.css">\n'
            '<script>document.documentElement.classList.add("js")</script>\n'
            f'<script src="{root}assets/site.js" defer></script>\n</head>\n<body>\n'
            f'{header(root, here)}\n<main id="main">\n{body}</main>\n{footer(root)}\n</body>\n</html>\n')
        out = os.path.join(SITE, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, "w", encoding="utf-8").write(page)
        written.append(rel)

# ---------- 3. assets ----------
shutil.copytree(os.path.join(WEB, "assets"), os.path.join(SITE, "assets"), dirs_exist_ok=True)

# ---------- 4. checks ----------
need = ["index.html", "trade/index.html", "assets/site.css", "assets/site.js"] + [n["href"] + "index.html" for n in CFG["nav"]]
missing = [p for p in need if not os.path.exists(os.path.join(SITE, p))]
if missing:
    fail("missing after build: " + ", ".join(missing))
for rel in written:
    s = open(os.path.join(SITE, rel), encoding="utf-8").read()
    if "{{" in s:
        fail(f"{rel}: a {{{{...}}}} placeholder was not filled in.")
print(f"web/build.py: institute site built ({len(written)} pages; tools in menu: {', '.join(t['label'] for t in tools)}; "
      f"figures: {'yes' if PF else 'no'}).")
