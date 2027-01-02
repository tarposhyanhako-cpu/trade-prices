"""Make the checked tables and every number of the Armenia complexity report from the raw Atlas files.

  python3 complexity/build.py RAW_DIR        writes data/complexity/*.csv and data/complexity/facts.json

Rank: countries ordered by the Atlas's published score (eciFixed) among the countries in its rankings.
Complex good: Product Complexity Index above 0, the average of all goods in that year.
Specialised: revealed comparative advantage of 1 or more.
Also imported: Armenia's imports of the good are at least half of its exports of it (the rule of Armenia's Export Edge).
"""
import glob, json, os, sys
import numpy as np, pandas as pd
RAW, OUT = sys.argv[1], "data/complexity"
os.makedirs(OUT, exist_ok=True)
def table(n):
    return pd.DataFrame(next(iter(json.load(open(f"{RAW}/{n}.json")).values())))

F = {}
c = table("countries").set_index("countryId"); flags = table("flags_all")
ranked = set(flags[flags.inRankings == True].countryId)

def ranks(name):
    h = table(name); h = h[h.countryId.isin(ranked) & h.eciFixed.notna()].copy()
    h["iso3"] = h.countryId.map(c.iso3Code); h["country"] = h.countryId.map(c.nameShortEn)
    h["rank"] = h.groupby("year").eciFixed.rank(ascending=False, method="min").astype(int)
    h["countries"] = h.groupby("year").eciFixed.transform("count")
    return h
h = ranks("country_year_hs92"); h = h[h.year >= 1996]
h12 = ranks("country_year_hs12")
F["rank_hs12_2024"] = int(h12[(h12.iso3 == "ARM") & (h12.year == 2024)]["rank"].iloc[0])
F["score_hs12_2024"] = round(float(h12[(h12.iso3 == "ARM") & (h12.year == 2024)].eciFixed.iloc[0]), 2)
F["countries_2024"] = int(h[h.year == 2024].countries.iloc[0])
h[["country", "iso3", "year", "eciFixed", "rank", "countries"]].rename(columns={"eciFixed": "score"}).sort_values(["country", "year"]).to_csv(f"{OUT}/ranks.csv", index=False, float_format="%.4f")

p = h.pivot(index="year", columns="iso3", values="rank")
F["armenia_rank"] = {int(y): int(v) for y, v in p.ARM.items()}
P = {"1996-2002": (1996, 2002), "2003-2009": (2003, 2009), "2010-2014": (2010, 2014), "2015-2019": (2015, 2019), "2020-2024": (2020, 2024)}
t = pd.DataFrame({k: p.loc[a:b].median() for k, (a, b) in P.items()}); t["2024"] = p.loc[2024]
t["change_first_to_2015-2019"] = t["1996-2002"] - t["2015-2019"]; t["change_first_to_2024"] = t["1996-2002"] - t["2024"]
t.insert(0, "country", h.drop_duplicates("iso3").set_index("iso3").country)
t.to_csv(f"{OUT}/rank_periods.csv")
fall = -t["change_first_to_2015-2019"].dropna()
F["fall_places"] = float(fall.ARM); F["fall_rank"] = int(fall.rank(ascending=False, method="min").ARM); F["fall_countries"] = len(fall)

# --- Armenia's goods
pr = table("products_hs92_4"); pr = pr[pr.code.str.fullmatch(r"\d{4}")]
pr["section"] = pr.topParent.str["nameShortEn"]
py = table("product_year_hs92_4").rename(columns={"exportValue": "world"})
def goods(d):
    d = d.merge(pr[["productId", "code", "nameShortEn", "section"]], on="productId").merge(py, on=["productId", "year"])
    for k in ("exportValue", "importValue", "exportRca"): d[k] = d[k].fillna(0)
    return d
