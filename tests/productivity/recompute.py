# Productivity dataset: recompute every published value from the source files, independently of R/prod_build.R,
# and compare with data/productivity/productivity.csv and site/productivity/data.json.
# Plain Python (no packages), so it also runs in GitHub Actions. Usage: python3 tests/productivity/recompute.py [repo_dir]
import csv, json, math, sys, os
R = sys.argv[1] if len(sys.argv) > 1 else "."
S = os.path.join(R, "data", "productivity", "sources")
ALPHA, DS, DE, G0, Y0, Y1 = 0.3, 0.025, 0.10, 0.03, 1990, 2025
rows = lambda f: list(csv.DictReader(open(os.path.join(S, f), encoding="utf-8")))
num = lambda v: float(v) if v not in ("", "NA", None) else None
cty = [r["iso3"] for r in csv.DictReader(open(os.path.join(R, "data", "productivity", "countries.csv"), encoding="utf-8"))]
W = {}
for r in rows("wdi.csv"): W[(r["ind"], r["iso3"], int(r["year"]))] = num(r["value"])
w = lambda i, c, y: W.get((i, c, y))
ilo = lambda f: {(r["iso3"], int(r["year"])): num(r["value"]) for r in rows(f)}
EMP, HRS = ilo("ilo_EMP_2EMP_SEX_AGE_NB_A.csv"), ilo("ilo_HOW_2EMP_SEX_NB_A.csv")
PWT = {(r["iso3"], int(r["year"])): num(r["avh"]) for r in rows("pwt110.csv")}
CD = {}
for r in rows("pwt110_capital_detail.csv"):
    v = [num(r[k]) for k in ("Ic_Struc", "Ic_Mach", "Ic_TraEq", "Ic_Other")]
    CD[(r["iso3"], int(r["year"]))] = v[0] / sum(v) if None not in v and sum(v) else None

def fill(seq):  # last observation forward, then first observation backward
    out, last = [], None
    for v in seq:
        last = v if v is not None else last; out.append(last)
    first = next((v for v in out if v is not None), None)
    return [first if v is None else v for v in out]

def nocb(seq):  # only leading gaps take the next observed value (as data.table::nafill "nocb" also fills inner gaps backward)
    out, nxt = list(seq), None
    for k in range(len(out) - 1, -1, -1):
        nxt = out[k] if out[k] is not None else nxt; out[k] = nxt
    return out

# Armenia: Armstat, read straight from the raw statbank answers (not from armstat.csv made by R)
AJ = json.load(open(os.path.join(S, "armstat_statbank.json"), encoding="utf-8"))
def atab(tab, label):
    t = next(z for z in AJ["tables"] if z["table"].endswith("/" + tab)); v = t["metadata"]["variables"]
    yi = next(i for i, z in enumerate(v) if "year" in z["code"].lower()); oi = 1 - yi
    out = {}
    for r in t["response"]["data"]:
        item = v[oi]["valueTexts"][v[oi]["values"].index(r["key"][oi])]
        if item.startswith(label): out[int(v[yi]["valueTexts"][v[yi]["values"].index(r["key"][yi])].rstrip("*"))] = float(r["values"][0])
    return out
U8, U3 = atab("EF-NA-08A.px", "GDP, mil.USD"), atab("EF-NA-93A.px", "GDP, mil.USD")
P8, P3 = atab("EF-NA-08A.px", "Reference average annual de jure"), atab("EF-NA-93A.px", "Reference average annual de jure")
V8, V3 = atab("EF-NA-08AE03.px", "B.1*g"), atab("EF-NA-93AE03.px", "B.1*g")
AE, AH = atab("PS-eu-13-2024.px", "Employed Persons-Total"), atab("PS-eu-17-2024.px", "Average weekly hours actually worked - Total")
ratio = U8[2012] / U3[2012]
A_USD = {y: 1e6 * (U8[y] if y >= 2012 else U3[y] * ratio) for y in range(2000, 2026)}
A_POP = {y: 1e3 * (P8[y] if y >= 2012 else P3[y]) for y in range(2000, 2026)}
vol, A_VOL = 1.0, {2000: 1.0}
for y in range(2001, 2026): vol *= (V8[y] if y >= 2013 else V3[y]) / 100; A_VOL[y] = vol
A_PPP = {y: w("NY.GDP.MKTP.PP.KD", "ARM", 2021) * A_VOL[y] / A_VOL[2021] for y in A_VOL}

