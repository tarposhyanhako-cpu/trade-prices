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
3. Copies web/assets/ to site/assets/.
4. Checks the result and stops with an error if something is missing, so a
   broken site is never published (the live site then stays as it was).

Tools that a run did not build (for example city prices before its first
checked month) are left out of the Tools menu automatically.
"""
import html, json, os, re, shutil, sys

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


# ---------- 2. pages ----------
def header(root, here):
    nav = []
    tool_items = "".join(
        f'<li><a href="{root}{t["href"]}"><b>{E(t["label"])}</b><span>{E(t["text"])}</span></a></li>' for t in tools)
    nav.append(
        '<li class="dd"><button type="button" class="dd-btn" aria-expanded="false" aria-controls="tools-menu">'
        'Tools<svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M2 4l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.8"/></svg></button>'
        f'<ul class="dd-menu" id="tools-menu">{tool_items}'
        f'<li class="dd-all"><a href="{root}#tools">All tools</a></li></ul></li>')
    for n in CFG["nav"]:
        cur = ' aria-current="page"' if here == n["href"] else ""
        nav.append(f'<li><a href="{root}{n["href"]}"{cur}>{E(n["label"])}</a></li>')
    return (
        '<a class="skip" href="#main">Skip to content</a>'
        '<header class="hd"><div class="in">'
        f'<a class="logo" href="{root}"><span class="mk" aria-hidden="true">{E(CFG["short"])}</span><span>{E(CFG["name"])}</span></a>'
        '<button type="button" class="menu-btn" aria-expanded="false" aria-controls="nav">Menu</button>'
        f'<nav id="nav" aria-label="Main"><ul>{"".join(nav)}</ul></nav>'
        '</div></header>')


def footer(root):
    tl = "".join(f'<li><a href="{root}{t["href"]}">{E(t["label"])}</a></li>' for t in tools)
    nl = "".join(f'<li><a href="{root}{n["href"]}">{E(n["label"])}</a></li>' for n in CFG["nav"])
    return (
        '<footer class="ft"><div class="in">'
        f'<div><p class="ft-name">{E(CFG["name"])}</p><p>{E(CFG["tagline"])}.</p>'
        f'<p><a href="mailto:{E(CFG["email"])}">{E(CFG["email"])}</a></p></div>'
        f'<div><p class="ft-h">Tools</p><ul>{tl}</ul></div>'
        f'<div><p class="ft-h">Institute</p><ul>{nl}</ul></div>'
        f'</div><div class="in ft-base">All data, code and models are open: <a href="https://github.com/tarposhyanhako-cpu/trade-prices">source on GitHub</a>.</div></footer>')


def tool_cards(root):
    return "".join(
        f'<a class="tool" href="{root}{t["href"]}"><span class="tool-k">Live tool</span>'
        f'<h3>{E(t["label"])}</h3><p>{E(t["text"])}</p><span class="go">Open the tool</span></a>' for t in tools)


PAGES = os.path.join(WEB, "pages")
written = []
for dirpath, _, files in os.walk(PAGES):
    for f in files:
        if not f.endswith(".html"):
            continue
        rel = os.path.relpath(os.path.join(dirpath, f), PAGES).replace(os.sep, "/")
        here = rel[:-len("index.html")] if rel.endswith("index.html") else rel
        depth = rel.count("/")
        root = "../" * depth
        raw = open(os.path.join(dirpath, f), encoding="utf-8").read()
        m = re.match(r"\s*<!--\s*title:\s*(.*?)\s*\n\s*description:\s*(.*?)\s*-->\s*\n", raw, re.S)
        if not m:
            fail(f"web/pages/{rel}: first lines must be <!-- title: ... / description: ... -->")
        title, desc, body = m.group(1), m.group(2), raw[m.end():]
        full_title = CFG["name"] if title == "{{name}}" else f"{title} · {CFG['name']}"
        body = (body.replace("{{tool_cards}}", tool_cards(root))
                    .replace("{{name}}", E(CFG["name"]))
                    .replace("{{email}}", E(CFG["email"]))
                    .replace("{{root}}", root))
        page = (
            '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<meta name="x-site-page" content="institute">\n'
            f'<title>{E(full_title)}</title>\n<meta name="description" content="{E(desc)}">\n'
            '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
            '<link href="https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,600;8..60,700&family=Noto+Sans:wght@400;500;600;700&family=Noto+Sans+Armenian:wght@400;600&display=swap" rel="stylesheet">\n'
            f'<link rel="stylesheet" href="{root}assets/site.css">\n'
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
print(f"web/build.py: institute site built ({len(written)} pages; tools in menu: {', '.join(t['label'] for t in tools)}).")
