"""The page with all downloads of "Armenia's economy", the workbook and the one CSV file with everything in it.

indicators() is the list of what the page holds. The tables and charts of make.py, the list on the data page, the workbook and the CSV file are all
made from it, so they always hold the same numbers.
"""
import calendar, csv, os, re
from datetime import date
from urllib.parse import unquote
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as col
import data as d
from data import AA, AC, AL, AM, AQ, AS, AT, CB, CC, CM, CQ, IM, OTHER, OWN, S, nxt
from parts import *

XLSX, CSVF, SRCF = "productica-armenia-economy.xlsx", "productica-armenia-economy.csv", "productica-armenia-sources.csv"
YOY = "% on a year earlier"
USDM, USDB = "million US dollars", "billion US dollars"
THEMES = {k: v for k, v in SECTIONS if k not in ("overview", "credit-ratings")}
WHERE = {}      # indicator: its address on the page (section/name); make.py fills it in
bn = lambda s: s.map(lambda v: v / 1000)


def rate_months():
    out, p = {}, "2011-01"
    while p <= d.RATE[-1][0][:7]:
        out[p] = [v for t, v in d.RATE if t[:7] <= p][-1]
        p = nxt(p)
    return S(out, d.LINK["rate_changes"], "Refinancing rate", d.CBA)


def ends_of(s, f):
    """The last month of each year or quarter that is over."""
    return S({p[:4] if f == "A" else f"{p[:4]}-Q{int(p[5:]) // 3}": v for p, v in s.v.items() if v is not None and (p[5:] == "12" if f == "A" else int(p[5:]) % 3 == 0)}, s.link, s.label, s.src, s.pub)


def by_quarter(s, total=False):
    """The average, or the sum, of the three months of a quarter."""
    q = {}
    for p, v in s.v.items():
        q.setdefault(f"{p[:4]}-Q{(int(p[5:]) + 2) // 3}", []).append(v)
    return S({p: sum(v) / (1 if total else 3) for p, v in q.items() if len(v) == 3 and None not in v}, s.link, s.label, s.src, s.pub)


def parts_of_gdp():
    """Growth of industry with construction, and of services: the growth of each sector weighted with its part of GDP in the same quarter of the year before."""
    ind_, out = ("mining", "manuf", "energy", "water", "constr"), []
    for keys in (ind_, [k for k, *_ in d.SECTORS if k not in ind_ + ("agri",)]):
        v = {}
        for y in map(str, range(2014, int(d.GROWTH.last) + 1)):
            q = [(p, nxt(p, -4)) for p in (f"{y}-Q{k}" for k in (1, 2, 3, 4))]
            if all(AS["q_" + k][b] is not None and AS["g_" + k][p] is not None for p, b in q for k in keys):
                base = {k: [AS["q_" + k][b] * AQ["gdp_amd"][b] for _, b in q] for k in keys}
                v[y] = sum(w * (AS["g_" + k][p] - 100) for k in keys for w, (p, _) in zip(base[k], q)) / sum(map(sum, base.values()))
        out.append(S(v, AS["g_agri"].link, "", d.ARM))
    return out


def other_table(k):
    """Armstat publishes two sets of yearly growth rates and does not say which one is final: say so, with the widest gap of the last three years."""
    a, b = AC[k + "_year"], AA[k]
    y = max((y for y in list(b.v)[-3:] if a[y] is not None and b[y] is not None), key=lambda y: abs(a[y] - b[y]))
    return f" Years come from Armstat\u2019s list of indicators; its database gives {n(b[y] - 100)}% for {y}, not {n(a[y] - 100)}%."


