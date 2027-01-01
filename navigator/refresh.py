"""Go-to-Market Navigator: refresh the data from its sources (run every quarter).

Ported from the tool's own download notebook (run_all_sources_colab.ipynb, Go-to-Market Navigator/2_Data).
Every source that has an open download route is fetched again. Each variable then has to pass the checks
below before its new values replace the old ones; a variable that fails keeps its old values, and the run
is reported as a problem. Inside a variable that passes, a single country keeps its old value when the new one
is from an earlier year, changed more than threefold, or is missing. The report lists these for a person to
review; to let one through, add its iso3, var and year to data/navigator/accepted.csv. Sources with no download route (a PDF report, a pooled survey, a login-only file)
keep the values they have, and the report says how old they are.

Run from the repository root:
  python3 navigator/refresh.py              fetch, check, save data/navigator/values.csv and the report
  python3 navigator/refresh.py wdi imf      only these sources (names in SOURCES below)
Then python3 navigator/payload.py write puts the data into the tool page.

Writes data/navigator/report.md (for people) and data/navigator/status.json (for the workflow).
No AI and no estimates: every value is a published value, as the source gives it.
"""
import csv, datetime, io, json, os, sys, time, traceback

import numpy as np
import pandas as pd
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from payload import tidy   # the rounding the tool shows

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "navigator")
TODAY = datetime.date.today()
UA = {"User-Agent": "Mozilla/5.0 (compatible; ProducticaData/1.0; +https://productica.org)", "Accept-Language": "en"}
S = requests.Session()
S.headers.update(UA)


def get(url, params=None, timeout=120, tries=4):
    last = None
    for i in range(tries):
        try:
            r = S.get(url, params=params, timeout=timeout)
            if r.status_code == 200:
                return r
            last = f"HTTP {r.status_code}: {r.text[:200]!r}"
        except requests.RequestException as e:
            last = f"{type(e).__name__}: {e}"
        time.sleep(5 * (i + 1))
    raise RuntimeError(f"{url} failed: {last}")


def latest(df):
    """Newest year with a value, per country and variable (the tool shows one published value per country)."""
    df = df.dropna(subset=["value"])
    df = df[df["year"] <= TODAY.year]
    return df.sort_values("year").groupby(["iso3", "var"], as_index=False).last()[["iso3", "var", "value", "year"]]


# ---------------------------------------------------------------- sources

WB = "https://api.worldbank.org/v2"
WDI = {   # World Bank WDI and WGI, latest year per country since 2000
    "NY.GDP.PCAP.PP.CD": "gdp_pc_ppp_usd",
    "IT.NET.USER.ZS": "internet_users_pct",
    "GOV_WGI_PV.EST": "wgi_political_stability",
    "GOV_WGI_RQ.EST": "wgi_regulatory_quality",
    "BX.GSR.CCIS.ZS": "ict_service_exports_pct",
    "SP.URB.TOTL.IN.ZS": "urban_pop_pct",
    "SL.SRV.EMPL.ZS": "jobs_services_pct",
    "SL.AGR.EMPL.ZS": "jobs_agriculture_pct",
    "SL.IND.EMPL.ZS": "jobs_industry_pct",
    "TM.TAX.MRCH.SM.AR.ZS": "tariff_applied_simple_mean_pct",
    "TM.TAX.MRCH.WM.AR.ZS": "tariff_applied_weighted_mean_pct",
    "EN.GHG.CO2.PC.CE.AR5": "co2_per_capita",
    "SP.DYN.CBRT.IN": "birth_rate",
    "EN.POP.DNST": "population_density",
    "SH.XPD.GHED.CH.ZS": "gov_health_exp_pct",
    "SE.XPD.TOTL.GB.ZS": "gov_education_exp_pct",
}


def wb_indicator(code, var, start, source=None):
    out, page, pages = [], 1, 1
    while page <= pages:
        p = {"format": "json", "per_page": 20000, "page": page, "date": f"{start}:{TODAY.year}"}
        if source:
            p["source"] = source
        js = get(f"{WB}/country/all/indicator/{code}", p).json()
        if not isinstance(js, list) or len(js) != 2:
            raise RuntimeError(f"World Bank {code}: unexpected answer {str(js)[:200]}")
        pages = js[0]["pages"]
        for r in js[1] or []:
            iso3 = r["countryiso3code"] or r["country"]["id"]   # Findex leaves countryiso3code empty
            if r["value"] is not None and len(iso3) == 3:
                out.append({"iso3": iso3, "var": var, "year": int(r["date"]), "value": float(r["value"])})
        page += 1
    return pd.DataFrame(out, columns=["iso3", "var", "year", "value"])


