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
def score(v):
    own = v / v.groupby([d.cid, d.year]).transform("sum")
    world = v.groupby([d.code, d.year]).transform("sum") / v.groupby(d.year).transform("sum")
    r = (own / world).fillna(0); m = r / (1 + r)
    q = pd.DataFrame({"cid": d.cid, "year": d.year, "a": m * d.pci, "m": m}).groupby(["cid", "year"]).sum()
    return q.a / q.m, m
def place(x): return {int(y): int(x.xs(y, level="year").rank(ascending=False)["51"]) for y in (2021, 2022, 2023, 2024)}
V, I = d.exportValue, d.importValue
base, m = score(V)
j = pd.concat([base, E], axis=1, keys=["m", "e"]).dropna()
F["replica_correlation"] = round(float(min(x.m.corr(x.e) for _, x in j.groupby("year"))), 4)
T = {"no test": place(base)}
for k in (.25, .5, 1): T[f"imports below {k} of exports"] = place(score(V.where(I < k * V, 0))[0])
# Armenia's own customs records (UN Comtrade) for its imports as well
cm = pd.concat([pd.read_csv(f"data/compare/{f}_{y}.csv.gz", dtype={"cmdCode": str}).query("reporterCode==51 and partnerCode==0").assign(f=f, y=y) for f in "XM" for y in range(2021, 2025)])
cm = cm[cm.cmdCode.str.len() == 6]; N = cm.groupby([cm.cmdCode.str[:4], "y", "f"]).primaryValue.sum().unstack(fill_value=0)
for k in (.25, .5, 1):
    hit = set(N.index[N.M >= k * N.X]); own = (d.cid == "51") & pd.Series([z in hit for z in zip(d.code, d.year)])
    T[f"imports below {k} of exports, customs records too"] = place(score(V.where((I < k * V) & ~own, 0))[0])
F["rank_tests"] = T
pd.DataFrame(T).T.rename_axis("test").to_csv(f"{OUT}/rank_tests.csv")
# Two-way trade is common: the share of complex goods with strong exports that a country also imports, Armenia and the median ranked country
b = d[(d.exportRca >= 1) & (d.pci > 0) & (d.year == 2024)]; two = (b.importValue >= .5 * b.exportValue).groupby(b.cid).mean()
F["also_imported_share_2024"] = {"Armenia": round(float(two["51"]), 3), "median": round(float(two.median()), 3), "countries": len(two)}
own24 = a[(a.year == 2024) & a.special & a.complex & ~a.also_imported]
F["own_2024"] = {"goods": len(own24), "goods_with_customs_records": sum((k, 2024) not in set(N.index[N.M >= .5 * N.X]) for k in own24.code),
                 "exports_musd": round(own24.exportValue.sum() / 1e6), "monitors_musd": round(own24[own24.code == "8528"].exportValue.sum() / 1e6)}
F["comtrade"] = {}
for y in range(2021, 2026):
    q = {f: pd.read_csv(f"data/compare/{f}_{y}.csv.gz", dtype={"cmdCode": str}).query("reporterCode==51 and partnerCode==0") for f in "XM"}
    q = {f: x[x.cmdCode.str.len() == 6] for f, x in q.items()}
    F["comtrade"][y] = {"exports": round(q["X"].primaryValue.sum() / 1e6), **{n: [round(q[f][q[f].cmdCode.str[:4] == k].primaryValue.sum() / 1e6) for f in "XM"] for n, k in (("gold", "7108"), ("phones", "8517"), ("monitors", "8528"))}}
F["atlas_version"] = table("metadata").iloc[0].to_dict() if False else json.load(open(f"{RAW}/metadata.json"))["metadata"]
json.dump(F, open(f"{OUT}/facts.json", "w"), indent=1)
