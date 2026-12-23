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
check(4, "Armenia: TFP exactly 2008-2024 (Armstat employment and hours)", [y for y, v in zip(yrs, D["series"]["tfp_rel"]["ARM"]) if v is not None] == list(range(2008, 2025)))
check(5, "Moldova shows no per-worker, per-hour or TFP values", all(v is None for m in ["gdp_pw", "gdp_ph", "tfp_rel"] for v in D["series"][m]["MDA"]))
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
    pg = b.new_page(viewport={"width": 1280, "height": 900}); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(900)
    check(6, "no script errors", not errs, errs)
    y, v = last("gdp_ph", "ARM")
    check(7, "big number = Armenia GDP per hour, latest year", abs(num(pg.inner_text("#big b")) - v) < 0.051, (pg.inner_text("#big b"), v))
    check(8, "Armenia's latest year is Armstat data, not marked as an estimate", "2024" in pg.inner_text("#big span") and "գնահատական" not in pg.inner_text("#big span"), pg.inner_text("#big span"))
    check(9, "no comparison sentence under the big number", pg.locator("#big .s").count() == 0, pg.inner_text("#big"))
    rows = pg.eval_on_selector_all("#rank .br", "e=>e.map(x=>[x.querySelector('span').innerText,x.querySelector('b').innerText])")
    have = sorted(((D["series"]["gdp_ph"][c][yrs.index(y)], HY[c]) for c in iso if D["series"]["gdp_ph"][c][yrs.index(y)] is not None), reverse=True)
    check(10, "ranking: names, order and values", [r[0] for r in rows] == [h[1] for h in have] and all(abs(num(r[1]) - h[0]) < 0.051 for r, h in zip(rows, have)))
    check(11, "ranking names the countries without data", all(HY[c] in pg.inner_text("#sRank") for c in ["MDA", "UKR"]), pg.inner_text("#sRank"))
    pt = pg.evaluate("""()=>{const s=document.querySelector('#line svg');const t=[...s.querySelectorAll('.ax text')].map(e=>[+e.getAttribute('y')-5,e.textContent]);
      const c=[...s.querySelectorAll('circle')].find(e=>e.getAttribute('fill')==='#8A2BE2');return {t,cy:+c.getAttribute('cy')}}""")
    (y0, l0), (y1, l1) = pt["t"][0], pt["t"][-1]
    val = num(l0) + (num(l1) - num(l0)) * (pt["cy"] - y0) / (y1 - y0)
    check(12, "line chart: Armenia's last point read back from the axis", abs(val - v) < 0.01 * num(l1), (val, v))
    check(13, "axis labels are not cut off", pg.evaluate("[...document.querySelectorAll('#line .ax text')].every(e=>e.getBBox().x>=0)"))
    pg.evaluate("location.hash='#gdp_ph/UKR,GEO'"); pg.wait_for_timeout(300)
    check(14, "a country without data is named, not dropped", pg.locator("#chips li:not(.yr)").count() == 3 and "Ուկրաինա" in pg.inner_text("#chips") and "Ուկրաինա" in pg.inner_text("#sRank"), pg.inner_text("#sRank"))
    for bad in ["#toString/GEO", "#gdp_ph/constructor", "#gdp_ph/GEO,GEO,GEO", "#nonsense/XXX"]:
        pg.evaluate(f"location.hash='{bad}'"); pg.wait_for_timeout(200)
    check(15, "bad web addresses cause no errors and no duplicates", not errs and pg.locator("#chips li:not(.yr)").count() <= 5, errs)
    pg.goto(URL + "#tfp_rel/"); pg.wait_for_timeout(600)
    check(16, "an empty comparison stays empty after reload", pg.locator("#chips li:not(.yr)").count() == 1)
    pg.goto(URL + "#gdp_pc/GEO"); pg.wait_for_timeout(600)
    check(17, "old link to another measure shows GDP per hour", pg.inner_text("#big span").startswith("ՀՆԱ մեկ աշխատաժամում"), pg.inner_text("#big span"))
    check(18, "estimate note names the ILO", "ԱՄԿ" in pg.inner_text("#estLine"), pg.inner_text("#estLine"))
    pg.click(".lang button[data-l=en]"); pg.wait_for_timeout(200)
    txt = pg.inner_text("body")
    check(19, "English: no Armenian letters in titles and notes", not re.search("[Ա-և]", pg.inner_text("#title") + pg.inner_text("#stand") + pg.inner_text("#text") + pg.inner_text("#tLine")))
    check(20, "money values are in US dollars at market exchange rates", "US dollars at market exchange rates" in pg.inner_text("#sLine") and "PPP" not in pg.inner_text("#sLine"), pg.inner_text("#sLine"))
    small = pg.evaluate("[...document.querySelectorAll('body *')].filter(e=>e.childNodes.length&&[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())&&e.offsetParent!==null&&e.tagName!=='SUP'&&!e.closest('.logo')&&parseFloat(getComputedStyle(e).fontSize)<16).map(e=>e.tagName+':'+e.textContent.slice(0,20))")
    check(21, "no visible text smaller than 16 px", not small, small[:5])
    check(22, "Excel and CSV downloads work", pg.request.get(URL + "productivity.xlsx").status == 200 and pg.request.get(URL + "productivity.csv").status == 200)
    for w in (320, 390, 768):
        pg.set_viewport_size({"width": w, "height": 800}); pg.goto(URL); pg.wait_for_timeout(500)
        sw = pg.evaluate("document.documentElement.scrollWidth"); ov = pg.evaluate("(()=>{const r=document.createRange();r.selectNodeContents(document.querySelector('#crumb'));const b=document.querySelector('.lang').getBoundingClientRect();return [...r.getClientRects()].some(a=>a.width&&a.right>b.left&&a.bottom>b.top&&a.top<b.bottom)})()")
        if sw > w or ov: check(23, f"no sideways scroll and no header overlap at {w}px", False, (sw, ov)); break
    else: check(23, "no sideways scroll and no header overlap at 320, 390, 768 px", True)
    check(24, "still no script errors at the end", not errs, errs)
    b.close()
print(f"{sum(res)} of {len(res)} checks passed"); sys.exit(0 if all(res) else 1)
