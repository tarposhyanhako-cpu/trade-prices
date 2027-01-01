# Productivity page: 100 quality checks in 6 groups. Expected numbers come from an independent recomputation
# of the sources (recompute.py), never from the page itself. Usage: python3 check_100.py URL REPO_DIR
import json, sys, re, os, csv, subprocess, zipfile, hashlib, importlib.util, time, urllib.request
from playwright.sync_api import sync_playwright
URL, R = sys.argv[1].rstrip("/") + "/", sys.argv[2]
OK = []
def check(name, ok, detail=""):
    OK.append(bool(ok)); n = len(OK)
    print(f"{'PASS' if ok else 'FAIL'} {n:3d} {name}" + ("" if ok else f" | {str(detail)[:300]}"))

# independent values
spec = importlib.util.spec_from_file_location("rc", os.path.join(R, "tests", "productivity", "recompute.py"))
sys_argv = sys.argv; sys.argv = ["recompute.py", R]
rc = subprocess.run([sys.executable, os.path.join(R, "tests", "productivity", "recompute.py"), R], capture_output=True, text=True)
src = open(os.path.join(R, "tests", "productivity", "recompute.py"), encoding="utf-8").read()
ns = {"__name__": "rc"}; exec(compile(src[:src.index("fails, n = [], 0")], "rc", "exec"), ns); sys.argv = sys_argv
RES = ns["res"]
D = json.load(open(os.path.join(R, "site", "productivity", "data.json"), encoding="utf-8"))
yrs, iso = D["years"], [c["iso3"] for c in D["countries"]]
HY = {c["iso3"]: c["hy"] for c in D["countries"]}; EN = {c["iso3"]: c["en"] for c in D["countries"]}
CSV = list(csv.DictReader(open(os.path.join(R, "data", "productivity", "productivity.csv"), encoding="utf-8")))
MAP = {"gdp_ph": "gdp_per_hour_usd", "gdp_pw": "gdp_per_worker_usd", "gdp_pc": "gdp_per_person_usd", "k_ph": "capital_per_hour_usd", "avh": "hours_per_worker", "tfp_rel": "tfp_us_100"}
def exp(m, c, y): return RES[(c, y)][MAP[m]]
def last(m, c):
    for y in reversed(yrs):
        if exp(m, c, y) is not None: return y, exp(m, c, y)
def num(s):
    s = re.sub(r"[\s  $]", "", s).replace(",", "."); return float(re.sub(r"[^0-9.\-]", "", s))

