"""Editor and Brand Guard, automatic part: checks the site's source files against qa/house-rules.md.

Usage:
  python3 qa/checks/house_rules.py                 # every source file, all findings
  python3 qa/checks/house_rules.py --base origin/main   # also marks findings on lines this branch added as NEW

Exit code 1 only when a NEW finding is a Blocker (so existing issues never block an unrelated change).
Writes the report to stdout (Markdown) and, inside GitHub Actions, to the job summary.
What a script cannot judge (tone, made-up content, pictures, Armenian quality) is left to the qa-editor-brand agent.
"""
import os, re, sys, subprocess, html
from html.parser import HTMLParser

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SOURCES = ["web/pages", "web/assets", "web/config.json", "web/build.py", "rates/index.html",
           "productivity/index.html", "site/index.html", "edge"]
SKIP_DIRS = {"fonts", "hairline", "vendor", "art", "photos", "tools"}
EXT = (".html", ".css", ".js", ".json", ".py")

# (rule id, severity, what, regex, where) ; where = "text" (visible words), "code" (CSS/HTML/JS source), "head" (h1-h3 text)
RULES = [
    ("audience-name", "Blocker", 'Audience must be "Companies", never "Exporters and business"', r"exporters\s+(and|&amp;|&)\s+business", "text"),
    ("font-instrument-serif", "Blocker", "Instrument Serif is banned", r"instrument[\s_-]*serif", "code"),
    ("word-quiet", "Major", 'Banned word "quiet"', r"\bquiet(ly|er|est)?\b", "text"),
    ("word-real", "Major", 'Banned word "real"', r"\breal\b", "text"),
    ("dot-separator", "Major", "Dots between words", r"\s(·|&middot;|•)\s", "text"),
    ("sparkle", "Major", "Sparkle icons", r"✨|❇|✳|\bsparkle", "code"),
    ("question-headline", "Major", "Question headlines were rejected", r"\?\s*$", "head"),
    ("blur-glow", "Major", "Blurry glow (check it is not behind the hero)", r"(?<!backdrop-)filter\s*:\s*blur\(", "code"),
    ("pulse", "Major", "Pulsing element (pulsing dots are banned)", r"@keyframes\s+[\w-]*pulse|animation[^;]*pulse", "code"),
    ("left-border", "Minor", "Coloured left border (check it is not an accent bar)", r"border-left\s*:\s*([2-9]|\d{2,})(\.\d+)?px[^;]*(#|rgb|var\()", "code"),
    ("eyebrow", "Minor", "Possible eyebrow label (uppercase + letter-spacing)", r"text-transform\s*:\s*uppercase[^}]*letter-spacing|letter-spacing[^}]*text-transform\s*:\s*uppercase", "code"),
    ("scroll-fade", "Minor", "Possible fade-in on scroll (check)", r"IntersectionObserver[\s\S]{0,400}opacity|opacity[\s\S]{0,400}IntersectionObserver", "code"),
    ("dithering", "Major", "Dithering", r"dither", "code"),
    ("placeholder", "Blocker", "Placeholder or made-up filler", r"lorem ipsum|\bTODO\b|\bTBD\b|example\.com|john doe|jane doe|xxx-xxx", "text"),
]

class Text(HTMLParser):
    """Collects visible text with line numbers, and h1-h3 text."""
    def __init__(self):
        super().__init__(convert_charrefs=True); self.skip = 0; self.head = 0; self.text = []; self.heads = []
    def handle_starttag(self, t, a):
        if t in ("script", "style", "svg", "noscript"): self.skip += 1
        if t in ("h1", "h2", "h3"): self.head += 1; self.heads.append([self.getpos()[0], ""])
    def handle_endtag(self, t):
        if t in ("script", "style", "svg", "noscript") and self.skip: self.skip -= 1
        if t in ("h1", "h2", "h3") and self.head: self.head -= 1
    def handle_data(self, d):
        if self.skip: return
        self.text.append((self.getpos()[0], d))
        if self.head and self.heads: self.heads[-1][1] += d

