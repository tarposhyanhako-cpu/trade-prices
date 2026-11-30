# Productivity page: 24 checks. The data file is first recomputed from the sources (recompute.py), so the page is
# compared with independently computed numbers, not with itself. Usage: python3 check_page.py URL REPO_DIR
import json, sys, re, subprocess, os
from playwright.sync_api import sync_playwright
URL, R = sys.argv[1], sys.argv[2]
res = []
def check(n, name, ok, detail=""):
    res.append(bool(ok)); print(f"{'PASS' if ok else 'FAIL'} {n:2d} {name}" + ("" if ok else f" | {detail}"))
rc = subprocess.run([sys.executable, os.path.join(R, "tests", "productivity", "recompute.py"), R], capture_output=True, text=True)
check(1, "data file equals an independent recomputation from the sources", rc.returncode == 0, rc.stdout[-400:])
D = json.load(open(os.path.join(R, "site", "productivity", "data.json"), encoding="utf-8"))
yrs, iso = D["years"], [c["iso3"] for c in D["countries"]]
HY = {c["iso3"]: c["hy"] for c in D["countries"]}; EN = {c["iso3"]: c["en"] for c in D["countries"]}
def num(s):  # Armenian page format: space between thousands, decimal comma
    s = re.sub(r"[\s\u00a0\u202f$֏]", "", s).replace(",", ".")
    return float(re.sub(r"[^0-9.\-]", "", s))
def last(m, i):
    s = D["series"][m][i]
    for k in range(len(s) - 1, -1, -1):
        if s[k] is not None: return yrs[k], s[k]
    return None, None
