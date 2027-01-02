"""Typeset the Armenia complexity report: numbers from data/complexity, words from body.html, PDF through Chrome.

  python3 complexity/report.py          writes web/pages/reports/armenia-product-complexity-2026.pdf
Needs: pip install playwright pandas, and Google Chrome.
"""
import json, os, pathlib, re
import pandas as pd
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / "data/complexity"
HERE = pathlib.Path(__file__).resolve().parent
TEXT, PDF = HERE / "body.html", ROOT / "web/pages/reports/armenia-product-complexity-2026.pdf"
F = json.load(open(D / "facts.json"))
R = pd.read_csv(D / "ranks.csv"); T = pd.read_csv(D / "rank_periods.csv").set_index("iso3"); G = pd.read_csv(D / "armenia_goods.csv").set_index("year")
INK, VIOLET, ICE, LINE = "#161616", "#8A2BE2", "#F4F6FC", "#D5D9E6"

def tx(x, y, s, a="start", w=400, size=8.6, fill=INK):
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{a}" font-weight="{w}" font-size="{size}" fill="{fill}">{s}</text>'

def fig_rank():
    W, H, L, B, TOP = 505, 165, 26, 16, 6
    X = lambda y: L + 6 + (y - 1996) / 28 * (W - L - 78); Y = lambda r: TOP + (r - 1) / 129 * (H - TOP - B)
    o = []
    for r in (1, 25, 50, 75, 100, 125):
        o.append(f'<line x1="{L}" x2="{X(2024):.1f}" y1="{Y(r):.1f}" y2="{Y(r):.1f}" stroke="{LINE}" stroke-width=".7"/>' + tx(L - 6, Y(r) + 3, r, "end"))
    for y in range(1996, 2025, 4): o.append(tx(X(y), H - 3, y, "middle"))
    for iso, name, col, w in (("EST", "Estonia", "#C97F00", 1.5), ("AZE", "Azerbaijan", "#7C7C86", 1.5), ("GEO", "Georgia", INK, 1.5), ("ARM", "Armenia", VIOLET, 2.8)):
        q = R[R.iso3 == iso].sort_values("year")
        o.append(f'<polyline fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round" points="' + " ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in zip(q.year, q["rank"])) + '"/>')
        last = int(q["rank"].iloc[-1]); o.append(f'<circle cx="{X(2024):.1f}" cy="{Y(last):.1f}" r="{3.4 if iso == "ARM" else 2.4}" fill="{col}"/>')
        o.append(tx(X(2024) + 8, Y(last) + 3, f"{name} {last}", w=700 if iso == "ARM" else 400, size=9))
    for y in (1997, 2016): v = F["armenia_rank"][str(y)]; o.append(tx(X(y), Y(v) + (-6 if y == 1997 else 13), f"{v} in {y}", "middle", 700, 9))
    return f'<svg viewBox="0 0 {W} {H}">{"".join(o)}</svg>'

NAMES = {"7108": "Gold", "7113": "Jewellery", "8525": "Phones and similar equipment", "2603": "Copper ore", "7106": "Silver", "7102": "Diamonds", "7110": "Platinum", "2402": "Cigarettes and cigars", "2208": "Spirits", "8528": "Televisions and monitors"}
def fig_exports():
    q = F["exports_2024"]["top"]; W, L, rh = 505, 135, 13; H = rh * len(q) + 2; o = []
    for i, (k, (_, _, v, cx)) in enumerate(q.items()):
        y = i * rh + 2; w = max(1.5, v / 43 * (W - L - 30))
        o.append(tx(0, y + 9, NAMES[k]) + f'<rect x="{L}" y="{y}" width="{w:.1f}" height="9.5" fill="{VIOLET if cx else "#B9BAC4"}"/>' + tx(L + w + 5, y + 9, f"{v:.0f}", w=700))
    return f'<svg viewBox="0 0 {W} {H}">{"".join(o)}</svg>'

# Plain names for the goods of Tables 1, 3 and 4; the key is the four-digit product code
SAY = {"8525": "Phones and similar", "7110": "Platinum", "8528": "Televisions, monitors", "7607": "Aluminium foil", "9021": "Orthopaedic aids", "8509": "Home appliances", "8518": "Headphones", "8450": "Washing machines", "9001": "Spectacle lenses", "2206": "Fermented drinks", "9003": "Spectacle frames", "7115": "Precious metal goods", "9609": "Pencils and crayons", "9603": "Brooms and brushes", "9004": "Glasses", "8520": "Sound recorders", "8451": "Fabric machines", "3306": "Dental care products", "8436": "Poultry equipment", "1601": "Sausages", "8112": "Rare metals", "6909": "Technical ceramics", "4014": "Rubber hygiene goods", "8605": "Railway coaches", "8454": "Casting machines", "8510": "Electric shavers", "8519": "Sound players", "8311": "Welding wire", "8459": "Drilling machines", "8447": "Knitting machines", "6912": "Ceramic tableware", "4303": "Fur clothing", "7017": "Laboratory glassware", "9106": "Time recorders", "3702": "Photographic film", "8442": "Printing machinery", "8410": "Water turbines", "4006": "Raw rubber rods", "4304": "Artificial fur", "9110": "Clock movements", "5005": "Silk waste yarn", "9204": "Accordions",
 "4002": "Synthetic rubber", "8504": "transformers", "8501": "electric motors", "8458": "lathes", "7202": "ferroalloys", "9406": "Prefabricated buildings", "8446": "looms", "7304": "seamless steel pipes", "8462": "metal presses", "8502": "generating sets", "7207": "semi-finished steel", "8413": "pumps", "8477": "rubber and plastics machines", "7305": "large steel pipes", "7228": "alloy steel bars", "8460": "grinding machines", "8537": "switchboards", "9005": "binoculars", "7213": "hot-rolled steel bars", "8461": "metal planing machines", "8468": "soldering machines", "8453": "leather machines", "8427": "fork-lift trucks", "9101": "precious metal watches", "8526": "radar", "8480": "casting moulds", "7216": "steel angles", "2815": "caustic soda", "7215": "other steel bars", "7302": "railway track material", "8456": "laser cutting machines", "7211": "narrow steel strip", "2825": "metal oxides", "9209": "musical instrument parts", "2918": "organic acids", "7224": "alloy steel ingots", "8445": "spinning machines", "7407": "copper bars", "5403": "artificial yarn", "2929": "chemicals for plastic foam", "8108": "titanium", "7226": "alloy steel strip", "7222": "stainless steel bars", "8434": "dairy machines", "8102": "molybdenum", "8205": "hand tools", "8432": "ploughs and other soil machines", "7315": "steel chain",
 "9028": "Gas, water, electricity meters", "8212": "Razors", "4301": "Raw furs", "0705": "Lettuce and chicory", "8606": "Railway wagons", "5703": "Tufted carpets", "2818": "Aluminium oxide", "4302": "Tanned furs", "2209": "Vinegar", "5515": "Synthetic fibre fabrics", "2205": "Vermouth and flavoured wine"}
amount = lambda v: f"{v:,.0f}" if v >= 99.5 else f"{v:.1f}"
def goods24(shown=8):
    """Set as the tables of IMF country reports: one list, a heading for each group, a line for the rest and a total. The rest is named in the note."""
    q = F["complex_2024"]; own = [k for k in q if not q[k][3]]; also = [k for k in q if q[k][3]]; rest = also[shown:]
    add = lambda ks: [sum(q[k][i] for k in ks) for i in (1, 2)]
    row = lambda name, x, m, c="": f'<tr{c}><th>{name}</th><td>{amount(x)}</td><td>{amount(m)}</td><td>{m / x * 100:.0f}</td></tr>'
    head = lambda s: f'<tr class="grp"><th colspan="4">{s}</th></tr>'
    o = head("Goods that Armenia imports little (6)") + "".join(row(SAY[k], *q[k][1:3]) for k in own)
    o += head("Goods that Armenia also imports in large amounts") + "".join(row(SAY[k] + (" 1/" if k == "8528" else ""), *q[k][1:3]) for k in also[:shown]) + row(f"Other goods ({len(rest)})", *add(rest))
    o += row(f"Total ({len(q)} goods)", *add(q), ' class="sum"')
    assert q[rest[0]][1] < 10 and len(own) + shown + len(rest) == len(q)
    t = f'<table class="imf in"><thead><tr><th></th><th>Exports</th><th>Imports</th><th>Imports as a percent<br>of exports</th></tr></thead><tbody>{o}</tbody></table>'
    return t
KIND = {"Machine tools and machines": "8459 8458 8446 8462 8413 8477 8460 8447 8461 8468 8453 8454 8451 8427 8480 8456 8445 8434 8432", "Electrical goods and instruments": "8504 8501 8502 8537 9005 9101 8526 9209", "Metals and metal goods": "7202 7304 7207 7305 7228 7607 7213 7110 7216 7215 7302 7211 7224 7407 8108 7226 7222 8102 8205 7315", "Chemicals and other": "4002 2815 2825 2918 2929 9406 8605 5403"}
def goods97():
    q = F["complex_1997"]; now = F["complex_2024"]; o = []
    assert sorted(" ".join(KIND.values()).split()) == sorted(q), "every good of 1997 has one industry"
    for h, ks in KIND.items():
        e = sum(q[k][1] for k in ks.split()); m = len(ks.split())
        ks = sorted(ks.split(), key=lambda k: -q[k][1]); w = [SAY[k][0].lower() + SAY[k][1:] for k in ks]; w[0] = w[0][0].upper() + w[0][1:]
        o.append(f"<tr><th>{h}</th><td>" + ", ".join(f'<b>{n}</b>' if k in now else n for k, n in zip(ks, w)) + f"</td><td>{m}</td><td>{e:.1f}</td></tr>")
    o.append(f'<tr class="sum"><th>Total</th><td></td><td>{len(q)}</td><td>{sum(v[1] for v in q.values()):.1f}</td></tr>')
    return f'<table class="imf g97"><thead><tr><th>Industry</th><th>Goods, largest export first</th><th>Number</th><th>Exports</th></tr></thead><tbody>{"".join(o)}</tbody></table>'
def next_goods():
    o = "".join(f"<tr><th>{SAY[k]}</th><td>{v[3]:.1f}</td><td>{v[6]:.1f}</td><td>{v[4]}</td><td>{v[1]:.2f}</td></tr>" for k, v in NG["goods"].items())
    return f'<table class="imf"><thead><tr><th></th><th>World<br>trade</th><th>Demand<br>growth</th><th>Rivals</th><th>Armenia’s<br>exports</th></tr><tr class="unit"><th></th><th>(Billions of<br>US dollars)</th><th>(Percent)</th><th>(Number)</th><th>(Millions of<br>US dollars)</th></tr></thead><tbody>{o}</tbody></table>'
def imf(head, rows, cls=""):
    return f'<table class="imf {cls}"><thead><tr>' + "".join(f"<th>{x}</th>" for x in head) + "</tr></thead><tbody>" + "".join(f'<tr{" class=grp" if len(w) == 1 else ""}><th>{w[0]}</th>' + "".join(f"<td>{x}</td>" for x in w[1:]) + "</tr>" for w in rows) + "</tbody></table>"
def indicators():
    """Table 1: the indicators as rows and the years as columns."""
    ys = ["1997", "2008", "2016", "2022", "2023", "2024"]; C = F["climbers"]["ARM"]; g = F["goods"]
    return imf([""] + ys, [["Rank in the Economic Complexity Index (1 = most complex)"] + [F["armenia_rank"][y] for y in ys], ["Goods exports (millions of US dollars)"] + [f"{g[y]['exports_musd']:,.0f}" for y in ys],
                           ["Goods in which Armenia does well (number)"] + [int(g[y]["specialised_goods"]) for y in ys], ["Of which: complex goods (number)"] + [C["complex_goods"][y] for y in ys], ["Complex goods in exports (percent)"] + [f"{F['complex_share'][y]:.0f}" for y in ys],
                           ["Gold in exports (percent)"] + [f"{100 * g[y]['gold_musd'] / g[y]['exports_musd']:.0f}" for y in ys]], "yrs")
def ranks_table():
    """Table 2: three groups of countries, Armenia first."""
    o = []; ks = ["1996-2002", "2003-2009", "2010-2014", "2015-2019"]
    for h, isos in (("", ["ARM"]), ("Neighbours and Russia", ["TUR", "GEO", "RUS", "IRN", "AZE"]), ("Baltic countries", ["EST", "LTU", "LVA"]), ("Other countries that climbed", ["VNM", "TUN", "CRI"])):
        if h: o.append([h])
        for i in isos: d = int(T.loc[i, "1996-2002"] - T.loc[i, "2024"]); o.append([T.loc[i, "country"].replace("Turkiye", "Türkiye")] + [f"{T.loc[i, k]:.0f}" for k in ks + ["2024"]] + [f"{d:+d}"])
    return imf([""] + ks + ["2024", "Change"], o, "in rk")
def climb_table():
    C = F["climbers"]; n = lambda i, y: C[i]["complex_goods"][y]; h = lambda i, y: f"{C[i]['complex_share'][y]:.0f}"
    say = {"LTU": ("Lithuania", "Scientists of Soviet institutes who sold abroad early", "Laboratory reagents, lasers"), "CRI": ("Costa Rica", "An agency that prepared workers and sites for chosen investors", "Medical devices, for a time chips"),
           "TUN": ("Tunisia", "Tax relief for exporters, grants for machines", "Car and aircraft parts, meters"), "VNM": ("Vietnam", "One very large investor with long tax relief", "Phones, electronics")}
    rows = "".join(f'<tr><th>{a}</th><td>{T.loc[i, "1996-2002"]:.0f}</td><td>{T.loc[i, "2024"]:.0f}</td><td>{h(i, "1997")}</td><td>{h(i, "2024")}</td><td class="w">{b}</td><td class="w">{d}</td></tr>' for i, (a, b, d) in say.items())
    arm = f'<tr><th>Armenia</th><td>{T.loc["ARM", "1996-2002"]:.0f}</td><td>{T.loc["ARM", "2024"]:.0f}</td><td>{h("ARM", "1997")}</td><td>{h("ARM", "2024")}</td><td class="w"></td><td class="w"></td></tr>'
    return f'<table class="imf clm"><thead><tr class="top"><th></th><th colspan="2">Rank</th><th colspan="2">Complex goods in<br>exports (percent)</th><th class="w"></th><th class="w"></th></tr><tr><th></th><th>1996-2002</th><th>2024</th><th>1997</th><th>2024</th><th class="w">What started the climb</th><th class="w">Main new goods</th></tr></thead><tbody>{rows}{arm}</tbody></table>'
def steps():
    q = [("1. Count Armenian goods and resold goods separately in export statistics", "Armenia’s own test: 36 of 42 complex goods are also imported", "Support for goods that only pass through"),
         ("2. Give Enterprise Armenia a short list of industries, and let it approach firms by name, for example makers of meters", "Costa Rica: one agency and one minister dealt with Intel", "Relying on one investor, who may leave"),
         ("3. Train workers together with the investor before the plant opens", "Costa Rica: a one-year certificate open to any employer", "Courses that serve one firm only"),
         ("4. Share the cost of new machines with small firms, and prepare them to supply foreign plants", "Tunisia: grants with a share paid by the firm. Vietnam: experts sent to suppliers", "Tax relief without an end date, and plants without local suppliers"),
         ("5. Found an institute that turns research into products, and venture funds that pay for the first steps", "Lithuania: scientists founded firms and found buyers abroad", "Waiting: in Lithuania it took more than ten years"),
         ("6. Raise the minimum pay of teachers, and open ARMATH engineering laboratories in more schools", "Lithuania: most laser workers come from one faculty", "Equipment without teachers"),
         ("7. Let every industry, and not only high-tech firms, deduct twice its researchers’ pay{c18}. Turn dominant firms into open joint-stock companies, and adopt one national plan for innovation", "Dissertation: firms without rivals have little reason to innovate", "A plan for science alone, such as the programme of 2026{c20}")]
    return '<table class="imf stp"><thead><tr><th>Step</th><th>Experience behind it</th><th>What to avoid</th></tr></thead><tbody>' + "".join("<tr>" + "".join(f"<td>{x.replace('{c18}', c(18)).replace('{c20}', c(20))}</td>" for x in w) + "</tr>" for w in q) + "</tbody></table>"
def fig_climb():
    W, H, L, B, TOP = 505, 150, 26, 16, 6; X = lambda y: L + 6 + (y - 1996) / 28 * (W - L - 78); Y = lambda r: TOP + (r - 1) / 109 * (H - TOP - B); o = []
    for r in (1, 25, 50, 75, 100): o.append(f'<line x1="{L}" x2="{X(2024):.1f}" y1="{Y(r):.1f}" y2="{Y(r):.1f}" stroke="{LINE}" stroke-width=".7"/>' + tx(L - 6, Y(r) + 3, r, "end"))
    for y in range(1996, 2025, 4): o.append(tx(X(y), H - 3, y, "middle"))
    for iso, name, col, w, dy in (("LTU", "Lithuania", "#C97F00", 1.7, -4), ("VNM", "Vietnam", INK, 1.7, -9), ("TUN", "Tunisia", "#7C7C86", 1.7, 9.5), ("CRI", "Costa Rica", "#1E7A6D", 1.7, 3), ("ARM", "Armenia", VIOLET, 2.8, 0)):
        q = R[R.iso3 == iso].sort_values("year"); v = int(q["rank"].iloc[-1])
        o.append(f'<polyline fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round" points="' + " ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in zip(q.year, q["rank"])) + f'"/><circle cx="{X(2024):.1f}" cy="{Y(v):.1f}" r="2.4" fill="{col}"/>' + tx(X(2024) + 8, Y(v) + 3 + dy, f"{name} {v}", w=700 if iso == "ARM" else 400, size=9))
    return f'<svg viewBox="0 0 {W} {H}">{"".join(o)}</svg>'
def all24():
    """Annex: every complex good of 2024, in two halves side by side under the same headings."""
    q = F["complex_2024"]; ks = list(q); h = len(ks) // 2; cell = lambda k: f"<th>{SAY[k]}{'' if q[k][3] else ' 1/'}</th><td>{q[k][1]:,.1f}</td><td>{q[k][2]:,.1f}</td>"
    o = "".join(f'<tr>{cell(ks[i])}<td class="gap"></td>{cell(ks[i + h])}</tr>' for i in range(h)); hd = "<th></th><th>Exports</th><th>Imports</th>"
    return f'<table class="imf pair"><thead><tr>{hd}<th class="gap"></th>{hd}</tr></thead><tbody>{o}</tbody></table>'
def fig_story():
    W, H, L, B, TOP = 520, 106, 24, 15, 6; X = lambda y: L + (y - 1996) / 28 * (W - L - 8); Y = lambda v: TOP + (1 - v / 125) * (H - TOP - B); o = []
    for v in (0, 25, 50, 75, 100, 125): o.append(f'<line x1="{L}" x2="{W - 8}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{LINE}" stroke-width=".7"/>' + tx(L - 5, Y(v) + 3, v, "end"))
    for y in (1996, 2003, 2010, 2017, 2024): o.append(tx(X(y) + (8 if y == 2024 else 0), H - 3, y, "end" if y == 2024 else "middle"))
    for k, col, w in (("4002", INK, 1.8), ("7607", VIOLET, 2.6)): o.append(f'<polyline fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round" points="' + " ".join(f"{X(int(y)):.1f},{Y(v):.1f}" for y, v in FR[k].items()) + '"/>')
    o.append(f'<line x1="{X(2006):.1f}" x2="{X(2006):.1f}" y1="{Y(108):.1f}" y2="{Y(0):.1f}" stroke="{INK}" stroke-width=".8" stroke-dasharray="2 2"/>' + tx(X(2006) - 3, Y(108) + 6, "Foil plant reopens", "end") + tx(X(2006) - 3, Y(108) + 15, "in 2006", "end"))
    o.append(tx(X(2015), Y(52), "Aluminium foil", "middle", 700, 9) + tx(X(2017.4), Y(9), "Synthetic rubber", "middle", 700, 9))
    return f'<svg viewBox="0 0 {W} {H}">{"".join(o)}</svg>'

r, g, t = F["armenia_rank"], F["goods"], F["rank_tests"]
P = T.loc["ARM"]; a24, a97, a21 = g["2024"], g["1997"], g["2021"]; ct = F["comtrade"]; ex = F["examples"]
cust = [v for k, v in t.items() if "customs" in k]; tests = [v for k, v in t.items() if k != "no test" and "customs" not in k]; lo24, hi24 = min(v["2024"] for v in tests), max(v["2024"] for v in tests); lo21, hi21 = min(v["2021"] for v in tests), max(v["2021"] for v in tests)
cg = [v["2021"] - v["2024"] for v in cust]; O, W2 = F["own_2024"], F["also_imported_share_2024"]
N = dict(cg0=min(cg), cg1=max(cg), clo24=min(v["2024"] for v in cust), chi24=max(v["2024"] for v in cust), two=round(W2["Armenia"] * 100), twom=round(W2["median"] * 100), mon=O["monitors_musd"], ownx=O["exports_musd"], ownc=O["goods_with_customs_records"],
         rank=r["2024"], n=F["countries_2024"], r21=r["2021"], p1=int(P["1996-2002"]), p4=int(P["2015-2019"]), fall=int(F["fall_places"]), fn=F["fall_countries"],
         own24=int(a24["complex_own"]), imp24=int(a24["complex_also_imported"]), all24=int(a24["complex_own"] + a24["complex_also_imported"]), own97=int(a97["complex_own"]), own21=int(a21["complex_own"]), all21=int(a21["complex_own"] + a21["complex_also_imported"]),
         new=F["new_2024"]["new"], newimp=F["new_2024"]["new_also_imported"], lo24=lo24, hi24=hi24, lo21=lo21, hi21=hi21, base=t["no test"]["2024"], base21=t["no test"]["2021"],
         rub=ex["4002"]["1997"][1], rubr=round(ex["4002"]["1997"][3]), rub24=ex["4002"]["2024"][1] * 1000, cop97=ex["2603"]["1997"][1], cop24=round(ex["2603"]["2024"][1]),
         ph=round(ex["8525"]["2024"][1]), phm=round(ex["8525"]["2024"][2]), ph21=ex["8525"]["2021"][1])
n_also = sum(v[3] for v in F["complex_2024"].values()); n_own = len(F["complex_2024"]) - n_also
NG, FR = F["next_goods"], F["foil_and_rubber"]
L97, TOP = F["goods_1997"], F["fall_among_top"]; rk = lambda iso, y: int(R[(R.iso3 == iso) & (R.year == y)]["rank"].iloc[0]); med = lambda iso, k: f"{T.loc[iso, k]:.0f}"
assert list(TOP["largest"])[0] == "Armenia" and TOP["countries"] == 40 and TOP["largest"]["Armenia"] == N["fall"] and F["fall_1997_2016"]["larger"] == ["Libya"] and (rk("DNK", 1997), rk("ARM", 1997), rk("DOM", 2016), rk("ARM", 2016), rk("KAZ", 2016)) == (22, 23, 80, 81, 82)
assert med("DJI", "1996-2002") == "43" and L97["all_complex"] == N["own97"] + int(a97["complex_also_imported"])
X24, CS = F["exports_2024"]["top"], F["complex_share"]
assert all(r[str(y)] >= r["2023"] for y in range(2008, 2023)) and r["2007"] < r["2023"] and max(r.values()) == r["2016"] and min(r.values()) == r["1997"]
assert 0.72 < CS["2024"] * X24["7108"][1] / X24["7108"][2] / (CS["2023"] * g["2023"]["exports_musd"] / 100) < 0.77
assert 2.7 < g["2024"]["gold_musd"] / g["2023"]["gold_musd"] < 3
assert len(NG["goods"]) == 11 and len(NG["stricter_or_looser"]["nearest fifth"]) == 7 and sum(k in F["complex_2024"] for k in F["complex_1997"]) == 7 and sum(not v[3] for v in X24.values()) == 7
assert N["ownc"] == 6 and (rk("BIH", 2024), rk("TUN", 2024)) == (45, 47) and list(NG["goods"])[0] == "9028" and 0 < NG["goods"]["8212"][6] < .5
assert (n_own, n_also) == (6, 36) and F["plain_shares_2024"]["also_on_the_list"] == F["plain_shares_2024"]["complex_strong"] and len(NG["stricter_or_looser"]["at most 15 rivals"]) == 5
assert max(F["complex_1997"], key=lambda k: F["complex_1997"][k][1]) == "4002" and FR["7607"]["2007"] > max(v for y, v in FR["7607"].items() if int(y) < 2007), "what the text says of rubber and foil"
assert sum(v[3] for k, v in F["complex_2024"].items() if k not in F["complex_1997"]) > 25, "most newer goods are also imported"
assert all((F["scores_2024"][k] > 0) == up for k, up in (("8458", 1), ("8501", 1), ("0705", 1), ("7408", 0), ("2603", 0), ("7108", 0)))
assert F["fall_rank"] == 6 and N["rank"] == F["rank_hs12_2024"]
CL = F["climbers"]; share = lambda i: f"{CL[i]['complex_share']['2024']:.0f}"
def good(i, k, y): v = CL[i]["goods"][k][str(y)]; return f"{v:,.0f}" if v >= 10 else f"{v:.1f}"
bn = lambda i, k, y: f"{CL[i]['goods'][k][str(y)] / 1000:.1f}"
rk0 = lambda i: int(med(i, "1996-2002")) - rk(i, 2024)
c = lambda *n: '<sup>' + ",".join(map(str, n)) + '</sup>'

# Fills the pages in order. Text runs on over a page break, a figure that does not fit goes to the top of the next page and the text goes on before it.
PAGINATE = """() => {
  const main = document.querySelector('main'), todo = [...main.children], LIM = 12 * 3.78; let page, n = 0, held = [];
  const over = () => { const e = page.lastElementChild; return e && e.getBoundingClientRect().bottom > page.getBoundingClientRect().bottom - LIM - 2 * 3.78 };
  const open = () => { page = document.createElement('div'); page.className = 'page' + (n ? '' : ' first'); n++; document.body.append(page); const h = held; held = []; h.forEach(f => page.append(f)); };
  const head = e => e && /^H[23]$/.test(e.tagName);
  const next = () => { const tail = []; while (head(page.lastElementChild)) { tail.unshift(page.lastElementChild); page.lastElementChild.remove() } open(); tail.forEach(t => page.append(t)) };
  open();
  while (todo.length) {
    const b = todo.shift();
    if (b.classList.contains('newpage') || (b.tagName == 'H2' && held.length)) next();
    page.append(b); if (!over()) continue;
    if (b.matches('.cols, ol.refs')) {
      const rest = b.cloneNode(false); while (over() && b.children.length) rest.prepend(b.lastElementChild);
      if (b.matches('ol')) rest.start = (b.start || 1) + b.children.length;
      if (!b.children.length) b.remove();
      if (rest.children.length == 1 && b.children.length > 2 && !b.matches('ol')) rest.prepend(b.lastElementChild);
      next(); todo.unshift(rest);
    } else if (b.matches('figure')) { b.remove(); held.push(b); if (head(page.lastElementChild)) { next() } }
    else { b.remove(); next(); todo.unshift(b) }
  }
  if (held.length) open();
  main.remove();
  document.querySelectorAll('.page').forEach((p, i) => { const s = document.createElement('b'); s.className = 'no'; s.textContent = i + 1; p.append(s) });
}"""
REFS = (HERE / "sources.html").read_text()
BODY = eval("f\'\'\'" + TEXT.read_text() + "\'\'\'")
# Sources are numbered in the order in which the text first cites them; a source that nothing cites is left out
li = re.findall(r"<li>.*?</li>", REFS, re.S); main_, tail = BODY.split(REFS); order = []
for m in re.findall(r"<sup>([\d,]+)</sup>", main_): order += [int(k) for k in m.split(",") if int(k) not in order]
main_ = re.sub(r"<sup>([\d,]+)</sup>", lambda m: "<sup>" + ",".join(map(str, sorted(order.index(int(k)) + 1 for k in m[1].split(",")))) + "</sup>", main_)
assert max(order) <= len(li); print("sources cited:", len(order), "left out:", sorted(set(range(1, len(li) + 1)) - set(order)))
BODY = main_ + REFS.replace("\n".join(li), "\n".join(li[k - 1] for k in order)) + tail
assert all(li[k - 1] in BODY for k in order) and BODY.count("<li>") == main_.count("<li>") + len(order)
fonts = (ROOT / "web/assets/fonts").as_uri()
CSS = f"""
@font-face{{font-family:N;font-weight:400 600;src:url({fonts}/newsreader-display-latin.woff2)}}@font-face{{font-family:I;font-weight:100 900;src:url({fonts}/inter-latin-wght-normal.woff2)}}
@page{{size:A4;margin:0}}.page{{position:relative;width:210mm;height:296.8mm;padding:14mm 16mm 12mm;overflow:hidden;break-after:page}}.page:last-child{{break-after:auto}}.first{{padding-top:0}}.no{{position:absolute;right:16mm;bottom:7mm;font:400 8.6pt I}}
*{{box-sizing:border-box}}body{{margin:0;font:10pt/1.46 I;color:{INK};-webkit-print-color-adjust:exact}}
h1,h2{{font-family:N;font-weight:500;margin:0;break-after:avoid}}h2{{font-size:18pt;line-height:1.15;margin:0 0 2.4mm}}h3{{font:700 10pt/1.35 I;margin:0 0 .8mm}}p{{margin:0 0 2.1mm}}.nw{{white-space:nowrap}}sup{{font-size:6.6pt;line-height:0;margin-left:.3mm}}
section{{margin-bottom:5mm}}h2{{padding-top:3mm}}.page>h2:first-child{{padding-top:0}}h3{{padding-top:1.5mm}}.cols+figure,.split{{margin-top:3.5mm}}.split{{margin-bottom:4mm}}.cols{{margin-bottom:1mm}}figure+.cols{{margin-top:3.5mm}}.cols+ul{{margin-top:2mm}}.brief{{margin-bottom:6mm}}.brief p{{font-size:11pt}}figcaption,.src{{line-height:1.35}}figcaption{{font-size:9.35pt}}.imf .gap{{width:7mm;min-width:7mm}}.pair tbody th:nth-child(5){{padding-left:0}}.pair tbody td,.pair tbody th{{padding-top:.25mm;padding-bottom:.25mm}}.cols{{columns:2;column-gap:7mm}}.cols p{{orphans:2;widows:2}}
header{{position:relative;margin:0 -16mm 5mm;padding:9mm 16mm 6mm;background:{INK};color:#fff;height:70mm;overflow:hidden}}header .art{{position:absolute;right:-22mm;top:0;height:100%;width:auto}}header>*:not(.art){{position:relative}}
header h1{{font-size:26pt;line-height:1.08;width:118mm;margin:6mm 0 3mm}}header p{{font-size:11pt;line-height:1.35;width:104mm;margin:0 0 2mm}}header p.date{{font-size:9.35pt;margin:0}}
.logo{{display:flex;gap:3mm;align-items:center}}.logo svg{{width:10mm}}.logo b{{display:block;font:500 14pt/1 N}}.logo span{{font-size:8.6pt}}
ul{{margin:0;padding:0;list-style:none}}li{{margin:0 0 1.5mm}}.key ul{{columns:2;column-gap:7mm}}.key li{{break-inside:avoid;margin-bottom:2.2mm}}
figure{{margin:0 0 3.6mm;break-inside:avoid}}figcaption{{margin-bottom:1.4mm;line-height:1.35}}svg{{display:block;width:100%;font-family:I}}.src{{font-size:8.4pt;margin:1mm 0 0}}
.lg{{display:inline-block;margin-left:2mm}}.lg i{{display:inline-block;width:2.8mm;height:2.8mm;margin:0 1.2mm 0 2.5mm;vertical-align:-.3mm}}.lg i.o{{border-radius:50%}}
.split{{display:grid;grid-template-columns:1.12fr 1fr;gap:7mm}}.two{{grid-template-columns:1fr 1fr}}.two figure .lg{{display:block;margin:.8mm 0 0 -2.5mm}}
table{{border-collapse:collapse;width:100%;font-size:8.4pt;line-height:1.2;font-variant-numeric:tabular-nums}}td{{text-align:right;padding:.33mm 1.3mm}}th{{font-weight:400;text-align:left;padding:.33mm 0;white-space:nowrap}}thead th{{text-align:right;padding:.6mm 1.3mm .9mm;border-bottom:.3mm solid {INK};vertical-align:bottom}}thead th:first-child{{text-align:left;padding-left:0}}.me *{{font-weight:700;background:#E9DAFB}}.t1{{font-size:9pt}}.t1 td,.t1 th{{padding:.4mm 1.3mm;border-bottom:.2mm solid {LINE}}}.grp th{{font-weight:700;padding-top:1.6mm}}
.v{{color:{VIOLET}}}.split.wide{{grid-template-columns:1fr 1.12fr;gap:5mm}}.split figure:last-child{{margin-bottom:0}}.story .split{{margin:0}}.story figure{{margin-bottom:2mm}}.imf{{font-size:9pt;line-height:1.25;border-top:.35mm solid {INK};border-bottom:.35mm solid {INK}}}.imf th,.imf td{{padding:.42mm 1.3mm}}.imf th:first-child{{padding-left:0}}.imf thead th{{border:0;padding:.8mm 1.3mm;font-weight:600}}.imf thead tr:last-child th{{border-bottom:.2mm solid {INK}}}.imf .unit th{{font-weight:400;font-size:8.4pt;padding-top:0}}.imf tbody tr:first-child>*{{padding-top:1.2mm}}.imf tbody tr:last-child>*{{padding-bottom:1mm}}.imf .grp th{{font-weight:700;padding-top:1.4mm}}.imf.in tr:not(.grp):not(.sum)>th:first-child{{padding-left:4mm}}.imf .sum>*{{font-weight:700;padding-top:1.2mm}}.imf.in td,.imf.in thead th:not(:first-child){{width:31mm}}
.g97 tbody th{{white-space:normal;width:33mm;vertical-align:top}}.g97 td{{vertical-align:top}}.g97 td:nth-child(2),.g97 thead th:nth-child(2){{text-align:left;line-height:1.35}}.g97 tbody tr:not(.sum)>*{{padding-bottom:1mm}}
.fine p{{margin-bottom:2mm}}.lg.top{{display:block;margin:0 0 1.2mm -2.5mm;font-size:9pt}}.yrs td,.rk td{{width:17mm}}.clm th,.clm td{{vertical-align:top}}.clm .w,.stp td,.stp th{{text-align:left;white-space:normal}}.clm td.w{{padding-left:4mm}}.clm thead th.w{{padding-left:4mm}}.imf.clm thead .top th{{border:0;text-align:center}}.stp td{{vertical-align:top;padding:.9mm 3mm .9mm 0;line-height:1.32;width:33%}}.stp td:first-child{{width:42%}}.stp thead th{{padding-left:0}}h3{{break-after:avoid}}ol.refs{{margin:0 0 2mm;padding-left:5mm;columns:2;column-gap:9mm;font-size:8.6pt;line-height:1.24}}.refs li{{margin:0 0 .4mm;break-inside:avoid}}footer{{font-size:9pt}}.last li{{margin-bottom:.9mm}}ul.do{{list-style:disc;padding-left:4.5mm}}.do li{{margin-bottom:1.3mm}}.do li::marker{{color:{VIOLET}}}
"""
BODY = re.sub(r"(?<![\d>])(\d{4}-\d{4})(?!\d)", r'<span class="nw">\1</span>', BODY)   # a period never breaks over two lines
html = f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Armenia’s Product Complexity Report 2026</title><meta name="author" content="Productica"><style>{CSS}</style></head><body>{BODY}</body></html>'
assert not re.search("[\u2012-\u2015\u2212]", html), "only the hyphen is used, never a longer dash"
tmp = pathlib.Path(os.environ.get("TMPDIR", "/tmp")) / "complexity-report.html"; tmp.write_text(html)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    pg = b.new_page(); pg.goto(tmp.as_uri()); pg.evaluate("document.fonts.ready")
    pg.emulate_media(media="print")
    pg.evaluate(PAGINATE)
    room = pg.evaluate("[...document.querySelectorAll('.page')].map(p => { const e = [...p.children].filter(x => x.className != 'no').pop(); return Math.round((p.getBoundingClientRect().bottom - e.getBoundingClientRect().bottom) / 3.78) })")
    print("mm left under each page's text:", room)
    assert min(room) >= 12 or os.environ.get("DRAFT"), "a page overflows"
    assert pg.evaluate("(h => h.getBoundingClientRect().bottom - h.lastElementChild.getBoundingClientRect().bottom > 8)(document.querySelector('header'))"), "the title band cuts its text"
    pg.pdf(path=str(PDF), prefer_css_page_size=True, print_background=True, tagged=True, outline=True); b.close()
# The first page as a picture for the Reports page, and the tables and code as one file to download
import zipfile, pypdfium2
im = pypdfium2.PdfDocument(str(PDF))[0].render(scale=1920 / 595.3).to_pil().convert("RGB")
im.resize((1080, 1528)).save(ROOT / "web/assets/tools/complexity-report-page.webp", quality=86, method=6)   # the whole page, for the list on Reports
im = im.crop((0, 0, 1920, 1440))
im.save(ROOT / "web/assets/tools/complexity-report.webp", quality=84, method=6)
im.resize((1080, 810)).save(ROOT / "web/assets/tools/complexity-report-1080.webp", quality=84, method=6)
D = ROOT / "data/complexity"
with zipfile.ZipFile(PDF.with_name(PDF.stem + "-data.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for f in [ROOT / "complexity" / n for n in ("README.txt", "fetch.py", "build.py")] + [D / n for n in ("ranks.csv", "rank_periods.csv", "armenia_goods.csv", "rank_tests.csv", "facts.json")]:
        z.writestr(zipfile.ZipInfo(f.name, (2026, 12, 31, 0, 0, 0)), f.read_bytes(), zipfile.ZIP_DEFLATED)
