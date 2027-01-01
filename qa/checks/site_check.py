"""Site Tester and Security, automatic part: crawls a Productica site and checks every page.

Usage:  python3 qa/checks/site_check.py https://productica.org      (live)
        python3 qa/checks/site_check.py http://localhost:8000/      (a local build of site/)

Checks per page: answers 200; internal links and files resolve; no requests to other sites
(scripts, styles, fonts, images, frames); <html lang>; <title>; meta description; exactly one <h1>;
alt text on images; no class or id that ad blockers hide; canonical link (warning). Site-wide: robots.txt and sitemap.xml (warning).
Exit code 1 if any Blocker. Report in Markdown on stdout and in the GitHub job summary.
"""
import os, re, sys, html, urllib.request, urllib.error, urllib.parse
from html.parser import HTMLParser

START = sys.argv[1] if len(sys.argv) > 1 else "https://productica.org/"
if not START.endswith("/"): START += "/"
HOST = urllib.parse.urlparse(START).netloc
MAX_PAGES = 300
UA = {"User-Agent": "productica-qa/1.0"}
LOAD_ATTRS = {("script", "src"), ("img", "src"), ("iframe", "src"), ("source", "src"), ("video", "src"),
              ("audio", "src"), ("embed", "src"), ("img", "srcset"), ("source", "srcset")}

class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.loads, self.imgs_no_alt, self.h1 = [], [], [], 0
        self.ad = []
        self.lang = self.title = self.desc = self.canonical = None; self._t = False
    def handle_starttag(self, t, a):
        a = dict(a)
        if t == "html": self.lang = a.get("lang")
        if t == "title" and self.title is None: self._t = True; self.title = ""   # later ones belong to drawings
        if t == "h1": self.h1 += 1
        self.ad += [c for c in (a.get("class") or "").split() + [a.get("id") or ""] if re.search(r"(^|[-_])(ads?|advert\w*|banner|sponsor\w*)([-_]|$)", c, re.I)]
        if t == "meta" and (a.get("name") or "").lower() == "description": self.desc = a.get("content")
        if t == "a" and a.get("href"): self.links.append(a["href"])
        if t == "link":
            rel = (a.get("rel") or "").lower()
            if "canonical" in rel: self.canonical = a.get("href")
            if a.get("href") and any(r in rel for r in ("stylesheet", "icon", "preload", "modulepreload", "manifest", "prefetch")):
                self.loads.append(a["href"])
        for (tag, at) in LOAD_ATTRS:
            if t == tag and a.get(at):
                vals = [v.strip().split(" ")[0] for v in a[at].split(",")] if at == "srcset" else [a[at]]
                self.loads += [v for v in vals if v]
        if t == "img" and a.get("alt") is None and (a.get("aria-hidden") != "true") and a.get("role") != "presentation":
            self.imgs_no_alt.append(a.get("src", "?"))
    def handle_endtag(self, t):
        if t == "title": self._t = False
    def handle_data(self, d):
        if self._t: self.title += d

cache = {}
def get(url):
    if url in cache: return cache[url]
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read() if "html" in r.headers.get("Content-Type", "") or url.split("?")[0].endswith(".css") else b""
            res = (r.status, r.headers.get("Content-Type", ""), body, r.geturl())
    except urllib.error.HTTPError as e:
        res = (e.code, "", b"", url)
    except Exception as e:
        res = (0, str(e)[:80], b"", url)
    cache[url] = res
    return res

def norm(u, base):
    u = urllib.parse.urljoin(base, html.unescape(u.strip()))
    return urllib.parse.urldefrag(u)[0]

findings = []   # (severity, page, what, detail)
def add(sev, page, what, detail=""): findings.append((sev, page.replace(START, "/"), what, str(detail)[:160]))

seen, queue, pages = set(), [START], 0
while queue and pages < MAX_PAGES:
    url = queue.pop(0)
    if url in seen: continue
    seen.add(url)
    status, ctype, body, final = get(url)
    if status != 200:
        add("Blocker", url, f"Page does not answer (HTTP {status})", ctype); continue
    if "html" not in ctype: continue
    pages += 1
    p = Page(); p.feed(body.decode("utf-8", "replace"))
    base_tag = re.search(rb'<base\s+href="([^"]+)"', body)
    base = urllib.parse.urljoin(final, base_tag.group(1).decode()) if base_tag else final
    if not p.lang: add("Major", url, "No lang attribute on <html>")
    if not (p.title or "").strip(): add("Major", url, "No <title>")
    if not (p.desc or "").strip(): add("Minor", url, "No meta description")
    if p.h1 != 1: add("Minor", url, f"{p.h1} <h1> headings (expected 1)")
    if not p.canonical and b"l.rel='canonical'" not in body: add("Minor", url, "No canonical link")
    for s in sorted(set(p.ad)): add("Major", url, "Name that ad blockers hide (class or id)", s)
    for s in sorted(set(p.imgs_no_alt)): add("Major", url, "Image without alt text", s)
    for raw in p.loads:
        if raw.startswith(("data:", "blob:")): continue
        u = norm(raw, base)
        if urllib.parse.urlparse(u).netloc != HOST:
            add("Blocker", url, "Loads a file from another site (privacy)", u)
        else:
            st = get(u)[0]
            if st != 200: add("Blocker", url, f"Missing file (HTTP {st})", u)
            elif u.split("?")[0].endswith(".css"):   # fonts and images inside CSS
                css = get(u)[2].decode("utf-8", "replace")
                for m in re.findall(r"url\(\s*['\"]?([^'\")]+)", css):
                    if m.startswith("data:"): continue
                    cu = norm(m, u)
                    if urllib.parse.urlparse(cu).netloc != HOST: add("Blocker", url, "CSS loads a file from another site", cu)
                    elif get(cu)[0] != 200: add("Major", url, "CSS points to a missing file", cu)
                for m in re.findall(r"@import\s+(?:url\()?['\"]?([^'\");]+)", css):
                    if urllib.parse.urlparse(norm(m, u)).netloc != HOST: add("Blocker", url, "CSS imports from another site", m)
    for raw in p.links:
        if raw.startswith(("mailto:", "tel:", "javascript:", "#")): continue
        u = norm(raw, base)
        pu = urllib.parse.urlparse(u)
        if pu.scheme not in ("http", "https"): continue
        if pu.netloc == HOST:
            if u not in seen and u not in queue: queue.append(u)
        # external links are not followed here (they are checked by the weekly link step)

for f in ("robots.txt", "sitemap.xml"):
    if get(START + f)[0] != 200: add("Major", START, f"No /{f} (search engines and AI crawlers use it)")

order = {"Blocker": 0, "Major": 1, "Minor": 2}
findings = sorted(set(findings), key=lambda r: (order[r[0]], r[1], r[2]))
n = {s: sum(1 for f in findings if f[0] == s) for s in order}
head = "FAIL" if n["Blocker"] else "PASS"
out = [f"## Site check of {START}: {head}", "",
       f"{pages} pages checked. {n['Blocker']} blocker, {n['Major']} major, {n['Minor']} minor.", ""]
if findings:
    out += ["| Severity | Page | Problem | Detail |", "|---|---|---|---|"]
    out += [f"| {s} | `{pg}` | {w} | {html.escape(d).replace('|', '&#124;')} |" for s, pg, w, d in findings]
report = "\n".join(out) + "\n"
print(report)
if os.environ.get("GITHUB_STEP_SUMMARY"):
    open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8").write(report)
sys.exit(1 if n["Blocker"] else 0)
