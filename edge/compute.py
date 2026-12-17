"""Armenia's edge: products where Armenia is strong, the product is complex,
and world demand is growing. Source: UN Comtrade yearly data already in the
trade-prices repo (data/compare), reporters' exports/imports to World.

Run from the repository root:
  python3 edge/compute.py data/compare <out dir> <harmonized-system.csv>
  python3 edge/make_page.py <out dir> web/pages/tools/edge/index.html web/pages/tools/edge/armenia-export-edge.csv
HS names: https://github.com/datasets/harmonized-system (data/harmonized-system.csv).
"""
import sys, json
import numpy as np, pandas as pd

D = sys.argv[1]  # data/compare
OUT = sys.argv[2]
YEARS = [2022, 2023, 2024]
ARM = 51
MIN_TOTAL = 1e9  # exporters with < $1bn exports are left out of RCA/PCI (as in the Atlas)

def load(flow, y):
    df = pd.read_csv(f"{D}/{flow}_{y}.csv.gz", dtype={"cmdCode": str},
                     usecols=["reporterCode", "partnerCode", "cmdCode", "primaryValue"])
    df = df[df.partnerCode == 0].drop(columns="partnerCode")
    df = df[df.cmdCode.str.len() == 6]
    return df.groupby(["reporterCode", "cmdCode"], as_index=False).primaryValue.sum()

X = {y: load("X", y) for y in [2021] + YEARS}
M = {y: load("M", y) for y in [2022, 2024]}

# --- exports: average 2022-2024 per country and product
x = pd.concat([X[y].assign(year=y) for y in YEARS])
xm = x.groupby(["reporterCode", "cmdCode"]).primaryValue.sum().div(len(YEARS)).unstack(fill_value=0)
tot = xm.sum(axis=1)
xm_big = xm[tot >= MIN_TOTAL]
xm_big = xm_big.loc[:, xm_big.sum() > 0]

# --- RCA and binary matrix
share_c = xm_big.div(xm_big.sum(axis=1), axis=0)
share_w = xm_big.sum() / xm_big.values.sum()
rca = share_c / share_w
Mb = (rca >= 1).astype(float)
Mb = Mb.loc[Mb.sum(axis=1) > 0, Mb.sum() > 0]
kc = Mb.sum(axis=1); kp = Mb.sum()

# --- PCI (Hidalgo-Hausmann eigenvector method)
Mv = Mb.values
Mt = (Mv / kp.values[None, :]).T @ (Mv / kc.values[:, None])   # products x products
w, v = np.linalg.eig(Mt)
order = np.argsort(-w.real)
vec = v[:, order[1]].real
if np.corrcoef(vec, kp.values)[0, 1] > 0:
    vec = -vec
pci = pd.Series((vec - vec.mean()) / vec.std(), index=Mb.columns)
# ECI for sanity check
Mc = (Mv / kc.values[:, None]) @ (Mv / kp.values[None, :]).T
w2, v2 = np.linalg.eig(Mc)
e = v2[:, np.argsort(-w2.real)[1]].real
if np.corrcoef(e, kc.values)[0, 1] < 0:
    e = -e
eci = pd.Series((e - e.mean()) / e.std(), index=Mb.index).sort_values(ascending=False)

# --- PCI at HS4 (as the Atlas of Economic Complexity does), used for the test
x4 = xm_big.T.groupby(xm_big.columns.str[:4]).sum().T
r4 = (x4.div(x4.sum(axis=1), axis=0)) / (x4.sum() / x4.values.sum())
M4 = (r4 >= 1).astype(float); M4 = M4.loc[M4.sum(axis=1) > 0, M4.sum() > 0]
k4c = M4.sum(axis=1).values; k4p = M4.sum().values
T4 = (M4.values / k4p[None, :]).T @ (M4.values / k4c[:, None])
w4, v4 = np.linalg.eig(T4)
p4 = v4[:, np.argsort(-w4.real)[1]].real
if np.corrcoef(p4, k4p)[0, 1] > 0: p4 = -p4
pci4 = pd.Series((p4 - p4.mean()) / p4.std(), index=M4.columns)

# --- world demand: imports from World by reporters present in both 2022 and 2024.
# HS6 growth; where the 2022 value is under a third of 2024 (usually a code that
# changed with HS2022), the HS4 heading's growth is used instead.
bal = set(M[2022].reporterCode) & set(M[2024].reporterCode)
def tot(y, n):
    d = M[y][M[y].reporterCode.isin(bal)]
    return d.groupby(d.cmdCode.str[:n]).primaryValue.sum()