a = goods(table("armenia_products_hs92_4")); a = a[a.pci.notna() & (a.year >= 1996)].copy()
a["special"] = a.exportRca >= 1; a["complex"] = a.pci > 0; a["also_imported"] = a.importValue >= .5 * a.exportValue
s = a[a.special]
g = pd.DataFrame({"specialised_goods": s.groupby("year").size(),
                  "complex_own": s[s.complex & ~s.also_imported].groupby("year").size(),
                  "complex_also_imported": s[s.complex & s.also_imported].groupby("year").size(),
                  "exports_musd": a.groupby("year").exportValue.sum() / 1e6,
                  "exports_also_imported_musd": a[a.also_imported].groupby("year").exportValue.sum() / 1e6,
                  "gold_musd": a[a.code == "7108"].groupby("year").exportValue.sum() / 1e6})
g.to_csv(f"{OUT}/armenia_goods.csv", float_format="%.1f")
F["goods"] = json.loads(g.round(1).to_json(orient="index"))
a[a.year.isin([1997, 2021, 2024]) & (a.exportValue > 0)][["year", "code", "nameShortEn", "section", "exportValue", "importValue", "exportRca", "pci", "special", "complex", "also_imported"]]\
    .rename(columns={"nameShortEn": "good"}).sort_values(["year", "exportValue"], ascending=[True, False]).to_csv(f"{RAW}/../armenia_goods_detail.csv", index=False, float_format="%.3f")
old = set(s[s.year == 2021].code); s24 = s[s.year == 2024]; new = s24[~s24.code.isin(old)]; kept = s24[s24.code.isin(old)]
F["new_2024"] = {"new": len(new), "new_also_imported": int(new.also_imported.sum()), "kept": len(kept), "kept_also_imported": int(kept.also_imported.sum())}
F["sensitivity_complex_own"] = {str(k): {int(y): int((a.special & a.complex & (a.year == y) & (a.importValue < k * a.exportValue)).sum()) for y in (1997, 2005, 2015, 2021, 2024)} for k in (.25, .5, .75, 1)}
F["examples"] = {k: {int(y): [round(float(v), 2) for v in (r.pci, r.exportValue / 1e6, r.importValue / 1e6, r.exportRca)] for y, r in a[(a.code == k) & a.year.isin([1997, 2019, 2021, 2024])].set_index("year").iterrows()}
                 for k in ("0808", "2009", "2209", "4001", "4002", "4011", "4016", "2603", "2613", "7607", "7108", "8525", "8528", "7102", "7113", "2402", "2208")}

# --- What the rank would be without goods that a country also imports, the same test for every ranked country.
# The Atlas score is close to the mean complexity of a country's goods weighted by RCA/(1+RCA) (correlation 0.99, see facts.json).
d = goods(pd.concat([pd.DataFrame(json.load(open(f))["countryProductYear"]).assign(cid=os.path.basename(f)[:-5]) for f in glob.glob(f"{RAW}/cpy/*.json")]))
d = d[d.pci.notna()].reset_index(drop=True)
E = h.assign(cid=h.countryId.str.split("-").str[1]).set_index(["cid", "year"]).eciFixed
def place(x): return {int(y): int(x.xs(y, level="year").rank(ascending=False)["51"]) for y in (2021, 2022, 2023, 2024)}
V, I = d.exportValue, d.importValue
# The published measure of strong exports is used for the test, so that it matches the goods in the tables
W = d.exportRca.fillna(0)
def without(out):
    r = W.where(~out, 0); m = r / (1 + r); q = pd.DataFrame({"cid": d.cid, "year": d.year, "a": m * d.pci, "m": m}).groupby(["cid", "year"]).sum(); return q.a / q.m