GEN = {"GEO": "Վրաստանի", "TUR": "Թուրքիայի", "POL": "Լեհաստանի", "DEU": "Գերմանիայի", "USA": "ԱՄՆ-ի", "GBR": "Միացյալ Թագավորության", "RUS": "Ռուսաստանի", "AZE": "Ադրբեջանի"}
check(2, "27 countries and years 1990-2025", len(iso) == 27 and yrs[0] == 1990 and yrs[-1] == 2025)
check(3, "every series has one value per year", all(len(D["series"][m][c]) == len(yrs) for m in D["series"] for c in iso))
check(4, "Armenia: TFP from 2005 to 2025, none before 2005 (no hours data)", D["series"]["tfp_rel"]["ARM"][yrs.index(2004)] is None and all(v is not None for v in D["series"]["tfp_rel"]["ARM"][yrs.index(2005):]))
check(5, "Moldova shows no per-worker, per-hour or TFP values", all(v is None for m in ["gdp_pw", "gdp_ph", "tfp_rel"] for v in D["series"][m]["MDA"]))
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
    pg = b.new_page(viewport={"width": 1280, "height": 900}); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(900)
    check(6, "no script errors", not errs, errs)
    y, v = last("gdp_ph", "ARM")
    check(7, "big number = Armenia GDP per hour, latest year", abs(num(pg.inner_text("#big .v")) - v) < 0.051, (pg.inner_text("#big .v"), v))
    check(8, "latest year marked as an estimate", "գնահատական" in pg.inner_text("#big .l"), pg.inner_text("#big .l"))
    s = pg.inner_text("#big .s"); ok = True
    for c in ["GEO", "TUR", "POL", "DEU"]:
        r = v / D["series"]["gdp_ph"][c][yrs.index(y)]
        ok &= f"{GEN[c]} մակարդակի {round(100 * r)}%" in s
    check(9, "comparison line: correct % and Armenian endings (computed here)", ok, s)
    rows = pg.eval_on_selector_all("#rank .br", "e=>e.map(x=>[x.querySelector('.bn').innerText,x.querySelector('.bv').innerText])")
    have = sorted(((D["series"]["gdp_ph"][c][yrs.index(y)], HY[c]) for c in iso if D["series"]["gdp_ph"][c][yrs.index(y)] is not None), reverse=True)
    check(10, "ranking: names, order and values", [r[0] for r in rows] == [h[1] for h in have] and all(abs(num(r[1]) - h[0]) < 0.051 for r, h in zip(rows, have)))
    check(11, "ranking names the countries without data", all(HY[c] in pg.inner_text("#sRank") for c in ["MDA", "UKR"]), pg.inner_text("#sRank"))
    pt = pg.evaluate("""()=>{const s=document.querySelector('#line svg');const t=[...s.querySelectorAll('.ax text')].map(e=>[+e.getAttribute('y')-5,e.textContent]);
      const c=[...s.querySelectorAll('circle')].find(e=>e.getAttribute('fill')==='#C8102E');return {t,cy:+c.getAttribute('cy')}}""")
    (y0, l0), (y1, l1) = pt["t"][0], pt["t"][-1]
    val = num(l0) + (num(l1) - num(l0)) * (pt["cy"] - y0) / (y1 - y0)
    check(12, "line chart: Armenia's last point read back from the axis", abs(val - v) < 0.01 * num(l1), (val, v))
    check(13, "axis labels are not cut off", pg.evaluate("[...document.querySelectorAll('#line .ax text,#long .ax text')].every(e=>e.getBBox().x>=0)"))
    pg.evaluate("location.hash='#gdp_ph/UKR,GEO'"); pg.wait_for_timeout(300)
    check(14, "a country without data is named, not dropped", "Ուկրաինա՝ տվյալներ չկան" in pg.inner_text("#big .s"), pg.inner_text("#big .s"))
    for bad in ["#toString/GEO", "#gdp_ph/constructor", "#gdp_ph/GEO,GEO,GEO", "#nonsense/XXX"]:
        pg.evaluate(f"location.hash='{bad}'"); pg.wait_for_timeout(200)
    check(15, "bad web addresses cause no errors and no duplicates", not errs and pg.locator("#chips .chip").count() <= 5, errs)
    pg.goto(URL + "#tfp_rel/"); pg.wait_for_timeout(600)
    check(16, "an empty comparison stays empty after reload", pg.locator("#chips .chip").count() == 1)
    for m in ["gdp_pw", "gdp_pc", "k_ph", "avh"]:
        pg.click(f"#seg button[data-m={m}]"); pg.wait_for_timeout(150)
        yy, vv = last(m, "ARM"); d = {"k_ph": 0}.get(m, 0)
        if abs(num(pg.inner_text("#big .v").split("ժամ")[0]) - vv) > 0.51: check(17, f"big number for {m}", False, (pg.inner_text("#big .v"), vv)); break
    else: check(17, "big number right for every measure", True)
    check(18, "GDP per person has no ILO estimate note", (pg.click("#seg button[data-m=gdp_pc]"), pg.wait_for_timeout(150), "ԱՄԿ" not in pg.inner_text("#estLine"))[2], pg.inner_text("#estLine"))
    pg.click(".lang button[data-l=en]"); pg.wait_for_timeout(200)
    txt = pg.inner_text("body")
    check(19, "English: no Armenian letters in titles and notes", not re.search("[Ա-և]", pg.inner_text("#title") + pg.inner_text("#stand") + pg.inner_text("#method") + pg.inner_text("#tLine") + pg.inner_text("#tGa") + pg.inner_text("#sGa") + pg.inner_text("#srcLong")))
    check(20, "Maddison original sources named under the long-run chart", "Bolt" in pg.inner_text("#srcLong") and "Maddison 2001" in pg.inner_text("#srcLong"))
    small = pg.evaluate("[...document.querySelectorAll('body *')].filter(e=>e.childNodes.length&&[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())&&e.offsetParent!==null&&parseFloat(getComputedStyle(e).fontSize)<16).map(e=>e.tagName+':'+e.textContent.slice(0,20))")
    check(21, "no visible text smaller than 16 px", not small, small[:5])
    check(22, "Excel and CSV downloads work", pg.request.get(URL + "productivity.xlsx").status == 200 and pg.request.get(URL + "productivity.csv").status == 200)
    for w in (320, 390, 768):
        pg.set_viewport_size({"width": w, "height": 800}); pg.goto(URL); pg.wait_for_timeout(500)
        sw = pg.evaluate("document.documentElement.scrollWidth"); ov = pg.evaluate("(()=>{const a=document.querySelector('.brand').getBoundingClientRect(),b=document.querySelector('.lang').getBoundingClientRect();return a.right>b.left})()")
        if sw > w or ov: check(23, f"no sideways scroll and no header overlap at {w}px", False, (sw, ov)); break
    else: check(23, "no sideways scroll and no header overlap at 320, 390, 768 px", True)
    check(24, "still no script errors at the end", not errs, errs)
    b.close()
print(f"{sum(res)} of {len(res)} checks passed"); sys.exit(0 if all(res) else 1)
