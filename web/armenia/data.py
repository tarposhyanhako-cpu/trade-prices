"""Armenia's Economy: read the source files, check them, work out the few derived series.

web/armenia/source/*.txt hold what the publishers printed, one series per line, with the web address above it:
    id|label at the source|first period|last period|nCOUNT|sSUM|v1,v2,...        "-" = nothing published
Count and sum were made on the publisher's own page when the numbers were read. Here both are made again and must match.

A number that is not in a source file does not exist on the pages. Nothing is typed in here.
"""
import os
from urllib.parse import quote

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "source")
AS_OF = "23 December 2026"
MON = "January February March April May June July August September October November December".split()

ARM = "Armstat"
CBA = "Central Bank of Armenia"
IMF = "IMF"
OWN = "Productica, own calculation"

# Armstat's database gives every table a page of its own: the code of the table and the folder it stands in, spelled as on the site
STATBANK = "https://statbank.armstat.am/pxweb/en/ArmStatBank/"
_NA = "1 Econnomy and finance__15 National Accounts"
FOLDER = {"EF-NA-01": _NA, "EF-gf-3": "1 Econnomy and finance__14 Government Finances",
          "EF-cpi-mi3": "1 Econnomy and finance__12 Consumer Prices__1.2.1 Monthly indicators", "EF-cpi-mi6": "1 Econnomy and finance__12 Consumer Prices__1.2.1 Monthly indicators",
          "EF-NA-08AE03": _NA + "__151 SNA 2008__1511 Annual data__15112 Expenditure of GDP (by main consumption elements)",
          "EF-NA-08QE01": _NA + "__151 SNA 2008__1512 Quarterly data__15122 Expenditure of GDP (by main consumption elements)",
          "EF-NA-08QE04": _NA + "__151 SNA 2008__1512 Quarterly data__15122 Expenditure of GDP (by main consumption elements)",
          "EF-NA-08QP04": _NA + "__151 SNA 2008__1512 Quarterly data__15121 Production of GDP",
          "EF-NA-08QP02": _NA + "__151 SNA 2008__1512 Quarterly data__15121 Production of GDP",
          "EF-NA-08AP02": _NA + "__151 SNA 2008__1511 Annual data__15111 Production of GDP",
          "EF-NA-08QPES05": _NA + "__151 SNA 2008__1512 Quarterly data__15123 Calculation of quarterly data of GDP with seasonal adjustment",
          "FT-5-2025": "5 Foreign trade", "FT-1-2025": "5 Foreign trade",
          "IC-ind-m-02": "3 Industry, Construction, trade and services__32 Industry__321 Industry, RA__3212 Monthly indicators"}


def addresses(t):
    """The "@" line above a series: one or two web addresses, or the code and name of a table in Armstat's database."""
    if t.startswith("http") or not t:
        return t.split(" and ") if t else []
    code = t.split()[0]
    return [STATBANK + quote("ArmStatBank__" + FOLDER[code], safe="(),") + f"/{code}.px/"] if code in FOLDER else [STATBANK]


def stop(msg):
    raise SystemExit("web/armenia: " + msg)


def num(t):
    return None if t in ("", "-") else float(t)


# ---------- periods: "2026", "2026-Q3", "2026-11" ----------
def nxt(p, k=1):
    if "Q" in p:
        y, q = int(p[:4]), int(p[6]) - 1 + k
        return f"{y + q // 4}-Q{q % 4 + 1}"
    if "-" in p:
        y, m = int(p[:4]), int(p[5:]) - 1 + k
        return f"{y + m // 12}-{m % 12 + 1:02d}"
    return str(int(p) + k)


def freq(p):
    return "Q" if "Q" in p else "M" if "-" in p else "A"


