"""Go-to-Market Navigator: the data block inside the tool page.

The tool (web/navigator/index.html) carries its data as one JSON block,
<script id="payload" type="application/json">{countries, vars, vals, years}</script>.
This file reads and writes that block from the tables in data/navigator/:

  countries.csv   iso3, name, region, income_group, flag   (217 rows, order = order in the tool)
  variables.csv   id, label, group, unit, source, tags, dir, method, vintage   (105 rows, order = order in the tool)
  values.csv      iso3, var, value, year   (one row per country and variable that has a value)

Run from the repository root:
  python3 navigator/payload.py write    tables -> page (only the data block changes)
  python3 navigator/payload.py seed     page -> tables (used once, to bring the data into the repository)
"""
import csv, json, math, os, re, sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "navigator")
PAGE = os.path.join(ROOT, "web", "navigator", "index.html")
BLOCK = re.compile(r'(<script id="payload" type="application/json">)(.*?)(</script>)', re.S)
META = ["id", "label", "group", "unit", "source", "tags", "dir"]   # what the tool reads, in this order
COVERAGE = "data_coverage_count"   # computed here: how many of the other variables a country has


def tidy(x):
    """Round as the tool's data always was: 5 significant digits, at least 1 and at most 4 decimals."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return None
    x = float(x)
    whole = len(str(int(abs(x)))) if abs(x) >= 1 else 0
    return round(x, min(4, max(1, 5 - whole)))


def read_page():
    html = open(PAGE, encoding="utf-8").read()
    m = BLOCK.search(html)
    if not m:
        sys.exit("No data block in " + PAGE)
    return html, json.loads(m.group(2))


def read_tables():
    with open(os.path.join(DATA, "countries.csv"), encoding="utf-8") as f:
        countries = list(csv.DictReader(f))
    with open(os.path.join(DATA, "variables.csv"), encoding="utf-8") as f:
        variables = list(csv.DictReader(f))
    with open(os.path.join(DATA, "values.csv"), encoding="utf-8") as f:
        values = list(csv.DictReader(f))
    return countries, variables, values


def write_csv(name, rows, fields):
    with open(os.path.join(DATA, name), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def seed():
    _, d = read_page()
    os.makedirs(DATA, exist_ok=True)
    write_csv("countries.csv", [dict(zip(["iso3", "name", "region", "income_group", "flag"], c)) for c in d["countries"]],
              ["iso3", "name", "region", "income_group", "flag"])
    write_csv("variables.csv", [{**{k: v[k] for k in META}, "method": "", "vintage": ""} for v in d["vars"]],
              META + ["method", "vintage"])
    rows = []
    for j, v in enumerate(d["vars"]):
        if v["id"] == COVERAGE:
            continue
        for i, c in enumerate(d["countries"]):
            x = d["vals"][j][i]
            if x is not None:
                rows.append({"iso3": c[0], "var": v["id"], "value": repr(float(x)), "year": d["years"][j][i] or ""})
    write_csv("values.csv", rows, ["iso3", "var", "value", "year"])
    print(f"seeded {len(d['countries'])} countries, {len(d['vars'])} variables, {len(rows)} values")


def build():
    countries, variables, values = read_tables()
    iso = [c["iso3"] for c in countries]
    pos = {k: i for i, k in enumerate(iso)}
    vid = [v["id"] for v in variables]
    vals = {k: [None] * len(iso) for k in vid}
    exact = {k: [] for k in vid}   # unrounded, for the distribution figures
    years = {k: [None] * len(iso) for k in vid}
    for r in values:
        if r["var"] in vals and r["iso3"] in pos:
            vals[r["var"]][pos[r["iso3"]]] = tidy(float(r["value"]))
            exact[r["var"]].append(float(r["value"]))
            years[r["var"]][pos[r["iso3"]]] = int(r["year"]) if r["year"] else None
    if COVERAGE in vals:
        others = [k for k in vid if k != COVERAGE]
        vals[COVERAGE] = [float(sum(vals[k][i] is not None for k in others)) for i in range(len(iso))]
        exact[COVERAGE] = vals[COVERAGE]
    out_vars = []
    for v in variables:
        x = np.array(exact[v["id"]], float)
        m = {k: v[k] for k in META[:5]}
        m["cov"] = int(len(x))
        m.update({k: v[k] for k in META[5:]})
        for p in (10, 25, 50, 75, 90):
            m[f"p{p}"] = tidy(np.percentile(x, p)) if len(x) else None
        m["lo"] = tidy(x.min()) if len(x) else None
        m["hi"] = tidy(x.max()) if len(x) else None
        out_vars.append(m)
    return {"countries": [[c["iso3"], c["name"], c["region"], c["income_group"], c["flag"]] for c in countries],
            "vars": out_vars, "vals": [vals[k] for k in vid], "years": [years[k] for k in vid]}


def write():
    html, _ = read_page()
    text = json.dumps(build(), ensure_ascii=False, separators=(",", ":"))
    new = BLOCK.sub(lambda m: m.group(1) + text + m.group(3), html, count=1)
    if new != html:
        open(PAGE, "w", encoding="utf-8").write(new)
    print("page data block", "updated" if new != html else "unchanged")


if __name__ == "__main__":
    {"seed": seed, "write": write}[sys.argv[1] if len(sys.argv) > 1 else "write"]()