def indicators():
    """id, theme, name, unit, decimals, what it means, {"A","Q","M": published series}, worked out by Productica: which frequencies."""
    X, M = CM["x"], CM["m"]
    tb = S({p: X[p] - M[p] for p in X.v if M[p] is not None}, X.link, "Goods trade balance", d.CBA)
    iv, sv = parts_of_gdp()
    core = CM["core"].pct()
    rm, bm = rate_months(), CM["bond"]
    sa = AQ["gdp_sa"]
    qoq = S({p: (v / sa[nxt(p, -1)] - 1) * 100 for p, v in sa.v.items() if v and sa[nxt(p, -1)]}, sa.link, sa.label, sa.src, sa.pub)
    y = lambda k: {"A": IM[k]}
    return [
        ("gdp_g", "growth", "GDP growth", YOY, 1, "Change in the volume of everything produced in the country, after taking out price changes.", {"A": d.GROWTH, "Q": AQ["gdp_g"].pct()}, ""),
        ("gdp_qoq", "growth", "Growth on the quarter before", "% on the quarter before", 1, "Change in the volume of GDP from one quarter to the next, without seasonal swings.", {"Q": qoq}, "Q"),
        ("gdp_level", "growth", "GDP level", "2015 = 100", 1, "Volume of GDP by quarter, without seasonal swings.", {"Q": AQ["gdp_sa"]}, ""),
        ("gdp_amd", "growth", "GDP in drams", "billion drams", 1, f"Value of everything produced in the country, at the prices of the time. The year is the sum of its quarters; Armstat\u2019s yearly table gives {n(AA['gdp_amd']['2024'] / 1000)} for 2024.", {"A": bn(AC["gdp_amd_year"]), "Q": bn(AQ["gdp_amd"])}, ""),
        ("gdp_usd", "growth", "GDP in US dollars", USDB, 1, "The same value turned into dollars at the average rate of the year.", y("gdp_usd"), ""),
        ("gdp_pc", "growth", "GDP per person", "US dollars", 0, "GDP in dollars divided by the number of people.", y("gdp_pc"), ""),
        ("pop", "growth", "Population", "million people", 3, "People living in Armenia, as used by the IMF.", y("pop"), ""),
        ("cons", "growth", "Household spending", YOY, 1, "Volume of what households spend on goods and services.", {"A": AA["cons"].pct(), "Q": AQ["cons"].pct()}, ""),
        ("gov", "growth", "State spending on services", YOY, 1, "Volume of what the state spends on services such as schools, health and defence.", {"A": AA["gov"].pct(), "Q": AQ["gov"].pct()}, ""),
        ("inv", "growth", "Investment", YOY, 1, "Volume of spending on buildings, machines and other lasting assets.", {"A": AA["inv"].pct(), "Q": AQ["inv"].pct()}, ""),
        ("exp_g", "growth", "Exports of goods and services", YOY, 1, "Volume of what is sold abroad.", {"A": AA["exp_g"].pct(), "Q": AQ["exp_g"].pct()}, ""),
        ("imp_g", "growth", "Imports of goods and services", YOY, 1, "Volume of what is bought abroad.", {"A": AA["imp_g"].pct(), "Q": AQ["imp_g"].pct()}, ""),
        ("eai", "activity", "Economic activity", YOY, 1, "Armstat\u2019s monthly measure of output in the main sectors. It comes out before GDP.", {"M": AM["eai"].pct()}, ""),
        ("indp", "activity", "Industrial output", YOY, 1, "Volume of output of mines, factories, and energy and water companies.", {"A": AC["indp_year"].pct(), "M": AM["indp"].pct()}, ""),
        ("constr", "activity", "Construction", YOY, 1, "Volume of building work. Months are published for 2026 only." + other_table("constr"), {"A": AC["constr_year"].pct(), "M": AC["constr"].pct()}, ""),
        ("retail", "activity", "Retail trade", YOY, 1, "Volume of sales by shops. Months are published for 2026 only." + other_table("retail"), {"A": AC["retail_year"].pct(), "M": AC["retail"].pct()}, ""),
        ("serv", "activity", "Services", YOY, 1, "Volume of services sold, without trade. Months are published for 2026 only." + other_table("serv"), {"A": AC["serv_year"].pct(), "M": AC["serv"].pct()}, ""),
        ("agri", "activity", "Farm output", YOY, 1, "Volume of output of farms, forestry and fishing.", {"A": AC["agri_year"].pct()}, ""),
        ("tour", "activity", "Tourists", "thousand people", 1, "Tourists who came to Armenia. The Central Bank adds the months up from January; Productica took them apart.", {"A": d.TOUR_YEAR, "M": d.TOUR}, "M"),
    ] + [
        ("va_" + k, "growth", nm + ", value added", YOY, 1, f"{what[:1].upper() + what[1:]}. {n(AS['y_' + k][AS['y_' + k].last])}% of GDP in {AS['y_' + k].last}.", {**({"A": AA["agri"].pct()} if k == "agri" else {}), "Q": AS["g_" + k].pct()}, "")
        for k, nm, what in d.SECTORS
    ] + [
        ("ind_va", "growth", "Industry and construction, value added", YOY, 1, "Mining, factories, energy, water and building work together, weighted with their parts of GDP.", {"A": iv}, "A"),
        ("serv_va", "growth", "All services, value added", YOY, 1, "Trade, transport, IT, finance and all other services together, weighted with their parts of GDP.", {"A": sv}, "A"),
        ("unemp", "labour", "Unemployment rate", "% of the labour force", 1, "People aged 15 to 74 without work who look for it, out of all who work or look. The survey changed in 2014; figures from 2024 are preliminary.", {"A": AL["unemp_year"], "Q": AL["unemp"]}, ""),
        ("empl", "labour", "People in work", "thousand people", 1, "Everyone aged 15 to 74 with a job, the self-employed included. The survey changed in 2014; figures from 2024 are preliminary.", {"A": AL["empl_year"], "Q": AL["empl"]}, ""),
        ("wage", "labour", "Average monthly wage", "drams, before tax", 0, "Average pay of employees before tax. The source of the figures changed in 2013 and 2018.", {"A": AL["wage_year"], "M": AL["wage"]}, ""),
        ("wage_g", "labour", "Wage growth", YOY, 1, "Change in the average monthly wage before tax.", {"A": AL["wage_growth"].pct(), "M": AL["wage"].yoy()}, "M"),
        ("wage_r", "labour", "Wage growth after inflation", YOY, 1, "Change in what the average wage can buy.", {"A": AL["wage_real"].pct()}, ""),
        ("prod", "labour", "Output per hour of work", "US dollars of 2021, adjusted for price differences between countries", 1, "GDP divided by all hours worked. Worked out by Productica from Armstat\u2019s GDP and labour force survey and the World Bank\u2019s comparison of prices in 2021.", {"A": P_()}, "A"),
        ("cpi", "inflation", "Inflation", YOY, 1, "Change in consumer prices. For years: the average of the year.", {**y("cpi"), "Q": by_quarter(d.CPI), "M": d.CPI}, "Q"),
        ("cpi_e", "inflation", "Inflation, end of period", YOY, 1, "Change in consumer prices in the last month of the year or the quarter.", {**y("cpi_e"), "Q": ends_of(d.CPI, "Q")}, ""),
        ("food", "inflation", "Food prices", YOY, 1, "Consumer prices of food and soft drinks.", {"A": d.FOOD.yearly("avg"), "M": d.FOOD}, "A"),
        ("core", "inflation", "Core inflation", YOY, 1, "Consumer prices without the items that swing most.", {"A": core.yearly("avg"), "M": core}, "A"),
        ("core_ex", "inflation", "Inflation without food and energy", YOY, 1, "Consumer prices without food and energy, as counted by the Central Bank.", {"A": CC["core_ex"].yearly("avg"), "M": CC["core_ex"]}, "A"),
        ("ppi", "inflation", "Producer prices in industry", YOY, 1, "Prices that industrial firms charge for what they make. Months are published for 2026 only.", {"A": AC["ppi_year"].pct(), "M": AC["ppi"].pct()}, ""),
        ("rate", "interest-rates", "Policy rate", "% a year, end of period", 2, "The Central Bank\u2019s refinancing rate, which steers other interest rates in drams.", {"A": ends_of(rm, "A"), "Q": ends_of(rm, "Q"), "M": rm}, ""),
        ("lend", "interest-rates", "Bank loans", "% a year", 2, "Average rate on new dram loans of up to a year.", {"A": CM["lend"].yearly("avg"), "M": CM["lend"]}, "A"),
        ("dep", "interest-rates", "Bank deposits", "% a year", 2, "Average rate on new dram deposits of up to a year.", {"A": CM["dep"].yearly("avg"), "M": CM["dep"]}, "A"),
        ("loan_firm", "interest-rates", "Growth of loans to firms", YOY, 1, "All bank loans to firms at the end of the month.", {"A": ends_of(CC["loan_firm"], "A"), "M": CC["loan_firm"]}, ""),
        ("loan_cons", "interest-rates", "Growth of consumer loans", YOY, 1, "All consumer loans of banks at the end of the month.", {"A": ends_of(CC["loan_cons"], "A"), "M": CC["loan_cons"]}, ""),
        ("loan_mort", "interest-rates", "Growth of mortgages", YOY, 1, "All mortgages of banks at the end of the month.", {"A": ends_of(CC["loan_mort"], "A"), "M": CC["loan_mort"]}, ""),
        ("npl", "interest-rates", "Unpaid bank loans", "% of all bank loans, end of period", 2, "Loans not being repaid as agreed (nonperforming loans). Loans that the banks only watch more closely are not counted.", {"A": ends_of(CB["npl"], "A"), "M": CB["npl"]}, ""),
        ("cap", "interest-rates", "Capital of the banks", "% of risk-weighted assets, end of period", 2, "Regulatory capital, the banks\u2019 own money that covers losses.", {"A": ends_of(CB["cap"], "A"), "M": CB["cap"]}, ""),
        ("roe", "interest-rates", "Profit of the banks", "% of equity", 2, "Return on equity, worked out by the Central Bank from profit before tax.", {"M": CB["roe"]}, ""),
        ("tbill", "interest-rates", "One-year government bills", "% a year", 2, "Average yield when the government sells its bills.", {"A": CM["tbill"].yearly("avg"), "M": CM["tbill"]}, "A"),
        ("bond", "interest-rates", "Ten-year government bonds", "% a year", 2, "Yield of dram bonds with ten years left, average of the days. December 2026 runs to the 18th.", {"A": OTHER["bond_year"], "M": CM["bond"]}, ""),
        ("m2x", "interest-rates", "Broad money", "billion drams, end of period", 1, "Cash and bank deposits in drams and foreign currency (M2X).", {"A": ends_of(bn(CM["m2x"]), "A"), "M": bn(CM["m2x"])}, ""),
        ("m2x_g", "interest-rates", "Growth of broad money", YOY, 1, "Change in cash and bank deposits.", {"A": ends_of(CM["m2x"].yoy(), "A"), "M": CM["m2x"].yoy()}, "AM"),
        ("usd", "exchange-rate", "Drams per US dollar", "drams, average", 2, "Average official rate. A higher number means a weaker dram.", {"A": OTHER["usd_year"], "M": CM["usd"]}, ""),
        ("usd_e", "exchange-rate", "Drams per US dollar, end of period", "drams, last day", 2, "Official rate on the last day.", {"A": OTHER["usd_end_year"], "Q": ends_of(CM["usd_e"], "Q"), "M": CM["usd_e"]}, ""),
        ("eur", "exchange-rate", "Drams per euro", "drams, average", 2, "Average official rate. A higher number means a weaker dram.", {"A": OTHER["eur_year"], "M": CM["eur"]}, ""),
        ("res", "external-sector", "Reserves of the Central Bank", USDM + ", end of period", 1, "Foreign money and gold that the Central Bank holds.", {"A": ends_of(CM["res"], "A"), "M": CM["res"]}, ""),
        ("rev", "public-finances", "State revenue", "% of GDP", 1, "Taxes, duties, grants and other income of the state.", y("rev"), ""),
        ("spend", "public-finances", "State spending", "% of GDP", 1, "Everything the state spends.", y("spend"), ""),
        ("bal", "public-finances", "Budget balance", "% of GDP", 1, "Revenue minus spending. Below zero is a deficit.", y("bal"), ""),
        ("debt", "public-finances", "Public debt", "% of GDP, end of year", 1, "Everything the state owes, at home and abroad.", y("debt"), ""),
        ("debt_ext", "public-finances", "Central government debt owed abroad", "% of GDP, end of year", 1, "The part owed to lenders outside Armenia. Armstat counts the central government only, so this and the next row do not add up to the public debt of the IMF above.", {"A": AA["debt_ext_gdp"]}, ""),
        ("debt_dom", "public-finances", "Central government debt owed at home", "% of GDP, end of year", 1, "The part owed to lenders in Armenia, as counted by Armstat.", {"A": AA["debt_dom_gdp"]}, ""),
        ("x", "external-sector", "Exports of goods", USDM, 1, "Goods sold abroad. For years: the sum of the months.", {"A": X.yearly("sum"), "M": X}, "A"),
        ("m", "external-sector", "Imports of goods", USDM, 1, "Goods bought abroad, freight and insurance included. For years: the sum of the months.", {"A": M.yearly("sum"), "M": M}, "A"),
        ("tb", "external-sector", "Goods trade balance", USDM, 1, "Exports of goods minus imports of goods.", {"A": tb.yearly("sum"), "M": tb}, "AM"),
        ("ca", "external-sector", "Current account", "% of GDP", 1, "Money from trade, work and transfers coming in, minus the same going out.", y("ca"), ""),
        ("ca_usd", "external-sector", "Current account in dollars", USDM, 1, "The same balance by quarter, in dollars.", {"Q": CQ["ca"]}, ""),
        ("transf", "external-sector", "Money sent through banks", USDM, 1, "Private transfers from abroad that arrive through banks.", {"A": OTHER["transf_year"], "M": CM["transf"]}, ""),
        ("tr_ru", "external-sector", "Money sent through banks from Russia", USDM, 1, "The part of these transfers that comes from Russia.", {"M": CC["tr_ru"]}, ""),
        ("tr_us", "external-sector", "Money sent through banks from the United States", USDM, 1, "The part that comes from the United States.", {"M": CC["tr_us"]}, ""),
        ("tr_oth", "external-sector", "Money sent through banks from other countries", USDM, 1, "The part that comes from all other countries.", {"M": CC["tr_oth"]}, ""),
        ("remit", "external-sector", "Remittances, all ways", USDM, 1, "Pay earned abroad and private transfers, cash included, from the balance of payments.", {"A": CQ["remit"].yearly("sum"), "Q": CQ["remit"]}, "A"),
        ("fdi", "external-sector", "Investment from abroad", USDM, 1, "Foreign direct investment, net of what is taken out. For years: the sum of the quarters.", {"A": CQ["fdi"].yearly("sum"), "Q": CQ["fdi"]}, "A"),
        ("extd", "external-sector", "External debt", USDM + ", end of period", 1, "Everything the state, banks and firms owe abroad.", {"A": S({p[:4]: v for p, v in CQ["extd"].v.items() if p[6] == "4" and v is not None}, CQ["extd"].link, "", CQ["extd"].src, CQ["extd"].pub), "Q": CQ["extd"]}, ""),
        ("extgov", "external-sector", "Government debt owed abroad", USDM + ", end of period", 1, "The part of external debt owed by the government. Quarters are published for 2026 only.", {"A": AC["extgov_year"], "Q": AC["extgov"]}, ""),
    ]


