"""Armenia's economy: the parts the page is built from. The table of a section and its chart, the list of contents, words around numbers."""
import csv, html, json, os, re
import data as d
from data import MON, S, nxt, freq, stop

E = html.escape
OUT = os.path.join(os.path.dirname(d.HERE), "pages", "data", "armenia")
FILES = os.path.join(OUT, "files")
URL = "{{root}}data/armenia/"
# the sections of the page in the order of the list of contents: id, name
SECTIONS = [("overview", "Overview"), ("growth", "Economic growth"), ("activity", "Economic activity"), ("labour", "Labour market"), ("public-finances", "Public finances"), ("inflation", "Inflation"),
            ("interest-rates", "Money, interest rates and bond yields"), ("exchange-rate", "Foreign exchange"), ("external-sector", "External sector"), ("credit-ratings", "Credit ratings")]
REGION = ("region", "Regional view")      # it stands below the list as a button of its own


# ---------- words around numbers ----------
def half(v, dec):
    """Rounded as Excel and a browser do it: 45.25 becomes 45.3."""
    return round(v + (1e-9 if v > 0 else -1e-9), dec)


def n(v, dec=1):
    s = f"{abs(half(v, dec)):,.{dec}f}"
    return ("\u2212" if v < 0 and float(s.replace(",", "")) else "") + s


def low(t):
    """A name inside a sentence: small first letter, but GDP stays GDP."""
    return t if t[:2].isupper() else t[:1].lower() + t[1:]


ORD = ["first", "second", "third", "fourth"]


def when(p, short=False):
    """2026-11: November 2026. 2026-Q3: third quarter of 2026 (short: Q3 2026)."""
    if "Q" in p:
        return f"Q{p[6]} {p[:4]}" if short else f"{ORD[int(p[6]) - 1]} quarter of {p[:4]}"
    if "-" in p:
        return f"{MON[int(p[5:7]) - 1][:3] if short else MON[int(p[5:7]) - 1]} {p[:4]}"
    return p


def day(t):
    return f"{int(t[8:])} {MON[int(t[5:7]) - 1]} {t[:4]}"


def ago(p):
    return nxt(p, {"Q": -4, "M": -12, "A": -1}[freq(p)])


def moved(a, b, dec=1):
    """a now, b before: 'up from', 'down from' or 'the same as'."""
    a, b = half(a, dec), half(b, dec)
    return "up from" if a > b else "down from" if a < b else "the same as"


def extreme(s, p=None):
    """'the highest since March 2025', when the newest value stands out over at least two years; otherwise ''."""
    p = p or s.last
    v, best = s[p], ""
    for word, worse in (("highest", lambda x: x >= v), ("lowest", lambda x: x <= v)):
        q, k = nxt(p, -1), 0
        while s[q] is not None and not worse(s[q]):
            q, k = nxt(q, -1), k + 1
        if k >= {"M": 18, "Q": 8, "A": 5}[freq(p)]:
            best = f"the {word} since {when(q)}" if s[q] is not None else f"the {word} since the figures begin in {when(s.first)}"
    return best


# what a table is called where one publisher has several of them under a chart: end of the address, words
TABLE = {"EF-cpi-mi3.px/": "consumer prices", "EF-cpi-mi6.px/": "prices by group", "EF-NA-08AP02.px/": "shares of GDP by year", "EF-NA-08QP02.px/": "shares of GDP by quarter", "EF-NA-08QP04.px/": "growth by quarter",
         "nid=12&id=01001": "GDP by year", "nid=12&id=03001": "farming", "nid=12&id=04001": "industry and economic activity", "nid=12&id=06001": "retail trade", "nid=12&id=06002": "services", "nid=12&id=08001": "wages by month", "nid=12&id=08002": "wages by year",
         "99572748.xlsx": "survey by quarter", "99572743.xlsx": "survey by year", "YC_ENG.xlsx": "yield curve", "Yield%20Curves.xls": "yield curve before 2020", "11_Deposit_rates_eng.xlsx": "deposit rates", "12_Lending_rates_eng.xlsx": "loan rates",
         "13_Gov_securities_yield_eng.xlsx": "treasury bills"}