class S:
    """One series: values by period, with the publisher and the addresses the numbers were read at.
    src: who made the numbers (the publisher, or Productica for a sum or a growth rate); pub: the publication they come from.
    early: the series that the years before the publisher's own first year come from.
    actual: the last published year of a series of the IMF, when it is not the last year that is over."""

    early = actual = None

    def __init__(self, v, link="", label="", src="", pub=""):
        self.v, self.label, self.src, self.pub = v, label, src, pub or src
        self.links = [link] if isinstance(link, str) and link else list(link)

    first = property(lambda s: min(p for p, v in s.v.items() if v is not None))
    last = property(lambda s: max(p for p, v in s.v.items() if v is not None))
    f = property(lambda s: freq(next(iter(s.v))))
    link = property(lambda s: s.links[0] if s.links else "")

    def __getitem__(self, p):
        return self.v.get(str(p))

    def _new(self, v, src=None):
        s = S(v, self.links, self.label, src or self.src, self.pub)
        s.early = self.early
        return s

    def of(self, p):
        """The series that the number of period p was read in."""
        return self.early if self.early is not None and p <= self.early.last else self

    def map(self, fn, src=None):
        return self._new({p: None if v is None else fn(v) for p, v in self.v.items()}, src)

    def cut(self, a=None, b=None):
        return self._new({p: v for p, v in self.v.items() if (a is None or p >= str(a)) and (b is None or p <= str(b))})

    def put(self, p, v):
        return self._new({**self.v, p: v})

    def pct(self):
        """Index with the year before = 100, as % change."""
        return self.map(lambda v: round(v - 100, 2))

    def yoy(self, dec=1):
        """% change on the same period a year earlier."""
        k = {"Q": 4, "M": 12, "A": 1}[self.f]
        return self._new({p: round((v / self.v[nxt(p, -k)] - 1) * 100, dec) for p, v in self.v.items()
                          if v is not None and self.v.get(nxt(p, -k))}, OWN)

    def roll(self, k=12):
        """Sum of the last k periods."""
        ps = list(self.v)
        w = {ps[i]: [self.v[p] for p in ps[i - k + 1:i + 1]] for i in range(k - 1, len(ps))}
        return self._new({p: round(sum(a), 1) for p, a in w.items() if None not in a}, OWN)

    def yearly(self, how="sum"):
        """Full years only: sum, average or last value."""
        k, g = {"Q": 4, "M": 12}[self.f], {}
        for p, v in self.v.items():
            if v is not None:
                g.setdefault(p[:4], []).append(v)
        fn = {"sum": sum, "avg": lambda a: sum(a) / k, "last": lambda a: a[-1]}[how]
        return self._new({y: round(fn(a), 2) for y, a in g.items() if len(a) == k}, self.src if how == "last" else OWN)


def lines(name):
    link = []
    for i, t in enumerate(open(os.path.join(SRC, name + ".txt"), encoding="utf-8"), 1):
        t = t.rstrip("\n")
        if t.startswith("@"):
            link = addresses(t[1:].strip())
        elif t and not t.startswith("#"):
            yield i, link, t.split("|")


def read(name, src):
    """All series of one source file, checked against the count and sum made at the source."""
    out = {}
    for i, link, a in lines(name):
        if len(a) != 7 or a[4][:1] != "n" or a[5][:1] != "s":
            stop(f"{name}.txt line {i}: expected id|label|first|last|nCOUNT|sSUM|values")
        k, label, p0, p1, n, s, t = a
        if k.endswith("_raw"):   # columns with changes of coverage in between; the clean series is in armstat_labour.txt
            continue
        v = [num(x) for x in t.split(",")]
        have = [x for x in v if x is not None]
        if int(n[1:]) not in (len(v), len(have)):
            stop(f"{name}.txt {k}: {len(v)} values, the source page counted {n[1:]}")
        if abs(sum(have) - float(s[1:])) > .05:
            stop(f"{name}.txt {k}: values add up to {sum(have):.3f}, the source page made {s[1:]}")
        if freq(p0) == "M":   # quarters are sometimes written as their last month (2026-06 = second quarter)
            span = (int(p1[:4]) - int(p0[:4])) * 12 + int(p1[5:]) - int(p0[5:])
            if len(v) > 1 and span == 3 * (len(v) - 1):
                p0, p1 = (f"{p[:4]}-Q{int(p[5:]) // 3}" for p in (p0, p1))
        d, p = {}, p0
        for x in v:
            d[p] = x
            p = nxt(p)
        if nxt(p1) != p:
            stop(f"{name}.txt {k}: {len(v)} values do not run from {p0} to {p1}")
        out[k] = S(d, link, label, src)
    return out


