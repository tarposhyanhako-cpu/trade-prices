# Productivity page: 20 checks in a real browser against the page data. Usage: python3 check_page.py URL SITE_DIR
import json, sys, re
from playwright.sync_api import sync_playwright
URL, DIR = sys.argv[1], sys.argv[2]
D = json.load(open(f"{DIR}/data.json")); res = []
def check(n, name, ok, detail=""):
    res.append(ok); print(f"{'PASS' if ok else 'FAIL'} {n:2d} {name}" + ("" if ok else f" | {detail}"))
num = lambda s: float(re.sub(r"[^0-9.,-]", "", s).replace(",", "")) if re.search(r"\d", s) else None
yrs = D["years"]; iso = [c["iso3"] for c in D["countries"]]
def last(m, i):
    s = D["series"][m][i]
    for k in range(len(s) - 1, -1, -1):
        if s[k] is not None: return yrs[k], s[k]
check(1, "27 countries", len(iso) == 27)
check(2, "years 1990-2025", yrs[0] == 1990 and yrs[-1] == 2025)
check(3, "every measure has every country", all(set(D["series"][m]) == set(iso) for m in D["series"]))
check(4, "Armenia has every measure for 2025", all(D["series"][m]["ARM"][-1] is not None for m in D["series"]))
check(5, "growth accounting adds up", all(abs(r["g"] - r["h"] - r["k"] - r["t"]) < 0.02 for v in D["ga"].values() for r in v))
check(6, "TFP of the United States is 100", all(abs(v - 100) < 0.05 for v in D["series"]["tfp_rel"]["USA"] if v is not None))
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
    for w, tag in [(1280, "computer"), (390, "phone")]:
        pg = b.new_page(viewport={"width": w, "height": 900}); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(900)
        if tag == "computer":
            check(7, "no script errors", not errs, errs)
            y, v = last("gdp_ph", "ARM")
            check(8, "big number = Armenia per hour, latest year", abs(num(pg.inner_text("#big .v")) - v) < 0.06, (pg.inner_text("#big .v"), v))
            check(9, "default comparison: Georgia, Türkiye, Poland, Germany", pg.evaluate("location.hash") == "#gdp_ph/GEO,TUR,POL,DEU")
            rows = pg.eval_on_selector_all("#rank .br", "e=>e.map(x=>[x.querySelector('.bn').innerText,x.querySelector('.bv').innerText])")
            y = last("gdp_ph", "ARM")[0]; have = [i for i in iso if D["series"]["gdp_ph"][i][yrs.index(y)] is not None]
            check(10, "ranking has every country with data that year, sorted", len(rows) == len(have) and all(num(rows[i][1]) >= num(rows[i + 1][1]) for i in range(len(rows) - 1)), (len(rows), len(have)))
            exp = sorted(((D["series"]["gdp_ph"][i][yrs.index(y)], i) for i in have), reverse=True)
            check(11, "ranking values match the data", all(abs(num(r[1]) - e[0]) < 0.06 for r, e in zip(rows, exp)))
            check(12, "line chart: 5 countries, solid and dashed parts", pg.locator("#line path").count() == 10 and pg.locator("#line path[stroke-dasharray]").count() == 5)
            check(13, "growth accounting cards for 5 countries", pg.locator("#ga .gc").count() == 5)
            for m in ["gdp_pw", "gdp_pc", "tfp_rel", "k_ph", "avh"]:
                pg.click(f"#seg button[data-m={m}]"); pg.wait_for_timeout(150)
            y, v = last("avh", "ARM")
            check(14, "hours measure shows Armenia hours", abs(num(pg.inner_text("#big .v")) - v) < 1, (pg.inner_text("#big .v"), v))
            pg.click("#chips button[data-x=DEU]"); pg.wait_for_timeout(150); pg.click("#add"); pg.wait_for_timeout(200)
            check(15, "country list offers the 23 countries not shown", pg.locator("#panel .it").count() == 23, pg.locator("#panel .it").count())
            pg.click("#panel .it[data-c=AZE]"); pg.wait_for_timeout(200)
            check(16, "chosen country added and kept in the address", "AZE" in pg.evaluate("location.hash"))
            pg.click(".lang button[data-l=en]"); pg.wait_for_timeout(200)
            check(17, "English switch: no Armenian letters left in headings", not re.search("[Ա-և]", pg.inner_text("#title") + pg.inner_text("#tLine") + pg.inner_text("#tGa")))
            check(18, "download link points to the Excel file", pg.get_attribute(".dl", "href") == "productivity.xlsx" and pg.request.get(URL + "productivity.xlsx").status == 200)
            check(19, "sources named in the footer", all(k in pg.inner_text("footer") for k in ["World Bank", "ILO", "Penn World Table", "IMF"]))
        else:
            check(20, "phone: nothing wider than the screen", pg.evaluate("document.documentElement.scrollWidth") <= 391, pg.evaluate("document.documentElement.scrollWidth"))
    b.close()
print(f"{sum(res)} of {len(res)} checks passed"); sys.exit(0 if all(res) else 1)