def sources(src):
    """src: [(publication, address)]. Armstat (consumer prices, prices by group): the publisher once, a link with a name for each of its tables."""
    by = {}
    for s, u in src:
        by.setdefault(s, []).append(u.replace("https://productica.org/", "{{root}}"))
    out = []
    for s, us in by.items():
        us = list(dict.fromkeys(us))
        if len(us) == 1:
            prev = next((o for o in reversed(list(by)[:len(out)])), "")
            a, _, b = s.rpartition(", ")
            if prev and s.startswith(prev + ", "):              # the publisher was just named: and its Monetary Policy Report, December 2026
                out[-1] += f' and its <a href="{E(us[0])}">{E(s[len(prev) + 2:])}</a>'
                out.append("")
            elif prev and a and prev.startswith(a + ", "):      # the same publication, another edition: and October 2026
                out[-1] += f' and <a href="{E(us[0])}">{E(b)}</a>'
                out.append("")
            else:
                out.append(f'<a href="{E(us[0])}">{E(s)}</a>')
        else:
            a = [f'<a href="{E(u)}">{next((w for k, w in TABLE.items() if u.endswith(k)), "") or stop(f"parts.TABLE has no name for {u}")}</a>' for u in us]
            out.append(f"{E(s)} ({', '.join(a)})")
    return "; ".join(o for o in out if o)


# ---------- the table of a section and its chart ----------
CHARTS, SOURCES, ROWS, FILE = {}, [], {}, {}     # charts of the page; every line of sources once; rows of the CSV files; section: name of its file
FREQ = {"A": "Annual", "Q": "Quarterly", "M": "Monthly"}
ICON = '<svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{}</svg>'
DOWN, INFO = ICON.format('<path d="M10 2.8v10M5.8 8.9l4.2 4.2 4.2-4.2M3.2 16.8h13.6"/>'), ICON.format('<circle cx="10" cy="10" r="7.6"/><path d="M10 9.2v4.6M10 6.1v.1"/>')


def slug(t):
    """A name as it stands in an address: armenia.js makes the same one."""
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def t0(p):
    return "Q:" + p.replace("-Q", "-") if "Q" in p else "M:" + p if "-" in p else "A:" + p


def ser(name, s, dec, c=""):
    """One line of a chart: its first period and its values, a gap where nothing is published."""
    p, vals = s.first, []
    while p <= s.last:
        v = s[p]
        vals.append(None if v is None else half(v, dec) if dec else int(half(v, 0)))
        p = nxt(p)
    return {"n": name, "t": t0(s.first), "v": vals, **({"c": c} if c else {})}


def used(s):
    """Where the figures of a series come from: [(publication, address)]."""
    return [(s.pub, u) for u in s.links] + ([(s.early.pub, u) for u in s.early.links] if s.early is not None and s.first <= s.early.last else [])


def source_line(ss, note=""):
    """The number of the line below a chart: who published the figures, then what a reader has to know about them."""
    t = f"Source: {sources(list(dict.fromkeys(x for s in ss for x in used(s))))}.{' ' + note if note else ''}"
    if t not in SOURCES:
        SOURCES.append(t)
    return SOURCES.index(t)


def rows_of(name, unit, s, own=False):
    """The lines of a CSV file for one series."""
    by = lambda y: f"{d.OWN} from {y.pub}" if own else y.pub
    return [(name, p, v, unit, by(s.of(p)), " ".join(s.of(p).links)) for p, v in s.v.items() if v is not None]


def chart(id_, views):
    """The chart of a section. Its menus, its switch, its slider and its two buttons are made by armenia.js, which draws it."""
    CHARTS[id_] = {"v": views}
    names = [slug(v["i"]) + v["f"] for v in views]
    if len(set(names)) < len(names):
        stop(f"chart {id_}: two views have the same name")
    return (f'<figure class="ae-c" data-c="{id_}" aria-label="{E(dict(SECTIONS + [REGION])[id_])}, chart"><div class="ae-bar"></div><div class="ae-hd"><p class="ae-u"></p></div>'
            f'<div class="ae-plot"><noscript><p>The chart needs JavaScript. All figures are in the files that can be downloaded here.</p></noscript></div><figcaption class="ae-src"></figcaption></figure>')