def files():
    for s in SOURCES:
        p = os.path.join(ROOT, s)
        if os.path.isfile(p): yield s
        elif os.path.isdir(p):
            for d, dirs, fs in os.walk(p):
                dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
                for f in sorted(fs):
                    if f.endswith(EXT): yield os.path.relpath(os.path.join(d, f), ROOT)

def added_lines(base):
    """{file: set(line numbers added on this branch)}"""
    out, cur = {}, None
    diff = subprocess.run(["git", "diff", "-U0", base + "...HEAD", "--"] + SOURCES, cwd=ROOT,
                          capture_output=True, text=True).stdout
    for line in diff.splitlines():
        if line.startswith("+++ "): cur = line[6:] if line.startswith("+++ b/") else None
        m = re.match(r"@@ -\S+ \+(\d+)(?:,(\d+))? @@", line)
        if m and cur:
            a, n = int(m.group(1)), int(m.group(2) or 1)
            out.setdefault(cur, set()).update(range(a, a + n))
    return out

def scan(path):
    raw = open(os.path.join(ROOT, path), encoding="utf-8", errors="replace").read()
    found = []
    text_chunks = []
    if path.endswith(".html"):
        p = Text(); p.feed(raw); text_chunks = p.text; heads = p.heads
    elif path.endswith(".json"):   # visible strings in config files
        text_chunks = [(raw.count("\n", 0, m.start()) + 1, m.group(1)) for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', raw)]
        heads = []
    else:
        heads = []
    for rid, sev, what, rx, where in RULES:
        r = re.compile(rx, re.I)
        if where == "text":
            for ln, t in text_chunks:
                for m in r.finditer(t):
                    found.append((path, ln, rid, sev, what, t.strip()[:120]))
        elif where == "head":
            for ln, t in heads:
                if r.search(t.strip()): found.append((path, ln, rid, sev, what, t.strip()[:120]))
        else:
            for m in r.finditer(raw):
                ln = raw.count("\n", 0, m.start()) + 1
                found.append((path, ln, rid, sev, what, raw.splitlines()[ln - 1].strip()[:120]))
    return found

def main():
    base = sys.argv[sys.argv.index("--base") + 1] if "--base" in sys.argv else None
    added = added_lines(base) if base else {}
    rows = []
    for f in files():
        for r in scan(f):
            new = r[0] in added and r[1] in added[r[0]]
            rows.append(r + (new,))
    order = {"Blocker": 0, "Major": 1, "Minor": 2}
    rows.sort(key=lambda r: (not r[6], order[r[3]], r[0], r[1]))
    new_block = [r for r in rows if r[6] and r[3] == "Blocker"]
    count = lambda sev, new=None: sum(1 for r in rows if r[3] == sev and (new is None or r[6] == new))
    head = "FAIL" if new_block else "PASS"
    out = [f"## Editor and Brand Guard (automatic): {head}", ""]
    if base:
        out.append(f"New on this branch: {count('Blocker', True)} blocker, {count('Major', True)} major, {count('Minor', True)} minor. "
                   f"Already live: {count('Blocker', False)} blocker, {count('Major', False)} major, {count('Minor', False)} minor.")
    else:
        out.append(f"{count('Blocker')} blocker, {count('Major')} major, {count('Minor')} minor.")
    out += ["", "Rules: `qa/house-rules.md`. Minor items are prompts to look, not certain breaches. Text changes are proposed to Jigyar first.", ""]
    if rows:
        out += ["| | Severity | File | Line | Rule | Text |", "|---|---|---|---|---|---|"]
        for r in rows:
            f, ln, rid, sev, what, t, new = r
            out.append(f"| {'NEW' if new else ''} | {sev} | `{f}` | {ln} | {what} | {html.escape(t).replace('|', '&#124;')} |")
    report = "\n".join(out) + "\n"
    print(report)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8").write(report)
    sys.exit(1 if new_block else 0)

if __name__ == "__main__":
    main()