res = {}
for c in cty:
    years = sorted({y for (i, cc, y) in W if cc == c and i in ("NY.GDP.MKTP.PP.KD", "NY.GDP.MKTP.KD", "NY.GDP.PCAP.PP.KD", "NE.GDI.FTOT.KD", "NE.GDI.FTOT.ZS", "SP.POP.TOTL") and y <= Y1})
    g90, k90 = w("NY.GDP.MKTP.PP.KD", c, Y0), w("NY.GDP.MKTP.KD", c, Y0)
    def gk(y):
        if y >= Y0 or g90 is None: return w("NY.GDP.MKTP.PP.KD", c, y)
        kd = w("NY.GDP.MKTP.KD", c, y); return None if kd is None or k90 is None else g90 * kd / k90
    def inv(y):
        g = gk(y); f, kd, sh = w("NE.GDI.FTOT.KD", c, y), w("NY.GDP.MKTP.KD", c, y), w("NE.GDI.FTOT.ZS", c, y)
        if g is None: return None
        if f is not None and kd is not None: return f / kd * g
        return None if sh is None else sh / 100 * g
    first = next((y for y in years if inv(y) is not None and gk(y) is not None), None)
    start = min(first, Y0) if first is not None else Y0
    ys = [y for y in years if y >= start]
    I = nocb([inv(y) for y in ys]); sh = fill([CD.get((c, y)) for y in ys])
    # investment of the last year can be missing; it is never used (capital in t uses investment of t-1)
    Is, Ie = [None if a is None else a * b for a, b in zip(I, sh)], [None if a is None else a * (1 - b) for a, b in zip(I, sh)]
    def pim(I, d):
        K = [sum(I[:5]) / len(I[:5]) / (G0 + d)]
        for t in range(1, len(I)): K.append(None if I[t - 1] is None or K[-1] is None else (1 - d) * K[-1] + I[t - 1])
        return K
    K = [None if a is None or b is None else a + b for a, b in zip(pim(Is, DS), pim(Ie, DE))]
    Kd = dict(zip(ys, K))
    h05, p05 = HRS.get((c, 2005)), PWT.get((c, 2005))
    for y in range(Y0, Y1 + 1):
        gdp, pop = w("NY.GDP.MKTP.PP.KD", c, y), w("SP.POP.TOTL", c, y)
        emp = None if c == "MDA" or EMP.get((c, y)) is None else EMP[(c, y)] * 1e3
        if y >= 2005: avh = None if HRS.get((c, y)) is None else HRS[(c, y)] * 52
        else: avh = h05 * 52 * PWT[(c, y)] / p05 if PWT.get((c, y)) is not None and p05 is not None and h05 is not None else None
        cd, pc_usd, pc_ppp = w("NY.GDP.MKTP.CD", c, y), w("NY.GDP.PCAP.CD", c, y), w("NY.GDP.PCAP.PP.KD", c, y)
        if c == "ARM":
            gdp, pop, cd = A_PPP.get(y), A_POP.get(y), A_USD.get(y)
            emp = AE[y] * 1e3 if y in AE else None; avh = AH[y] * 52 if y in AH else None
            pc_usd = cd / pop if cd and pop else None; pc_ppp = gdp / pop if gdp and pop else None
        k = Kd.get(y); hrs = emp * avh if emp is not None and avh is not None else None
        tfp = gdp / (k ** ALPHA * hrs ** (1 - ALPHA)) if None not in (gdp, k, hrs) else None
        res[(c, y)] = dict(gdp=gdp, k=k, hrs=hrs, tfp=tfp, gdp_per_person_ppp=pc_ppp,
            gdp_per_worker_ppp=gdp / emp if emp and gdp else None, gdp_per_hour_ppp=gdp / hrs if hrs and gdp else None, hours_per_worker=avh,
            employment_per_100_people=100 * emp / pop if emp and pop else None, capital_per_hour_ppp=k / hrs if hrs and k else None,
            gdp_per_person_usd=pc_usd, gdp_per_worker_usd=cd / emp if emp and cd else None,
            gdp_per_hour_usd=cd / hrs if hrs and cd else None, capital_per_hour_usd=k / gdp * cd / hrs if hrs and k and cd and gdp else None)
