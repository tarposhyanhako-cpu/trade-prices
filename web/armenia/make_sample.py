"""Write data/armenia/armenia.xlsx for the mockup, in the layout the Armenia economy page reads.

    python3 web/armenia/make_sample.py     (then: python3 web/armenia/build_data.py)

Published figures (yearly outcomes, other institutions' forecasts, ratings) come from public_data.py. Everything else is
INVENTED by a seeded random generator: all Productica forecasts, ranges and earlier editions, all quarters and months,
and the yearly outcomes of the indicators that public_data.py does not cover.
To put the page live, replace the numbers in the workbook (same sheets, same indicator ids), set
Settings > sample to "no" and run build_data.py. Needs openpyxl.
"""
import json, os, random
from public_data import FORECASTS, OUTCOMES, RATINGS
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

random.seed(20261222)
OUT = os.path.join("data", "armenia", "armenia.xlsx")
Y0, YL, YF = 2012, 2025, 2030            # first year, last actual year, last forecast year
YEARS = list(range(Y0, YF + 1))
QS = [f"{y}Q{q}" for y in range(2021, 2028) for q in range(1, 5)]
MS = [f"{y}-{m:02d}" for y in range(2023, 2027) for m in range(1, 13)]
LASTQ, LASTM = "2026Q3", "2026-10"
ARM, CBA, MOF = "Armstat", "Central Bank of Armenia", "Ministry of Finance of Armenia"