# ---------- A. data (20) ----------
check("independent recomputation of every value agrees", rc.returncode == 0, rc.stdout[-300:])
check("27 countries", len(iso) == 27)
check("years 1990-2025", yrs[0] == 1990 and yrs[-1] == 2025 and len(yrs) == 36)
check("every series has one value per year", all(len(D["series"][m][c]) == 36 for m in D["series"] for c in iso))
check("no text or NaN inside numbers", all(v is None or isinstance(v, (int, float)) for m in D["series"] for c in iso for v in D["series"][m][c]))
check("all US-dollar values positive", all(v is None or v > 0 for m in ["gdp_ph", "gdp_pw", "gdp_pc", "k_ph"] for c in iso for v in D["series"][m][c]))
check("GDP per person = World Bank published (NY.GDP.PCAP.CD)", all(abs((D["series"]["gdp_pc"][c][k] or 0) - (RES[(c, y)]["gdp_per_person_usd"] or 0)) < 0.6 for c in iso for k, y in enumerate(yrs)))
check("per hour x hours per worker = per worker (US$)", all(abs(D["series"]["gdp_ph"][c][k] * D["series"]["avh"][c][k] / D["series"]["gdp_pw"][c][k] - 1) < 0.002 for c in iso for k in range(36) if None not in (D["series"]["gdp_ph"][c][k], D["series"]["avh"][c][k], D["series"]["gdp_pw"][c][k])))
a24 = D["series"]["gdp_ph"]["ARM"][yrs.index(2024)]
check("Armenia 2024 per hour within 3% of the Ministry of Economy ($10.3)", abs(a24 / 10.3 - 1) < 0.03, a24)
check("United States TFP = 100 in every year", all(v is None or abs(v - 100) < 0.01 for v in D["series"]["tfp_rel"]["USA"]))
check("Moldova: no per-worker, per-hour, capital or TFP values", all(v is None for m in ["gdp_pw", "gdp_ph", "k_ph", "tfp_rel"] for v in D["series"][m]["MDA"]))
check("Ukraine: no per-hour values after 2021", all(v is None for v in D["series"]["gdp_ph"]["UKR"][yrs.index(2022):]))
A = D["series"]["gdp_ph"]["ARM"]
check("Armenia (Armstat): per-hour values exactly 2008-2024", [y for y, v in zip(yrs, A) if v is not None] == list(range(2008, 2025)))
check("hours per worker between 1,300 and 2,700", all(v is None or 1300 <= v <= 2700 for c in iso for v in D["series"]["avh"][c]))
check("employed per 100 people between 20 and 65", all(v is None or 20 <= v <= 65 for c in iso for v in D["series"]["emp_rate"][c]))
check("estimates: 2024-2025 for the 26 ILO countries, none for Armenia (Armstat)", D["estimate_from"] == 2024 and D.get("no_estimate") == ["ARM"] and all((r["estimate"] == "TRUE") == (int(r["year"]) >= 2024 and r["iso3"] != "ARM") for r in CSV))
check("country names in Armenian and English all filled", all(HY[c] and EN[c] for c in iso))
check("country groups are the 5 expected ones", {c["group"] for c in D["countries"]} == {"Armenia", "Neighbours", "Former USSR", "New EU members", "Advanced economies"})
check("build date is recent (within 10 days)", (time.time() - time.mktime(time.strptime(D["built"], "%Y-%m-%d"))) < 10 * 86400, D["built"])
check("csv has the 12 variables", {r["variable"] for r in CSV} == {"gdp_per_person_usd", "gdp_per_worker_usd", "gdp_per_hour_usd", "capital_per_hour_usd", "gdp_per_person_ppp", "gdp_per_worker_ppp", "gdp_per_hour_ppp", "capital_per_hour_ppp", "hours_per_worker", "employment_per_100_people", "tfp_us_100", "tfp_index_2010_100"})

# ---------- B. Excel and downloads (15) ----------
import openpyxl
XL = os.path.join(R, "data", "productivity", "productivity.xlsx")
wb = openpyxl.load_workbook(XL)  # fails here if the file does not open
need = ["Read me", "GDP per person (US$)", "GDP per worker (US$)", "GDP per hour (US$)", "Capital per hour (US$)", "Hours per worker", "Employed per 100 people", "TFP (United States = 100)", "TFP index (2010 = 100)", "Cross-check", "Published figures", "PPP", "PPP long run (Maddison)"]
check("Excel has all expected sheets", all(s in wb.sheetnames for s in need), wb.sheetnames)
z = zipfile.ZipFile(XL); names = set(z.namelist()); dangling = []
for n in names:
    if n.endswith(".rels"):
        base = os.path.dirname(os.path.dirname(n))
        for t in re.findall(r'Target="([^"]+)"', z.read(n).decode()):
            if t.startswith("http"): continue
            full = os.path.normpath(os.path.join(base, t)).lstrip("/") if not t.startswith("/") else t.lstrip("/")
            if full not in names: dangling.append(full)
check("Excel has no broken internal links (no repair message)", not dangling, dangling[:3])
def sheet(n):
    rows = list(wb[n].iter_rows(values_only=True)); return rows[0], rows[1:]
for n, v, d in [("GDP per hour (US$)", "gdp_per_hour_usd", 1), ("GDP per person (US$)", "gdp_per_person_usd", 0), ("TFP (United States = 100)", "tfp_us_100", 1)]:
    h, rows = sheet(n); bad = 0
    for r in rows:
        c = next(k for k in iso if EN[k] == r[0])
        for j, col in enumerate(h[2:], start=2):
            e = RES[(c, int(col))][v]
            if (r[j] is None) != (e is None) or (e is not None and abs(r[j] - round(e, d)) > 0.51 * 10 ** -d): bad += 1
    check(f"Excel sheet '{n}' equals the recomputation in every cell", bad == 0, bad)
