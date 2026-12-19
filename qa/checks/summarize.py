"""Turns the accessibility (pa11y-ci --json) and Lighthouse results into one Markdown section.
Usage: python3 qa/checks/summarize.py qa-out/pa11y.json qa-out/lighthouse/manifest.json
Accessibility errors and low Lighthouse scores are Major (they never block on their own)."""
import json, os, sys, html
from collections import Counter

out = ["## Accessibility (WCAG 2.2 AA, axe) and speed (Lighthouse)", ""]
try:
    a = json.load(open(sys.argv[1], encoding="utf-8"))
    res = a.get("results", {})
    total = sum(len(v) for v in res.values() if isinstance(v, list))
    out.append(f"Accessibility: {total} errors on {len(res)} pages (Major).")
    if total:
        out += ["", "| Page | Errors | Most common |", "|---|---|---|"]
        for url, issues in res.items():
            if not isinstance(issues, list): issues = []
            c = Counter(i.get("message", "?").split("(")[0].strip() for i in issues)
            top = "; ".join(f"{m} ({n})" for m, n in c.most_common(3))
            out.append(f"| {url} | {len(issues)} | {html.escape(top)} |")
except Exception as e:
    out.append(f"Accessibility results not available ({e}).")
out.append("")
try:
    m = json.load(open(sys.argv[2], encoding="utf-8"))
    out += ["| Page | Performance | Accessibility | Best practices | SEO |", "|---|---|---|---|---|"]
    low = 0
    for r in m:
        s = r["summary"]
        cells = []
        for k, lim in (("performance", .8), ("accessibility", .9), ("best-practices", .9), ("seo", .9)):
            v = s.get(k)
            if v is not None and v < lim: low += 1
            cells.append("n/a" if v is None else f"{round(v * 100)}{' (low)' if v < lim else ''}")
        out.append(f"| {r['url']} | " + " | ".join(cells) + " |")
    out += ["", f"Lighthouse: {low} scores below target (Major)."]
except Exception as e:
    out.append(f"Lighthouse results not available ({e}).")
report = "\n".join(out) + "\n"
print(report)
if os.environ.get("GITHUB_STEP_SUMMARY"):
    open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8").write(report)