def P_():
    import pieces
    return pieces.productivity()


FREQ = {"A": "yearly", "Q": "quarterly", "M": "monthly"}
OVER = {"A": "2025", "Q": "2026-Q3", "M": "2026-12"}      # the last year and quarter that are over; of December 2026 only the policy rate and bond yields are out
# quarters worked out from the published months: average, sum, or the value of the last month
Q_AVG, Q_SUM, Q_END = {"lend", "dep", "tbill", "bond", "usd", "eur", "food", "core", "core_ex", "wage"}, {"x", "m", "tb", "transf"}, {"m2x", "m2x_g", "loan_firm", "loan_cons", "loan_mort", "npl", "cap", "res"}
IND = []


def load():
    """The list of indicators with every series cut at the last period that is over. Nothing in it is estimated or expected."""
    if not IND:
        for i in sorted(indicators(), key=lambda i: list(THEMES).index(i[1])):
            id_, s, own = i[0], dict(i[6]), i[7]
            if "M" in s and "Q" not in s and id_ in Q_AVG | Q_SUM | Q_END:
                s["Q"] = by_quarter(s["M"], id_ in Q_SUM) if id_ not in Q_END else ends_of(s["M"], "Q")
                own += "Q" if id_ not in Q_END or "M" in own else ""
            if id_ == "wage_g":
                s["Q"], own = by_quarter(AL["wage"]).yoy(), own + "Q"
            IND.append(i[:6] + ({f: s[f].cut(None, OVER[f]) for f in "AQM" if f in s}, own))
    return IND