# id, section, name, unit, decimals, chart, how quarters and months add up to the year, frequencies, band width, source, definition
IND = [
 ("gdp_g","growth","GDP growth","% change on a year earlier",1,"bar","avg","AQ",.45,ARM,"Change in the volume of everything produced in Armenia, with the effect of price changes removed."),
 ("gdp_amd","growth","GDP in dram","AMD billion, current prices",0,"line","sum","A",1.6,ARM,"The value of everything produced in Armenia in the year, at the prices of that year."),
 ("gdp_usd","growth","GDP in US dollars","USD billion, current prices",1,"line","sum","A",2.2,ARM,"GDP in dram divided by the average exchange rate of the year."),
 ("gdp_pc","growth","GDP per person","USD, current prices",0,"line","sum","A",2.2,ARM,"GDP in US dollars divided by the resident population."),
 ("cons","growth","Household consumption","% change on a year earlier",1,"bar","avg","AQ",.6,ARM,"What households spend on goods and services."),
 ("gov","growth","Government consumption","% change on a year earlier",1,"bar","avg","AQ",.9,ARM,"What the state spends on public services such as schools, health and defence."),
 ("inv","growth","Fixed investment","% change on a year earlier",1,"bar","avg","AQ",1.3,ARM,"Spending on buildings, machinery, equipment and other lasting assets."),
 ("exp_g","growth","Exports of goods and services","% change on a year earlier",1,"bar","avg","AQ",1.6,ARM,"Volume of goods and services sold abroad."),
 ("imp_g","growth","Imports of goods and services","% change on a year earlier",1,"bar","avg","AQ",1.5,ARM,"Volume of goods and services bought from abroad."),
 ("eai","activity","Economic activity indicator","% change on a year earlier",1,"bar","avg","AM",.5,ARM,"Armstat's monthly early measure of output across the main sectors."),
 ("indp","activity","Industrial production","% change on a year earlier",1,"bar","avg","AM",.9,ARM,"Volume of output in mining, manufacturing, energy and water."),
 ("constr","activity","Construction","% change on a year earlier",1,"bar","avg","AM",1.2,ARM,"Volume of building work carried out."),
 ("retail","activity","Retail trade","% change on a year earlier",1,"bar","avg","AM",.8,ARM,"Volume of sales by shops and other retailers."),
 ("agri","activity","Agriculture","% change on a year earlier",1,"bar","avg","A",.9,ARM,"Volume of value added in farming, forestry and fishing."),
 ("serv","activity","Services","% change on a year earlier",1,"bar","avg","AM",.7,ARM,"Volume of services sold, without trade."),
 ("unemp","labour","Unemployment rate","% of the labour force, average",1,"line","avg","AQ",.4,ARM,"People without work who are looking for a job, as a share of everyone working or looking."),
 ("empl","labour","Employment","Thousand people, average",0,"line","avg","AQ",.6,ARM,"Everyone aged 15 or over with a job, including the self-employed."),
 ("wage","labour","Average monthly wage","AMD thousand, before tax",0,"line","avg","AQ",1.2,ARM,"Average pay of employees before tax and other deductions."),
 ("prod","labour","Labour productivity","% change on a year earlier, GDP per worker",1,"bar","avg","A",.5,ARM,"Change in GDP per employed person, constant prices."),
 ("cpi","prices","Inflation, average","% change on a year earlier",1,"line","avg","AQM",.5,ARM,"Average change in consumer prices over the period compared with the same period a year earlier."),
 ("cpi_e","prices","Inflation, end of period","% change on a year earlier",1,"line","eop","AQ",.6,ARM,"Change in consumer prices in the last month of the period compared with the same month a year earlier."),
 ("core","prices","Core inflation","% change on a year earlier",1,"line","avg","AQM",.4,CBA,"Inflation without the items whose prices swing most, such as fresh food and regulated prices."),
 ("food","prices","Food prices","% change on a year earlier",1,"line","avg","AQM",1.0,ARM,"Change in consumer prices of food and non-alcoholic drinks."),
 ("rate","money","Central bank policy rate","%, end of period",2,"line","eop","AQM",.4,CBA,"The refinancing rate, which steers other interest rates in dram."),
 ("lend","money","Bank lending rate","%, average",1,"line","avg","AQ",.5,CBA,"Average interest rate that banks charge on loans."),
 ("bond","money","Ten-year government bond yield","%, end of period",2,"line","eop","AQ",.4,MOF,"The yearly return investors ask for to lend to the government for ten years in dram."),
 ("m2","money","Broad money","% change on a year earlier, end of period",1,"bar","eop","AQ",1.5,CBA,"Growth of cash and bank deposits in the economy."),
 ("usd","fx","Dram per US dollar, average","AMD per USD",0,"line","avg","AQM",1.6,CBA,"Average official exchange rate. A higher number means a weaker dram."),
 ("usd_e","fx","Dram per US dollar, end of period","AMD per USD",0,"line","eop","AQ",1.8,CBA,"Official exchange rate on the last day of the period. A higher number means a weaker dram."),
 ("eur","fx","Dram per euro, average","AMD per EUR",0,"line","avg","AQM",2.0,CBA,"Average official exchange rate. A higher number means a weaker dram."),
 ("bal","fiscal","Budget balance","% of GDP",1,"bar","avg","A",.4,MOF,"Revenue minus spending. A negative number is a deficit."),
 ("rev","fiscal","Government revenue","% of GDP",1,"line","avg","A",.4,MOF,"Taxes, duties, grants and other income of the government."),
 ("spend","fiscal","Government spending","% of GDP",1,"line","avg","A",.5,MOF,"All spending of the government."),
 ("debt","fiscal","Public debt","% of GDP, end of year",1,"line","eop","A",.9,MOF,"What the government owes at home and abroad."),
 ("ca","external","Current account balance","% of GDP",1,"bar","avg","A",.7,CBA,"Income from the rest of the world minus payments to it. A negative number is a deficit."),
 ("x","external","Goods exports","USD billion",1,"line","sum","AQM",2.6,ARM,"Value of goods sold abroad."),
 ("m","external","Goods imports","USD billion",1,"line","sum","AQM",2.6,ARM,"Value of goods bought from abroad."),
 ("tb","external","Goods trade balance","USD billion",1,"bar","sum","AQM",2.0,ARM,"Goods exports minus goods imports."),
 ("remit","external","Money transfers from abroad","USD billion",1,"line","sum","A",2.4,CBA,"Money that people working abroad send or bring to households in Armenia."),
 ("fdi","external","Foreign direct investment","% of GDP, net",1,"bar","avg","A",.4,CBA,"New investment by foreign owners in Armenian companies, minus withdrawals."),
 ("res","external","International reserves","USD billion, end of year",1,"line","eop","A",2.6,CBA,"Foreign currency, gold and other assets the central bank can use at short notice."),
 ("extd","external","External debt","% of GDP, end of year",1,"line","eop","A",1.2,CBA,"Everything the state, banks and companies owe abroad."),
]
# how each indicator is called inside a sentence (for exchange rates: the foreign currency)
TEXT = {'gdp_g': 'GDP growth', 'gdp_amd': 'GDP', 'gdp_usd': 'GDP', 'gdp_pc': 'GDP per person', 'cons': 'Household consumption', 'gov': 'Government consumption', 'inv': 'Fixed investment', 'exp_g': 'The volume of exports', 'imp_g': 'The volume of imports', 'eai': 'Economic activity', 'indp': 'Industrial production', 'constr': 'Construction', 'retail': 'Retail trade', 'agri': 'Farm output', 'serv': 'Services output', 'unemp': 'The unemployment rate', 'empl': 'Employment', 'wage': 'The average monthly wage', 'prod': 'Labour productivity', 'cpi': 'Average inflation', 'cpi_e': 'Inflation at the end of the year', 'core': 'Core inflation', 'food': 'Food price inflation', 'rate': 'The policy rate', 'lend': 'The average bank lending rate', 'bond': 'The ten-year bond yield', 'm2': 'Broad money', 'usd': 'US dollar', 'usd_e': 'US dollar', 'eur': 'euro', 'rev': 'Government revenue', 'spend': 'Government spending', 'bal': 'The budget balance', 'debt': 'Public debt', 'ca': 'The current account balance', 'x': 'Goods exports', 'm': 'Goods imports', 'tb': 'The goods trade balance', 'remit': 'Money transfers from abroad', 'fdi': 'Foreign direct investment', 'res': 'International reserves', 'extd': 'External debt'}
KEYS = ["gdp_g", "cpi", "rate", "usd", "unemp", "bal", "debt", "ca"]
SEC = [("growth","Economic growth"),("activity","Economic activity"),("labour","Labour market"),("prices","Prices"),
       ("money","Money and interest rates"),("fx","Exchange rate"),("fiscal","Public finances"),("external","Trade and external position")]