AQ, AM, AA, AL, AC = (read("armstat_" + n, ARM) for n in ("quarterly", "monthly", "annual", "labour", "activity"))
AS = read("armstat_sectors", ARM)     # g_ growth of value added, y_ and q_ share of GDP by year and quarter
# the sectors Armstat splits GDP into: id, name on the pages, what belongs to it
SECTORS = [("agri", "Farming", "farms, forestry and fishing"), ("mining", "Mining", "mines and quarries"), ("manuf", "Manufacturing", "factories and workshops"),
           ("energy", "Electricity and gas", "the supply of electricity, gas and heat"), ("water", "Water and waste", "water supply, sewerage and waste collection"),
           ("constr", "Construction", "building work"), ("trade", "Trade and repair", "wholesale and retail trade and the repair of cars"),
           ("transp", "Transport and storage", "transport and warehouses"), ("hotel", "Hotels and restaurants", "hotels, restaurants and cafes"),
           ("it", "IT and communication", "software, telecoms, publishing and broadcasting"), ("fin", "Finance and insurance", "banks, insurers and other financial firms"),
           ("estate", "Real estate", "letting and dealing in property"), ("prof", "Professional services", "professional, scientific and technical work"),
           ("admin", "Administrative services", "administrative and support services to firms"), ("public", "Public administration", "the state\u2019s administration"),
           ("edu", "Education", "schools and universities"), ("health", "Health and social care", "hospitals, doctors and social work"),
           ("arts", "Arts and recreation", "arts, entertainment and recreation"), ("other", "Other services", "other services to people")]
SECTORS.sort(key=lambda s: -AS["y_" + s[0]][AS["y_" + s[0]].last])      # the largest part of GDP first
CM, CQ = read("cba_monthly", CBA), read("cba_quarterly", CBA)
CB = read("cba_banks", CBA)           # cap capital, npl loans not repaid as agreed, roe profit
CC = read("cba_charts_2026q4", CBA)   # loan_ growth of bank loans, tour_ tourists added up from January, tr_ money sent by country, core_ex inflation without food and energy
for _s in CC.values():
    _s.pub = "Central Bank of Armenia, chart file of the Monetary Policy Report, December 2026"
_t = [CC[f"tour_{y}"] for y in range(2022, 2027)]
TOUR_YEAR = S({s.last[:4]: s[s.last] / 1000 for s in _t if s.last[5:] == "12"}, _t[0].link, "Tourists", CBA, _t[0].pub)
TOUR = S({p: (v - (s[nxt(p, -1)] or 0)) / 1000 for s in _t for p, v in s.v.items()}, _t[0].link, "Tourists", OWN, _t[0].pub)      # the month by itself
AT = read("armstat_trade", ARM)       # xc_, mc_ exports and imports by country; xp_, mp_ by group of goods
IM, _old = read("imf", IMF), read("imf_history", IMF)
for _k, _s in _old.items():
    if any(abs(_s[y] - IM[_k][y]) > 1e-9 for y in ("2012", "2013")):
        stop(f"imf_history.txt {_k}: 2012 and 2013 differ from imf.txt")
    if _k != "unemp":      # another way of counting before 2008
        IM[_k].v = {**{y: v for y, v in _s.v.items() if "2001" <= y < "2012"}, **IM[_k].v}      # before 2001 prices rose by up to 5,273% a year, which would flatten every chart
for _k, _s in IM.items():
    _s.pub = "IMF, Fiscal Monitor, October 2026" if _k in ("rev", "spend") else "IMF, World Economic Outlook, October 2026"