h, rows = sheet("GDP per worker (US$)")
check("every measure sheet has 27 countries", all(len(list(wb[n].iter_rows())) - 1 == 27 for n in need[1:9]))
check("Excel numbers are numbers, not text", all(not isinstance(x, str) for r in rows for x in r[2:]))
ppp = list(wb["PPP"].iter_rows(values_only=True))
check("PPP sheet: 4 measures x 27 countries", len([r for r in ppp[3:] if r[0]]) == 108, len(ppp))
pub = [r for r in wb["Published figures"].iter_rows(values_only=True)]
check("Published figures sheet has the Ministry of Economy line", any(r and r[0] and "Ministry of Economy" in str(r[0]) and r[2] == "$10.3" for r in pub))
check("Read me names US dollars as the main unit", any(r[0] and "current US dollars at market exchange rates" in str(r[0]) for r in wb["Read me"].iter_rows(values_only=True)))
check("Read me: no sentence joined by a colon", not [r[0] for r in list(wb["Read me"].iter_rows(values_only=True))[1:] if r[0] and re.search(r"[a-z]: [a-z]", str(r[0]))], "")
check("measure sheets have frozen headers", all(wb[n].freeze_panes for n in need[1:9]))
lo = subprocess.run(["soffice", "--headless", "--convert-to", "csv", "--outdir", "/tmp/c100", XL], capture_output=True, text=True, timeout=120)
check("Excel converts in LibreOffice without error", lo.returncode == 0 and os.path.exists("/tmp/c100/productivity.csv"), lo.stderr[-200:])