def walk(start, target, vol, lo=-99, hi=1e9, keep=.55):
    """A path that starts at start, is pulled to target and calms down once the forecasts begin."""
    v, out = start, {}
    for y in YEARS:
        s = vol if y <= YL else vol * .22
        v = max(lo, min(hi, target + (v - target) * keep + random.gauss(0, s)))
        out[y] = v
    return out

REAL = {k: v[1] for k, v in OUTCOMES.items()}
FY = range(YL + 1, YF + 1)
def ahead(k, target, vol, keep=.55):
    """Published outcomes, then invented forecasts that start from the last outcome."""
    out = dict(REAL[k]); v = out[YL]
    for y in FY:
        v = target + (v - target) * keep + random.gauss(0, vol); out[y] = v
    return out
def join(k, f): return {**REAL[k], **{y: f(y) for y in FY}}

A = {}
g = A["gdp_g"] = ahead("gdp_g", 4.7, .35)
A["cpi"] = ahead("cpi", 3.1, .3)
defl = {y: A["cpi"][y] * .7 + 1 for y in YEARS}
A["gdp_amd"] = dict(REAL["gdp_amd"])
for y in FY: A["gdp_amd"][y] = A["gdp_amd"][y - 1] * (1 + g[y] / 100) * (1 + defl[y] / 100)
A["usd"] = ahead("usd", 394, 3, .6)
A["gdp_usd"] = join("gdp_usd", lambda y: A["gdp_amd"][y] / A["usd"][y])
A["gdp_pc"] = join("gdp_pc", lambda y: A["gdp_usd"][y] * 1e6 / 3085)
near = lambda k, m, a, s: {y: g[y] * m + a + random.gauss(0, s if y <= YL else s * .2) for y in YEARS}
pub = lambda k, m, a, s: join(k, lambda y: g[y] * m + a + random.gauss(0, s * .2))
A["cons"] = pub("cons", .9, .4, 1.1); A["gov"] = pub("gov", .3, 2.2, 2.4); A["inv"] = pub("inv", 1.6, -1, 3.2)
A["exp_g"] = pub("exp_g", 1.4, -1, 4.5); A["imp_g"] = pub("imp_g", 1.4, -1.2, 4.0)
A["eai"] = near("eai", 1.05, .3, .5); A["indp"] = near("p", 1.1, .2, 1.8); A["constr"] = near("c", 1.5, .3, 3)
A["retail"] = near("r", 1.0, .4, 1.4); A["agri"] = pub("agri", .2, 1.0, 2.2); A["serv"] = near("s", 1.3, .8, 1.3)
A["unemp"] = join("unemp", lambda y: 12.8 - .2 * (y - YL) + random.gauss(0, .08))
A["empl"] = {y: 1020 + 11 * (y - Y0) + random.gauss(0, 7 if y <= YL else 1) - (26 if y == 2020 else 0) for y in YEARS}
A["wage"] = {}; w = 142.0
for y in YEARS:
    w *= 1 + (g[y] * .5 + A["cpi"][y] * .7 + 1.6) / 100; A["wage"][y] = w
