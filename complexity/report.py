"""Typeset the Armenia complexity report: numbers from data/complexity, words from body.html, PDF through Chrome.

  python3 complexity/report.py                        writes web/pages/reports/armenia-economic-complexity-2026.pdf
  python3 complexity/report.py body-trends.html X.pdf the same report in the style of Armenian Trends, to X.pdf only
Needs: pip install playwright pandas, and Google Chrome.
"""
import json, os, pathlib, re, sys
import pandas as pd
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / "data/complexity"
HERE = pathlib.Path(__file__).resolve().parent
TEXT, PDF = (HERE / sys.argv[1], pathlib.Path(sys.argv[2])) if len(sys.argv) == 3 else (HERE / "body.html", ROOT / "web/pages/reports/armenia-economic-complexity-2026.pdf")
F = json.load(open(D / "facts.json"))
R = pd.read_csv(D / "ranks.csv"); T = pd.read_csv(D / "rank_periods.csv").set_index("iso3"); G = pd.read_csv(D / "armenia_goods.csv").set_index("year")
INK, VIOLET, ICE, LINE = "#161616", "#8A2BE2", "#F4F6FC", "#D5D9E6"

def tx(x, y, s, a="start", w=400, size=8.6, fill=INK):
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{a}" font-weight="{w}" font-size="{size}" fill="{fill}">{s}</text>'