def newest(i):
    """The newest published value: the most frequent series wins."""
    for f in "MQA":
        if f in i[6]:
            return f, i[6][f]


def by(s, f, own):
    """Who made the numbers of a series: the publisher, or Productica when it is worked out from published figures."""
    return OWN if f in own else s.src + (f" from {nxt(s.early.last)}, {s.early.src} before" if s.early is not None and s.first <= s.early.last else "")


def ends(p):
    """The last day of a period, as a date a spreadsheet can sort and draw."""
    y, m = int(p[:4]), int(p[6]) * 3 if "Q" in p else int(p[5:7]) if "-" in p else 12
    return date(y, m, calendar.monthrange(y, m)[1])


SRC, USED = {}, {}      # (publication, address): the short name that stands for it in the column "source" of the files; what was read there


def src(pub, links, what=""):
    """The short names of the places a number was read at: S07, or S07 S08."""
    for u in links if what else ():
        USED.setdefault((pub, u), {})[what] = 1
    return " ".join(SRC.setdefault((pub, u), f"S{len(SRC) + 1:02d}") for u in links)


def read_there(k):
    """The first few things that were read at a source."""
    a = list(USED.get(k, {}))
    return "; ".join(a[:4]) + (f"; {len(a) - 4} more" if len(a) > 4 else "")


def partners():
    """Trade by country and by group of goods: [(id, flow, by, name, series)]."""
    from pieces import COUNTRY, GOODS
    c = {**COUNTRY, "eu": "All countries of the EU", "cis": "All countries of the CIS"}
    return [(k + i, flow, kind, nm, AT[k + i]) for flow, k0 in (("Exports", "x"), ("Imports", "m")) for kind, k1, names in (("country", "c_", c), ("product", "p_", GOODS))
            for i, nm in names.items() for k in [k0 + k1] if k + i in AT]


def near(armenia=False):
    """The IMF's figures for the countries around Armenia: [(id, name, unit, decimals, series)]."""
    from pieces import NEAR_BY
    return [(f"{ind}_{c}", f"{nm}, {land}", unit, dec, d.NB[f"{ind}_{c}"]) for ind, nm, unit, dec in NEAR_BY + [("pop", "Population", "million people", 3)] for c, land in d.NEIGHBOURS if armenia or c != "am"]


def rows():
    """Everything in one long table: id, theme, indicator, unit, frequency, period, last day, value, published by, source."""
    out = []

    def add(id_, theme, name, unit, s, f, who=""):
        for p, v in s.v.items():
            if v is not None:
                v = round(v, 4)
                out.append([id_, theme, name, unit, FREQ[f], p, ends(p), int(v) if v == int(v) else v, who or s.of(p).src, src(s.of(p).pub, s.of(p).links, name)])

    for id_, th, name, unit, dec, text, ser_, own in load():
        for f in "AQM":
            if f in ser_:
                add(id_, THEMES[th], name, unit, ser_[f], f, OWN if f in own else "")
    for k, nm, _ in PARTS:
        for f, s in (("A", AS["y_" + k]), ("Q", AS["q_" + k])):
            add("share_" + k, THEMES["growth"], nm + ", share of GDP", SHARE, s, f)
    for id_, flow, kind, nm, s in partners():
        add(id_, THEMES["external-sector"], f"{flow} by {kind}: {nm}", USDM, s, "A")
    for id_, name, unit, dec, s in near():
        add(id_, "Neighbours", name, unit, s, "A")
    return out


SHARE = "% of GDP, prices of the time"
PARTS = d.SECTORS + [("tax", "Taxes on products", "value added tax, excise and customs duty, minus subsidies"), ("fisim", "Bank services paid through interest", "counted in the output of banks and taken off once more")]




# ---------------------------------------------------------------- the workbook
INK, ACC = "161616", "8A2BE2"
LONG = ["id", "theme", "indicator", "unit", "frequency", "period", "last day", "value", "published by", "source"]
thin, line = Side(style="thin", color="D5D9E6"), Side(style="thin", color=INK)
fnt = lambda **k: Font(name="Arial", size=k.pop("size", 10), **k)
BLACK, INDENT = fnt(color=INK), Alignment(horizontal="left", indent=1)      # shared by the thousands of cells of the long table


def head(ws, r, cells, widths=None, right=(), pad=()):
    """The dark line of column names. right: columns of numbers, pad: columns of words that follow a column of numbers."""
    for c, t in enumerate(cells, 1):
        x = ws.cell(r, c, t)
        x.font, x.fill = fnt(bold=True, color="FFFFFF"), PatternFill("solid", fgColor=INK)
        x.alignment = Alignment(horizontal="right" if t in right or c > 1 and str(t)[:4].isdigit() else "left", vertical="center", wrap_text=True, indent=1 if t in pad else 0)
    for c, w in enumerate(widths or [], 1):
        ws.column_dimensions[col(c)].width = w


def title(ws, t, sub):
    ws["A1"], ws["A2"] = t, sub
    ws["A1"].font, ws["A2"].font = fnt(bold=True, size=14), fnt()
    ws.sheet_view.showGridLines = False


def fmt(dec):
    return "#,##0" + ("." + "0" * dec if dec else "")


def short(link):
    """What a cell shows for a long address: the site, and the file or table when it has a name."""
    host, _, path = re.sub(r"^https?://(www\.)?", "", link).partition("/")
    last = unquote(path.rstrip("/").split("/")[-1])
    return host + (f", {last}" if re.search(r"\.(px|pdf|xlsx?)$", last) else "")


