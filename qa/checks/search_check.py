"""Search setup check: is everything on the site also in what search engines and AI assistants read?

Usage:  python3 qa/checks/search_check.py https://productica.org [--days 14]
        python3 qa/checks/search_check.py http://localhost:8000/      (a local build of site/)

Run every two weeks (Jigyar, 22 Dec 2026). Needs update: a page, tool, dataset or language that is live but missing
from sitemap.xml, llms.txt, robots.txt, the canonical links, link previews, language labels or dataset records.
Changed: what was edited in the repository in the last --days days, to send to Google and Bing again.
Markdown on stdout. Exit code 1 if anything needs an update.
"""
import argparse, csv, html, io, json, os, re, subprocess, sys, urllib.error, urllib.parse, urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("start", nargs="?", default="https://productica.org/")
ap.add_argument("--days", type=int, default=14)
args = ap.parse_args()
START = args.start.rstrip("/") + "/"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CFG = json.load(open(os.path.join(ROOT, "web", "config.json"), encoding="utf-8"))
PUBLIC = CFG["url"].rstrip("/") + "/"   # addresses in the files are public ones, also when a local build is checked
todo = []


def get(path):
    try:
        req = urllib.request.Request(START + path, headers={"User-Agent": "productica-qa/1.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""


def tags(page, name):
    """Every <name ...> tag of a page as a dict of its attributes."""
    page = re.sub(r"<script\b.*?</script>", "", page, flags=re.S)   # tags written inside scripts are not tags of the page
    return [{k.lower(): html.unescape(v) for k, v in re.findall(r'([\w:-]+)\s*=\s*"([^"]*)"', t)}
            for t in re.findall(rf"<{name}\b[^>]*>", page, re.I)]


# ---------- the three files ----------
files = {}
for f in ("sitemap.xml", "robots.txt", "llms.txt"):
    st, files[f] = get(f)
    if st != 200:
        todo.append(("/" + f, f"does not open (HTTP {st})"))
sm_paths = [html.unescape(u).replace(PUBLIC, "", 1) for u in re.findall(r"<loc>(.*?)</loc>", files["sitemap.xml"])]
if PUBLIC + "sitemap.xml" not in files["robots.txt"]:
    todo.append(("/robots.txt", "does not name the sitemap"))
if re.search(r"^Disallow:\s*/\s*$", files["robots.txt"], re.M):
    todo.append(("/robots.txt", "blocks the whole site for some crawlers"))

# ---------- every page a visitor can reach, plus every page in the sitemap ----------
pages, queue = {}, [""] + sm_paths
while queue:
    p = queue.pop(0)
    if p in pages or len(pages) > 300:
        continue
    st, body = get(p)
    if st != 200:
        pages[p] = None
        todo.append(("/" + p, f"does not open (HTTP {st})"))
        continue
    pages[p] = body
    base = next((b["href"] for b in tags(body, "base") if b.get("href")), "")
    for a in tags(body, "a"):
        u = urllib.parse.urldefrag(urllib.parse.urljoin(urllib.parse.urljoin(START + p, base), a.get("href", "")))[0]
        rel = u[len(START):] if u.startswith(START) else None
        if rel is not None and re.search(r"(^|/|\.html)(\?lang=\w+)?$", rel):
            queue.append(rel)

langs = {}
for p, body in sorted(pages.items()):
    if body is None:
        continue
    links = tags(body, "link")
    metas = {m.get("name", m.get("property", "")): m.get("content", "") for m in tags(body, "meta")}
    canon = next((l["href"] for l in links if l.get("rel") == "canonical"), None)
    in_browser = "l.rel='canonical'" in body   # bilingual tool pages set it in the browser
    if canon and canon != PUBLIC + p:   # a moved page: the address it points to is the one that counts
        if canon.replace(PUBLIC, "", 1) not in sm_paths:
            todo.append(("/" + p, f"points to {canon}, which is not in the sitemap"))
        continue
    if not canon and not in_browser:
        todo.append(("/" + p, "has no canonical address"))
    if p not in sm_paths:
        todo.append(("/" + p, "is not in the sitemap"))
    if not metas.get("og:title") or not metas.get("og:image"):
        todo.append(("/" + p, "has no link preview"))
    if not (metas.get("description") or metas.get("og:description")):
        todo.append(("/" + p, "has no description"))
    # Language labels: every version a page names must open, be in the sitemap and name the others.
    alts = {l["hreflang"]: l["href"].replace(PUBLIC, "", 1) for l in links if l.get("hreflang")}
    lang = next((h.get("lang") for h in tags(body, "html")), None) or "none"
    for code in ([c for c in alts if c != "x-default"] or [lang]):
        langs.setdefault(code, set()).add(p.split("?")[0])
    for code, target in alts.items():
        if target not in sm_paths:
            todo.append(("/" + p, f"names a {code} version that is not in the sitemap: /{target}"))
    if not alts and lang != "en":
        todo.append(("/" + p, f"is in another language ({lang}) and has no language labels"))
    if alts and p not in alts.values():
        todo.append(("/" + p, "is not among its own language labels"))
    # A page under /hy/ (or another two-letter folder) and its English page must name each other.
    m = re.match(r"([a-z]{2})/(.*)$", p)
    if m and m.group(2) in pages and pages[m.group(2)] and PUBLIC + p not in pages[m.group(2)]:
        todo.append(("/" + m.group(2), f"does not name its {m.group(1)} version, /{p}"))

# ---------- tools and datasets in web/config.json ----------
for t in CFG["tools"]:
    if t["label"] not in files["llms.txt"]:
        todo.append((t["label"], "is not in the AI summary (llms.txt)"))
    if t["text"] not in files["llms.txt"]:
        todo.append((t["label"], "has a different description in the AI summary (llms.txt)"))
    if t["href"] not in sm_paths:
        todo.append((t["label"], "is not in the sitemap"))
st, table = get("productivity/productivity.csv")
data_page = pages.get("data/") or ""
m = re.search(r'<script type="application/ld\+json">(.*?)</script>', data_page, re.S)
ds = next((g for g in json.loads(m.group(1))["@graph"] if g["@type"] == "Dataset"), None) if m else None
if not ds:
    todo.append(("Productivity Monitor", "has no dataset record on the Data page"))
elif st == 200:
    rows = list(csv.DictReader(io.StringIO(table.lstrip("\ufeff"))))
    years = [int(r["year"]) for r in rows if (r.get("year") or "").isdigit()]
    if years and ds["temporalCoverage"] != f"{min(years)}/{max(years)}":
        todo.append(("Productivity Monitor", f"dataset record says {ds['temporalCoverage']}, the file covers {min(years)}/{max(years)}"))

# ---------- what changed in the repository ----------
git = subprocess.run(["git", "-C", ROOT, "log", f"--since={args.days} days ago", "--name-only", "--format=", "--",
                      "web/pages", "web/config.json", "web/navigator", "site/index.html", "productivity/index.html", "rates/index.html",
                      "data/productivity/productivity.csv"], capture_output=True, text=True)
changed = sorted({f for f in git.stdout.split("\n") if f.strip()})

n_pages = sum(b is not None for b in pages.values())
print(f"## Search setup of {START}: {'NEEDS UPDATE' if todo else 'UP TO DATE'}\n")
print(f"{n_pages} pages read, {len(sm_paths)} addresses in the sitemap. Languages: "
      + ", ".join(f"{k} ({len(v)} pages)" for k, v in sorted(langs.items())) + ".\n")
if todo:
    print("| Where | What needs an update |\n|---|---|")
    for w, what in sorted(set(todo)):
        print(f"| {w} | {what} |")
    print()
print(f"### Changed in the last {args.days} days\n")
if git.returncode:
    print("Not known: the git history could not be read.")
else:
    print("\n".join(f"- `{f}`" for f in changed) or "Nothing.")
sys.exit(1 if todo else 0)