A["prod"] = {y: ((1 + g[y] / 100) / (A["empl"][y] / A["empl"].get(y - 1, A["empl"][y] / 1.01)) - 1) * 100 for y in YEARS}
A["cpi_e"] = join("cpi_e", lambda y: A["cpi"][y] * .8 + .7 + random.gauss(0, .1))
A["core"] = {y: A["cpi"][y] * .75 + .8 + random.gauss(0, .3 if y <= YL else .08) for y in YEARS}
A["food"] = {y: A["cpi"][y] * 1.35 - .8 + random.gauss(0, .9 if y <= YL else .15) for y in YEARS}
A["rate"] = {y: round((A["cpi_e"][y] * .5 + 5.2) * 4) / 4 for y in YEARS}
A["lend"] = ahead("lend", 12.6, .15, .7)
A["bond"] = {y: A["rate"][y] + 1.7 + random.gauss(0, .25 if y <= YL else .05) for y in YEARS}
A["m2"] = ahead("m2", 9.5, .5)
A["usd_e"] = {y: (A["usd"][y] + A["usd"].get(y + 1, A["usd"][y])) / 2 + random.gauss(0, 3 if y <= YL else .4) for y in YEARS}
cross = walk(1.24, 1.13, .035, 1.0, 1.4, .8); A["eur"] = {y: A["usd"][y] * cross[y] for y in YEARS}
A["rev"] = ahead("rev", 26.4, .15, .7); A["spend"] = join("spend", lambda y: A["rev"][y] + 3.7 - .2 * (y - YL) + random.gauss(0, .08))
A["fdi"] = ahead("fdi", 2.6, .2); A["ca"] = ahead("ca", -5.6, .3, .7)
A["x"], A["m"] = dict(REAL["x"]), dict(REAL["m"])
for y in FY:
    A["x"][y] = A["x"][y - 1] * (1 + (A["exp_g"][y] + 2) / 100); A["m"][y] = A["m"][y - 1] * (1 + (A["imp_g"][y] + 1.2) / 100)
A["remit"] = join("remit", lambda y: 1.574 + .06 * (y - YL)); A["res"] = join("res", lambda y: A["m"][y] / 12 * 5)
A["extd"] = ahead("extd", 60, .5, .7)

DEC = {i[0]: i[4] for i in IND}; META = {i[0]: i for i in IND}
r = lambda k, v: round(v, DEC[k]) if DEC[k] else int(round(v))
for k in list(A):
    A[k] = {y: r(k, v) for y, v in A[k].items()}
A["bal"] = {y: r("bal", v) for y, v in join("bal", lambda y: A["rev"][y] - A["spend"][y]).items()}
d = REAL["debt"][YL]; A["debt"] = {y: r("debt", v) for y, v in REAL["debt"].items()}
for y in FY:                                   # debt follows from the balance and the growth of GDP
    d = d / ((1 + g[y] / 100) * (1 + defl[y] / 100)) - A["bal"][y] + .3; A["debt"][y] = r("debt", d)
A["tb"] = {y: r("tb", v) for y, v in join("tb", lambda y: A["x"][y] - A["m"][y]).items()}