dem = pd.DataFrame({"m2022": tot(2022, 6), "m2024": tot(2024, 6)}).fillna(0)
h4 = pd.DataFrame({"a": tot(2022, 4), "b": tot(2024, 4)}).fillna(0)
g4 = (h4.b / h4.a - 1).replace(np.inf, np.nan)
g6 = (dem.m2024 / dem.m2022 - 1).replace(np.inf, np.nan)
odd = dem.m2022 < dem.m2024 / 3
dem["growth"] = np.where(odd, g4.reindex(dem.index.str[:4]).values, g6)
dem["growth_from_hs4"] = odd
# Codes new in HS2022 (little or no world imports reported in 2021, e.g. 2404.11 heated tobacco): many countries started
# reporting them during 2022-2024, so growth uses only the countries that reported the code in both years.
m21 = load("M", 2021).groupby("cmdCode").primaryValue.sum()
new_codes = dem.index[m21.reindex(dem.index).fillna(0).values < dem.m2022.values / 3]   # 2021 under a third of 2022: barely reported before
a = M[2022].set_index(["cmdCode", "reporterCode"]).primaryValue
b = M[2024].set_index(["cmdCode", "reporterCode"]).primaryValue
both = a.index.intersection(b.index)
gs = (b.loc[both].groupby(level=0).sum() / a.loc[both].groupby(level=0).sum() - 1)
fix = new_codes.intersection(gs.index)
dem.loc[fix, "growth"] = gs.loc[fix]
dem["new_code"] = dem.index.isin(new_codes)
world_growth = dem.m2024.sum() / dem.m2022.sum() - 1

# --- Armenia
arm = xm.loc[ARM]
arm = arm[arm > 0]
world_x = xm.sum()
rank = xm.rank(axis=0, ascending=False, method="min")
arm_imp = pd.concat([load("M", y).query("reporterCode == @ARM").set_index("cmdCode").primaryValue for y in YEARS], axis=1).fillna(0).mean(axis=1)

df = pd.DataFrame({
    "arm_export": arm,
    "world_export": world_x.reindex(arm.index),
    "arm_rank": rank.loc[ARM].reindex(arm.index),
    "n_exporters": (xm > 0).sum().reindex(arm.index),
    "rca": rca.loc[ARM].reindex(arm.index) if ARM in rca.index else np.nan,
    "n_rca": kp.reindex(arm.index),
    "pci6": pci.reindex(arm.index),
    "pci": pci4.reindex(arm.index.str[:4]).values,
    "growth_from_hs4": dem.growth_from_hs4.reindex(arm.index),
    "world_import_2024": dem.m2024.reindex(arm.index),
    "demand_growth": dem.growth.reindex(arm.index),
    "arm_import": arm_imp.reindex(arm.index).fillna(0),
})
df["arm_share"] = df.arm_export / df.world_export
df["reexport_flag"] = df.arm_import >= 0.5 * df.arm_export
df.index.name = "hs6"

hs = pd.read_csv(sys.argv[3], dtype=str).set_index("hscode").description
df["name"] = [hs.get(c, hs.get(c[:4], "")) for c in df.index]
df["section_name"] = [hs.get(c[:2], "") for c in df.index]

crit = pd.DataFrame({
    "strong": df.rca >= 1,
    "complex": df.pci > 0,
    "growing": df.demand_growth > 0,
    "few_rivals": df.n_rca <= 20,
    "own_product": ~df.reexport_flag,
    "material": df.arm_export >= 1e6,
})
df = df.join(crit)
df["edge"] = crit.all(axis=1)
pci4.to_csv(f"{OUT}/pci_hs4.csv")
df.sort_values("arm_export", ascending=False).to_csv(f"{OUT}/armenia_products.csv")

summary = {
    "years": YEARS, "n_countries_pci": int(len(Mb.index)), "n_products_pci": int(len(Mb.columns)),
    "world_import_growth_2022_2024": world_growth, "n_balanced_importers": len(bal),
    "armenia_eci": float(eci.get(ARM, np.nan)), "armenia_eci_rank": int(list(eci.index).index(ARM) + 1) if ARM in eci.index else None,
    "eci_top10": [int(c) for c in eci.index[:10]], "eci_bottom5": [int(c) for c in eci.index[-5:]],
    "pci4_top10": [(c, hs.get(c, "")) for c in pci4.sort_values(ascending=False).index[:10]],
    "pci4_bottom5": [(c, hs.get(c, "")) for c in pci4.sort_values().index[:5]],
    "armenia_total_export": float(arm.sum()),
    "counts": {k: int(v.sum()) for k, v in crit.items()}, "edge_count": int(df.edge.sum()),
    "edge_value": float(df.loc[df.edge, "arm_export"].sum()),
}
json.dump(summary, open(f"{OUT}/summary.json", "w"), indent=1, default=str)
print(json.dumps(summary, indent=1, default=str))
cols = ["name", "arm_export", "arm_share", "arm_rank", "rca", "n_rca", "pci", "demand_growth", "reexport_flag"]
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 50)
print(df[df.edge].sort_values("arm_export", ascending=False)[cols].head(40))