base = without(W < 0)
j = pd.concat([base, E], axis=1, keys=["m", "e"]).dropna()
F["replica_correlation"] = round(float(min(x.m.corr(x.e) for _, x in j.groupby("year"))), 4)
T = {"no test": place(base)}
for k in (.25, .5, 1): T[f"imports below {k} of exports"] = place(without(I >= k * V))
# Armenia's own customs records (UN Comtrade) for its imports as well
cm = pd.concat([pd.read_csv(f"data/compare/{f}_{y}.csv.gz", dtype={"cmdCode": str}).query("reporterCode==51 and partnerCode==0").assign(f=f, y=y) for f in "XM" for y in range(2021, 2025)])
cm = cm[cm.cmdCode.str.len() == 6]; N = cm.groupby([cm.cmdCode.str[:4], "y", "f"]).primaryValue.sum().unstack(fill_value=0)
for k in (.25, .5, 1):
    hit = set(N.index[N.M >= k * N.X]); own = (d.cid == "51") & pd.Series([z in hit for z in zip(d.code, d.year)])
    T[f"imports below {k} of exports, customs records too"] = place(without((I >= k * V) | own))
F["rank_tests"] = T
pd.DataFrame(T).T.rename_axis("test").to_csv(f"{OUT}/rank_tests.csv")
# Two-way trade is common: the share of complex goods with strong exports that a country also imports, Armenia and the median ranked country
b = d[(d.exportRca >= 1) & (d.pci > 0) & (d.year == 2024)]; two = (b.importValue >= .5 * b.exportValue).groupby(b.cid).mean()
F["also_imported_share_2024"] = {"Armenia": round(float(two["51"]), 3), "median": round(float(two.median()), 3), "countries": len(two)}
own24 = a[(a.year == 2024) & a.special & a.complex & ~a.also_imported]
F["own_2024"] = {"goods": len(own24), "goods_with_customs_records": sum((k, 2024) not in set(N.index[N.M >= .5 * N.X]) for k in own24.code),
                 "exports_musd": round(own24.exportValue.sum() / 1e6), "monitors_musd": round(own24[own24.code == "8528"].exportValue.sum() / 1e6)}
# The furthest fall among the 40 or so most complex economies of 1996-2002
top = t[t["1996-2002"] <= 40]; f40 = (top["2015-2019"] - top["1996-2002"]).sort_values(ascending=False)
F["fall_to_2024"] = {n: float(t[t.country == n].eval("`2024` - `1996-2002`").iloc[0]) for n in ("Armenia", "Russia", "Australia")}
F["fall_among_top"] = {"countries": len(top), "largest": {top.country[i]: float(v) for i, v in f40.head(8).items()}}
# Best and worst year: 1997 and 2016
w = (p.loc[2016] - p.loc[1997]).dropna().sort_values(ascending=False); F["fall_1997_2016"] = {"places": int(w.ARM), "position": int((w > w.ARM).sum()) + 1, "countries": len(w), "larger": [t.country[i] for i in w.index[w > w.ARM]]}
# Years before 1996: only the older classification (SITC) has them, on very little recorded trade
e = table("country_year_sitc"); e = e[e.countryId.isin(ranked) & e.eci.notna()]; e["rank"] = e.groupby("year").eci.rank(ascending=False, method="min")
q = table("armenia_products_sitc_4").groupby("year").exportValue.sum() / 1e6
F["early_years_sitc"] = {int(r.year): {"rank": int(r["rank"]), "exports_musd": round(float(q[r.year]), 1)} for _, r in e[(e.countryId == "country-51") & (e.year <= 1996)].iterrows()}
# What became of the complex goods of 1997 that Armenia did not also import
o97 = a[(a.year == 1997) & a.special & a.complex & ~a.also_imported]; now = a[a.year == 2024].set_index("code")
# What Armenia exports in the last year, and the share of complex goods in exports
b = a[a.year == 2024].sort_values("exportValue", ascending=False); b_sum = b.exportValue.sum()
F["exports_2024"] = {"total_musd": round(b_sum / 1e6, 1), "top": {r.code: [r.nameShortEn, round(r.exportValue / 1e6, 1), round(r.exportValue / b_sum * 100, 1), bool(r.complex)] for _, r in b.head(10).iterrows()}}
F["complex_share"] = {int(y): round(float(g.exportValue[g.complex].sum() / g.exportValue.sum() * 100), 1) for y, g in a.groupby("year")}
s98 = a[(a.year == 1998) & a.special].code
F["goods_1997"] = {"goods": len(o97), "all_complex": int(((a.year == 1997) & a.special & a.complex).sum()), "still_strong_1998": int(o97.code.isin(s98).sum()), "still_strong_2024": int(now.special.reindex(o97.code).fillna(False).astype(bool).sum()),
                   "table": {r.code: [r.nameShortEn, round(r.exportValue / 1e6, 2), round(float(now.exportValue.get(r.code, 0)) / 1e6, 2)] for _, r in o97.sort_values("exportValue", ascending=False).head(35).iterrows()}}