def src_wdi():
    frames = []
    for code, var in WDI.items():
        frames.append(wb_indicator(code, var, 2000))
        time.sleep(1)
    return latest(pd.concat(frames))


def src_findex():   # Global Findex, made or received a digital payment, % 15+ (survey years only)
    return latest(wb_indicator("g20.any", "digital_payment_any_pct", 2011, source=28))


def src_imf():   # IMF AI Preparedness Index and its four parts. Codes, not labels: the IMF's label for RE is wrong.
    rows = []
    for code, var in {"AI_PI": "aipi_overall", "DI": "aipi_digital_infra", "IEI": "aipi_innovation_econ",
                      "HCLMP": "aipi_human_capital", "RE": "aipi_regulation_ethics"}.items():
        vals = get(f"https://www.imf.org/external/datamapper/api/v1/{code}").json().get("values", {}).get(code, {})
        for iso3, by_year in vals.items():
            for y, v in by_year.items():
                if v is not None:
                    rows.append({"iso3": iso3, "var": var, "year": int(y), "value": float(v)})
    return latest(pd.DataFrame(rows))


ILO_SHARES = {   # ILO aggregate sectors, % of total employment
    "ECO_AGGREGATE_AGR": "emp_share_agriculture_ilo_pct",
    "ECO_AGGREGATE_MAN": "emp_share_manufacturing_pct",
    "ECO_AGGREGATE_CON": "emp_share_construction_pct",
    "ECO_AGGREGATE_MEL": "emp_share_mining_utilities_pct",
    "ECO_AGGREGATE_MKT": "emp_share_trade_transport_business_pct",
    "ECO_AGGREGATE_PUB": "emp_share_public_social_services_pct",
}


def src_ilo():   # ILOSTAT employment by economic activity (survey data, not ILO modelled estimates)
    r = get("https://rplumber.ilo.org/data/indicator/", {"id": "EMP_TEMP_SEX_ECO_NB_A", "sex": "SEX_T",
            "timefrom": "2010", "type": "code", "format": ".csv"}, timeout=600)
    d = pd.read_csv(io.StringIO(r.text))
    d = d[d["classif1"].str.startswith("ECO_AGGREGATE_")]
    d["ref_area"] = d["ref_area"].replace("KOS", "XKX")   # ILO's code for Kosovo
    w = d.pivot_table(index=["ref_area", "time"], columns="classif1", values="obs_value", aggfunc="first")
    w = w[w["ECO_AGGREGATE_TOTAL"] > 0]
    rows = []
    for (iso3, y), r_ in w.iterrows():
        for code, var in ILO_SHARES.items():
            if code in r_ and pd.notna(r_[code]):
                rows.append({"iso3": iso3, "var": var, "year": int(y), "value": 100 * r_[code] / r_["ECO_AGGREGATE_TOTAL"]})
    return latest(pd.DataFrame(rows))


def src_taxfoundation():   # statutory corporate income tax rate
    d = pd.read_csv(io.StringIO(get("https://raw.githubusercontent.com/TaxFoundation/worldwide-corporate-tax-rates/"
                                    "master/final_data/final_data_long.csv").text))
    d.columns = [c.strip().lower() for c in d.columns]
    d = d.rename(columns={"iso_3": "iso3", "rate": "value"})[["iso3", "year", "value"]]
    d["var"] = "corporate_tax_rate_pct"
    d["year"] = pd.to_numeric(d["year"], errors="coerce")
    return latest(d.dropna(subset=["year"]).astype({"year": int}))