for (c, y), d in res.items():
    us, b = res[("USA", y)]["tfp"], res[(c, 2010)]["tfp"]
    d["tfp_us_100"] = 100 * d["tfp"] / us if d["tfp"] and us else None
    d["tfp_index_2010_100"] = 100 * d["tfp"] / b if d["tfp"] and b else None

fails, n = [], 0
def same(a, b, tol):
    return (a is None and b is None) or (a is not None and b is not None and abs(a - b) <= tol * max(1.0, abs(b)))
pub = {(r["iso3"], int(r["year"]), r["variable"]): float(r["value"]) for r in csv.DictReader(open(os.path.join(R, "data", "productivity", "productivity.csv"), encoding="utf-8"))}
VARS = ["gdp_per_person_usd", "gdp_per_worker_usd", "gdp_per_hour_usd", "capital_per_hour_usd", "gdp_per_person_ppp", "gdp_per_worker_ppp", "gdp_per_hour_ppp", "capital_per_hour_ppp", "hours_per_worker", "employment_per_100_people", "tfp_us_100", "tfp_index_2010_100"]
for (c, y), d in res.items():
    for v in VARS:
        n += 1
        if not same(pub.get((c, y, v)), d[v], 2e-5): fails.append(f"csv {c} {y} {v}: published {pub.get((c, y, v))} recomputed {d[v]}")
J = json.load(open(os.path.join(R, "site", "productivity", "data.json"), encoding="utf-8"))
key = {"gdp_ph": ("gdp_per_hour_usd", 5), "gdp_pw": ("gdp_per_worker_usd", 0), "gdp_pc": ("gdp_per_person_usd", 0), "avh": ("hours_per_worker", 0),
       "emp_rate": ("employment_per_100_people", 4), "k_ph": ("capital_per_hour_usd", 5), "tfp_rel": ("tfp_us_100", 5)}
for m, (v, dg) in key.items():
    for c in cty:
        for k, y in enumerate(J["years"]):
            n += 1; a, b = J["series"][m][c][k], res[(c, y)][v]
            if not same(a, None if b is None else round(b, dg), 0) and not (a is not None and b is not None and abs(a - b) <= max(0.51 * 10 ** -dg, 2e-5 * abs(b))):
                fails.append(f"json {m} {c} {y}: page {a} recomputed {b}")
for c, per in J["ga"].items():
    for r in per:
        a, e = map(int, r["p"].split("-")); x0, x1 = res[(c, a)], res[(c, e)]; nn = e - a
        lg = math.log(x1["gdp"] / x0["gdp"]) / nn; f = ((x1["gdp"] / x0["gdp"]) ** (1 / nn) - 1) / lg
        exp = dict(g=100 * (f * lg), h=100 * f * math.log(x1["hrs"] / x0["hrs"]) / nn,
                   k=100 * f * ALPHA * (math.log(x1["k"] / x0["k"]) - math.log(x1["hrs"] / x0["hrs"])) / nn, t=100 * f * math.log(x1["tfp"] / x0["tfp"]) / nn)
        for q in "ghkt":
            n += 1
            if abs(r[q] - exp[q]) > 0.006: fails.append(f"growth accounting {c} {r['p']} {q}: page {r[q]} recomputed {exp[q]:.3f}")
print(f"Independent recomputation: {n - len(fails)} of {n} values agree.")
for f in fails[:20]: print("  " + f)
sys.exit(1 if fails else 0)