def table(id_, tabs, about, what="Indicator"):
    """The table of a section. tabs: [(key, name in the menu, column heads, rows)], rows: [(name, unit, cells, link to the chart)] or a string, the heading of a group.
    about: what the rows mean and where they come from, behind the round i."""
    title, out = dict(SECTIONS + [REGION])[id_], ""
    for k, (key, name, heads, rows) in enumerate(tabs):
        body = ""
        for r in rows:
            if isinstance(r, str):
                body += f'<tr class="g"><th scope="colgroup" colspan="{len(heads) + 1}"><span>{r}</span></th></tr>'
                continue
            nm, u, cells, to = r
            body += (f'<tr{f""" data-i="{to}\"""" if to else ""}><th scope="row"><span class="ae-rn">{E(nm)}{f" <small>({u})</small>" if u else ""}</span></th>'
                     + "".join(f'<td>{c or "&ndash;"}</td>' for c in cells) + "</tr>")
        out += (f'<div class="ae-t" data-f="{key}" data-n="{E(name)}" tabindex="0" role="region" aria-label="{E(title)}, {E(low(name))}"><table><colgroup><col class="a"></colgroup><thead><tr><th scope="col">{what}</th>'
                + "".join(f'<th scope="col">{h}</th>' for h in heads) + f"</tr></thead><tbody>{body}</tbody></table></div>")
    return (f'<div class="ae-dt" data-dt="{id_}"><div class="ae-dt-h"><h3>Data</h3><details class="ae-i"><summary aria-label="What the figures mean: {E(title)}">{INFO}</summary><div class="ae-i-p">{about}</div></details>'
            f'<div class="ae-dt-c"></div><a class="ae-ic" href="{URL}files/{FILE[id_]}.csv" download="productica-armenia-{FILE[id_]}.csv" aria-label="Download these figures as a CSV file: {E(title)}" title="Download CSV">{DOWN}</a></div>{out}</div>\n')


# ---------- page frame ----------
def toc():
    """The list of contents. It stays beside the page, marks the section that is being read and jumps to the one that is chosen (armenia.js)."""
    li = "".join(f'<li><a href="#{i}">{E(t)}</a></li>' for i, t in SECTIONS)
    mark = '<i class="ae-toc-w" aria-hidden="true"><svg width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3.5 9.6l3.6 3.6 7.4-8.4"/></svg></i>'
    return (f'<aside class="ae-toc-c"><nav class="ae-toc" aria-label="Contents of this page"><p class="ae-toc-h">Contents</p>'
            f'<button type="button" class="ae-toc-b" aria-expanded="false" aria-controls="ae-toc-l"><span>Contents</span></button>'
            f'<div class="ae-toc-l" id="ae-toc-l">{mark}<ul>{li}</ul><a class="ae-reg" href="#{REGION[0]}">{REGION[1]}</a></div></nav></aside>')


def section(id_, body, head=""):
    name = dict(SECTIONS + [REGION])[id_]
    return f'<section class="ae-s" id="{id_}" aria-labelledby="{id_}-h">{head or f"""<h2 id="{id_}-h">{E(name)}</h2>"""}\n{body}</section>\n'


def band(h1, text, act, crumb="Armenia\u2019s economy", up=""):
    return ('<section class="ph ph-plain ae-ph">\n<div class="in">\n<div><nav class="crumb" aria-label="Breadcrumb"><a href="{{root}}">Home</a> <span aria-hidden="true">\u203a</span> <a href="{{root}}data/">Data</a> <span aria-hidden="true">\u203a</span> '
            f'{up}<span aria-current="page">{crumb}</span></nav>\n<h1>{h1}</h1>\n<p class="intro">{text}</p></div>\n{act}</div>\n</section>\n')


def write(here, title, desc, body):
    """One page: head comment for web/build.py, the body, the numbers of its charts, the two files of the section."""
    if len(desc) > 165:
        stop(f"{here or 'the page'}: the description for Google has {len(desc)} characters, 165 is the most")
    path = os.path.join(OUT, here, "index.html")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    js = json.dumps({"c": CHARTS, "s": SOURCES}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    # a number and its unit stay on one line
    body = re.sub(r"<p\b.*?</p>", lambda m: re.sub(r"(?<=\d)(% of GDP| billion| million| points| drams)", lambda u: u[1].replace(" ", "&nbsp;"), m[0]), body, flags=re.S)
    page = (f"<!-- title: {title}\ndescription: {desc}\ncss: tool -->\n" + '<link rel="stylesheet" href="{{root}}assets/armenia/armenia.css">\n' + body
            + f'\n<script type="application/json" id="ae-d">{js}</script>\n' + '<script src="{{root}}assets/armenia/armenia.js" defer></script>\n')
    open(path, "w", encoding="utf-8").write(page)
    CHARTS.clear()


def files():
    """The CSV file behind every section."""
    os.makedirs(FILES, exist_ok=True)
    for f in os.listdir(FILES):
        os.remove(os.path.join(FILES, f))
    for name, rows in ROWS.items():
        seen = {}
        for r in rows:
            v = round(r[2], 4)
            k, v = r[:2] + r[3:5], int(v) if v == int(v) else v
            if seen.setdefault(k, (v, r[5]))[0] != v:
                stop(f"{name}.csv: two numbers for {k}: {seen[k][0]} and {v}")
        with open(os.path.join(FILES, name + ".csv"), "w", encoding="utf-8-sig", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["indicator", "period", "value", "unit", "published by", "source"])
            w.writerows([*k[:2], v, *k[2:], u] for k, (v, u) in seen.items())