def src_oecd():   # OECD Taxing Wages: total tax wedge, single person, no children, 100% of average wage, % of labour costs
    r = get("https://sdmx.oecd.org/public/rest/data/OECD.CTP.TPS,DSD_TAX_WAGES_COMP@DF_TW_COMP,1.0/all",
            {"format": "csvfilewithlabels", "startPeriod": "2015"}, timeout=300)
    d = pd.read_csv(io.StringIO(r.text), low_memory=False)
    keep = (d["MEASURE"].eq("AV_TW") & d["HOUSEHOLD_TYPE"].eq("S_C0") & d["INCOME_PRINCIPAL"].eq("AW100")
            & d["UNIT_MEASURE"].eq("PT_COS_LB") & d["INCOME_SPOUSE"].eq("_Z"))
    if not keep.any():
        raise RuntimeError("no rows for the chosen slice; codes in the file: " + "; ".join(
            f"{c}={sorted(d[c].dropna().astype(str).unique())[:12]}" for c in d.columns if c.isupper() and d[c].nunique() < 40))
    d = d[keep].rename(columns={"REF_AREA": "iso3", "TIME_PERIOD": "year", "OBS_VALUE": "value"})
    d["var"] = "tax_wedge_single_100aw_pct"
    return latest(d[["iso3", "var", "year", "value"]].astype({"year": int}))


