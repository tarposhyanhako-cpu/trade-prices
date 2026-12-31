"""Typeset the Armenia complexity report: numbers from data/complexity, words here, PDF through Chrome.

  python3 complexity/report.py          writes web/pages/reports/armenia-economic-complexity-2026.pdf
Needs: pip install playwright pandas, and Google Chrome.
"""
import json, os, pathlib
import pandas as pd
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / "data/complexity"
PDF = ROOT / "web/pages/reports/armenia-economic-complexity-2026.pdf"
F = json.load(open(D / "facts.json"))
R = pd.read_csv(D / "ranks.csv"); T = pd.read_csv(D / "rank_periods.csv").set_index("iso3"); G = pd.read_csv(D / "armenia_goods.csv").set_index("year")
INK, VIOLET, ICE, LINE = "#161616", "#8A2BE2", "#F4F6FC", "#D5D9E6"

def tx(x, y, s, a="start", w=400, size=8.6, fill=INK):
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{a}" font-weight="{w}" font-size="{size}" fill="{fill}">{s}</text>'

def fig_rank():
    W, H, L, B, TOP = 505, 146, 26, 16, 6
    X = lambda y: L + (y - 1996) / 28 * (W - L - 72); Y = lambda r: TOP + (r - 1) / 129 * (H - TOP - B)
    o = []
    for r in (1, 25, 50, 75, 100, 125):
        o.append(f'<line x1="{L}" x2="{X(2024):.1f}" y1="{Y(r):.1f}" y2="{Y(r):.1f}" stroke="{LINE}" stroke-width=".7"/>' + tx(L - 6, Y(r) + 3, r, "end"))
    for y in (1996, 2000, 2004, 2008, 2012, 2016, 2020, 2024): o.append(tx(X(y), H - 3, y, "middle"))
    for iso, name, col, w in (("EST", "Estonia", "#C97F00", 1.5), ("AZE", "Azerbaijan", "#7C7C86", 1.5), ("GEO", "Georgia", INK, 1.5), ("ARM", "Armenia", VIOLET, 2.8)):
        q = R[R.iso3 == iso].sort_values("year")
        o.append(f'<polyline fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round" points="' + " ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in zip(q.year, q["rank"])) + '"/>')
        last = int(q["rank"].iloc[-1]); o.append(f'<circle cx="{X(2024):.1f}" cy="{Y(last):.1f}" r="{3.4 if iso == "ARM" else 2.4}" fill="{col}"/>')
        o.append(tx(X(2024) + 8, Y(last) + 3, f"{name} {last}", w=700 if iso == "ARM" else 400, size=9))
    for y in (1997, 2016): v = F["armenia_rank"][str(y)]; o.append(tx(X(y), Y(v) + (-6 if y == 1997 else 13), v, "middle", 700, 9))
    return f'<svg viewBox="0 0 {W} {H}">{"".join(o)}</svg>'

def fig_goods():
    W, H, L, B, TOP = 505, 136, 22, 16, 6
    n = len(G); step = (W - L) / n; bw = step - 3; mx = 84; Y = lambda v: TOP + (1 - v / mx) * (H - TOP - B); o = []
    for v in (0, 20, 40, 60, 80): o.append(f'<line x1="{L}" x2="{W}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{LINE}" stroke-width=".7"/>' + tx(L - 5, Y(v) + 3, v, "end"))
    for i, (y, r) in enumerate(G.iterrows()):
        x = L + i * step + 1.5; a, b = int(r.complex_own), int(r.complex_also_imported)
        o.append(f'<rect x="{x:.1f}" y="{Y(a):.1f}" width="{bw:.1f}" height="{Y(0) - Y(a):.1f}" fill="{VIOLET}"/><rect x="{x:.1f}" y="{Y(a + b):.1f}" width="{bw:.1f}" height="{Y(a) - Y(a + b) - 1:.1f}" fill="#B9BAC4"/>')
        if y in (1997, 2005, 2009, 2015, 2021, 2024):
            o.append(tx(x + bw / 2, Y(a) + 9.5, a, "middle", 700, 8.6, "#fff") + tx(x + bw / 2, Y(a + b) + 9.5, b, "middle", 700, 8.6))
        if y % 4 == 0: o.append(tx(x + bw / 2 if y < 2024 else W, H - 3, y, "middle" if y < 2024 else "end"))
    return f'<svg viewBox="0 0 {W} {H}">{"".join(o)}</svg>'

GII = [("Institutions", 78, 37), ("Human capital and research", 99, 62), ("Infrastructure", 70, 72), ("Market sophistication", 80, 57), ("Business sophistication", 80, 72), None, ("Knowledge and technology", 60, 70), ("Creative outputs", 45, 70)]
def fig_gii():
    W, L, rh = 250, 118, 15.5; X = lambda r: L + (r - 30) / 75 * (W - L - 6); y = 24; o = []
    H = 24 + rh * 7 + 36
    for r in (40, 60, 80, 100): o.append(f'<line x1="{X(r):.1f}" x2="{X(r):.1f}" y1="12" y2="{H - 14}" stroke="{LINE}" stroke-width=".7"/>' + tx(X(r), H - 3, r, "middle"))
    o.append(tx(0, 14, "What goes in", w=700))
    for g in GII:
        if g is None: y += 14; o.append(tx(0, y - 3, "What comes out", w=700)); y += 8; continue
        n, a, b = g; y0 = y + 5
        o.append(f'<line x1="{X(a):.1f}" x2="{X(b):.1f}" y1="{y0}" y2="{y0}" stroke="#B9BAC4" stroke-width="1.6"/><circle cx="{X(b):.1f}" cy="{y0}" r="3.6" fill="{INK}"/><circle cx="{X(a):.1f}" cy="{y0}" r="4.4" fill="{VIOLET}"/>' + tx(0, y0 + 3, n)); y += rh
    return f'<svg viewBox="0 0 {W} {H}">{"".join(o)}</svg>'

def shade(r):
    lo, hi = (0xD9, 0xC2, 0xF5), (0xFF, 0xFF, 0xFF); k = min(1, max(0, (r - 8) / 90))
    return "#%02X%02X%02X" % tuple(round(a + (b - a) * k) for a, b in zip(lo, hi))
def tab():
    per = ["1996-2002", "2003-2009", "2010-2014", "2015-2019", "2020-2024"]; q = T.loc["ARM AZE GEO TUR IRN RUS BLR UKR KAZ KGZ TJK EST LVA POL HUN MKD ISR NOR CAN".split()].copy()
    q = q.sort_values("change_first_to_2024", ascending=False); f = lambda v: f"{v:.0f}" if v == int(v) else f"{v:.1f}"
    rows = ""
    for iso, r in q.iterrows():
        ch = r.change_first_to_2024; s = f"+{f(ch)}" if ch > 0 else (f"−{f(-ch)}" if ch < 0 else "0")
        rows += f'<tr{" class=me" if iso == "ARM" else ""}><th>{r.country.replace("Turkiye", "Türkiye")}</th>' + "".join(f'<td style="background:{shade(r[k])}">{f(r[k])}</td>' for k in per + ["2024"]) + f"<td>{s}</td></tr>"
    return "<table><thead><tr><th>Country</th>" + "".join(f"<th>{k[:5].replace('-', '–')}<br>{k[5:]}</th>" for k in per) + "<th>2024</th><th>Change</th></tr></thead><tbody>" + rows + "</tbody></table>"

r, g, t = F["armenia_rank"], F["goods"], F["rank_tests"]
P = T.loc["ARM"]; a24, a97, a21 = g["2024"], g["1997"], g["2021"]; ct = F["comtrade"]; ex = F["examples"]
cust = [v for k, v in t.items() if "customs" in k]; tests = [v for k, v in t.items() if k != "no test" and "customs" not in k]; lo24, hi24 = min(v["2024"] for v in tests), max(v["2024"] for v in tests); lo21, hi21 = min(v["2021"] for v in tests), max(v["2021"] for v in tests)
cg = [v["2021"] - v["2024"] for v in cust]; O, W2 = F["own_2024"], F["also_imported_share_2024"]
N = dict(cg0=min(cg), cg1=max(cg), clo24=min(v["2024"] for v in cust), chi24=max(v["2024"] for v in cust), two=round(W2["Armenia"] * 100), twom=round(W2["median"] * 100), mon=O["monitors_musd"], ownx=O["exports_musd"], ownc=O["goods_with_customs_records"],
         rank=r["2024"], n=F["countries_2024"], r21=r["2021"], p1=int(P["1996-2002"]), p4=int(P["2015-2019"]), fall=int(F["fall_places"]), fn=F["fall_countries"],
         own24=int(a24["complex_own"]), imp24=int(a24["complex_also_imported"]), all24=int(a24["complex_own"] + a24["complex_also_imported"]), own97=int(a97["complex_own"]), own21=int(a21["complex_own"]), all21=int(a21["complex_own"] + a21["complex_also_imported"]),
         new=F["new_2024"]["new"], newimp=F["new_2024"]["new_also_imported"], lo24=lo24, hi24=hi24, lo21=lo21, hi21=hi21, base=t["no test"]["2024"], base21=t["no test"]["2021"],
         rub=ex["4002"]["1997"][1], rubr=round(ex["4002"]["1997"][3]), rub24=ex["4002"]["2024"][1] * 1000, cop97=ex["2603"]["1997"][1], cop24=round(ex["2603"]["2024"][1]),
         ph=round(ex["8525"]["2024"][1]), phm=round(ex["8525"]["2024"][2]), ph21=ex["8525"]["2021"][1],
         e24=ct["2024"]["exports"] / 1000, e25=ct["2025"]["exports"] / 1000, g24=ct["2024"]["gold"][0] / 1000, g25=ct["2025"]["gold"][0] / 1000, p24=ct["2024"]["phones"][0], p25=ct["2025"]["phones"][0], pm25=ct["2025"]["phones"][1] / 1000)
assert F["fall_rank"] == 6 and N["rank"] == F["rank_hs12_2024"] and all(v["2024"] < v["2021"] for v in tests + cust) and min(v["2021"] - v["2024"] for v in tests) >= t["no test"]["2021"] - t["no test"]["2024"]
c = lambda *n: '<sup>' + ",".join(map(str, n)) + '</sup>'

BODY = f"""
<div class="page first"><header><img class="art" src="{(ROOT / 'web/assets/art/report-band-2880.webp').as_uri()}">
 <div class="logo"><svg viewBox="0 0 60 60"><path d="M50.57,18.64 A24,24 0 1 1 28.95,7.02" fill="none" stroke="#fff" stroke-width="6.5"/><path fill="#C79BF5" d="M30.74,29.58 L32.41,2.28 A27.35,27.35 0 0 1 52.14,12.56 Z"/></svg><div><b>Productica</b><span>Institute for Competitiveness and Productivity</span></div></div>
 <h1>Armenia’s Economic Complexity Report 2026</h1>
 <p>Armenia has won back much of its lost rank. Nearly all of the increase is in complex goods that it also imports.</p>
 <p class="date">December 2026, with trade data up to 2024</p></header>
<section class="key"><h2>Main findings</h2><ul>
<li><b>Armenia ranks {N['rank']}th of {N['n']} countries</b> in the Economic Complexity Index for 2024, up from {N['r21']}th in 2021.</li>
<li><b>The climb follows a long fall.</b> Armenia’s typical rank slid from {N['p1']}th in 1996–2002 to {N['p4']}th in 2015–2019. Only five of {N['fn']} countries lost more places.</li>
<li><b>Most complex goods that Armenia exports it also imports.</b> Armenia is a strong exporter of {N['all24']} complex goods, up from {N['all21']} in 2021. It also imports {N['imp24']} of them in large amounts, which may point to re-export. That leaves {N['own24']}, against about 30 a year in 1998–2002.</li>
<li><b>Lasting progress is likely to need innovation.</b> Armenia is weakest where new industries begin: in skills, research and the links between science and firms.</li></ul></section>
<section><h2>Why complexity matters</h2><div class="cols">
<p>A country’s income depends on what it knows how to make. A farmer who sells apples only as apples earns the price of an apple. Processed, the same harvest becomes juice, preserves and vinegar. Each step needs more knowledge and leaves more value at home.</p>
<p>Economic complexity measures this knowledge across a whole economy. For Armenia it matters more than for most: a small, landlocked country cannot win on volume or on transport costs. It can win on goods that few others make.</p></div></section>


<section><h2>What the index measures</h2><div class="cols">
<p>The Economic Complexity Index was developed by César Hidalgo and Ricardo Hausmann{c(2)}. It reads a country’s knowledge from its exports and asks two things. How many different goods does the country export well? How many other countries can do the same? A country scores high when it exports many goods that few others can.</p>
<p>The same method scores each product. Machine tools and medicines are complex, because few countries make them and those countries make much else. Copper ore and raw gold are simple: having them depends on geology more than on know-how. In this report a <i>complex good</i> is one that scores above the average of all goods in that year. Armenia is a <i>strong exporter</i> of a good when the good’s share in its exports is at least as large as in world trade.</p></div></section>
<figure><figcaption><b>Figure 1. Armenia fell for two decades, then rose sharply after 2021</b><br>Rank in the Economic Complexity Index, 1 = most complex</figcaption>{fig_rank()}<p class="src">Source: Productica, from the Growth Lab at Harvard University{c(12)}.</p></figure>
<b class="no">1</b></div>
<div class="page"><section><h2>What the research says</h2><div class="cols">
<p><b>Complexity goes together with income and growth.</b> The <i>Atlas of Economic Complexity</i> finds that it accounts for 78 percent of the differences in income per person among 75 countries with few natural-resource exports. A country one standard deviation higher on the index is estimated to grow 1.9 percent a year faster{c(1)}. A later review finds evidence that complexity leads to growth, but notes that cause is hard to establish with such data{c(4)}.</p>
<p><b>Countries move to nearby goods.</b> New exports tend to use skills and suppliers a country already has{c(3)}. Losing complex industries therefore means losing the starting points for new ones.</p>
<p><b>Institutions shape complexity.</b> Across up to 115 countries, better institutions go with higher complexity. The author’s explanation is that they reward innovative firms and the building of skills{c(7)}. The dissertation on which this report builds reaches a similar result for innovative entrepreneurship in 27 countries: the quality of regulation, property rights and targeted public spending are the main tools{c(11)}.</p>
<p><b>The index has limits.</b> Some economists argue that it undervalues diversification and propose other measures{c(5)}. It also counts gross exports, including parts and goods made elsewhere. Rankings based on value added at home look different, and explain growth better in a sample of 40 countries{c(6)}. For Armenia today this limit matters.</p>
<p><b>Studies of Armenia agree on the decline.</b> The IMF, using an earlier edition of the index, finds a fall from 32nd to 79th place in about two decades, and exports that shifted towards raw materials and food{c(8)}. The World Bank counts 65 new export products in 2021, against 449 in 2003{c(9)}. A 2026 study by the ISET Policy Institute sees Armenia’s complexity rising again, but not yet broadly{c(10)}. This report tests where that rise comes from.</p></div></section>
<section><h2>How Armenia lost its place</h2><div class="cols">
<p>From the 1950s Armenia was among the scientific leaders of the Soviet Union, known for space research, computing and navigation equipment{c(11)}. Some of that industry was still exporting in the 1990s. In 1997 Armenia was a strong exporter of lathes, looms, electric motors and transformers.</p>
<p>Then the economy became simpler. A shortage of technology, investment and innovation pushed it towards goods with little value added{c(11)}. Rubber and copper show the change. In 1997 Armenia sold ${N['rub']:.1f} million of synthetic rubber, {N['rubr']} times its expected share of the world market. By 2024 these exports had fallen to about ${N['rub24']:.0f},000. Over the same years exports of copper ore, which leaves the country with little processing, grew from ${N['cop97']:.1f} million to ${N['cop24']} million.</p>
</div></section>

<section class="split"><div><h2>A fall few countries matched</h2>
<p>Table 1 repeats the comparison of the 2022 dissertation with revised, longer data. The finding holds. Between 1996–2002 and 2015–2019 Armenia dropped {N['fall']} places, the sixth-largest fall among {N['fn']} countries. Among those that fell further are Venezuela, Libya and Azerbaijan, which live mainly from oil.</p>
<p>Estonia, Latvia and Hungary started near Armenia’s level and moved up. Türkiye did too. Georgia and Russia fell, as Armenia did.</p>
<p>Since 2021 Armenia has gained {N['r21'] - N['rank']} places. Only Kazakhstan, Togo and Afghanistan gained more. Russia dropped from {int(R[(R.iso3 == 'RUS') & (R.year == 2021)]['rank'].iloc[0])}th to {int(T.loc['RUS', '2024'])}th. The timing matches the sanctions on Russia in 2022. From March to September that year Armenia’s exports to Russia more than doubled, led by re-exports of machinery and vehicles{c(9)}.</p></div>
<figure><figcaption><b>Table 1. Rank in the Economic Complexity Index</b><br>Middle (median) rank of each period, ordered by change</figcaption>{tab()}<p class="src">Change: first period to 2024, plus means a better rank. Darker means more complex. Source: Productica, from the Growth Lab{c(12)}.</p></figure></section>
<b class="no">2</b></div>
<div class="page"><section><h2>What brought Armenia back</h2><div class="cols">
<p>We checked each good that Armenia exports against its imports of the same good. When imports are worth at least half of exports, the good may be passing through, or only lightly processed. Trade in both directions is common, but more so in Armenia: the test catches {N['two']} percent of its complex goods, and {N['twom']} percent in the median country.</p>
<p>In 2021 Armenia was a strong exporter of {N['all21']} complex goods. In 2024 it was {N['all24']}. But the number that it does not also import in large amounts barely moved, from {N['own21']} to {N['own24']}. Monitors make up ${N['mon']} million of their ${N['ownx']} million, and Armenia’s own customs records show imports of monitors nearly as large as exports. By those records only {N['ownc']} of the {N['own24']} remain.</p>
<p>Phones are the clearest case. Exports of phones and similar equipment rose from ${N['ph21']:.0f} million in 2021 to ${N['ph']} million in 2024, beside imports of ${N['phm']} million.</p></div></section>
<figure><figcaption><b>Figure 2. Nearly all of the increase since 2021 is in complex goods that Armenia also imports</b><br>Number of complex goods in which Armenia is a strong exporter
<span class="lg"><i style="background:{VIOLET}"></i>Mainly Armenia’s own <i style="background:#B9BAC4"></i>Also imported, at half of exports or more</span></figcaption>{fig_goods()}<p class="src">Goods at four-digit level of the Harmonized System. Source: Productica, from the Growth Lab{c(12)}.</p></figure>

<section><h2>How far the climb would hold</h2><div class="cols">
<p>We then removed such goods for every country and ranked all of them again. Armenia comes between {N['lo24']}th and {N['hi24']}th in 2024, up from between {N['lo21']}th and {N['hi21']}th in 2021. With the same method and no goods removed, it moves from {N['base21']}th to {N['base']}st. So Armenia’s level is lower, but its climb is no smaller.</p>
<p>The result depends on the import data. When we add Armenia’s own customs records, which we could do for Armenia only, it comes between {N['clo24']}th and {N['chi24']}st in 2024, and the gain is between {N['cg0']} and {N['cg1']} places.</p>
<p>Trade is already shifting. Customs records show exports of ${N['e24']:.1f} billion in 2024 and ${N['e25']:.1f} billion in 2025, as gold sales fell from ${N['g24']:.1f} billion to ${N['g25']:.1f} billion{c(13)}. Re-exports of precious metals and stones kept declining in 2026{c(15)}. A rank that rests on such trade can fade when routes change.</p></div></section>
<section class="split two"><div><h2>Why the base stays narrow</h2>
<p>New industries need skills, research and firms willing to take risks. In the Global Innovation Index{c(14)} Armenia ranks 77th of 139 economies on what goes into innovation and 52nd on what comes out. The dissertation found the same pattern in 2021{c(11)}.</p>
<p>The weakest area is human capital and research, at 99th. Armenia spent 0.29 percent of its GDP on research and development in 2024, and ranks 120th for cooperation between universities and firms. Georgia spends slightly less on research, but ranks 41 places higher on institutions.</p>
<p>There are strengths. Armenia is 17th in the world for the share of ICT services in its trade, which this ranking of goods leaves out. Aluminium foil shows that a complex good can be made in Armenia and sold abroad, though its exports fell from $95 million in 2021 to $63 million in 2024.</p></div>
<figure><figcaption><b>Figure 3. Armenia’s results in innovation are ahead of its conditions</b><br>Rank among 139 economies, 2026, better to the left
<span class="lg"><i class="o" style="background:{VIOLET}"></i>Armenia <i class="o" style="background:{INK}"></i>Georgia</span></figcaption>{fig_gii()}<p class="src">Source: WIPO, Global Innovation Index 2026{c(14)}.</p></figure></section>
<b class="no">3</b></div>
<div class="page last"><section><h2>What would help</h2><p>If it is easier for a firm to reach its goals without innovating, it will not innovate. Policy should change that calculation. The steps below draw on this report and on the proposals of the 2022 dissertation{c(11)}.</p>
<ul class="do"><li><b>Count what Armenia makes.</b> Publish exports of Armenian origin and re-exports separately, product by product, together with regular statistics on innovation. Targets for complexity should use the first number.</li>
<li><b>Make competition reward innovation.</b> Enforce competition and property rights, including intellectual property, and require dominant firms to become open joint-stock companies.</li>
<li><b>Connect research with firms.</b> Set up a technology transfer institution that takes research to market, and help venture funds to invest at the early stage.</li>
<li><b>Build the skills.</b> Bring entrepreneurship and innovation into university courses and into lifelong learning.</li>
<li><b>Aim public support at nearby goods.</b> Support firms that move one step up from what Armenia already makes, such as metals into metal products, and tie the support to value added at home.</li></ul></section>
<section class="fine"><h2>Data and method</h2><p>Ranks order the {N['n']} countries in the Growth Lab’s ranking by its published score, using the 1992 product classification, which goes back furthest. The newer classification on the Growth Lab’s website gives Armenia the same rank for 2024. The Growth Lab revised its method in 2026, so past ranks differ from those in the 2022 dissertation, which had Armenia at 29th in 1996–2002 and 70th in 2015–2019. The first year, 1995, is left out because Armenia’s trade records were thin. In the 1990s exports were small (${a97['exports_musd']:.0f} million in 1997), so modest sales could make Armenia a strong exporter of a good. The import test is an approximation: some imported goods are processed in Armenia, and some re-exports escape it. In 1997, the peak in Figure 2, a third of the complex goods earned under $100,000. Our re-ranking follows the Growth Lab’s score closely (correlation 0.99) without copying it exactly. Tables and code: productica.org/reports.</p></section>
<section class="fine refs"><h2>Sources</h2><ol>
<li>Hausmann, R., Hidalgo, C. et al. (2013). <i>The Atlas of Economic Complexity</i>. MIT Press, pp. 27, 31.</li>
<li>Hidalgo, C., Hausmann, R. (2009). The building blocks of economic complexity. <i>PNAS</i> 106(26), 10570–10575.</li>
<li>Hidalgo, C., Klinger, B., Barabási, A.-L., Hausmann, R. (2007). The product space conditions the development of nations. <i>Science</i> 317, 482–487.</li>
<li>Hidalgo, C. (2021). Economic complexity theory and applications. <i>Nature Reviews Physics</i> 3, 92–113.</li>
<li>Tacchella, A. et al. (2012). A new metrics for countries’ fitness and products’ complexity. <i>Scientific Reports</i> 2, 723.</li>
<li>Koch, P. (2021). Economic complexity and growth: Can value-added exports better explain the link? <i>Economics Letters</i> 198, 109682.</li>
<li>Vu, T. V. (2022). Does institutional quality foster economic complexity? <i>Empirical Economics</i> 63, 1571–1604.</li>
<li>Akepanidtaworn, K. et al. (2022). Raising Armenia’s export potential. IMF Working Paper 22/214.</li>
<li>World Bank (2023). <i>Reconfiguring Trade to Overcome Geographical Limitations: A Trade Competitiveness Diagnostic for Armenia</i>.</li>
<li>Keshelava, D., Nebulishvili, G., Surguladze, T. (2026). Trade diversification, export complexity, and structural transformation in the South Caucasus and Central Asia. FREE Network, 30 March.</li>
<li>Tarposhyan, H. (2022). <i>The impact of institutions on innovative entrepreneurship: the case of Armenia</i> (in Armenian). Dissertation, Public Administration Academy of Armenia, Yerevan.</li>
<li>Growth Lab at Harvard University. <i>The Atlas of Economic Complexity</i>, data version of August 2026, built on UN Comtrade. atlas.hks.harvard.edu, accessed 31 December 2026.</li>
<li>UN Comtrade, Armenia’s reported trade, 2021–2025.</li>
<li>WIPO (2026). <i>Global Innovation Index 2026</i>, profiles of Armenia and Georgia.</li>
<li>World Bank (2026). <i>Armenia Monthly Economic Update</i>, December.</li></ol></section>
<footer>Productica, Institute for Competitiveness and Productivity. productica.org, info@productica.org. Text and figures are free to use with credit to Productica (CC BY 4.0). The Growth Lab’s data remain under its own terms.</footer><b class="no">4</b></div>
"""
fonts = (ROOT / "web/assets/fonts").as_uri()
CSS = f"""
@font-face{{font-family:N;font-weight:400 600;src:url({fonts}/newsreader-display-latin.woff2)}}@font-face{{font-family:I;font-weight:100 900;src:url({fonts}/inter-latin-wght-normal.woff2)}}
@page{{size:A4;margin:0}}.page{{position:relative;width:210mm;height:296.8mm;padding:14mm 16mm 12mm;overflow:hidden;break-after:page}}.page:last-child{{break-after:auto}}.first{{padding-top:0}}.no{{position:absolute;right:16mm;bottom:7mm;font:400 8.6pt I}}
*{{box-sizing:border-box}}body{{margin:0;font:9.35pt/1.4 I;color:{INK};-webkit-print-color-adjust:exact}}
h1,h2{{font-family:N;font-weight:500;margin:0;break-after:avoid}}h2{{font-size:15.5pt;line-height:1.15;margin:0 0 1.6mm}}p{{margin:0 0 1.7mm}}sup{{font-size:6.6pt;line-height:0;margin-left:.3mm}}
section{{margin-bottom:3.2mm}}.cols{{columns:2;column-gap:7mm}}.cols p{{orphans:2;widows:2}}
header{{position:relative;margin:0 -16mm 5mm;padding:9mm 16mm 6mm;background:{INK};color:#fff;height:70mm;overflow:hidden}}header .art{{position:absolute;right:-22mm;top:0;height:100%;width:auto}}header>*:not(.art){{position:relative}}
header h1{{font-size:26pt;line-height:1.08;width:118mm;margin:6mm 0 3mm}}header p{{font-size:11pt;line-height:1.35;width:104mm;margin:0 0 2mm}}header p.date{{font-size:9.35pt;margin:0}}
.logo{{display:flex;gap:3mm;align-items:center}}.logo svg{{width:10mm}}.logo b{{display:block;font:500 14pt/1 N}}.logo span{{font-size:8.6pt}}
ul{{margin:0;padding:0;list-style:none}}li{{margin:0 0 1.5mm}}.key ul{{columns:2;column-gap:7mm}}.key li{{break-inside:avoid;margin-bottom:2.2mm}}
figure{{margin:0 0 3.6mm;break-inside:avoid}}figcaption{{margin-bottom:1.4mm;line-height:1.35}}svg{{display:block;width:100%;font-family:I}}.src{{font-size:8.4pt;margin:1mm 0 0}}
.lg{{display:inline-block;margin-left:2mm}}.lg i{{display:inline-block;width:2.8mm;height:2.8mm;margin:0 1.2mm 0 2.5mm;vertical-align:-.3mm}}.lg i.o{{border-radius:50%}}
.split{{display:grid;grid-template-columns:1.12fr 1fr;gap:7mm}}.two{{grid-template-columns:1fr 1fr}}.two figure .lg{{display:block;margin:.8mm 0 0 -2.5mm}}
table{{border-collapse:collapse;width:100%;font-size:8.4pt;line-height:1.2;font-variant-numeric:tabular-nums}}td{{text-align:right;padding:.33mm 1.3mm}}th{{font-weight:400;text-align:left;padding:.33mm 0;white-space:nowrap}}thead th{{text-align:right;padding:.6mm 1.3mm .9mm;border-bottom:.3mm solid {INK};vertical-align:bottom}}thead th:first-child{{text-align:left;padding-left:0}}.me *{{font-weight:700}}
.fine{{font-size:9pt;line-height:1.38;margin-bottom:4mm}}.fine h2{{font-size:12pt;margin-bottom:1mm}}.refs ol{{margin:0;padding-left:5mm;columns:2;column-gap:12mm}}.last .refs li{{margin:0 0 1mm;break-inside:avoid}}footer{{font-size:9pt}}.last li{{margin-bottom:2mm}}
"""
html = f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Armenia’s Economic Complexity Report 2026</title><meta name="author" content="Productica"><style>{CSS}</style></head><body>{BODY}</body></html>'
tmp = pathlib.Path(os.environ.get("TMPDIR", "/tmp")) / "complexity-report.html"; tmp.write_text(html)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    pg = b.new_page(); pg.goto(tmp.as_uri()); pg.evaluate("document.fonts.ready")
    pg.emulate_media(media="print")
    room = pg.evaluate("[...document.querySelectorAll('.page')].map(p => { const e = [...p.children].filter(x => x.className != 'no').pop(); return Math.round((p.getBoundingClientRect().bottom - e.getBoundingClientRect().bottom) / 3.78) })")
    print("mm left under each page's text:", room)
    assert min(room) >= 12, "a page overflows"
    assert pg.evaluate("(h => h.getBoundingClientRect().bottom - h.lastElementChild.getBoundingClientRect().bottom > 8)(document.querySelector('header'))"), "the title band cuts its text"
    pg.pdf(path=str(PDF), prefer_css_page_size=True, print_background=True, tagged=True, outline=True); b.close()
# The first page as a picture for the Reports page, and the tables and code as one file to download
import zipfile, pypdfium2
im = pypdfium2.PdfDocument(str(PDF))[0].render(scale=1920 / 595.3).to_pil().convert("RGB").crop((0, 648, 1920, 2088))   # below the dark title band
im.save(ROOT / "web/assets/tools/complexity-report.webp", quality=84, method=6)
im.resize((1080, 810)).save(ROOT / "web/assets/tools/complexity-report-1080.webp", quality=84, method=6)
D = ROOT / "data/complexity"
with zipfile.ZipFile(PDF.with_name(PDF.stem + "-data.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for f in [ROOT / "complexity" / n for n in ("README.txt", "fetch.py", "build.py")] + [D / n for n in ("ranks.csv", "rank_periods.csv", "armenia_goods.csv", "rank_tests.csv", "facts.json")]:
        z.writestr(zipfile.ZipInfo(f.name, (2026, 12, 31, 0, 0, 0)), f.read_bytes(), zipfile.ZIP_DEFLATED)