# Early estimate for 2025: the Atlas stops at 2024. Countries' own customs records, the complexity of goods of the first year,
# countries in the ranking that reported both years. Tested on the three pairs of years before it.
pci = {y: g.set_index("code").pci for y, g in py.merge(pr[["productId", "code"]], on="productId").dropna(subset=["pci"]).groupby("year")}
other = {842: 840, 251: 250, 699: 356, 757: 756, 579: 578}; cid = lambda r: f"country-{other.get(r, r)}"
def reported(y):
    x = pd.read_csv(f"data/compare/X_{y}.csv.gz", usecols=["reporterCode", "partnerCode", "cmdCode", "primaryValue"], dtype={"cmdCode": str}).query("partnerCode==0")
    x = x[x.cmdCode.str.len() == 6]; return x.groupby([x.cmdCode.str[:4], "reporterCode"]).primaryValue.sum().unstack(fill_value=0)
rep = {y: reported(y) for y in range(2021, 2026)}
def early(y, cs, weights):
    x = rep[y][cs]; x = x[x.index.isin(weights.index)]; r = (x / x.sum()).div(x.sum(axis=1) / x.values.sum(), axis=0).fillna(0); m = r / (1 + r)
    return int((m.mul(weights.reindex(x.index), axis=0).sum() / m.sum()).rank(ascending=False)[51])
F["early_estimate"] = {}
for y in range(2022, 2026):
    cs = [r for r in rep[y - 1].columns.intersection(rep[y].columns) if cid(r) in ranked]; iso = [c.iso3Code[cid(r)] for r in cs]
    pub = [int(p.loc[k, [i for i in iso if i in p]].rank()["ARM"]) if k in p.index else None for k in (y - 1, y)]
    F["early_estimate"][y] = {"countries": len(cs), "estimate": [early(y - 1, cs, pci[y - 1]), early(y, cs, pci[y - 1])], "published_same_countries": pub}
F["comtrade"] = {}
for y in range(2021, 2026):
    q = {f: pd.read_csv(f"data/compare/{f}_{y}.csv.gz", dtype={"cmdCode": str}).query("reporterCode==51 and partnerCode==0") for f in "XM"}
    q = {f: x[x.cmdCode.str.len() == 6] for f, x in q.items()}
    F["comtrade"][y] = {"exports": round(q["X"].primaryValue.sum() / 1e6), **{n: [round(q[f][q[f].cmdCode.str[:4] == k].primaryValue.sum() / 1e6) for f in "XM"] for n, k in (("gold", "7108"), ("phones", "8517"), ("monitors", "8528"))}}
# The complex goods themselves: all with strong exports in 2024 and those of 1997 worth $0.1 million or more
customs = set(N.index[N.M >= .5 * N.X])   # goods that Armenia's own customs records show as also imported (2021 to 2024)
def named(y, least=0):
    q = a[(a.year == y) & a.special & a.complex & (a.exportValue >= least)].sort_values("exportValue", ascending=False)
    return {r.code: [r.nameShortEn, round(r.exportValue / 1e6, 2), round(r.importValue / 1e6, 2), bool(r.also_imported or (r.code, y) in customs)] for _, r in q.iterrows()}