def put(ws, r, c, v, dec=None, link=None):
    x = ws.cell(r, c, short(v) if link and v == link else v)
    x.font = fnt(color=ACC if link else INK, underline="single" if link else None)
    if dec is not None:
        x.number_format = fmt(dec)
    if link:
        x.hyperlink = link
    return x


def workbook():
    IND_ = load()
    wb = Workbook()
    wb.properties.creator = wb.properties.lastModifiedBy = "Productica"
    wb.properties.title = "Armenia\u2019s economy: published figures"
    # ---- Yearly
    ws = wb.active
    ws.title = "Read me"
    y0, y1 = 2001, int(OVER["A"])
    ya = wb.create_sheet("Yearly")
    title(ya, "Armenia, yearly figures", "Published figures only. An empty cell means that nothing is published for that year.")
    head(ya, 4, ["Theme", "Indicator", "Unit", "Published by"] + list(range(y0, y1 + 1)), [15, 38, 32, 28] + [10] * (y1 - y0 + 1))
    r = 5
    for id_, th, name, unit, dec, text, ser_, own in IND_:
        s = ser_.get("A")
        if not s:
            continue
        for c, v in enumerate([THEMES[th], name, unit, by(s, "A", own)], 1):
            put(ya, r, c, v).alignment = Alignment(wrap_text=c > 2, vertical="top")
        for y in range(y0, y1 + 1):
            if s[y] is not None:
                put(ya, r, 5 + y - y0, round(s[y], 4), dec).alignment = Alignment(vertical="top")
        r += 1
    ya.freeze_panes = "C5"
    ya.auto_filter.ref = f"A4:D{r - 1}"
    # ---- Quarterly and monthly: periods downwards, each with its last day as a date
    for f, nm, first in (("Q", "Quarterly", "2008-Q1"), ("M", "Monthly", "2011-01")):
        ws2 = wb.create_sheet(nm)
        use = [i for i in IND_ if f in i[6]]
        title(ws2, f"Armenia, {FREQ[f]} figures", "Published figures only. An empty cell means that nothing is published for that period.")
        head(ws2, 5, ["Indicator", ""] + [i[2] for i in use], right=[i[2] for i in use])
        for k, v in ((4, "Theme"), (6, "Unit"), (7, "Published by")):
            ws2.cell(k, 1, v).font, ws2.cell(k, 1).alignment = fnt(bold=True), Alignment(vertical="top")
        ws2.cell(7, 2, "Last day").font, ws2.cell(7, 2).alignment = fnt(bold=True), Alignment(vertical="top", horizontal="right")
        ws2.column_dimensions["A"].width, ws2.column_dimensions["B"].width = 14, 12
        for c, i in enumerate(use, 3):
            ws2.column_dimensions[col(c)].width = 17
            for k, v in ((4, THEMES[i[1]]), (6, i[3]), (7, by(i[6][f], f, i[7]))):
                x = ws2.cell(k, c, v)
                x.font, x.alignment = fnt(), Alignment(wrap_text=True, vertical="top", horizontal="right")
        for c in range(1, len(use) + 3):
            ws2.cell(7, c).border = Border(bottom=line)
        p, r = first, 8
        last = max(i[6][f].last for i in use)
        while p <= last:
            put(ws2, r, 1, p).font = fnt(bold=True)
            put(ws2, r, 2, ends(p)).number_format = "yyyy-mm-dd"
            for c, i in enumerate(use, 3):
                v = i[6][f][p]
                if v is not None:
                    put(ws2, r, c, round(v, 4), i[4])
            p, r = nxt(p), r + 1
        ws2.freeze_panes = "C8"
    # ---- what GDP is made of
    se = wb.create_sheet("Sectors")
    title(se, "What Armenia\u2019s GDP is made of", "Share of each sector in GDP at the prices of the time, %. The parts add up to 100, apart from rounding. How fast each sector grows is on the sheet Quarterly.")
    pe = [("y_", p) for p in AS["y_agri"].v] + [("q_", p) for p in AS["q_agri"].v]
    head(se, 4, ["Part of GDP", "What belongs to it"] + [int(p) if f == "y_" else p for f, p in pe], [36, 58] + [10] * len(pe))
    for r, (k, nm, what) in enumerate(PARTS, 5):
        put(se, r, 1, nm).font = fnt(bold=True)
        put(se, r, 2, what[:1].upper() + what[1:])
        for c, (f, p) in enumerate(pe, 3):
            put(se, r, c, AS[f + k][p], 1)
    se.freeze_panes = "C5"
    # ---- who Armenia trades with, and in what
    tr, part_ = wb.create_sheet("Trade partners and goods"), partners()
    yt = [int(y) for y in part_[0][4].v]
    title(tr, "Goods trade by country and by group of goods", f"{USDM[:1].upper() + USDM[1:]} a year, from Armstat. The EU and the CIS stand beside their member countries, so the rows of countries do not add up to the total. Not every country and group is listed.")
    head(tr, 4, ["Flow", "By", "Country or group of goods"] + yt, [12, 12, 36] + [10] * len(yt))
    for r, (_, flow, kind, nm, s) in enumerate(part_, 5):
        for c, v in enumerate([flow, kind, nm], 1):
            put(tr, r, c, v)
        for c, y in enumerate(yt, 4):
            if s[y] is not None:
                put(tr, r, c, s[y], 1)
    tr.freeze_panes, tr.auto_filter.ref = "D5", f"A4:C{r}"
    # ---- the countries around Armenia
    nb, near_ = wb.create_sheet("Neighbours"), near(True)
    yn_ = list(range(int(near_[0][4].first), int(OVER["A"]) + 1))
    title(nb, "Armenia and its neighbours", "Published figures only, all from the IMF, October 2026. An empty cell means that the IMF has only an estimate for that year. For Iran a year is the fiscal year: 2025 stands for 2025/26.")
    head(nb, 4, ["Indicator", "Country", "Unit"] + yn_, [20, 14, 26] + [10] * len(yn_))
    for r, (_, name, unit, dec, s) in enumerate(near_, 5):
        nm, _, land = name.rpartition(", ")
        put(nb, r, 1, nm), put(nb, r, 2, land), put(nb, r, 3, unit)
        for c, y in enumerate(yn_, 4):
            if s[y] is not None:
                put(nb, r, c, s[y], dec)
    nb.freeze_panes, nb.auto_filter.ref = "D5", f"A4:C{r}"
    # ---- interest rates by day, price groups, ratings
    ot = wb.create_sheet("Rates, groups, ratings")
    title(ot, "Figures that are not a time series by month, quarter or year", f"Read on {d.AS_OF}.")
    head(ot, 4, ["Policy rate applies from", "%"], [26, 10], ("%",))
    for k, (t, v) in enumerate(d.RATE, 5):
        put(ot, k, 1, date.fromisoformat(t)).number_format = "yyyy-mm-dd"
        ot.cell(k, 1).alignment = Alignment(horizontal="left")
        put(ot, k, 2, v, 2)
    for c, w in ((4, 30), (5, 14), (6, 14), (7, 14), (9, 44), (10, 12), (12, 18), (13, 12), (14, 14), (15, 20), (16, 22), (17, 44)):
        ot.column_dimensions[col(c)].width = w
    names = ["1 day", "1 month", "3 months", "6 months", "9 months", "1 year"] + [f"{y} years" for y in d.CURVE_X[6:]]
    blocks = [(4, ["Government bond yield, by term"] + list(d.CURVES), [[a] + [d.CURVES[t][k] for t in d.CURVES] for k, a in enumerate(names)], 2),
              (9, ["Consumer prices by group, November 2026", YOY], [[a, v] for v, a in zip(d.GROUPS, d.GROUP_NAMES)], 1),
              (12, ["Rating agency", "Rating", "Outlook", "Date", "As reported by", "Link"], [[x["agency"], x["rating"], x["outlook"], x["date"], "" if x["at"] == "own" else x["at"], x["link"]] for x in d.RATINGS], None)]
    for c0, h, body, dc in blocks:
        for c, t in enumerate(h):
            x = ot.cell(4, c0 + c, t)
            x.font, x.fill, x.alignment = fnt(bold=True, color="FFFFFF"), PatternFill("solid", fgColor=INK), Alignment(wrap_text=True, vertical="center", horizontal="left" if c == 0 else "right" if dc is not None else "left")
        for k, line_ in enumerate(body, 5):
            for c, v in enumerate(line_):
                put(ot, k, c0 + c, v, dc if dc is not None and c else None, link=v if isinstance(v, str) and v.startswith("http") else None)
    ot.freeze_panes = "A5"
    # ---- everything once more as one long table, for pivot tables and other programs
    lo, long_ = wb.create_sheet("All figures"), rows()
    title(lo, "All series in one long table", "The same table as the CSV file. The last column names the source; the sheet Sources has its address.")
    head(lo, 4, LONG, [12, 16, 42, 40, 11, 11, 12, 13, 34, 10], ("value",), ("published by",))
    for r, q in enumerate(long_, 5):
        for c, v in enumerate(q, 1):
            x = lo.cell(r, c, v)
            x.font = BLACK
            if c == 7:
                x.number_format = "yyyy-mm-dd"
            elif c == 9:
                x.alignment = INDENT
    lo.freeze_panes, lo.auto_filter.ref = "A5", f"A4:J{r}"
    so = wb.create_sheet("Indicators")
    title(so, "What each indicator means and where it comes from", f"All sources were read on {d.AS_OF}. \u201cProductica, own calculation\u201d means a sum, a balance or a growth rate made from the published figures.")
    head(so, 4, ["Id", "Theme", "Indicator", "Unit", "What it means", "Frequency", "From", "To", "Published by", "Source"], [13, 16, 40, 40, 74, 12, 11, 11, 34, 14])
    r = 5
    share = [("gdp_g_ge, cpi_tr \u2026", None, "Seven figures for Georgia, Azerbaijan, Iran and Turkey", "as for Armenia", 1, "The IMF\u2019s figures for the countries around Armenia, on the sheet Neighbours.", {"A": d.NB["gdp_g_ge"]}, ""),
             ("share_\u2026", "growth", "Share of each sector in GDP", SHARE, 1, "Value added of a sector divided by GDP, on the sheet Sectors.", {"A": AS["y_agri"], "Q": AS["q_agri"]}, ""),
             ("xc_\u2026, mc_\u2026", "external-sector", "Goods trade by country", USDM, 1, "Exports and imports of goods by partner country, on the sheet Trade partners and goods.", {"A": AT["xc_russia"]}, ""),
             ("xp_\u2026, mp_\u2026", "external-sector", "Goods trade by group of goods", USDM, 1, "Exports and imports by group of goods, on the sheet Trade partners and goods.", {"A": AT["xp_gold"]}, "")]
    for id_, th, name, unit, dc, text, ser_, own in IND_ + share:
        for f in "AQM":
            s = ser_.get(f)
            if s:
                ids = " ".join(dict.fromkeys(" ".join(src(q.pub, q.links) for q in (s.early, s) if q is not None and (q is s or s.first <= q.last)).split()))
                for c, v in enumerate([id_, THEMES[th] if th else "Neighbours", name, unit, text, FREQ[f], s.first, s.last, by(s, f, own), ids], 1):
                    put(so, r, c, v).alignment = Alignment(wrap_text=c == 5, vertical="top")
                r += 1
    so.freeze_panes, so.auto_filter.ref = "D5", f"A4:J{r - 1}"
    sc = wb.create_sheet("Sources")
    title(sc, "Sources", f"All of them were read on {d.AS_OF}.")
    head(sc, 4, ["Source", "Publication", "Read there", "Link"], [10, 74, 80, 110])
    for r, ((pub, u), k) in enumerate(SRC.items(), 5):
        put(sc, r, 1, k).font = fnt(bold=True)
        put(sc, r, 2, pub), put(sc, r, 3, read_there((pub, u))), put(sc, r, 4, u, link=u)
        for c in range(1, 5):
            sc.cell(r, c).alignment = Alignment(wrap_text=c == 3, vertical="top")
        sc.cell(r, 4).value = u
    sc.freeze_panes = "A5"
    # ---- read me
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 26, 110
    title(ws, "Armenia\u2019s economy: published figures", f"Productica, Institute for Competitiveness and Productivity. Figures read on {d.AS_OF}.")
    k = 4
    for a, b in SHEETS():
        put(ws, k, 1, a).font = fnt(bold=True)
        put(ws, k, 2, b).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(k, 1).alignment = Alignment(vertical="top")
        k += 1
    k += 1
    for a, b in [("What is not in it", "Forecasts and estimates. Every figure is one that a publisher has printed, or a sum, an average, a balance or a growth rate worked out from such figures."),
                 ("Use", "Free to use when you name Productica and the original publisher of the figure."),
                 ("How to cite", CITE), ("On the web", "https://productica.org/data/armenia/")]:
        put(ws, k, 1, a).font = fnt(bold=True)
        put(ws, k, 2, b).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(k, 1).alignment = Alignment(vertical="top")
        k += 1
    for w in wb.worksheets:
        w.page_setup.orientation, w.page_setup.fitToWidth, w.page_setup.fitToHeight = "landscape", 1, 0
        w.sheet_properties.pageSetUpPr.fitToPage = True
        if w.title != "Read me":
            w.print_title_rows = "4:7" if w.title in ("Quarterly", "Monthly") else "4:4"
    os.makedirs(FILES, exist_ok=True)
    wb.save(os.path.join(FILES, XLSX))
    with open(os.path.join(FILES, CSVF), "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(LONG)
        w.writerows(long_)
    with open(os.path.join(FILES, SRCF), "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["source", "publication", "read there", "link", "read on"])
        w.writerows([k, pub, read_there((pub, u)), u, d.AS_OF] for (pub, u), k in SRC.items())


CITE = f"Productica (2026), Armenia\u2019s economy, https://productica.org/data/armenia/, figures of {d.AS_OF}."


def SHEETS():
    n_ = {f: len([i for i in load() if f in i[6]]) for f in "AQM"}
    return [("Yearly", f"{n_['A']} indicators by year, the longest from 2001"),
            ("Quarterly", f"{n_['Q']} indicators by quarter, the oldest from 2008"),
            ("Monthly", f"{n_['M']} indicators by month, from 2011"),
            ("Sectors", f"What GDP is made of: the share of {len(d.SECTORS)} sectors by year from {AS['y_agri'].first} and by quarter from {AS['q_agri'].first[:4]}"),
            ("Trade partners and goods", f"Exports and imports by country and by group of goods, {AT['xc_russia'].first} to {AT['xc_russia'].last}"),
            ("Neighbours", f"Seven figures for Armenia, Georgia, Azerbaijan, Iran and Turkey, {d.NB['gdp_g_ge'].first} to {d.NB['gdp_g_ge'].last}, all from the IMF"),
            ("Rates, groups, ratings", f"Each change of the policy rate since {d.RATE[0][0][:4]}, bond yields by term, prices by group, credit ratings"),
            ("All figures", "All series as one long table, for pivot tables"),
            ("Indicators and Sources", "What each indicator means, who publishes it, and the address it was read at")]


# ---------------------------------------------------------------- the page
# other words people search for
ALSO = {"gdp_g": "economic growth gross domestic product", "gdp_level": "gross domestic product index", "gdp_amd": "gross domestic product nominal", "gdp_usd": "gross domestic product nominal size", "gdp_pc": "gross domestic product per capita income",
        "pop": "people inhabitants demography", "cons": "consumption private", "gov": "consumption public government", "inv": "gross fixed capital formation capex", "exp_g": "export", "imp_g": "import", "eai": "eai index monthly gdp", "indp": "manufacturing factories production",
        "constr": "building real estate", "retail": "shops sales turnover", "agri": "agriculture farming", "unemp": "jobless labour labor market", "empl": "employment jobs labour labor", "wage": "salary pay earnings income", "wage_g": "salary pay earnings nominal",
        "wage_r": "salary pay earnings purchasing power", "prod": "productivity labour labor", "cpi": "consumer price index cpi", "cpi_e": "consumer price index cpi", "food": "cpi", "core": "cpi", "ppi": "producer price index ppi",
        "rate": "refinancing interest key rate monetary policy", "lend": "lending credit interest", "dep": "savings interest", "tbill": "treasury bill yield interest", "bond": "treasury bond yield interest", "m2x": "money supply m2", "m2x_g": "money supply m2",
        "usd": "exchange rate currency amd usd fx", "usd_e": "exchange rate currency amd usd fx", "eur": "exchange rate currency amd eur fx", "res": "foreign exchange fx reserves gold", "rev": "government income tax fiscal", "spend": "government expenditure fiscal",
        "bal": "deficit surplus fiscal government", "debt": "government state sovereign", "debt_ext": "sovereign foreign", "debt_dom": "sovereign", "x": "export", "m": "import", "tb": "trade deficit", "ca": "balance of payments", "ca_usd": "balance of payments",
        "transf": "remittances transfers migrants", "remit": "transfers migrants", "fdi": "fdi direct investment", "extd": "foreign debt", "extgov": "foreign debt sovereign state",
        "tour": "visitors tourism travel arrivals", "core_ex": "cpi underlying core", "loan_firm": "credit lending corporate business companies", "loan_cons": "credit lending households people", "loan_mort": "credit lending housing home mortgage",
        "npl": "nonperforming npl bad loans overdue default banking", "cap": "capital adequacy ratio car banking", "roe": "return on equity profitability banking", "tr_ru": "remittances transfers migrants", "tr_us": "remittances transfers migrants usa", "tr_oth": "remittances transfers migrants"}


def file_rows():
    """What is not one series but a sheet of the Excel file: {theme: [(name, text, unit, source, periods, link, words of the link, other words)]}"""
    span = lambda a: f"{when(a.first, True)} to {when(a.last, True)}"
    link = lambda w, u: f'<a class="ae-l-s" href="{E(u)}">{E(w)}</a>'
    arm, cba, nb, x = link(d.ARM, AT["xc_russia"].link), link(d.CBA, d.LINK["curve"][0]), d.NB["gdp_g_ge"], AT["xc_russia"]
    k = [len([1 for q in partners() if q[0][:3] == c]) - 2 for c in ("xc_", "mc_")]
    xl, r = f"{URL}files/{XLSX}", [q["rating"].replace("-", "\u2212") for q in d.RATINGS]
    return {"growth": [("Share of each sector in GDP", f"{len(d.SECTORS)} sectors, taxes on products and bank services paid through interest.", "% of GDP", link(d.ARM, AS["y_agri"].link), span(AS["y_agri"]), xl, "Excel", "structure composition agriculture industry services"),
                       ("Armenia and its neighbours", "Growth, GDP per person, inflation, unemployment, public debt, current account and population of five countries.", "By year", link("IMF", nb.link), span(nb), URL + "#region", "Chart", "georgia azerbaijan iran turkey region caucasus comparison countries")],
            "inflation": [("Prices by group of goods", "Twelve groups, from food to restaurants.", YOY, cba.replace(E(d.LINK["curve"][0]), E(d.LINK["groups_2026_11"][0])), "Nov 2026", xl, "Excel", "cpi food housing transport health")],
            "interest-rates": [("Government bond yields by term", "Fifteen terms, from one day to thirty years, on three days.", "% a year", cba, " and ".join(sorted({t[:4] for t in d.CURVES})), xl, "Excel", "yield curve treasury term structure")],
            "external-sector": [("Goods trade by country", f"Exports to {k[0]} and imports from {k[1]} countries, the EU and the CIS.", USDM, arm, span(x), xl, "Excel", "partner russia china emirates eu export import"),
                                ("Goods trade by group of goods", "Gold, ores, tobacco, drinks, fuels, machines, cars and other goods.", USDM, arm, span(x), xl, "Excel", "product copper brandy export import")],
            "public-finances": [("Credit ratings", "Grades and outlooks of Fitch, Moody\u2019s and S&amp;P.", "Letters", "", ", ".join(r), URL + "#credit-ratings", "Show", "rating agency sovereign fitch moody s&p investment grade")]}


def data_page():
    lists, groups, total, more = "", [], 0, file_rows()
    for th, tn in THEMES.items():
        groups.append((th, tn, [i for i in load() if i[1] == th and i[0][:3] != "va_"], more.get(th, [])))
        if th == "growth":
            groups.append((th, "Growth by sector", [i for i in load() if i[0][:3] == "va_"], []))
    for th, tn, items, files_ in groups:
        li = ""

        def line(find, name, text, unit, src_, value, date_, links):
            return (f'<li data-find="{E(find.lower())}"><div><b>{name}</b><span>{text}</span></div><div><span>{unit[:1].upper() + unit[1:]}</span><span>{src_}</span></div>'
                    f'<div><span><b class="ae-l-v">{value}</b>{date_}</span></div><div class="ae-l-a">{links}</div></li>')

        for i in items:
            id_, _, name, unit, dec, text, ser_, own = i
            f, s = newest(i)
            srcs, seen = [], set()
            for q in "MQA":
                if q in ser_:
                    for o in ([ser_[q]] if ser_[q].early is None else [ser_[q], ser_[q].early]):
                        who = OWN if q in own else o.src
                        if who not in seen:
                            seen.add(who)
                            srcs.append(f'<a class="ae-l-s" href="{E(o.link)}">{E(who)}</a>' if who != OWN else E(who))
            at = WHERE.get(id_)
            links = f'<a href="{URL}#{at}">Chart</a>' if at else f'<a href="{URL}files/{XLSX}" download>Excel</a>'
            li += line(" ".join([name, unit, text, tn, ALSO.get(id_, "sector industry gdp")]), E(name), E(text), E(unit), "; ".join(srcs), n(s[s.last], dec), when(s.last, True), links)
        for name, text, unit, src_, newest_, to, word, also in files_:
            li += line(" ".join([name, unit, text, tn, also]).replace("&amp;", "&"), E(name), text, E(unit), src_, "", newest_, f'<a href="{to}"{" download" if word == "Excel" else ""}>{word}</a>')
        c = len(items) + len(files_)
        total += c
        lists += f'<details class="ae-l" data-group open><summary><h3>{tn}</h3><span>{c} indicators</span></summary><ul>{li}</ul></details>'
    act = f'<p class="acts"><a class="zb" href="{URL}files/{XLSX}" download>Download Excel</a><a class="zb zb-2" href="{URL}files/{CSVF}" download>Download CSV</a></p>'
    b = band("Downloads and definitions", "Every figure on the page about Armenia\u2019s economy, what it means and where it comes from. Free, no sign-up.", act, "Downloads and definitions", f'<a href="{URL}">Armenia\u2019s economy</a> <span aria-hidden="true">\u203a</span> ')
    sheets = "".join(f"<li><b>{a}</b><span>{x}</span></li>" for a, x in SHEETS())
    press = {x["at"] for x in d.RATINGS if x["at"] != "own"}
    if press != {"ArmBanks", "The Armenian Report"}:
        stop(f"data page: the paragraph about press reports names other sites than ratings.txt: {sorted(press)}")
    notes = f"""<div class="two-b ae-note"><h3>Published figures only</h3><p>Figures come from Armstat, the Central Bank of Armenia and the IMF; output per hour also uses the World Bank\u2019s comparison of prices. The IMF is the source of ratios to GDP and of growth before {nxt(d.GROWTH.early.last)}. Years that the IMF marks as estimates are left out, and so is every forecast. Nothing on these pages was estimated to fill a gap.</p>
<h3>Worked out by Productica</h3><p>Sums and averages of months or quarters, balances, growth rates of money and wages, growth on the quarter before, tourists by month, output per hour and the growth of industry and services as a whole are worked out from published figures. The files mark them.</p>
<h3>Where figures do not match</h3><p>Two publishers can give two numbers. Public debt for 2025 is {n(IM["debt"]["2025"])}% of GDP with the IMF and {n(AA["debt_ext_gdp"]["2025"] + AA["debt_dom_gdp"]["2025"])}% with Armstat, which counts the debt of the central government only. Each chart names the publisher it uses.</p>
<h3>Credit ratings</h3><p>Moody\u2019s rating was read in a file of the Central Bank of Armenia. Those of Fitch and S&amp;P are taken from news sites that report them, ArmBanks and The Armenian Report.</p>
<h3>What is missing</h3><ul><li>Years before 2001. Prices rose so fast in the early 1990s that they would flatten every chart.</li><li>Months of construction, retail trade, services and producer prices before 2026. Armstat shows the current year only.</li>
<li>The budget by month.</li><li>Tourists before 2022 and bank loans by kind before 2020.</li></ul></div>"""
    cite = f'<div class="ae-quote" id="cite"><h3>How to cite</h3><p id="ae-cite">{E(CITE)}</p><button class="zb zb-2" type="button" data-copy="ae-cite" hidden>Copy the citation</button></div>'
    find = f'<div class="ae-find"><label for="ae-q">Find an indicator, for example inflation, wages or debt</label><input id="ae-q" type="search" autocomplete="off"><p id="ae-n" aria-live="polite">{total} indicators</p></div>'
    files2 = f'<p class="ae-src">The CSV file is the sheet All figures. <a href="{URL}files/{SRCF}" download>A second, small CSV file</a> lists the sources that its last column names.</p>'
    write("data/", "Armenia economic data: free Excel and CSV download",
          "Download Armenia's economic data in one Excel or CSV file: GDP, inflation, wages, interest rates, exchange rate, budget and trade, with sources.",
          b + f'<section class="sec ae-p"><div class="in"><div class="ae-c-h"><h2>What is in the Excel file</h2><p>One sheet for each kind of figure.</p></div><ul class="ae-files">{sheets}</ul>{files2}{cite}</div></section>\n'
          + f'<section class="sec ae-p paper"><div class="in"><div class="ae-c-h"><h2>All indicators</h2></div>{find}{lists}</div></section>\n'
          + f'<section class="sec ae-p"><div class="in two"><div class="sh"><h2>Notes on the data</h2></div>{notes}</div></section>\n')