def src_eurostat():   # crude divorce rate, Europe and neighbours only
    js = get("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_ndivind",
             {"format": "JSON", "lang": "EN", "indic_de": "GDIVRT"}).json()
    order, sizes, dims = js["id"], js["size"], js["dimension"]
    strides, acc = {}, 1
    for dname, n in zip(reversed(order), reversed(sizes)):
        strides[dname] = acc
        acc *= n
    rev = {dname: {i: k for k, i in dims[dname]["category"]["index"].items()} for dname in order}
    rows = []
    for flat, v in js["value"].items():
        f = int(flat)
        at = {dname: rev[dname][(f // strides[dname]) % n] for dname, n in zip(order, sizes)}
        rows.append({"geo": at["geo"], "year": int(at["time"]), "value": float(v)})
    d = pd.DataFrame(rows)
    iso2 = {**{c["iso2Code"]: c["id"] for c in get(f"{WB}/country", {"format": "json", "per_page": 400}).json()[1]},
            "EL": "GRC", "UK": "GBR", "XK": "XKX"}
    d["iso3"] = d["geo"].map(iso2)
    d["var"] = "crude_divorce_rate"
    return latest(d.dropna(subset=["iso3"]))


def src_aei():   # Anthropic Economic Index on Hugging Face: newest release with a per-country file
    tree = "https://huggingface.co/api/datasets/Anthropic/EconomicIndex/tree/main"

    def walk(path="", depth=0):
        out = []
        for e in get(tree + (f"/{path}" if path else "")).json():
            if e.get("type") == "directory" and depth < 3:
                out += walk(e["path"], depth + 1)
            elif e.get("type") == "file":
                out.append(e)
        return out

    files = [f for f in walk() if f["path"].endswith(".csv") and "enriched" in f["path"].lower() and 0 < f.get("size", 0) <= 80e6]
    if not files:
        raise RuntimeError("no per-country (enriched) file found in the Anthropic Economic Index")
    pick = sorted(files, key=lambda f: f["path"])[-1]["path"]
    d = pd.read_csv(io.StringIO(get(f"https://huggingface.co/datasets/Anthropic/EconomicIndex/resolve/main/{pick}", timeout=600).text),
                    low_memory=False)
    d = d[(d["geography"] == "country") & (d["facet"] == "country")]
    want = {"usage_per_capita_index": "aei_usage_per_capita_index", "usage_pct": "aei_usage_share_pct", "usage_tier": "aei_usage_tier"}
    d = d[d["variable"].isin(want)]
    iso2 = {c["iso2Code"]: c["id"] for c in get(f"{WB}/country", {"format": "json", "per_page": 400}).json()[1]}
    geo = d["geo_id"].astype(str)
    d["iso3"] = np.where(geo.str.len() == 3, geo, geo.map(iso2))
    year = int(pd.to_datetime(d["date_end"]).dt.year.max()) if "date_end" in d else TODAY.year
    out = pd.DataFrame({"iso3": d["iso3"], "var": d["variable"].map(want), "year": year, "value": pd.to_numeric(d["value"], errors="coerce")})
    return latest(out.dropna(subset=["iso3"])), pick


def src_wpp():   # UN World Population Prospects, estimates only (no projections), newest revision found
    base = "https://population.un.org/wpp/assets/Excel%20Files/1_Indicator%20(Standard)/CSV_FILES"
    for rev in range(TODAY.year, 2023, -1):
        try:
            demo = pd.read_csv(io.BytesIO(get(f"{base}/WPP{rev}_Demographic_Indicators_Medium.csv.gz", timeout=600, tries=2).content),
                               compression="gzip", low_memory=False)
            break
        except Exception:
            continue
    else:
        raise RuntimeError("no WPP Demographic_Indicators file found")
    cutoff = rev - 1   # each revision has estimates up to the year before it
    demo = demo[demo["ISO3_code"].notna() & (demo["Time"] <= cutoff) & (demo["Variant"] == "Medium")]
    rows = []
    for _, r in demo[demo["Time"] == cutoff].iterrows():
        rows += [{"iso3": r["ISO3_code"], "var": "median_age", "year": cutoff, "value": r["MedianAgePop"]},
                 {"iso3": r["ISO3_code"], "var": "population_millions", "year": cutoff, "value": r["TPopulation1July"] / 1000}]
    age = None
    for name in (f"WPP{rev}_PopulationByAge5GroupSex_Medium.csv.gz", f"WPP{rev}_PopulationByAge5GroupSex_Estimates.csv.gz"):
        try:
            buf = io.BytesIO(get(f"{base}/{name}", timeout=900, tries=2).content)
        except Exception:
            continue
        parts = [c[(c["Time"] == cutoff) & c["ISO3_code"].notna() & (c["Variant"] == "Medium")]
                 for c in pd.read_csv(buf, compression="gzip", low_memory=False, chunksize=500_000,
                                      usecols=["ISO3_code", "Time", "Variant", "AgeGrpStart", "PopTotal"])]
        age = pd.concat(parts)
        break
    if age is not None:
        tot = age.groupby("ISO3_code")["PopTotal"].sum()
        for lo, hi, var in ((15, 65, "working_age_pct"), (0, 15, "youth_share_pct"), (65, 999, "age65plus_share_pct")):
            part = age[(age["AgeGrpStart"] >= lo) & (age["AgeGrpStart"] < hi)].groupby("ISO3_code")["PopTotal"].sum()
            for iso3, v in (100 * part / tot).items():
                rows.append({"iso3": iso3, "var": var, "year": cutoff, "value": v})
    return latest(pd.DataFrame(rows)), f"WPP {rev}" + ("" if age is not None else " (age groups file not found)")


def src_unsd():   # UNSD National Accounts Main Aggregates, GDP in current US$ (file 2 of the AMA download service)
    r = get("https://unstats.un.org/unsd/amaapi/api/file/2", timeout=600)
    x = pd.read_excel(io.BytesIO(r.content), header=None)
    head = next(i for i in range(30) if x.iloc[i].astype(str).str.contains("Country", case=False).any())
    x.columns = [str(c).strip()[:4] if str(c).strip()[:4].isdigit() else str(c).strip() for c in x.iloc[head]]
    x = x.iloc[head + 1:]
    x = x[x["IndicatorName"].astype(str).str.strip().eq("Gross Domestic Product (GDP)")]
    ycols = [c for c in x.columns if c[:4].isdigit()]
    long = x.melt(id_vars=["CountryID"], value_vars=ycols, var_name="year", value_name="value")
    long["value"] = pd.to_numeric(long["value"], errors="coerce") / 1e9
    long["year"] = long["year"].astype(int)
    import pycountry   # ISO 3166 numeric codes are the UN M49 codes for countries
    codes = {int(c.numeric): c.alpha_3 for c in pycountry.countries}
    codes[412] = "XKX"   # Kosovo has a UN statistical code but no ISO entry
    long["iso3"] = pd.to_numeric(long["CountryID"], errors="coerce").map(codes)
    long["var"] = "gdp_current_busd"
    return latest(long.dropna(subset=["iso3"]))


SOURCES = {   # name: (function, the source as the tool names it)
    "wdi": (src_wdi, "World Bank WDI/WGI"),
    "findex": (src_findex, "World Bank Global Findex"),
    "imf": (src_imf, "IMF AI Preparedness Index"),
    "ilo": (src_ilo, "ILOSTAT"),
    "taxfoundation": (src_taxfoundation, "Tax Foundation"),
    "oecd": (src_oecd, "OECD Taxing Wages"),
    "eurostat": (src_eurostat, "Eurostat"),
    "aei": (src_aei, "Anthropic Economic Index"),
    "wpp": (src_wpp, "UN WPP"),
    "unsd": (src_unsd, "UNSD National Accounts (AMA)"),
}
FIXED = {   # no download route: kept as they are, and the report shows how old they are
    "Numbeo": "kept until automatic download from Numbeo is confirmed as covered by its permission",
    "GEM APS (2002-2022 pooled)": "GEM publishes national data three years after collection, as SPSS files",
    "WEF Global Gender Gap 2025": "WEF publishes the index only as a PDF report, once a year",
    "Penn World Table 10.01": "a fixed release",
    "UN DESA Int'l Migrant Stock 2024": "a fixed release, every few years; un.org refuses downloads from data centres",
    "UNCTAD TRAINS / GTAP11 AVE": "a fixed research file behind a login",
}
# Left out since 23 December 2026: the GEM rates of nascent entrepreneurs, established business owners and people who
# intend to start a business. The file they came from does not match GEM's own reports: for Armenia in 2019 it said 35.4%
# nascent and 21.0% established, the national report says 14.0% and 7.8%. The total early-stage rate (gem_tea_pct) does
# match and stays. Bring the others back only from GEM's published tables, and check that nascent never exceeds the total.

# ---------------------------------------------------------------- checks

NEGATIVE_OK = {"wgi_political_stability", "wgi_regulatory_quality"}
LOWER = {"gov_education_exp_pct": 1}   # no state spends less than 1% of its budget on education: such a value is a mistake in the source
UPPER = {"aipi_": 1, "gender_gap_index": 1, "aei_usage_tier": 4, "wgi_": 2.6}


def jumped(var, d):
    """Rows (new value beside value_old) that moved too far to accept unseen."""
    if var in NEGATIVE_OK:   # indices around zero: a ratio means nothing, so look at the move itself
        return (d["value"] - d["value_old"]).abs() > 1
    ratio = (d["value"] / d["value_old"].where(d["value_old"] != 0)).abs()
    return (d["value_old"].abs() > 0.1) & ((ratio > 3) | (ratio < 1 / 3))


SETS = ["emp_share_", "jobs_"]   # shares of one total: a country's shares must come from the same survey


def hold(var, new, old, accepted, together=frozenset()):
    """Keep a country's old value where the new one looks wrong. `together`: countries
    held because another share of the same total is held. Returns the values to use, what was held, and where."""
    d = old.merge(new, on="iso3", how="left", suffixes=("_old", ""))
    gone = d["value"].isna()
    # The same figure under an earlier year is a corrected year, not an older observation.
    same = (d["value"] - d["value_old"]).abs() <= 0.001 * d["value_old"].abs()
    earlier = (d["year"] < d["year_old"]) & ~same
    ok = pd.Series([(i, var, int(y)) in accepted if pd.notna(y) else False for i, y in zip(d["iso3"], d["year"])], index=d.index, dtype=bool)
    d = d[((gone | earlier | jumped(var, d)) & ~ok) | (d["iso3"].isin(together) & ~same)]
    held = [f"{r.iso3} keeps {tidy(r.value_old):g} ({int(r.year_old)}), " +
            ("the source gave no value" if pd.isna(r.value) else f"the source gave {tidy(r.value):g} ({int(r.year)})")
            for r in d.itertuples()]
    out = pd.concat([new[~new["iso3"].isin(d["iso3"])], old[old["iso3"].isin(d["iso3"])]])
    return out[["iso3", "var", "value", "year"]], held, set(d["iso3"])


def repaired(new, old):
    """Shares whose old set did not add up to about 100% and whose new, no older, set does: the source fixed them."""
    out = set()
    for prefix in SETS:
        n, o = (d[d["var"].str.startswith(prefix)].groupby("iso3").agg(total=("value", "sum"), year=("year", "min")) for d in (new, old))
        m = n.join(o, rsuffix="_old", how="inner")
        good = m[((m["total"] - 100).abs() <= 5) & ((m["total_old"] - 100).abs() > 5) & (m["year"] >= m["year_old"])].index
        out |= {(r.iso3, r.var, int(r.year)) for r in new[new["iso3"].isin(good) & new["var"].str.startswith(prefix)].itertuples()}
    return out


def held_together(new, old, accepted):
    """For each set of shares, the countries where at least one share is held."""
    out = {}
    for prefix in SETS:
        ids = [v for v in new["var"].unique() if v.startswith(prefix)]
        out[prefix] = set().union(*(hold(v, new[new["var"] == v], old[old["var"] == v], accepted)[2] for v in ids))
    return out


def check(var, new, old):
    """Problems that stop this variable's new values (empty list = publish)."""
    probs = []
    if new.empty:
        return ["no values came back"]
    if new.duplicated(["iso3"]).any():
        probs.append("more than one value for a country")
    v = new["value"].astype(float)
    if not np.isfinite(v).all():
        probs.append("values that are not numbers")
    if var not in NEGATIVE_OK and (v < 0).any():
        probs.append(f"{int((v < 0).sum())} negative values")
    cap = next((c for k, c in UPPER.items() if var.startswith(k)), 100 if var.endswith("_pct") and "tariff" not in var and "ntm" not in var else None)
    if cap is not None and (v.abs() > cap * 1.0001).any():
        probs.append(f"{int((v.abs() > cap).sum())} values above {cap}")
    if (new["year"] > TODAY.year).any():
        probs.append("years in the future")
    if len(old):
        if len(new) < len(old) - max(5, 0.05 * len(old)):
            probs.append(f"fewer countries than before ({len(new)} against {len(old)})")
        both = new.merge(old, on=["iso3", "year"], suffixes=("", "_old"))
        if len(both) >= 15:
            same = (np.abs(both["value"] - both["value_old"]) <= 0.05 * np.abs(both["value_old"]) + 0.01).mean()
            if same < 0.8:
                probs.append(f"for the same country and year, only {same:.0%} of values agree with the old data (definition changed?)")
        any_ = new.merge(old, on="iso3", suffixes=("", "_old"))
        big = any_[jumped(var, any_)]
        if len(big) > max(3, 0.05 * len(any_)):
            probs.append(f"{len(big)} countries changed more than threefold")
    return probs


INTRO = ("\n\nEach variable is checked before its new values are used: no negative or impossible values, no large loss of"
         " countries, the same country and year still agree with the old data, and no mass jumps. A variable that fails"
         " keeps its old values. These are automatic checks; nobody has compared the numbers with the source by hand.\n\n")
HELD_HEAD = ("\nHeld for review: the old value stays in the tool because the new one is from an earlier year, changed more"
             " than threefold, or is missing. Employment shares are held as a set, so a country's shares still add up. To accept a new value, add its iso3, var and year to accepted.csv.\n")

# ---------------------------------------------------------------- run

def main(only):
    countries = pd.read_csv(os.path.join(DATA, "countries.csv"), keep_default_na=False)
    variables = pd.read_csv(os.path.join(DATA, "variables.csv"), keep_default_na=False)
    values = pd.read_csv(os.path.join(DATA, "values.csv"), keep_default_na=False)
    values["value"] = values["value"].astype(float)
    values["year"] = pd.to_numeric(values["year"], errors="coerce").astype("Int64")
    iso = set(countries["iso3"])
    old_values = values.copy()
    report, problems, held = [], [], []
    with open(os.path.join(DATA, "accepted.csv"), encoding="utf-8") as f:
        accepted = {(r["iso3"], r["var"], int(r["year"])) for r in csv.DictReader(f)}
    for name, (fn, label) in SOURCES.items():
        if only and name not in only:
            continue
        print(f"== {name}", flush=True)
        try:
            res = fn()
            new, vintage = res if isinstance(res, tuple) else (res, "")
        except Exception as e:
            traceback.print_exc()
            msg = f"{label}: download failed ({type(e).__name__}: {str(e)[:300]}). Old values kept."
            problems.append(msg)
            report.append(f"- ❌ {msg}")
            continue
        new = new[new["iso3"].isin(iso)].copy()
        new["year"] = new["year"].astype(int)
        known = old_values.dropna(subset=["year"]).astype({"year": int})
        accepted |= repaired(new, known)
        for var, low in LOWER.items():   # wrong on either side: never taken over and never kept
            bad = new[(new["var"] == var) & (new["value"] < low)]
            report += [f"- ⚠️ {var}: {r.iso3} {tidy(r.value):g} ({r.year}) from the source left out, below {low}" for r in bad.itertuples()]
            new = new.drop(bad.index)
            values = values[~((values["var"] == var) & (values["value"] < low))]
            known = known[~((known["var"] == var) & (known["value"] < low))]
        shares = held_together(new, known, accepted)
        for var in sorted(new["var"].unique()):
            if var not in set(variables["id"]):
                continue
            n, o = new[new["var"] == var], values[values["var"] == var].astype({"year": float}).astype({"year": "Int64"})
            o = o.dropna(subset=["year"]).astype({"year": int})
            probs = check(var, n, o)
            if probs:
                msg = f"{var} ({label}): " + "; ".join(probs) + ". Old values kept."
                problems.append(msg)
                report.append(f"- ❌ {msg}")
                continue
            together = next((c for prefix, c in shares.items() if var.startswith(prefix)), set())
            n, kept, _ = hold(var, n, o, accepted, together)
            held += [f"- {var}: {x}" for x in kept]
            changed = n.merge(o, on="iso3", how="outer", suffixes=("", "_old"), indicator=True)
            moved = changed["value"].map(tidy) != changed["value_old"].map(tidy)
            diff = int(((changed["_merge"] != "both") | moved | (changed["year"] != changed["year_old"])).sum())
            values = pd.concat([values[values["var"] != var], n])
            yrs = n["year"].value_counts().head(2)
            report.append(f"- ✅ {var}: {len(n)} countries, newest year {n['year'].max()} "
                          f"(most countries {', '.join(f'{y}' for y in yrs.index)}), {diff} countries changed"
                          + (f", {len(kept)} held for review" if kept else ""))
            variables.loc[variables["id"] == var, ["method", "vintage"]] = ["automatic", f"{vintage or label}, downloaded {TODAY}"]
        missing = sorted(set(variables.loc[variables["source"].str.startswith(label.split(" (")[0]), "id"]) - set(new["var"]))
        if missing and name != "wpp":
            msg = f"{label}: no values came back for {', '.join(missing)}. Old values kept."
            problems.append(msg)
            report.append(f"- ❌ {msg}")
    for src, why in FIXED.items():
        ids = variables.loc[variables["source"] == src, "id"]
        variables.loc[variables["source"] == src, "method"] = "fixed"
        yrs = values[values["var"].isin(ids)]["year"].dropna()
        report.append(f"- ⏸ {src} ({len(ids)} variables, newest year {int(yrs.max()) if len(yrs) else 'n/a'}): kept, {why}.")

    arm = values[values["iso3"] == "ARM"].merge(old_values[old_values["iso3"] == "ARM"], on="var", how="outer", suffixes=("", "_old"))
    arm = arm[arm["value"].map(tidy) != arm["value_old"].map(tidy)]
    if len(arm):
        report.append("\nArmenia, values that changed (old to new):\n")
        report += [f"- {r.var}: {tidy(r.value_old)} ({r.year_old}) to {tidy(r.value)} ({r.year})" for r in arm.itertuples()]
    if held:
        report.append(HELD_HEAD)
        report += held
    values = values.sort_values(["var", "iso3"])
    values["value"] = values["value"].map(repr)
    values.to_csv(os.path.join(DATA, "values.csv"), index=False, lineterminator="\n")
    variables.to_csv(os.path.join(DATA, "variables.csv"), index=False, lineterminator="\n")
    head = (f"## Go-to-Market Navigator data, {TODAY}: " + ("every variable passed its checks" if not problems else f"{len(problems)} problem(s)")
            + (f", {len(held)} single values still need a review by hand" if held else "") + INTRO)
    open(os.path.join(DATA, "report.md"), "w", encoding="utf-8").write(head + "\n".join(report) + "\n")
    json.dump({"date": str(TODAY), "ok": not problems, "problems": problems, "held": len(held)}, open(os.path.join(DATA, "status.json"), "w"), indent=1)
    print(open(os.path.join(DATA, "report.md"), encoding="utf-8").read())


if __name__ == "__main__":
    main(set(sys.argv[1:]))