F["complex_2024"], F["complex_1997"] = named(2024), named(1997, 1e5)
# The Growth Lab's measure and a plain comparison of shares: they part in 2024, when gold dominates Armenia's exports
y24 = a[a.year == 2024]; plain = (y24.exportValue / y24.exportValue.sum()) / (y24.world / py[(py.year == 2024) & py.productId.isin(pr.productId)].world.sum())
F["plain_shares_2024"] = {"complex_strong": int(((plain >= 1) & y24.complex).sum()), "also_on_the_list": int(((plain >= 1) & y24.complex & y24.special).sum()),
                          "phones_percent_of_world_trade": round(float(py[(py.year == 2024) & (py.productId == y24[y24.code == "8525"].productId.iloc[0])].world.iloc[0] / py[(py.year == 2024) & py.productId.isin(pr.productId)].world.sum() * 100), 2)}
F["foil_and_rubber"] = {k: {int(y): round(v / 1e6, 2) for y, v in a[a.code == k].set_index("year").exportValue.sort_index().items()} for k in ("7607", "4002")}

# Complex goods that Armenia could export next. The demand and rivals tests are those of Armenia's Export Edge (edge/compute.py), at four digits.
# Near: in the nearest quarter by the Growth Lab's distance, and by our own count that leaves out goods Armenia also imports.
x = d[d.year == 2024].pivot(index="cid", columns="code", values="exportRca").fillna(0); S = (x >= 1).astype(float); S = S.loc[:, S.sum() > 0]
k = S.sum().values; phi = (S.T @ S).values / np.maximum.outer(k, k); np.fill_diagonal(phi, 0)
z = a[a.year == 2024].set_index("code"); mine = S.loc["51"] * ~z.also_imported.reindex(S.columns).fillna(True).astype(bool) * [(g, 2024) not in customs for g in S.columns]
dist = table("armenia_distance_hs92_4").merge(pr[["productId", "code"]], on="productId").set_index("code").distance
def imported(y):
    q = pd.read_csv(f"data/compare/M_{y}.csv.gz", usecols=["reporterCode", "partnerCode", "cmdCode", "primaryValue"], dtype={"cmdCode": str}).query("partnerCode==0")
    q = q[q.cmdCode.str.len() == 6]; return q.groupby([q.cmdCode.str[:4], "reporterCode"]).primaryValue.sum().unstack(fill_value=0)
m0, m1 = imported(2022), imported(2024); both = m0.columns.intersection(m1.columns)
n = z[["nameShortEn", "exportValue", "importValue", "exportRca", "pci", "world"]].assign(rivals=S.sum(), near_all=dist, near_own=-pd.Series(phi @ mine.values.astype(float) / phi.sum(axis=0), index=S.columns),
    demand=m1[both].sum(axis=1) / m0[both].sum(axis=1) - 1)
n = n[(n.exportRca < 1) & (n.pci > 0)]; near = lambda q: (n.near_all.rank(pct=True) <= q) & (n.near_own.rank(pct=True) <= q)
pick = lambda q, r, g=0: n[near(q) & (n.rivals <= r) & (n.demand > g)]
F["next_goods"] = {"tested": len(n), "importers": len(both), "goods": {r.Index: [r.nameShortEn, round(r.exportValue / 1e6, 2), round(r.importValue / 1e6, 2), round(r.world / 1e9, 1), int(r.rivals), round(float(r.pci), 2), round(float(r.demand) * 100, 1)]
                   for r in pick(.25, 20).sort_values("pci", ascending=False).itertuples()},
                   "world_imports": round(float(m1[both].values.sum() / m0[both].values.sum() - 1) * 100, 1), "foil_demand": round(float(m1[both].loc["7607"].sum() / m0[both].loc["7607"].sum() - 1) * 100, 1),
                   "stricter_or_looser": {"nearest fifth": list(pick(.2, 20).index), "nearest third": list(pick(1 / 3, 20).index), "at most 15 rivals": list(pick(.25, 15).index), "at most 25 rivals": list(pick(.25, 25).index)}}
F["atlas_version"] = table("metadata").iloc[0].to_dict() if False else json.load(open(f"{RAW}/metadata.json"))["metadata"]
json.dump(F, open(f"{OUT}/facts.json", "w"), indent=1)
