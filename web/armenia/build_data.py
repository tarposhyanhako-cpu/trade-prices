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

def whole(v, what):
    """A whole number, or None with a message."""
    if v in (None, ""): return None
    try: return int(float(v))
    except (TypeError, ValueError): errors.append(f"{what} must be a whole number, not {v!r}"); return None

isn = lambda n: isinstance(n, (int, float)) and not isinstance(n, bool)
EDITION = re.compile(r"(January|February|March|April|May|June|July|August|September|October|November|December) \d{4}")
setting = {text(r["setting"]): text(r["value"]) for r in rows("Settings")}
sections = [{"id": text(r["id"]), "name": text(r["name"])} for r in rows("Sections")]
inds, order = {}, []
for r in rows("Indicators"):
    k = text(r["id"])
    if k in inds: errors.append(f"Indicators: id '{k}' appears twice")
    if text(r["section"]) not in {s["id"] for s in sections}: errors.append(f"Indicators: {k} has an unknown section '{r['section']}'")
    if text(r["chart"]) not in ("bar", "line"): errors.append(f"Indicators: {k}: chart must be bar or line")
    ffy, ffq, dec = whole(r.get("first_forecast_year"), f"Indicators: {k}: first_forecast_year"), text(r.get("first_forecast_quarter")), whole(r.get("decimals"), f"Indicators: {k}: decimals")
    if not ffy: errors.append(f"Indicators: {k}: first_forecast_year is empty")
    if ffq and not re.fullmatch(r"\d{4}Q[1-4]", ffq): errors.append(f"Indicators: {k}: first_forecast_quarter must look like 2026Q4, not '{ffq}'")
    inds[k] = {"id": k, "sec": text(r["section"]), "name": text(r["name"]), "say": text(r.get("in_text")) or text(r["name"]), "unit": text(r["unit"]), "dec": dec or 0,
               "chart": text(r["chart"]), "key": whole(r.get("key_order"), f"Indicators: {k}: key_order") or 0,
               "ff": {"A": str(ffy or 9999), "Q": ffq or "9999Q1", "M": "9999-12"},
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
            if f == "A" and (v[0] in L) != (v[0] in U): errors.append(f"{k} {v[0]}: only one of low and high is filled in")
            if f == "A" and v[0] >= inds[k]["ff"]["A"] and v[0] in L and v[0] in U:
                if not L[v[0]] <= v[1] <= U[v[0]]: errors.append(f"{k} {v[0]}: the forecast is outside its low and high")
                v += [L[v[0]], U[v[0]]]
        if vals: inds[k]["d"][f] = vals
for k in order:
    i = inds[k]; a = dict((v[0], v[1]) for v in i["d"].get("A", [])); ff = i["ff"]["A"]
    if not a: errors.append(f"Annual: no numbers for {k}"); continue
    if not any(y < ff for y in a): errors.append(f"Annual: {k} has no outcome before its first forecast year {ff}")
    if ff != "9999" and (ff not in a or str(int(ff) + 1) not in a): errors.append(f"Annual: {k} needs forecasts for {ff} and {int(ff) + 1}")
    if "Q" in i["d"] and i["ff"]["Q"] == "9999Q1" and max(v[0] for v in i["d"]["Q"])[:4] >= ff: errors.append(f"Indicators: {k} has quarters from {ff} on, so it needs a first_forecast_quarter")

def triples(name, first):
    out, seen = [], set()
    for r in rows(name, False):
        k = text(r["id"])
        if k not in inds: errors.append(f"{name}: id '{k}' is not in Indicators"); continue
        y = whole(r.get("year"), f"{name}: {k}: year")
        if not isn(r["value"]) or not y: errors.append(f"{name}: {text(r[first])} {k} needs a year and a number"); continue
        if not EDITION.fullmatch(text(r[first])): errors.append(f"{name}: edition must be text such as September 2026, not '{text(r[first])}'")
        if (text(r[first]), k, y) in seen: errors.append(f"{name}: {text(r[first])} {k} {y} appears twice")
        seen.add((text(r[first]), k, y)); out.append([text(r[first]), k, str(y), r["value"]])
    return out
prev, others = triples("Earlier forecasts", "edition"), []
for r in rows("Other forecasters", False):   # a value, or a low and a high when the institution gives a range
    k, v, a, b = text(r["id"]), r["value"], r.get("low"), r.get("high")
    y = whole(r.get("year"), f"Other forecasters: {k}: year")
    if k not in inds: errors.append(f"Other forecasters: id '{k}' is not in Indicators"); continue
    if not y: errors.append(f"Other forecasters: {text(r['forecaster'])} {k} has no year"); continue
    if not isn(v) and not (isn(a) and isn(b) and a <= b): errors.append(f"Other forecasters: {r} needs a value, or a low and a high"); continue
    link = text(r.get("link")); mid = v if isn(v) else (a + b) / 2; own = dict((q[0], q[1]) for q in inds[k]["d"].get("A", [])).get(str(y))
    if own is not None and inds[k]["unit"].startswith("%") and abs(mid - own) > 15: errors.append(f"Other forecasters: {text(r['forecaster'])} {k} {y} is {mid}, far from your {own}; check for a typing mistake")
    if link and not link.startswith("https://"): errors.append(f"Other forecasters: link must start with https://: {link}")
    others.append([text(r["forecaster"]), k, str(y), v if isn(v) else round((a + b) / 2, 4), a, b, text(r.get("published")), link, text(r.get("read_at"))])
if setting.get("sample") not in ("yes", "no"): errors.append("Settings: sample must be yes or no")
if not EDITION.fullmatch(setting.get("edition", "")): errors.append("Settings: edition must be text such as December 2026")
years = sorted({v[0] for i in inds.values() for v in i["d"].get("A", []) if v[0] >= i["ff"]["A"]})
if setting.get("key_year") and setting["key_year"] not in years[:3]: errors.append(f"Settings: key_year must be one of {', '.join(years[:3])}")
if setting.get("sample") == "no":   # nothing invented may go out as Productica's own
    if any("MOCKUP" in str(c) for row in (wb["Read me"].iter_rows(values_only=True) if "Read me" in wb.sheetnames else []) for c in row): errors.append("sample is no, but the Read me sheet still says MOCKUP")
    left = [k for k in order if inds[k]["hs"]]
    if left: errors.append(f"sample is no, but mockup_outcomes_from is still filled in for {', '.join(left)}; clear it once the outcomes are your own")
    try: made = json.load(open(os.path.join("web", "armenia", "sample_forecasts.json")))
    except FileNotFoundError: made = []
    for k in order:
        mine = {v[0]: v[1] for v in inds[k]["d"].get("A", [])}; same = [y for q, y, v in made if q == k and mine.get(str(y)) == v]
        if len(same) >= 4: errors.append(f"sample is no, but the {k} forecasts are still the invented ones")
if errors:
    print("web/armenia/build_data.py: nothing written.\n- " + "\n- ".join(errors[:40]), file=sys.stderr); sys.exit(1)

sample = setting["sample"] == "yes"
book = "productica_armenia-economy" + ("_SAMPLE" if sample else "") + ".xlsx"
data = {"sample": sample, "edition": setting.get("edition", ""), "updated": setting.get("updated", ""), "next": setting.get("next_update", ""),
        "keyYear": setting.get("key_year", ""), "book": book, "sections": sections, "ind": [inds[k] for k in order], "prev": prev, "others": others,
        "ratings": [[text(r["agency"]), text(r.get("rating")), text(r.get("outlook")), text(r.get("date")), text(r.get("link")), text(r.get("read_at"))] for r in rows("Ratings", False)],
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