def split(vals, n, mode, k, noise):
    """n parts for each year whose average, sum or last value is the year's value."""
    out = {}; ys = sorted(vals)
    for i, y in enumerate(ys):
        v, p, nx = vals[y], vals.get(y - 1, vals[y]), vals.get(y + 1, vals[y])
        if mode == "eop":
            part = [p + (v - p) * (j + 1) / n + (random.gauss(0, noise) if j < n - 1 else 0) for j in range(n)]
        else:
            t = [(j + .5) / n - .5 for j in range(n)]
            part = [v + (nx - p) / 2 * u + random.gauss(0, noise) for u in t]
            m = sum(part) / n; part = [q - m + v for q in part]
            if mode == "sum": part = [q / n for q in part]
        out[y] = part
    return out

Q, M = {}, {}
for k, sec, name, unit, dec, chart, mode, freq, *_ in IND:
    if k == "tb": continue
    big = max(abs(v) for v in A[k].values())
    noise = {"usd": 3, "eur": 4, "empl": 5, "wage": 3}.get(k, big * .035 if mode == "sum" else .35 if dec == 1 else .12)
    if "Q" in freq:
        s = split({y: A[k][y] for y in range(2021, 2028)}, 4, mode, k, noise)
        Q[k] = {f"{y}Q{j+1}": round(v, max(dec, 1) + (1 if mode == "sum" else 0)) if dec else int(round(v)) for y in s for j, v in enumerate(s[y])}
        if k == "rate": Q[k] = {p: round(v * 4) / 4 for p, v in Q[k].items()}
    if "M" in freq:
        s = split({y: A[k][y] for y in range(2023, 2027)}, 12, mode, k, noise * 1.3)
        M[k] = {f"{y}-{j+1:02d}": round(v, max(dec, 1) + (1 if mode == "sum" else 0)) if dec else int(round(v)) for y in s for j, v in enumerate(s[y]) if f"{y}-{j+1:02d}" <= LASTM}
        if k == "rate": M[k] = {p: round(v * 4) / 4 for p, v in M[k].items()}
for k in M:                                       # quarters that have months are worked out from them
    if k not in Q: continue
    for p in Q[k]:
        ms = [M[k].get(f"{p[:4]}-{(int(p[5]) - 1) * 3 + j:02d}") for j in (1, 2, 3)]
        if None in ms: continue
        mode = META[k][6]; v = ms[2] if mode == "eop" else sum(ms) / (3 if mode == "avg" else 1)
        Q[k][p] = round(v, max(DEC[k], 1) + (1 if mode == "sum" else 0)) if DEC[k] else int(round(v))
Q["tb"] = {p: round(Q["x"][p] - Q["m"][p], 2) for p in Q["x"]}
M["tb"] = {p: round(M["x"][p] - M["m"][p], 2) for p in M["x"]}

def band(k, y):
    h = y - YL; w = META[k][8] * (h ** .6)
    if META[k][3].split(",")[0].split()[0] in ("AMD", "USD", "Thousand"): w = abs(A[k][y]) * w / 100
    return r(k, A[k][y] - w), r(k, A[k][y] + w)

EDS = ["March 2024", "June 2024", "September 2024", "December 2024", "March 2025", "June 2025", "September 2025", "December 2025", "March 2026", "June 2026", "September 2026"]
prev = []
for k in A:
    for y in (2025, 2026, 2027, 2028):
        v = A[k][y]
        for i, e in reversed(list(enumerate(EDS))):
            if i < {2025: 0, 2026: 4, 2027: 4, 2028: 7}[y]: break
            if y == 2025 and i > 7: continue            # no more forecasts once the year is over
            lo, hi = band(k, max(y, 2026)); v += random.gauss(0, (hi - lo) * (.6 if y == 2025 else .17)); prev.append((e, k, y, round(v * 4) / 4 if k == 'rate' else r(k, v)))
prev.sort(key=lambda t: (EDS.index(t[0]), t[1], t[2]))

# ---------- workbook ----------
wb = Workbook(); H = PatternFill("solid", fgColor="00053D"); FC = PatternFill("solid", fgColor="E6F0FF"); GR = PatternFill("solid", fgColor="DDF3E1")
def sheet(name, rows, widths, first=False):
    ws = wb.active if first else wb.create_sheet(); ws.title = name
    for row in rows: ws.append(row)
    for c in ws[1]: c.fill, c.font = H, Font(bold=True, color="FFFFFF")
    for i, wd in enumerate(widths): ws.column_dimensions[get_column_letter(i + 1)].width = wd
    ws.freeze_panes = "A2"; return ws