def fig_rank():
    W, H, L, B, TOP = 505, 136, 26, 16, 6
    X = lambda y: L + (y - 1992) / 33 * (W - L - 72); Y = lambda r: TOP + (r - 1) / 129 * (H - TOP - B)
    o = [f'<rect x="{X(1992):.1f}" y="{TOP}" width="{X(1996) - X(1992):.1f}" height="{H - TOP - B}" fill="{ICE}"/>']
    for r in (1, 25, 50, 75, 100, 125):
        o.append(f'<line x1="{L}" x2="{X(2025):.1f}" y1="{Y(r):.1f}" y2="{Y(r):.1f}" stroke="{LINE}" stroke-width=".7"/>' + tx(L - 6, Y(r) + 3, r, "end"))
    for y in range(1992, 2025, 4): o.append(tx(X(y), H - 3, y, "middle"))
    for iso, name, col, w in (("EST", "Estonia", "#C97F00", 1.5), ("AZE", "Azerbaijan", "#7C7C86", 1.5), ("GEO", "Georgia", INK, 1.5), ("ARM", "Armenia", VIOLET, 2.8)):
        q = R[R.iso3 == iso].sort_values("year")
        o.append(f'<polyline fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round" points="' + " ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in zip(q.year, q["rank"])) + '"/>')
        last = int(q["rank"].iloc[-1]); o.append(f'<circle cx="{X(2024):.1f}" cy="{Y(last):.1f}" r="{3.4 if iso == "ARM" else 2.4}" fill="{col}"/>')
        o.append(tx(X(2025) + 8, Y(last) + 3, f"{name} {last}", w=700 if iso == "ARM" else 400, size=9))
    e = [(int(y), v["rank"]) for y, v in F["early_years_sitc"].items()][:4]
    o.append(f'<polyline fill="none" stroke="{VIOLET}" stroke-width="1.3" stroke-dasharray="3 2.4" points="' + " ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in e) + '"/>' + tx(X(1994), H - B - 5, "Thin records", "middle"))
    x, y = X(2025), Y(F["armenia_rank"]["2024"] + E25[1] - E25[0]); o.append(f'<line x1="{X(2024):.1f}" x2="{x:.1f}" y1="{Y(F["armenia_rank"]["2024"]):.1f}" y2="{y:.1f}" stroke="{VIOLET}" stroke-width="1.3" stroke-dasharray="3 2.4"/><circle cx="{x:.1f}" cy="{y:.1f}" r="2.8" fill="#fff" stroke="{VIOLET}" stroke-width="1.5"/>')
    for y in (1997, 2016): v = F["armenia_rank"][str(y)]; o.append(tx(X(y), Y(v) + (-6 if y == 1997 else 13), f"{v} in {y}", "middle", 700, 9))
    return f'<svg viewBox="0 0 {W} {H}">{"".join(o)}</svg>'

def fig_falls():
    q = dict(list(F["fall_among_top"]["largest"].items())[:5]); W, L, rh = 250, 66, 15.5; H = rh * len(q) + 2; o = []
    for i, (n, v) in enumerate(q.items()):
        y = i * rh + 2; a, b = T[T.country == n].iloc[0][["1996-2002", "2015-2019"]]; w = v / 32 * 112
        o.append(tx(0, y + 9, n, w=700 if i == 0 else 400) + f'<rect x="{L}" y="{y}" width="{w:.1f}" height="11.5" fill="{VIOLET if i == 0 else "#B9BAC4"}"/>' + tx(L + w + 5, y + 9, f"{v:.0f}", w=700) + tx(W, y + 9, f"{a:.0f} to {b:.0f}", "end"))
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

E25 = F["early_estimate"]["2025"]["estimate"]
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

def tab():
    per = ["1996-2002", "2015-2019", "2024"]; f = lambda v: f"{v:.0f}" if v == int(v) else f"{v:.1f}"
    near = T[T["1996-2002"].between(32, 43) & (T.index != "ARM")].sort_values("2024").index.tolist(); nb = [i for i in T.sort_values("2024").index if i in ("TUR", "RUS", "IRN", "AZE")]
    row = lambda i: f'<tr{" class=me" if i == "ARM" else ""}><th>{T.country[i].replace("Turkiye", "Türkiye")}</th>' + "".join(f"<td>{f(T.loc[i, k])}</td>" for k in per) + "</tr>"
    head = lambda h: f'<tr class="grp"><th colspan="4">{h}</th></tr>'
    return '<table class="t1"><thead><tr><th>Country</th>' + "".join(f"<th>{k}</th>" for k in per) + "</tr></thead><tbody>" + row("ARM") + head("Started near Armenia") + "".join(map(row, near)) + head("Other neighbours and Russia") + "".join(map(row, nb)) + "</tbody></table>"
GOODS = {"Almost gone": {"4002": "Synthetic rubber", "8458": "Lathes for metal", "8446": "Looms", "7304": "Seamless steel tubes", "9005": "Binoculars and telescopes"}, "Smaller": {"8504": "Electrical transformers", "8501": "Electric motors and generators"}, "Grown": {"7607": "Aluminium foil", "7202": "Ferroalloys"}}
def tab_goods():
    v = F["goods_1997"]["table"]; f = lambda x: f"{x:.1f}" if x >= 0.1 else "under 0.1"
    return '<table class="t1"><thead><tr><th>Exports, million dollars</th><th>1997</th><th>2024</th></tr></thead><tbody>' + "".join(f'<tr class="grp"><th colspan="3">{h}</th></tr>' + "".join(f"<tr><th>{n}</th><td>{f(v[k][1])}</td><td>{f(v[k][2])}</td></tr>" for k, n in q.items()) for h, q in GOODS.items()) + "</tbody></table>"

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
L97, TOP, EY = F["goods_1997"], F["fall_among_top"], F["early_years_sitc"]; rk = lambda iso, y: int(R[(R.iso3 == iso) & (R.year == y)]["rank"].iloc[0]); med = lambda iso, k: f"{T.loc[iso, k]:.0f}"
assert list(TOP["largest"])[0] == "Armenia" and TOP["countries"] == 40 and TOP["largest"]["Armenia"] == N["fall"] and F["fall_1997_2016"]["larger"] == ["Libya"] and (rk("DNK", 1997), rk("ARM", 1997), rk("DOM", 2016), rk("ARM", 2016), rk("KAZ", 2016)) == (22, 23, 80, 81, 82)
assert all(abs(v["estimate"][1] - v["published_same_countries"][1]) <= 5 for y, v in F["early_estimate"].items() if y != "2025")
assert med("DJI", "1996-2002") == "43" and L97["all_complex"] == N["own97"] + int(a97["complex_also_imported"])
assert F["fall_rank"] == 6 and N["rank"] == F["rank_hs12_2024"] and all(v["2024"] < v["2021"] for v in tests + cust) and min(v["2021"] - v["2024"] for v in tests) >= t["no test"]["2021"] - t["no test"]["2024"]
c = lambda *n: '<sup>' + ",".join(map(str, n)) + '</sup>'

REFS = (HERE / "sources.html").read_text()
BODY = eval("f\'\'\'" + TEXT.read_text() + "\'\'\'")
fonts = (ROOT / "web/assets/fonts").as_uri()
CSS = f"""
@font-face{{font-family:N;font-weight:400 600;src:url({fonts}/newsreader-display-latin.woff2)}}@font-face{{font-family:I;font-weight:100 900;src:url({fonts}/inter-latin-wght-normal.woff2)}}
@page{{size:A4;margin:0}}.page{{position:relative;width:210mm;height:296.8mm;padding:14mm 16mm 12mm;overflow:hidden;break-after:page}}.page:last-child{{break-after:auto}}.first{{padding-top:0}}.no{{position:absolute;right:16mm;bottom:7mm;font:400 8.6pt I}}
*{{box-sizing:border-box}}body{{margin:0;font:9.35pt/1.4 I;color:{INK};-webkit-print-color-adjust:exact}}
h1,h2{{font-family:N;font-weight:500;margin:0;break-after:avoid}}h2{{font-size:15.5pt;line-height:1.15;margin:0 0 1.6mm}}p{{margin:0 0 1.7mm}}.nw{{white-space:nowrap}}sup{{font-size:6.6pt;line-height:0;margin-left:.3mm}}
section{{margin-bottom:3.2mm}}.cols{{columns:2;column-gap:7mm}}.cols p{{orphans:2;widows:2}}
header{{position:relative;margin:0 -16mm 5mm;padding:9mm 16mm 6mm;background:{INK};color:#fff;height:70mm;overflow:hidden}}header .art{{position:absolute;right:-22mm;top:0;height:100%;width:auto}}header>*:not(.art){{position:relative}}
header h1{{font-size:26pt;line-height:1.08;width:118mm;margin:6mm 0 3mm}}header p{{font-size:11pt;line-height:1.35;width:104mm;margin:0 0 2mm}}header p.date{{font-size:9.35pt;margin:0}}
.logo{{display:flex;gap:3mm;align-items:center}}.logo svg{{width:10mm}}.logo b{{display:block;font:500 14pt/1 N}}.logo span{{font-size:8.6pt}}
ul{{margin:0;padding:0;list-style:none}}li{{margin:0 0 1.5mm}}.key ul{{columns:2;column-gap:7mm}}.key li{{break-inside:avoid;margin-bottom:2.2mm}}
figure{{margin:0 0 3.6mm;break-inside:avoid}}figcaption{{margin-bottom:1.4mm;line-height:1.35}}svg{{display:block;width:100%;font-family:I}}.src{{font-size:8.4pt;margin:1mm 0 0}}
.lg{{display:inline-block;margin-left:2mm}}.lg i{{display:inline-block;width:2.8mm;height:2.8mm;margin:0 1.2mm 0 2.5mm;vertical-align:-.3mm}}.lg i.o{{border-radius:50%}}
.split{{display:grid;grid-template-columns:1.12fr 1fr;gap:7mm}}.two{{grid-template-columns:1fr 1fr}}.two figure .lg{{display:block;margin:.8mm 0 0 -2.5mm}}
table{{border-collapse:collapse;width:100%;font-size:8.4pt;line-height:1.2;font-variant-numeric:tabular-nums}}td{{text-align:right;padding:.33mm 1.3mm}}th{{font-weight:400;text-align:left;padding:.33mm 0;white-space:nowrap}}thead th{{text-align:right;padding:.6mm 1.3mm .9mm;border-bottom:.3mm solid {INK};vertical-align:bottom}}thead th:first-child{{text-align:left;padding-left:0}}.me *{{font-weight:700;background:#E9DAFB}}.t1{{font-size:9pt}}.t1 td,.t1 th{{padding:.4mm 1.3mm;border-bottom:.2mm solid {LINE}}}.grp th{{font-weight:700;padding-top:1.6mm}}
.fine{{font-size:9pt;line-height:1.38;margin-bottom:4mm}}.fine h2{{font-size:12pt;margin-bottom:1mm}}.refs ol{{margin:0;padding-left:5mm;columns:2;column-gap:12mm}}.refs{{line-height:1.27}}.last .refs li{{margin:0 0 .5mm;break-inside:avoid}}footer{{font-size:9pt}}.last li{{margin-bottom:1.4mm}}
"""
BODY = re.sub(r"(?<![\d>])(\d{4}-\d{4})(?!\d)", r'<span class="nw">\1</span>', BODY)   # a period never breaks over two lines
html = f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Armenia’s Economic Complexity Report 2026</title><meta name="author" content="Productica"><style>{CSS}</style></head><body>{BODY}</body></html>'
assert not re.search("[\u2012-\u2015\u2212]", html), "only the hyphen is used, never a longer dash"
tmp = pathlib.Path(os.environ.get("TMPDIR", "/tmp")) / "complexity-report.html"; tmp.write_text(html)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    pg = b.new_page(); pg.goto(tmp.as_uri()); pg.evaluate("document.fonts.ready")
    pg.emulate_media(media="print")
    room = pg.evaluate("[...document.querySelectorAll('.page')].map(p => { const e = [...p.children].filter(x => x.className != 'no').pop(); return Math.round((p.getBoundingClientRect().bottom - e.getBoundingClientRect().bottom) / 3.78) })")
    print("mm left under each page's text:", room)
    assert min(room) >= 12 or os.environ.get("DRAFT"), "a page overflows"
    assert pg.evaluate("(h => h.getBoundingClientRect().bottom - h.lastElementChild.getBoundingClientRect().bottom > 8)(document.querySelector('header'))"), "the title band cuts its text"
    pg.pdf(path=str(PDF), prefer_css_page_size=True, print_background=True, tagged=True, outline=True); b.close()
if TEXT.name != "body.html": sys.exit()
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
