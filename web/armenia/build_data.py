"""Turn data/armenia/armenia.xlsx into what the Armenia economy page reads.

    python3 web/armenia/build_data.py

Writes web/assets/armenia/data.js and the download copy of the workbook beside the page. Run it after every
change to the workbook and commit the results; the website build itself needs no extra package. Needs openpyxl.
Stops with an error, and writes nothing, if the workbook has a mistake that the page would show.
"""
import datetime, json, os, re, shutil, sys
from openpyxl import load_workbook

SRC = os.path.join("data", "armenia", "armenia.xlsx")
wb = load_workbook(SRC, data_only=True)
errors = []

def rows(name, need=True):
    if name not in wb.sheetnames:
        if need: errors.append(f"sheet '{name}' is missing")
        return []
    it = wb[name].iter_rows(values_only=True); head = [str(h).strip() if h is not None else "" for h in next(it)]
    return [dict(zip(head, r)) for r in it if any(c not in (None, "") for c in r)]

def text(v):
    if isinstance(v, (datetime.datetime, datetime.date)): return v.strftime("%Y-%m-%d")
    return "" if v is None else str(v).strip()

setting = {text(r["setting"]): text(r["value"]) for r in rows("Settings")}
sections = [{"id": text(r["id"]), "name": text(r["name"])} for r in rows("Sections")]
inds, order = {}, []
for r in rows("Indicators"):
    k = text(r["id"])
    if k in inds: errors.append(f"Indicators: id '{k}' appears twice")
    if text(r["section"]) not in {s["id"] for s in sections}: errors.append(f"Indicators: {k} has an unknown section '{r['section']}'")
    if text(r["chart"]) not in ("bar", "line"): errors.append(f"Indicators: {k}: chart must be bar or line")
    ffy = r.get("first_forecast_year")
    inds[k] = {"id": k, "sec": text(r["section"]), "name": text(r["name"]), "say": text(r.get("in_text")) or text(r["name"]), "unit": text(r["unit"]), "dec": int(r["decimals"] or 0),
               "chart": text(r["chart"]), "key": int(r["key_order"]) if r.get("key_order") else 0,
               "ff": {"A": str(int(ffy)) if ffy else "9999", "Q": text(r.get("first_forecast_quarter")) or "9999Q1", "M": "9999-12"},
               "hs": text(r.get("mockup_outcomes_from")), "src": text(r["source"]), "def": text(r["definition"]), "d": {}}
    order.append(k)

FORM = {"Annual": r"\d{4}", "Quarterly": r"\d{4}Q[1-4]", "Monthly": r"\d{4}-(0[1-9]|1[0-2])"}
def grid(name, pattern, need=True):
    out = {}
    for r in rows(name, need):
        k = text(r.get("id"))
        if k not in inds: errors.append(f"{name}: id '{k}' is not in Indicators"); continue
        vals = []
        for h, v in r.items():
            if h in ("id", "name", ""): continue
            if not re.fullmatch(pattern, h): errors.append(f"{name}: column '{h}' is not a period such as in the sample"); continue
            if v in (None, ""): continue
            if not isinstance(v, (int, float)) or isinstance(v, bool): errors.append(f"{name}: {k} {h} is not a number: {v!r}"); continue
            vals.append([h, v])
        out[k] = sorted(vals)
    return out

lo, hi = dict(grid("Annual low", FORM["Annual"], False)), dict(grid("Annual high", FORM["Annual"], False))
for name, f in (("Annual", "A"), ("Quarterly", "Q"), ("Monthly", "M")):
    for k, vals in grid(name, FORM[name], f == "A").items():
        L, U = dict(lo.get(k, [])), dict(hi.get(k, []))
        for v in vals:
            if f == "A" and v[0] >= inds[k]["ff"]["A"] and v[0] in L and v[0] in U:
                if not L[v[0]] <= v[1] <= U[v[0]]: errors.append(f"{k} {v[0]}: the forecast is outside its low and high")
                v += [L[v[0]], U[v[0]]]
        if vals: inds[k]["d"][f] = vals
for k in order:
    if "A" not in inds[k]["d"]: errors.append(f"Annual: no numbers for {k}")

def triples(name, first):
    out = []
    for r in rows(name, False):
        k = text(r["id"])
        if k not in inds: errors.append(f"{name}: id '{k}' is not in Indicators"); continue
        if not isinstance(r["value"], (int, float)): errors.append(f"{name}: {r} has no number"); continue
        out.append([text(r[first]), k, str(int(r["year"])), r["value"]])
    return out
prev, others = triples("Earlier forecasts", "edition"), []
for r in rows("Other forecasters", False):   # a value, or a low and a high when the institution gives a range
    k, v, a, b = text(r["id"]), r["value"], r.get("low"), r.get("high"); isn = lambda n: isinstance(n, (int, float))
    if k not in inds: errors.append(f"Other forecasters: id '{k}' is not in Indicators"); continue
    if not isn(v) and not (isn(a) and isn(b) and a <= b): errors.append(f"Other forecasters: {r} needs a value, or a low and a high"); continue
    link = text(r.get("link"))
    if link and not link.startswith("https://"): errors.append(f"Other forecasters: link must start with https://: {link}")
    others.append([text(r["forecaster"]), k, str(int(r["year"])), v if isn(v) else round((a + b) / 2, 4), a, b, text(r.get("published")), link])
if setting.get("sample") not in ("yes", "no"): errors.append("Settings: sample must be yes or no")
if errors:
    print("web/armenia/build_data.py: nothing written.\n- " + "\n- ".join(errors[:40]), file=sys.stderr); sys.exit(1)

sample = setting["sample"] == "yes"
book = "productica_armenia-economy" + ("_SAMPLE" if sample else "") + ".xlsx"
data = {"sample": sample, "edition": setting.get("edition", ""), "updated": setting.get("updated", ""), "next": setting.get("next_update", ""),
        "keyYear": setting.get("key_year", ""), "book": book, "sections": sections, "ind": [inds[k] for k in order], "prev": prev, "others": others,
        "ratings": [[text(r["agency"]), text(r.get("rating")), text(r.get("outlook")), text(r.get("date")), text(r.get("link"))] for r in rows("Ratings", False)],
        "text": {text(r["topic"]): text(r.get("text")) for r in rows("Commentary", False)}}
os.makedirs("web/assets/armenia", exist_ok=True)
with open("web/assets/armenia/data.js", "w", encoding="utf-8") as f:
    f.write("/* Written by web/armenia/build_data.py from data/armenia/armenia.xlsx. Do not edit by hand. */\nwindow.PQ_ARMENIA = "
            + json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c") + ";\n")
page = os.path.join("web", "pages", "data", "armenia")
for f in os.listdir(page):
    if f.endswith(".xlsx"): os.remove(os.path.join(page, f))
shutil.copyfile(SRC, os.path.join(page, book))
print(f"wrote data for {len(order)} indicators, sample data: {'yes' if sample else 'no'}")
