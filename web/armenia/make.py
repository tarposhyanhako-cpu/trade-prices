"""Build "Armenia's economy": one page with the list of contents on its left, the page with all downloads, one CSV file for each section, one workbook.

    python3 web/armenia/make.py          (from the repository root)

data.py reads and checks the published numbers, book.py holds the list of indicators and makes the files, parts.py the table, the chart and the page frame.
Every section is built alike: a title, one table, one chart whose menu holds every row of the table. The only text stands in the overview, and every
number in it is worked out here from the numbers the charts use. Only published figures: nothing estimated, nothing expected.
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data as d
from data import AT, AA, CM, IM, OTHER, nxt
from pieces import *
from parts import *
import parts as P
import book

F = {"A": "annual", "Q": "quarterly", "M": "monthly"}
WIDE = 8         # periods in a table

# ---------------------------------------------------------------- the sections: rows of the table in groups; each row is a line of the chart below it
P.FILE.update({"growth": "economic-growth", "activity": "economic-activity", "labour": "labour-market", "public-finances": "public-finances", "inflation": "inflation", "interest-rates": "money-and-interest-rates",
               "exchange-rate": "foreign-exchange", "external-sector": "external-sector", "region": "regional-view"})
ROW = {
    "growth": [("", ["gdp_g", "gdp_qoq", "gdp_usd", "gdp_pc", "gdp_amd", "gdp_level", "pop"]), ("By spending", ["cons", "gov", "inv", "exp_g", "imp_g"]),
               ("By sector", ["va_agri", "ind_va", "serv_va", "va_manuf", "va_constr", "va_trade", "va_it", "va_fin", "va_estate"])],
    "activity": [("", ["eai", "indp", "constr", "retail", "serv", "agri", "tour"])],
    "labour": [("Work", ["unemp", "empl"]), ("Pay", ["wage", "wage_g", "wage_r", "prod"])],
    "public-finances": [("Budget", ["bal", "rev", "spend"]), ("Debt", ["debt", "debt_ext", "debt_dom"])],
    "inflation": [("", ["cpi", "cpi_e", "food", "core", "core_ex", "ppi"])],
    "interest-rates": [("Interest rates and bond yields", ["rate", "bond", "tbill", "lend", "dep"]), ("Money and loans", ["m2x_g", "m2x", "loan_firm", "loan_cons", "loan_mort"]), ("Banks", ["npl", "cap", "roe"])],
    "exchange-rate": [("", ["usd", "usd_e", "eur"])],
    "external-sector": [("Balance with other countries", ["ca", "ca_usd"]), ("Goods", ["tb", "x", "m"]), ("Money from abroad", ["transf", "tr_ru", "tr_us", "tr_oth", "remit", "fdi"]), ("Reserves and debt", ["res", "extd", "extgov"])],
}
OPEN = {"activity": "M"}      # the main row of this section, economic activity, is published by month only
DRAMS = {"usd", "usd_e", "eur"}
READ = {"billion US dollars": "billion dollars", "US dollars": "dollars", "million US dollars": "million dollars", "thousand people": "thousand people", "drams, before tax": "drams", "drams, average": "drams",
        "drams, last day": "drams", "billion drams": "billion drams", "million people": "million people"}
BREAK = {("unemp", "A"): [[2014, "New survey"]], ("unemp", "Q"): [[2014, "New survey"]], ("empl", "A"): [[2014, "New survey"]], ("empl", "Q"): [[2014, "New survey"]], ("wage", "A"): [[2013, "New source"], [2018, "New source"]]}
NOTES = {"unemp": "Figures from 2024 are preliminary.", "empl": "Figures from 2024 are preliminary.", "m": "Imports include freight and insurance.", "wage": "The source of the figures changed in 2013 and in 2018."}
TITLE = {"usd": "Armenian drams per US dollar", "usd_e": "Armenian drams per US dollar, last day", "eur": "Armenian drams per euro", "prod": "What an hour of work produces in Armenia", "extd": "What Armenia owes abroad", "extgov": "What Armenia\u2019s government owes abroad",
         "res": "Reserves of the Central Bank of Armenia", "tour": "Tourists who came to Armenia", "transf": "Money sent to Armenia through banks", "remit": "Remittances to Armenia, cash included"}


def unit_of(i, f):
    """The unit as the chart prints it for years, quarters or months."""
    u, yr = i[3], {"A": "year", "Q": "quarter", "M": "month"}[f]
    if u == book.YOY:
        return "% change on the year before" if f == "A" else f"% change on the same {yr} a year earlier"
    u = u.replace("% on the", "% change on the").replace("end of period", f"end of {yr}").replace("end of year", f"end of {yr}").replace(", last day", f", last day of the {yr}").replace(", average", f", average of the {yr}")
    if i[0] in ("lend", "dep", "tbill", "bond"):
        u += f", average of the {yr}"
    if i[0] in DRAMS:
        u = ("Drams for one euro" if i[0] == "eur" else "Drams for one US dollar") + u.removeprefix("drams")
    return u[:1].upper() + u[1:]


def alike(i):
    """What two rows must share to be drawn together: the unit without "end of month" and the like."""
    return "Drams" if i[0] in DRAMS else re.split(r",| on a year earlier", i[3])[0] if i[3] != book.YOY else "% change"


def short_unit(i):
    """The unit in brackets behind the name in the table."""
    for w in ("US dollars", "drams"):
        if w in i[2] and i[3].endswith(" " + w):
            return i[3].removesuffix(" " + w)
    if "million US dollars" in i[3]:
        return "$\u00a0million"
    return "%" if i[3] == book.YOY else {"% of the labour force": "%", "% a year, end of period": "%, end of period", "% a year": "%, average", "% of all bank loans, end of period": "% of all loans", "% of risk-weighted assets, end of period": "% of risk-weighted assets", "% of GDP, end of year": "% of GDP",
                                         "drams, average": "average", "drams, last day": "", "drams, before tax": "drams", "% on the quarter before": "%",
                                         "US dollars of 2021, adjusted for price differences between countries": "US dollars of 2021", "billion drams, end of period": "billion drams"}.get(i[3], i[3])


def dec_of(i):
    return 0 if i[0] in DRAMS or i[3].startswith(("million US", "billion drams", "thousand people")) else i[4]


HAVE = {i[0]: i for i in book.load()}


def views_of(i, group):
    """The lines of one indicator: by year, by quarter, by month."""
    id_, _, name, unit, _, text, pub, own = i
    out, dec, sf = [], dec_of(i), "%" if unit[:1] == "%" else ""
    for f in "AQM":
        s = pub.get(f)
        if not s:
            continue
        note = [NOTES[id_]] if id_ in NOTES and (id_ != "wage" or f == "A") else []
        if f in own:
            note.insert(0, "Worked out by Productica from these figures.")
        v = {"i": name, "f": f, "u": unit_of(i, f), "k": alike(i), "d": dec, "sf": sf, "s": [ser(name, s, max(dec, 1) if sf else dec)], "src": source_line([s], " ".join(note)),
             "pt": TITLE.get(id_, f"{name} in Armenia") + {"A": ", by year", "Q": ", by quarter", "M": ", by month"}[f]}
        if group:
            v["g"] = group
        if (id_, f) in BREAK:
            v["br"] = BREAK[(id_, f)]
        if READ.get(unit.split(", end of")[0]):
            v["ru"] = READ[unit.split(", end of")[0]]
        out.append(v)
    return out


def heading(p):
    return p if freq(p) == "A" else f"Q{p[6]} {p[2:4]}" if freq(p) == "Q" else when(p)[:3] + " " + p[2:4]


def data_and_chart(sec):
    """The table of a section and the chart below it, which draws every row."""
    title, groups = dict(SECTIONS)[sec], [(t, [HAVE[k] for k in ids]) for t, ids in ROW[sec]]
    views = [v for t, ii in groups for i in ii for v in views_of(i, t)]
    tabs, lines = [], []
    for f in "AQM":
        have = [i for _, ii in groups for i in ii if f in i[6]]
        if not have:
            continue
        end = max(i[6][f].last for i in have)
        ps = [nxt(end, -k) for k in range(WIDE - 1, -1, -1)]
        rows = []
        for t, ii in groups:
            r = [(i[2].removesuffix(", value added"), short_unit(i), ["" if i[6][f][p] is None else n(i[6][f][p], dec_of(i)) for p in ps], slug(i[2])) for i in ii if f in i[6] and i[6][f].last >= ps[0]]
            rows += ([t] if t and r else []) + r
        tabs.append((f, FREQ[f], [heading(p) for p in ps], rows))
    if sec in OPEN:
        tabs.sort(key=lambda t: t[0] != OPEN[sec])
        views.sort(key=lambda v: 0)
    about, who = "", []
    for _, ii in groups:
        for i in ii:
            about += f"<dt>{E(i[2])}</dt><dd>{E(i[5])}</dd>"
            who += [x for s in i[6].values() for x in used(s)]
            lines += [r for f, s in i[6].items() for r in rows_of(i[2], unit_of(i, f), s, f in i[7])]
            book.WHERE[i[0]] = f"{sec}/{slug(i[2])}"
    P.ROWS[P.FILE[sec]] = lines
    names = ", ".join(dict.fromkeys(("the " if p[:3] in ("IMF", "Cen", "Wor") else "") + p.partition(",")[0] for p, _ in who))
    about = (f'<dl>{about}</dl><p>% means the change on a year earlier unless the row says otherwise. A dash means that nothing is published. Figures read on {d.AS_OF}. '
             f'Published by {" and ".join(names.rsplit(", ", 1))}. <a href="{URL}data/">All sources and definitions</a></p>')
    return table(sec, tabs, about) + chart(sec, views)


def region():
    """Armenia and the countries it borders on: one indicator at a time, a row and a line for each country."""
    tabs, views, lines, ys = [], [], [], [str(y) for y in range(2018, 2026)]
    for ind, nm, unit, dec in NEAR_BY:
        ss = [(c, land, d.NB[f"{ind}_{c}"]) for c, land in d.NEIGHBOURS]
        tabs.append((slug(nm), nm, ys, [(land, "", ["" if s[y] is None else n(s[y], dec) for y in ys], "") for _, land, s in ss]))
        views.append({"i": nm, "f": "A", "u": unit[:1].upper() + unit[1:], "k": nm, "d": dec, "sf": "%" if unit[0] == "%" else "", "s": [ser(land, s, dec, c) for c, land, s in ss], "src": source_line([ss[0][2]], "For Iran, 2025 is the fiscal year 2025/26, and so on."),
                      "pt": f"{nm}: Armenia and its neighbours", **({} if unit[0] == "%" else {"ru": "dollars"})})
        lines += [r for c, land, s in ss for r in rows_of(f"{nm}, {land}", unit, s)]
    P.ROWS[P.FILE["region"]] = lines
    about = ('<p>Armenia and the four countries it borders on. All figures are from the International Monetary Fund, World Economic Outlook, October 2026, so they are counted alike and can differ a little from those of Armstat above. '
             'A dash means that the IMF has only an estimate for that year.</p>')
    return table("region", tabs, about, "Country") + chart("region", views)


# ---------------------------------------------------------------- the overview: the only text of the page
REPORT = f'<a href="{d.REP_LINK}">report of December 2026</a>'
now, eur_now = OTHER["usd_day"], OTHER["eur_day"]
(t1, r1), (t0_, r0) = d.RATE[-1], d.RATE[-2]


def latest():
    """The eight figures people ask for first: the newest published value, its period, and the one before."""
    y, was = "2025", "2024"
    Y = lambda k, dec=1: (f"{n(IM[k][y], dec)}%", f"% of GDP, {y}", f"{n(IM[k][was], dec)}% in {was}")
    q0, m0, u0 = ago(gl), ago(cpi.last), ago(un.last)
    K = [("GDP growth", "growth/gdp-growth", f"{n(g[gl])}%", f"{when(gl, True)}, on a year earlier", f"{n(g[nxt(gl, -1)])}% in {when(nxt(gl, -1), True)}"),
         ("Inflation", "inflation/inflation", f"{n(cpi[cpi.last])}%", f"{when(cpi.last)}", f"{n(cpi[nxt(cpi.last, -1)])}% in {when(nxt(cpi.last, -1))}"),
         ("Policy rate", "interest-rates/policy-rate", f"{n(r1, 2)}%", f"since {day(t1)}", f"{n(r0, 2)}% before"),
         ("Drams per US dollar", "exchange-rate/drams-per-us-dollar", n(now[now.last], 0), d.AS_OF, f"{n(OTHER['usd_end_year'][y], 0)} at the end of {y}"),
         ("Unemployment", "labour/unemployment-rate", f"{n(un[un.last])}%", when(un.last, True), f"{n(un[u0])}% in {when(u0, True)}"),
         ("Budget balance", "public-finances/budget-balance", *Y("bal")), ("Public debt", "public-finances/public-debt", *Y("debt")), ("Current account", "external-sector/current-account", *Y("ca"))]
    li = "".join(f'<li><a href="#{to}"><b>{nm}</b><strong>{v}</strong><span>{p}<br>{w}</span></a></li>' for nm, to, v, p, w in K)
    return f'<div class="ae-f"><h2>Latest figures</h2><ul>{li}</ul></div>'


def ratings():
    li = "".join(f'<li><b>{E(r["agency"])}</b><strong>{E(r["rating"]).replace("-", chr(8722))}</strong><span>{r["outlook"]} outlook</span></li>' for r in d.RATINGS)
    return f'<ul class="ae-r">{li}</ul>'


def story():
    """Where the economy stands, as short texts behind tabs. All five are on the page without a script."""
    p1 = nxt(gl, -1)
    if not all(gy[str(y)] > 10 for y in range(2002, 2008)) or gy["2008"] > 10:
        stop("overview: the sentence about growth before 2008 no longer fits")
    x, m, gold = (AA[k].pct()["2025"] for k in ("exp_g", "imp_g")), None, [(1 - AT[k]["2025"] / AT[k]["2024"]) * 100 for k in ("xp_gold", "mp_gold")]
    x, m = x
    if not (x < 0 and m < 0 and all(60 < v < 70 for v in gold)):
        stop("overview: the sentence about gold no longer fits the numbers")
    X, M = CM["x"].roll().map(lambda v: v / 1000), CM["m"].roll().map(lambda v: v / 1000)
    l, u, u4, w = X.last, un.last, ago(un.last), wg.last
    rv, sp, ba, de = (IM[k] for k in ("rev", "spend", "bal", "debt"))
    e, ep = eai.last, nxt(eai.last, -1)
    c0, cp = cpi.last, nxt(cpi.last, -1)
    cx, a = d.CC["core_ex"], ago(usd.last)
    top = sorted(zip(d.GROUPS, d.GROUP_NAMES), reverse=True)[0]
    ch, ce = (usd[usd.last] / usd[a] - 1) * 100, (eur[eur.last] / eur[a] - 1) * 100
    if cx.last != c0 or ch >= 0 or not gy["2009"] < 0 or not gy["2020"] < 0:
        stop("overview: a sentence about prices, the dollar or the crises no longer fits")
    more = lambda v: "more" if v >= 0 else "less"
    tabs = [
        ("State of play", [f"The economy grew {n(g[gl])}% in the {when(gl)}, after {n(g[p1])}% in the {when(p1).replace(' of ' + gl[:4], '')}. Services and construction led the growth, while factories produced slightly less (Central Bank, {REPORT}, page 20). Economic activity in {when(e)} was {n(eai[e])}% above a year earlier.",
                           f"In the {when(u)}, {n(un[u])}% of people who work or look for work had no job, {moved(un[u], un[u4])} {n(un[u4])}% a year earlier. The average wage was {n(wg[w], 0)} drams before tax in {when(w)}, {n(wy[w])}% {more(wy[w])} than a year earlier.",
                           f"In 2025 the state collected {n(rv['2025'])}% of GDP and spent {n(sp['2025'])}%. Public debt was {n(de['2025'])}% of GDP at the end of the year. In the twelve months to {when(l)} Armenia sold goods abroad worth {n(X[l])} billion US dollars and bought goods worth {n(M[l])} billion."]),
        ("Economic growth", [f"GDP rose {n(gy['2025'])}% in 2025, after {n(gy['2024'])}% in 2024. Exports of goods and services fell {n(abs(x))}% and imports {n(abs(m))}%, because trade in gold and precious stones shrank by about two thirds.",
                             f"The economy grew more than 10% in each year from 2002 to 2007. It shrank {n(abs(gy['2009']))}% in 2009, in the world financial crisis, and {n(abs(gy['2020']))}% in 2020, the year of the pandemic and the war. In 2022, when people and money arrived from Russia, it grew {n(gy['2022'])}%."]),
        ("Inflation", [f"Prices in {when(c0)} were {n(cpi[c0])}% higher than a year earlier, " + (f"the same as in {when(cp).split()[0]}" if half(cpi[c0], 1) == half(cpi[cp], 1) else f"{moved(cpi[c0], cpi[cp])} {n(cpi[cp])}% in {when(cp).split()[0]}") + ". The Central Bank aims for 3%.",
                       f"Food was {n(food[c0])}% dearer than a year earlier. Without food and energy, prices rose {n(cx[c0])}%. Of the twelve groups of goods, {low(top[1])} rose most, by {n(top[0])}%."]),
        ("Interest rate", [f"The Central Bank raised its policy rate to {n(r1, 2)}% on {day(t1)}, from {n(r0, 2)}%. Strong demand, dearer food and higher rents push prices up, it writes in its {REPORT} (page 6).",
                           f"In {when(CM['lend'].last)} a new dram loan of up to a year cost {n(CM['lend'][CM['lend'].last])}% and a new deposit earned {n(CM['dep'][CM['dep'].last])}%. The government paid {n(CM['bond'][nxt(CM['bond'].last, -1)])}% for ten years."]),
        ("Foreign exchange", [f"One US dollar cost {n(now[now.last], 0)} drams on {d.AS_OF} and one euro {n(eur_now[eur_now.last], 0)}. In {when(usd.last)} the dollar was {n(abs(ch))}% cheaper than a year earlier and the euro {n(abs(ce))}% {'cheaper' if ce < 0 else 'dearer'}.",
                              f"Loans and investment from abroad strengthened the dram this year, the Central Bank writes ({REPORT}, page 28). Its reserves were {n(CM['res'][CM['res'].last] / 1000)} billion US dollars at the end of {when(CM['res'].last)}."])]
    if r1 <= r0 or nxt(CM["bond"].last, -1) != CM["lend"].last:
        stop("overview: the sentences about interest rates no longer fit")
    body = "".join(f'<div class="ae-st-p" data-n="{t}"><h3>{t}</h3>{"".join(f"<p>{x}</p>" for x in ps)}</div>' for t, ps in tabs)
    return f'<div class="ae-st"><h2>Where the economy stands</h2>{body}<p class="ae-date">Figures of {d.AS_OF}</p></div>'


def overview():
    head = (f'<div class="ae-h1"><h1 id="overview-h">Armenia\u2019s economy</h1><a class="zb zb-2" href="{URL}files/{book.XLSX}" download>Download Excel</a></div>'
            f'<p class="ae-line">GDP grew {n(g[gl])}% in the {when(gl)}, {"faster" if g[gl] > g[nxt(gl, -1)] else "slower"} than in the quarter before.</p>')
    if half(g[gl], 1) == half(g[nxt(gl, -1)], 1):
        stop("overview: growth is the same as in the quarter before")
    return section("overview", latest() + f"<h2>Credit ratings</h2>{ratings()}" + story(), head)


def credit():
    """The grades with their dates, as the agencies' newest decisions."""
    li = "".join(f'<li><b>{E(r["agency"])}, <a href="{E(r["link"])}">{r["date"]}</a></b><span>Rating {E(r["rating"]).replace("-", chr(8722))}, {low(r["outlook"])} outlook{"" if r["at"] == "own" else f", as reported by {E(r['at'])}"}.</span></li>' for r in d.RATINGS)
    if any(r["outlook"] != "Positive" for r in d.RATINGS):
        stop("credit ratings: not all outlooks are positive any more")
    return (ratings() + '<p>Three agencies grade how safely Armenia pays its debts. All three stand three steps below investment grade, the level that many large funds require. A positive outlook means that the next change is more likely up than down.</p>'
            f'<h3>Newest decisions</h3><ul class="ae-n">{li}</ul>')


if __name__ == "__main__":
    body = overview() + "".join(section(s, data_and_chart(s)) for s in ROW) + section("credit-ratings", credit()) + section("region", region())
    end = f'<p class="ae-end">All figures of this page: <a href="{URL}files/{book.XLSX}" download>Excel</a>, <a href="{URL}files/{book.CSVF}" download>CSV</a>, <a href="{URL}data/">definitions and sources</a>. Free, no sign-up.</p>'
    b = ('<section class="ph ae-top0" aria-hidden="true"></section>\n'
         f'<section class="sec ae-p"><div class="in ae-cols">{toc()}<div class="ae-main">\n{body}{end}</div></div></section>\n')
    write("", "Armenia economy: GDP, inflation, interest rates and trade data",
          f"Armenia's economy in published figures: GDP growth {n(g[gl])}%, inflation {n(cpi[cpi.last])}%, policy rate {n(r1, 2)}%. Tables, charts and free Excel since 2001.", b)
    book.data_page()
    files()
    book.workbook()
    print(f"web/armenia: 2 pages, {len(ROWS)} CSV files, {sum(len(r) for r in ROWS.values()):,} rows")