ws = sheet("Read me", [["Armenia's economy: data file for the Productica page"],
  ["MOCKUP. Green cells and the sheets Other forecasters and Ratings hold published figures (source in the Indicators sheet or the link beside them). Every other number was invented to test the page: it is not a statistic and not a forecast by Productica."],
  ["Blue cells are forecasts. The first forecast period of each indicator is set in the Indicators sheet."],
  ["To use your own data: type over the numbers, keep the sheet names and the ids in column A, and add or remove years, quarters and months in the header row."],
  ["Leave a cell empty where there is no number; the page shows a dash."],
  ["Low and high are the two ends of the forecast range. Leave them empty to show no range."],
  ["In Settings, change sample to no once every number is yours: the sample notices then disappear."]], [120], True)
for row in ws.iter_rows(min_row=2):
    for c in row: c.alignment = Alignment(wrap_text=True, vertical="top")
sheet("Settings", [["setting", "value"], ["sample", "yes"], ["edition", "December 2026"], ["updated", "2026-12-22"], ["next_update", ""], ["key_year", 2027]], [20, 40])
sheet("Sections", [["id", "name"]] + [list(s) for s in SEC], [14, 40])
sheet("Indicators", [["id", "section", "name", "in_text", "unit", "decimals", "chart", "key_order", "first_forecast_year", "first_forecast_quarter", "mockup_outcomes_from", "source", "definition"]] +
  [[i[0], i[1], i[2], TEXT[i[0]], i[3], i[4], i[5], KEYS.index(i[0]) + 1 if i[0] in KEYS else None, YL + 1, "2026Q4" if "Q" in i[7] else None, OUTCOMES[i[0]][0] if i[0] in OUTCOMES else None, i[9], i[10]] for i in IND],
  [10, 11, 34, 34, 42, 10, 8, 10, 19, 21, 44, 30, 90])
def grid(name, cols, get, isf):
    rows = [["id", "name"] + cols]
    ids = [i for i in IND if any(get(i[0], c) is not None for c in cols)]
    for i in ids: rows.append([i[0], i[2]] + [get(i[0], c) for c in cols])
    ws = sheet(name, rows, [10, 34] + [9] * len(cols)); ws.freeze_panes = "C2"
    for row in ws.iter_rows(min_row=2, min_col=3):
        for c in row:
            if isf(cols[c.column - 3]): c.fill = FC
            elif name == "Annual" and row[0].row - 2 < len(ids) and ids[row[0].row - 2][0] in OUTCOMES: c.fill = GR
grid("Annual", YEARS, lambda k, y: A[k].get(y), lambda y: y > YL)
grid("Annual low", [y for y in YEARS if y > YL], lambda k, y: band(k, y)[0], lambda y: True)
grid("Annual high", [y for y in YEARS if y > YL], lambda k, y: band(k, y)[1], lambda y: True)
grid("Quarterly", QS, lambda k, p: Q.get(k, {}).get(p), lambda p: p > LASTQ)
grid("Monthly", [m for m in MS if m <= LASTM], lambda k, p: M.get(k, {}).get(p), lambda p: False)
sheet("Earlier forecasts", [["edition", "id", "year", "value"]] + [list(p) for p in prev], [18, 10, 8, 10])
sheet("Other forecasters", [["forecaster", "id", "year", "value", "low", "high", "published", "link", "read_at"]] + [list(o) for o in FORECASTS], [28, 10, 8, 10, 8, 8, 18, 90, 20])
sheet("Ratings", [["agency", "rating", "outlook", "date", "link", "read_at"]] + [list(x) for x in RATINGS], [24, 12, 14, 18, 60, 20])
sheet("Commentary", [["topic", "text"], ["gdp_g"], ["cpi"], ["rate"], ["usd"], ["bal"]], [12, 120])
wb.save(OUT)
with open(os.path.join("web", "armenia", "sample_forecasts.json"), "w") as f:   # lets build_data.py recognise these invented numbers
    json.dump([[k, y, A[k][y]] for k in A for y in FY], f, separators=(",", ":"))
print("wrote", OUT)