# Armenia and the four countries it borders on, clockwise from the north: gdp_g_ge, cpi_tr ...
NEIGHBOURS = [("am", "Armenia"), ("ge", "Georgia"), ("az", "Azerbaijan"), ("ir", "Iran"), ("tr", "Turkey")]
NB = read("imf_neighbours", IMF)
for _k, _s in NB.items():
    _s.pub = "IMF, World Economic Outlook, October 2026"
    if _k.endswith("_am") and any(abs(v - IM[_k[:-3]][p]) > 1e-9 for p, v in _s.v.items()):
        stop(f"imf_neighbours.txt {_k}: not the same as in imf.txt")
for _, _, a in lines("imf_actual"):
    if len(a) > 2:
        for (_c, _), _y in zip(NEIGHBOURS, a[1:], strict=True):
            NB[f"{a[0]}_{_c}"].actual = _y
    IM[a[0]].actual = a[1]
# only what is published: the years that the IMF estimates or expects are cut off here, so that nothing built from these series can show them
IM = {k: s.cut(None, s.actual) if s.actual else stop(f"imf_actual.txt does not name the last published year of {k}") for k, s in IM.items()}
NB = {k: s.cut(None, s.actual) for k, s in NB.items()}

# ---------- the Central Bank's other tables ----------
RATE, GROUPS, NOV, CURVES, OTHER = [], [], {}, {}, {}
CURVE_X = [1 / 365, 1 / 12, .25, .5, .75, 1, 2, 3, 4, 5, 7, 10, 15, 20, 30]
LINK = {}
for _, link, a in lines("cba_other"):
    LINK[a[0]] = link
    if a[0] == "rate_changes":
        RATE = [(d, float(v)) for d, v in (x.rsplit(":", 1) for x in a[1].split(","))]
    elif a[0].startswith("groups_"):
        GROUPS = [round(float(x) - 100, 2) for x in a[1].split(",")]
    elif a[0].startswith("nov_"):
        NOV = {k: float(v) for k, v in (x.split(":") for x in a[1].split(","))}
    elif a[0] == "curve":
        CURVES[a[1]] = [float(x) for x in a[2].split(",")]
    else:
        OTHER[a[0]] = S({p: float(v) for p, v in (x.split(":") for x in a[1].split(","))}, link, a[0], CBA)
GROUP_NAMES = ["Food and soft drinks", "Alcohol and tobacco", "Clothing and shoes", "Housing, water and energy", "Furniture, household goods", "Health",
               "Transport", "Communication", "Leisure and culture", "Education", "Restaurants and hotels", "Other goods and services"]
if len(RATE) != 106 or abs(sum(v for _, v in RATE) - 738.5) > .001 or len(GROUPS) != 12:
    stop("cba_other.txt: the list of rate changes or price groups is not complete")

# ---------- the Central Bank's report of December 2026, which the texts refer to ----------
REP_LINK = "https://www.cba.am/file_manager/Monetary%20policy%20en/Reports/MPR_2026_Q4_ENG.pdf"

# ---------- credit ratings ----------
RATINGS = []
for i, _, a in lines("ratings"):
    if len(a) != 6:
        stop(f"ratings.txt line {i}: expected agency|rating|outlook|date|link|read at")
    RATINGS.append(dict(zip(("agency", "rating", "outlook", "date", "link", "at"), (x if x.startswith("http") else x.replace("'", "\u2019") for x in a))))


# growth by year: Armstat from 2013, the IMF for the years before
GROWTH = AC["gdp_year"].pct()
GROWTH.early = IM["gdp_g"].cut(None, 2012)
GROWTH.v = {**GROWTH.early.v, **GROWTH.v}

# ---------- the newest month of consumer prices comes from the Central Bank's table ----------
CPI = AM["cpi"].put("2026-11", NOV["cpi"]).pct()
FOOD = AM["food"].put("2026-11", NOV["food"]).pct()
if abs(NOV["food"] - 100 - GROUPS[0]) > .01:
    stop("food prices in November 2026 differ between the two tables of the Central Bank")