# ---------- C-F in the browser ----------
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
    pg = b.new_page(viewport={"width": 1280, "height": 900}); errs, bad_req = [], []
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("response", lambda r: bad_req.append(r.url) if r.status >= 400 and "fonts" not in r.url and "favicon" not in r.url else None)
    t0 = time.time(); pg.goto(URL); pg.wait_for_selector("#big b"); load = time.time() - t0; pg.wait_for_timeout(600)
    sha = lambda b_: hashlib.sha256(b_).hexdigest()
    check("download Excel on the page = repository file", sha(pg.request.get(URL + "productivity.xlsx").body()) == sha(open(XL, "rb").read()))
    check("download CSV on the page = repository file", sha(pg.request.get(URL + "productivity.csv").body()) == sha(open(os.path.join(R, "data", "productivity", "productivity.csv"), "rb").read()))
    # ---------- C. content (20) ----------
    DATES = 1 if D["updated"] == "2026-11-30" else 2   # published and updated on the same day: the page shows the date once
    txt = pg.inner_text("body")
    check("Armenian title", pg.inner_text("#title").replace("\u00ad", "").startswith("Արտադրողականություն"))
    check("standfirst filled", len(pg.inner_text("#stand")) > 100)
    check("no author name on the page", "Թարփոշյան" not in txt and "Tarposhyan" not in txt)
    check("meta shows publishing date and latest update only", pg.locator("#meta").count() == 1 and len(re.findall(r"\d{4}", pg.inner_text("#meta"))) == DATES, pg.inner_text("#meta"))
    check("4 buttons: Excel, CSV, cite, share", pg.locator("#btns>*").count() == 4)
    check("Excel button links to productivity.xlsx", pg.get_attribute("#btns a.zb", "href") == "productivity.xlsx")
    check("CSV button links to productivity.csv", pg.locator('#btns a[href="productivity.csv"]').count() == 1)
    pg.click("#bCite"); pg.wait_for_timeout(100)
    check("cite button shows the citation", pg.is_visible("#citeBox") and "1990-2025" in pg.inner_text("#citeBox"))
    check("dates shown once, in the header, same format (dd.mm.yyyy)", pg.locator("#dates").count() == 0 and len(re.findall(r"\d{2}\.\d{2}\.\d{4}", pg.inner_text("#meta"))) == DATES, pg.inner_text("#meta"))
    check("intro lists the data (5 items)", pg.locator("#text .sec:first-child li").count() == 5, pg.locator("#text .sec:first-child li").count())
    check("no PPP numbers on the page (only a mention of the Excel sheet)", txt.count("PPP") <= 3, txt.count("PPP"))
    check("no em dash; an en dash only inside a range or for a missing value", "\u2014" not in txt and not re.search(r"\s\u2013\s", txt))
    check("no growth-accounting section", pg.locator("#tGa").count() == 0 and "Աճի աղբյուրները" not in txt)
    check("no long-run chart", pg.locator("#tLong").count() == 0)
    check("method section present", "Մեթոդը" in pg.inner_text("#text"))
    check("no checks section (removed on request)", "Ինչպես ենք ստուգել" not in txt)
    check("sources section lists 6 sources", len(re.findall("CC BY|նախարարություն|ԱՄՀ", pg.inner_text("#text"))) >= 6)
    check("how to cite present", "Ինչպես հղում անել" in pg.inner_text("#text"))
    check("sources section comes right after the method", pg.inner_text("#text").index("Աղբյուրներ") > pg.inner_text("#text").index("Մեթոդը"))
    check("one site footer, no second update line", pg.locator("footer").count() == 1 and "Թարմացվել է" not in txt)
    # ---------- D. numbers on screen (20) ----------
    y, v = last("gdp_ph", "ARM")
    check(f"big number = recomputed Armenia GDP per hour {y}", abs(num(pg.inner_text("#big b")) - round(v, 1)) <= 0.051, (pg.inner_text("#big b"), v))
    check("one measure only: no tab bar", pg.locator("#seg").count() == 0 and pg.locator("button[data-m]").count() == 0)
    check("the intro says the other measures are in the Excel file", "Excel" in pg.inner_text("#stand") and "մեկ շնչի" in pg.inner_text("#stand"))
    check("big number label names the measure, country and year", pg.inner_text("#big span").startswith("ՀՆԱ մեկ աշխատաժամում") and f"Հայաստան, {y}" in pg.inner_text("#big span"), pg.inner_text("#big span"))
    check("chart title: GDP per hour, 1990-2025", pg.inner_text("#tLine") == "ՀՆԱ մեկ աշխատաժամում, 1990-2025", pg.inner_text("#tLine"))
    pg.evaluate("location.hash='#tfp_rel/GEO,TUR,POL,DEU'"); pg.wait_for_timeout(200)
    check("an old link to another measure opens GDP per hour with its countries", abs(num(pg.inner_text("#big b")) - round(v, 1)) <= 0.051 and pg.locator("#chips li:not(.yr)").count() == 5)
    y, v = last("gdp_ph", "ARM")
    check("no comparison sentence under the big number", pg.locator("#big .s").count() == 0 and "մակարդակի" not in pg.inner_text("#big"), pg.inner_text("#big"))
    check("chart: Armenia's line is violet", pg.locator('#line path[stroke="#8A2BE2"]').count() >= 1)
    check("ranking: Armenia's bar is violet", "138, 43, 226" in pg.eval_on_selector("#rank .br[data-r=ARM] .bt i", "e=>getComputedStyle(e).backgroundColor"))
    check("each chosen country has its own chip colour and chart line", all(pg.locator(f'#line path[stroke="{c}"]').count() >= 1 for c in pg.eval_on_selector_all("#chips li i", "e=>e.map(x=>{const m=getComputedStyle(x).backgroundColor.match(/\\d+/g).map(Number);return '#'+m.slice(0,3).map(n=>n.toString(16).padStart(2,'0')).join('').toUpperCase()})")))
    yy = max(y for y in D["years"] if exp("gdp_ph", "ARM", y) is not None)
    rows = pg.eval_on_selector_all("#rank .br", "e=>e.map(x=>[x.dataset.r,x.querySelector('b').innerText])")
    want = sorted([(exp("gdp_ph", c, yy), c) for c in iso if exp("gdp_ph", c, yy) is not None], reverse=True)
    bad = [(r, w) for r, w in zip(rows, want) if r[0] != w[1] or abs(num(r[1]) - round(w[0], 1)) > 0.051]
    check(f"ranking {yy}: countries, order and values", len(rows) == len(want) and not bad, (len(rows), len(want), bad[:3]))
    check("ranking: no 'click a country' instruction line", "Սեղմեք" not in pg.inner_text("#sRank"), pg.inner_text("#sRank"))
    check("ranking title names the measure and the latest year, no year slider", pg.locator("#ry").count() == 0 and pg.inner_text("#tRank") == f"ՀՆԱ մեկ աշխատաժամում՝ ըստ երկրների, {yy}", pg.inner_text("#tRank"))
    check("Armenia's ranking value = the big number", next(r[1] for r in rows if r[0] == "ARM").replace("$", "") == pg.inner_text("#big b").replace("$", ""))
    check("ranking names countries without data (Moldova, Ukraine)", all(HY[c] in pg.inner_text("#sRank") for c in ["MDA", "UKR"]))
    pg.locator("#line svg").scroll_into_view_if_needed(); bb = pg.locator("#line svg").bounding_box()
    for frac in (0.55, 0.8, 0.98):
        pg.mouse.move(bb["x"] + bb["width"] * frac, bb["y"] + bb["height"] * 0.5); pg.wait_for_timeout(120)
        tip = pg.inner_text("#line .tip"); yy = int(tip.split()[0]); okt = True
        for c in ["ARM", "GEO", "TUR", "POL", "DEU"]:
            e = exp("gdp_ph", c, yy)
            if e is not None: okt &= f"{HY[c]}\n${str(round(e, 1)).replace('.', ',')}" in tip or f"{HY[c]}\t${str(round(e, 1)).replace('.', ',')}" in tip
        check(f"hover box {yy}: every country's value right", okt, tip.replace("\n", " | "))
    pg.mouse.move(5, 5); pg.wait_for_timeout(100)
    check("hover box hides when the mouse leaves", not pg.is_visible("#line .tip"))
    check("line chart: dashed estimate lines for the 4 ILO countries, solid line for Armenia", pg.locator("#line path[stroke-dasharray]").count() == 4 and pg.locator('#line path[stroke-dasharray][stroke="#8A2BE2"]').count() == 0)
    # ---------- E. interaction (13) ----------
    fresh = b.new_page(); fresh.goto(URL); fresh.wait_for_selector("#big b")
    check("default countries: Georgia, Türkiye, Poland", fresh.evaluate("location.hash") == "#gdp_ph/GEO,TUR,POL"); fresh.close()
    check("4 countries chosen: Add button replaced by a line saying how to add another", pg.locator("#add").count() == 0 and pg.is_visible("#addP"))
    pg.click("#chips button[data-x=DEU]"); pg.wait_for_timeout(100)
    check("removing a country updates chips and address", pg.locator("#chips li:not(.yr)").count() == 4 and "DEU" not in pg.evaluate("location.hash"))
    pg.click("#add"); pg.wait_for_timeout(150)
    check("country list shows the 23 countries not chosen", pg.locator("#panel button").count() == 23)
    check("country list is grouped (4 groups)", pg.locator("#panel .pick-g").count() == 4)
    pg.click("#panel button[data-c=AZE]"); pg.wait_for_timeout(150)
    check("picking a country adds it", "AZE" in pg.evaluate("location.hash") and not pg.is_visible("#pick"))
    pg.click("#rank .br[data-r=AZE]"); pg.wait_for_timeout(150)
    check("clicking a ranking row removes a chosen country", "AZE" not in pg.evaluate("location.hash"))
    pg.click("#rank .br[data-r=KAZ]"); pg.wait_for_timeout(150)
    check("clicking a ranking row adds a country", "KAZ" in pg.evaluate("location.hash"))
    check("Armenia's own row cannot be pressed", pg.is_disabled("#rank .br[data-r=ARM]") and pg.locator("#chips li:not(.yr)").count() == 5)
    h = pg.evaluate("location.hash"); pg.reload(); pg.wait_for_timeout(700)
    check("countries kept after reload", pg.evaluate("location.hash") == h and pg.locator("#chips li:not(.yr)").count() == 5)
    pg.click(".lang button[data-l=en]"); pg.wait_for_timeout(200)
    check("language switch keeps the state", pg.evaluate("location.hash") == h and "lang=en" in pg.url)
    check("English: no Armenian letters in title, summary, method", not re.search("[Ա-և]", pg.inner_text("#title") + pg.inner_text("#stand") + pg.inner_text("#text") + pg.inner_text("#text .sec:first-child")))
    for bad in ["#toString/GEO", "#gdp_ph/constructor", "#gdp_ph/GEO,GEO,GEO", "#xx/XXX,,", "#gdp_ph/ARM"]:
        pg.evaluate(f"location.hash='{bad}'"); pg.wait_for_timeout(120)
    check("bad web addresses: no errors, no duplicates, no Armenia chip twice", not errs and pg.locator("#chips li:not(.yr)").count() <= 5 and pg.locator("#chips li:not(.yr):not(:has(.x))").count() == 1, errs)
    # ---------- F. layout, accessibility, speed (12) ----------
    pg.goto(URL); pg.wait_for_timeout(500)
    small = pg.evaluate("[...document.querySelectorAll('body *')].filter(e=>e.offsetParent!==null&&[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())&&e.tagName!=='SUP'&&!e.closest('.logo')&&parseFloat(getComputedStyle(e).fontSize)<16).length")
    check("no visible text smaller than 16 px", small == 0, small)
    grey = pg.evaluate("""[...document.querySelectorAll('body *')].filter(e=>e.offsetParent!==null&&[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())).map(e=>getComputedStyle(e).color).filter(c=>{const m=c.match(/\\d+/g).map(Number);const [r,g,b]=m;return Math.abs(r-g)<12&&Math.abs(g-b)<12&&r>60&&r<200})""")
    check("no grey text", not grey, grey[:3])
    contrast = pg.evaluate("""(()=>{const L=c=>{const m=c.match(/[\\d.]+/g).map(Number).slice(0,3).map(v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)});return .2126*m[0]+.7152*m[1]+.0722*m[2]};
      const bg=e=>{while(e){const c=getComputedStyle(e).backgroundColor;if(c&&!c.includes('rgba(0, 0, 0, 0)')&&c!=='transparent')return c;e=e.parentElement}return 'rgb(255,255,255)'};
      let worst=99;document.querySelectorAll('body *').forEach(e=>{if(e.closest('.hd'))return;if(e.offsetParent===null||![...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()))return;const a=L(getComputedStyle(e).color),b=L(bg(e));const r=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);if(r<worst)worst=r});return worst})()""")
    check("text contrast at least 4.5:1 everywhere", contrast >= 4.5, round(contrast, 2))
    check("charts have an accessible label", pg.locator("#line svg[aria-label]").count() == 1)
    check("every button has a visible name or label", pg.evaluate("[...document.querySelectorAll('button')].every(b=>(b.innerText.trim()||b.getAttribute('aria-label')))"))
    # every line and end dot must stay inside the plot area, for every measure and every country
    groups = [["GEO", "TUR", "POL", "DEU"], ["USA", "GBR", "FRA", "ITA"], ["AZE", "IRN", "RUS", "KAZ"], ["BLR", "UKR", "KGZ", "UZB"],
              ["TJK", "CZE", "SVK", "HUN"], ["ROU", "BGR", "EST", "LVA"], ["LTU", "MDA", "GEO", "USA"]]
    outside = []
    for m in ["gdp_ph", "gdp_pw", "gdp_pc", "k_ph", "avh", "tfp_rel"]:
        for gset in groups:
            pg.evaluate(f"location.hash='{m}/{','.join(gset)}'"); pg.wait_for_timeout(120)
            r = pg.evaluate(r"""(()=>{const s=document.querySelector('#line svg');const ys=[...s.querySelectorAll('.ax line')].map(l=>+l.getAttribute('y1'));
              const xs=[...s.querySelectorAll('.ax line')].map(l=>[+l.getAttribute('x1'),+l.getAttribute('x2')]);const top=Math.min(...ys),bot=Math.max(...ys),x0=xs[0][0],x1=xs[0][1];
              const pts=[];s.querySelectorAll('path').forEach(p=>(p.getAttribute('d').match(/-?[\d.]+,-?[\d.]+/g)||[]).forEach(q=>{const [x,y]=q.split(',').map(Number);pts.push([x,y])}));
              s.querySelectorAll('circle[cx]').forEach(c=>pts.push([+c.getAttribute('cx'),+c.getAttribute('cy')]));
              const bad=pts.filter(([x,y])=>y<top-0.5||y>bot+0.5||x<x0-0.5||x>x1+0.5);return [pts.length,bad.length]})()""")
            if r[0] == 0 or r[1]:
                outside.append((m, gset, r))
    check("charts: every line and dot stays inside the plot (6 measures x 27 countries)", not outside, outside[:3])
    pg.goto(URL); pg.wait_for_timeout(500)
    check("no failed requests (except optional web fonts)", not bad_req, bad_req[:3])
    for w in (320, 390, 768, 1280):
        pg.set_viewport_size({"width": w, "height": 800}); pg.goto(URL); pg.wait_for_timeout(500)
        sw = pg.evaluate("document.documentElement.scrollWidth"); ov = pg.evaluate("(()=>{const r=document.createRange();r.selectNodeContents(document.querySelector('#crumb'));const b=document.querySelector('.lang').getBoundingClientRect();return [...r.getClientRects()].some(a=>a.width&&a.right>b.left&&a.bottom>b.top&&a.top<b.bottom)})()")
        check(f"{w}px: no sideways scroll, header does not overlap", sw <= w and not ov, (sw, ov))
    check("no script errors in the whole run", not errs, errs[:3])
    b.close()
print(f"{sum(OK)} of {len(OK)} checks passed"); sys.exit(0 if all(OK) and len(OK) == 100 else 1)
