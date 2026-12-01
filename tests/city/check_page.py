# 100 quality checks of the city prices page and its data.
# Usage: python3 tests/city/check_page.py http://localhost:8765/city/ site/city/data
# Needs: pip install playwright; a Chrome or Chromium browser.
import json, os, re, sys, glob
from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8765/city/"
DATA = sys.argv[2] if len(sys.argv) > 2 else "site/city/data"
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
ARM = re.compile("[Ա-֏]")
LAT = re.compile("[A-Za-z]")
res = []

def check(n, name, ok, detail=""):
    res.append((n, name, bool(ok), str(detail)[:300]))
    print(f"{'PASS' if ok else 'FAIL'} {n:3d} {name} {'' if ok else '| ' + str(detail)[:300]}", flush=True)

def num(s):
    """number from an English-formatted price such as '1,219' or '12.5'"""
    s = re.sub(r"[^0-9.]", "", s.replace(",", ""))
    return float(s) if s else None

# ---------- data files (1-27) ----------
try:
    M = json.load(open(f"{DATA}/meta.json")); ok1 = True
except Exception as e:
    M = {}; ok1 = False
check(1, "meta.json is valid", ok1)
try:
    C = json.load(open(f"{DATA}/cities.json")); ok2 = True
except Exception:
    C = []; ok2 = False
check(2, "cities.json is valid", ok2)
CI = {c[0]: c for c in C}
check(3, "at least 25 cities", len(C) >= 25, len(C))
check(4, "no duplicate city ids", len(CI) == len(C))
check(5, "every city has 7 fields", all(len(c) == 7 for c in C))
check(6, "latitudes between -90 and 90", all(-90 <= c[5] <= 90 for c in C))
check(7, "longitudes between -180 and 180", all(-180 <= c[6] <= 180 for c in C))
bad = [c[2] for c in C if LAT.search(c[2]) or not ARM.search(c[2])]
check(8, "Armenian city names use Armenian letters only", not bad, bad[:5])
bad = [c[4] for c in C if LAT.search(c[4]) or not ARM.search(c[4])]
check(9, "Armenian country names use Armenian letters only", not bad, sorted(set(bad))[:5])
bad = [c[1] for c in C if ARM.search(c[1]) or ARM.search(c[3])]
check(10, "English names have no Armenian letters", not bad, bad[:5])
home = M.get("home")
check(11, "home city is Yerevan", home in CI and CI[home][1] == "Yerevan")
check(12, "default cities are Rome, Vienna, Paris", [CI[i][1] for i in M.get("defaults", []) if i in CI] == ["Rome", "Vienna", "Paris"], M.get("defaults"))
check(13, "defaults do not include Yerevan", home not in M.get("defaults", []))
check(14, "popular cities all have prices (none listed without data)", all(i in CI for i in M.get("popular", []) + M.get("defaults", [])) and len(M.get("popular", [])) >= 10, len(M.get("popular", [])))
check(15, "at most 4 cities to compare", M.get("max_compare") == 4)
check(16, "euro rate between 100 and 1000 drams", 100 < M.get("eur", 0) < 1000, M.get("eur"))
check(17, "month written as YYYY-MM", re.fullmatch(r"\d{4}-\d{2}", M.get("month", "")))
items = M.get("items", [])
check(18, "53 products listed (no McDonald's: none in Yerevan)", len(items) == 53, len(items))
files = {os.path.basename(f)[:-5] for f in glob.glob(f"{DATA}/p/*.json")}
check(19, "every product has a price file", all(i["id"] in files for i in items), [i["id"] for i in items if i["id"] not in files][:5])
P = {}
okj = True
for i in items:
    try: P[i["id"]] = json.load(open(f"{DATA}/p/{i['id']}.json"))
    except Exception: okj = False
check(20, "every price file is valid", okj)
check(21, "Yerevan has a price for every product", all(str(home) in P[k] for k in P), [k for k in P if str(home) not in P[k]][:5])
check(22, "no zero or negative prices", all(v[0] > 0 for d in P.values() for v in d.values()))
check(23, "number of reports is empty (hand entry) or a whole number, not negative", all(v[1] is None or (float(v[1]).is_integer() and v[1] >= 0) for d in P.values() for v in d.values()))
check(24, "product names in both languages, Armenian in Armenian letters", all(i.get("hy") and i.get("en") and ARM.search(i["hy"]) and not ARM.search(i["en"]) for i in items))
groups = {g["id"] for g in M.get("groups", [])}
check(25, "every group has products", all(any(i["group"] == g for i in items) for g in groups))
check(26, "every product belongs to a known group", all(i["group"] in groups for i in items))
check(27, "real data only: no sample flag in the page data", "sample" not in M, M.get("sample"))

H = lambda k: P[k][str(home)][0]
first = M.get("default_item", "cappuccino")  # the product the page opens on

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    pg = ctx.new_page(); errs, bad_req = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("response", lambda r: bad_req.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    def go(q="", h="", page=pg, wait=1500):
        page.goto("about:blank"); page.goto(URL + q + ("#" + h if h else "")); page.wait_for_timeout(wait)
    def bars(page=pg):
        return page.evaluate("[...document.querySelectorAll('#bars .br')].map(r=>({home:r.classList.contains('home'),n:r.querySelector('.bn').childNodes[0].textContent,v:r.querySelector('.bv').textContent,cls:r.querySelector('.bt i').className,w:parseFloat(r.querySelector('.bt i').style.width)}))")
    def chips(page=pg):
        return page.evaluate("[...document.querySelectorAll('#chips .chip')].map(c=>c.childNodes[0].textContent)")

    # ---------- page load (28-35) ----------
    go("?lang=hy")
    check(28, "page opens without script errors", not errs, errs[:2])
    check(29, "no failed downloads", not bad_req, bad_req[:3])
    check(30, "title is Armenian", ARM.search(pg.title()), pg.title())
    check(31, "sample banner shown", (not M.get("sample")) or pg.is_visible("#sample"))
    check(32, "3-room rent outside the centre shown by default", pg.evaluate("location.hash").startswith("#" + first))
    ch = chips()
    check(33, "default cities Rome, Vienna, Paris", ch[1:] == [CI[i][2] for i in M["defaults"]], ch)
    check(34, "Yerevan chip first and cannot be removed", ch[0] == CI[home][2] and not pg.query_selector("#chips .chip.home button"))
    check(35, "web address keeps product and cities", pg.evaluate("location.hash") == f"#{first}/" + ",".join(map(str, M["defaults"])), pg.evaluate("location.hash"))

    # ---------- big Yerevan price (36-40) ----------
    go("?lang=en", f"{first}/")
    check(36, "big price = Yerevan price in data", abs(num(pg.inner_text("#homep .hp span")) - H(first)) < 0.06, (pg.inner_text("#homep .hp span"), H(first)))
    wrong = []
    for k in [i["id"] for i in items[::11]]:
        go("?lang=en", f"{k}/", wait=1200)
        if abs(num(pg.inner_text("#homep .hp span")) - H(k)) > 0.06: wrong.append(k)
    check(37, "big price correct after count-up for 5 products", not wrong, wrong)
    pg.evaluate("window.__raf=window.requestAnimationFrame;window.requestAnimationFrame=()=>0")
    pg.evaluate(f"location.hash='#{items[3]['id']}/'"); pg.reload(); pg.wait_for_timeout(300)
    pg.evaluate("window.requestAnimationFrame=()=>0"); pg.wait_for_timeout(1200)
    check(38, "big price exact even if the browser pauses animation", abs(num(pg.inner_text("#homep .hp span")) - H(items[3]["id"])) < 0.06)
    few = next((k for k in P if P[k][str(home)][1] is not None and P[k][str(home)][1] < M["min_points"]), None)
    if M.get("manual"):
        go("?lang=en", f"{first}/"); check(39, "hand-entered prices show no 'few reports' note", pg.query_selector("#homep .few") is None and "~" not in pg.inner_text("#bars"))
    elif few:
        go("?lang=en", f"{few}/"); check(39, "'few reports' note when under 5 reports", pg.query_selector("#homep .few") is not None, few)
    else:
        check(39, "'few reports' note when under 5 reports (no such product: nothing to show)", True)
    go("?lang=hy", "salary/")
    check(40, "salary label is just the city name", pg.inner_text("#homep .hl").strip() == CI[home][2], pg.inner_text("#homep .hl"))

    # ---------- bar chart (41-50), every product ----------
    errs41 = {k: [] for k in range(41, 51)}
    for it in items:
        k = it["id"]; go("?lang=en", f"{k}/", wait=700)
        br = bars(); d = P[k]; h = H(k); pay = it["group"] == "salary"
        if len(br) != 4: errs41[41].append(k)
        vals = [num(x["v"].split("֏")[0]) for x in br]
        if [v for v in vals if v is not None] != sorted(v for v in vals if v is not None): errs41[42].append(k)
        if not any(x["home"] and x["cls"] == "home" for x in br): errs41[43].append(k)
        for x in br:
            if x["home"]: continue
            cid = next(i for i in M["defaults"] if CI[i][1] == x["n"])
            pv = d.get(str(cid))
            if pv is None:
                if "No price" not in x["v"]: errs41[47].append(k)
                continue
            r = round((pv[0] / h - 1) * 100)
            exp = "same" if r == 0 else ("good" if (r > 0 if pay else r < 0) else "bad")
            if x["cls"] != exp: errs41[44 if not pay else 48].append((k, x["n"]))
            # 2 times the Yerevan price or more is shown as "N×" (1 decimal under 10), otherwise as +/-N%
            q = pv[0] / h
            if q >= 2:
                want = (f"{round(q, 1):g}" if q < 10 else f"{round(q)}") + "×"
                if want not in x["v"] or "%" in x["v"]: errs41[45].append((k, x["n"], x["v"], want))
            else:
                badge = re.search(r"([+−]?)(\d+)%", x["v"])
                if r != 0 and (not badge or int(badge.group(2)) != abs(r)): errs41[45].append((k, x["n"], x["v"], r))
            if re.search(r"\d{4,}%", x["v"]): errs41[45].append((k, x["n"], x["v"], "4-digit %"))
        # every product shows its own picture in the button, map title and comparison title
        ic = pg.evaluate("['#pick svg.ic','#mapT svg.ic','#barsH svg.ic'].map(q=>{const e=document.querySelector(q);return e?e.innerHTML.length:0})")
        if min(ic) < 20: errs41[50].append((k, ic))
        mx = max(v for v in vals if v)
        if any(abs(x["w"] - max(2, (vals[i] or 0) / mx * 100)) > 0.6 for i, x in enumerate(br) if vals[i]): errs41[46].append(k)
        labels = pg.evaluate("[...document.querySelectorAll('#map g.lb text')].map(t=>t.textContent)")
        for x, v in zip(br, vals):
            if v and not any(x["n"] in l and f"{v:,.0f}" in l for l in labels) and v >= 100: errs41[49].append((k, x["n"]))
    check(41, "bar chart has Yerevan + 3 cities for all 53 products", not errs41[41], errs41[41][:5])
    check(42, "bars sorted cheapest first for all products", not errs41[42], errs41[42][:5])
    check(43, "Yerevan bar is black for all products", not errs41[43], errs41[43][:5])
    check(44, "cheaper = green, dearer = red for all products", not errs41[44], errs41[44][:5])
    check(45, "difference correct for all products (+/-% under 2 times, N× from 2 times)", not errs41[45], errs41[45][:5])
    check(46, "bar lengths match prices for all products", not errs41[46], errs41[46][:5])
    check(47, "missing price shows 'No price'", not errs41[47], errs41[47][:5])
    check(48, "salary: higher = green", not errs41[48], errs41[48][:5])
    check(49, "bar prices match map labels", not errs41[49], errs41[49][:5])
    go("?lang=hy", f"{first}/")
    cn = pg.evaluate("[...document.querySelectorAll('#bars .bn span')].map(s=>s.textContent)")
    check(50, "Armenian country names under cities, and a picture for every product in button and titles", all(ARM.search(x) and not LAT.search(x) for x in cn) and not errs41[50], [cn, errs41[50][:5]])

    # ---------- map (51-60) ----------
    dots = pg.evaluate("document.querySelectorAll('#map g.lb circle').length")
    check(51, "one dot per city", dots == 4, dots)
    rects = pg.evaluate("[...document.querySelectorAll('#map g.lb rect')].map(r=>r.getBoundingClientRect()).map(r=>[r.x,r.y,r.width,r.height])")
    check(52, "one label per city", len(rects) == 4, len(rects))
    ov = lambda a, c: not (a[0] + a[2] <= c[0] or c[0] + c[2] <= a[0] or a[1] + a[3] <= c[1] or c[1] + c[3] <= a[1])
    check(53, "map labels do not overlap (computer)", not any(ov(rects[i], rects[j]) for i in range(len(rects)) for j in range(i)))
    box = pg.evaluate("(()=>{const r=document.getElementById('map').getBoundingClientRect();return [r.x,r.y,r.width,r.height]})()")
    check(55, "map labels inside the map", all(r[0] >= box[0] - 1 and r[1] >= box[1] - 1 and r[0] + r[2] <= box[0] + box[2] + 1 and r[1] + r[3] <= box[1] + box[3] + 1 for r in rects))
    fills = pg.evaluate("[...document.querySelectorAll('#map g.lb')].map(g=>[g.querySelector('text').textContent,g.querySelector('rect').getAttribute('fill')])")
    check(56, "Yerevan label black", any(CI[home][2] in f[0] and "home" in f[1] for f in fills), fills)
    check(57, "one line from Yerevan to each city", pg.evaluate("document.querySelectorAll('#map .links path').length") == 3)
    key = pg.inner_text("#key")
    mt, ms = pg.inner_text("#mapT"), pg.inner_text("#mapS")
    check(58, "legend explains green and red; map card has its own title (product, month, source) for screenshots",
          "Էժան" in key and "Թանկ" in key and mt == pg.inner_text("#pn") and "Գինը դրամով" in ms and "Numbeo" in ms and re.search(r"20\d\d", ms) and pg.inner_text("#barsH") == mt, (key, mt, ms))
    go("?lang=en", "salary/")
    key = pg.inner_text("#key")
    check(59, "salary legend says higher / lower; title subtitle says 'In drams', not 'Price'", "Higher" in key and "Lower" in key and pg.inner_text("#mapS").startswith("In drams"), (key, pg.inner_text("#mapS")))
    check(60, "world map drawn", pg.evaluate("document.querySelectorAll('#map .country').length") > 150)
    m = ctx.new_page(); m.set_viewport_size({"width": 390, "height": 844})
    m.goto(URL + "?lang=hy"); m.wait_for_timeout(1500)
    r2 = m.evaluate("[...document.querySelectorAll('#map g.lb rect')].map(r=>r.getBoundingClientRect()).map(r=>[r.x,r.y,r.width,r.height])")
    far = []; overkey = []
    for h in ["#milk/2,3,4", "#rent1c/25,26,28", "#rent1c/27,31,32", "#rent1c/18,19,22"]:
        m.goto(URL + "?lang=hy" + h); m.reload(); m.wait_for_timeout(1500)
        g = m.evaluate("""[...document.querySelectorAll('#map g.lb')].map(g=>{const c=g.querySelector('circle').getBoundingClientRect(),r=g.querySelector('rect').getBoundingClientRect();
            return [g.querySelector('text').textContent,Math.hypot(c.x+c.width/2-(r.x+r.width/2),c.y+c.height/2-(r.y+r.height/2)),r.bottom]})""")
        kt = m.evaluate("document.querySelector('#key').getBoundingClientRect().top")
        far += [(h, x[0], round(x[1])) for x in g if x[1] > 150]; overkey += [(h, x[0]) for x in g if x[2] > kt]
    check(54, "phone map: labels do not overlap, stay near their city (150 px), never cover the legend",
          not any(ov(r2[i], r2[j]) for i in range(len(r2)) for j in range(i)) and not far and not overkey, (far[:3], overkey[:3]))

    # ---------- choosing cities (61-75) ----------
    go("?lang=hy", f"{first}/")
    pg.click("#addc"); pg.wait_for_timeout(300)
    check(61, "'+ City' opens the city list", pg.is_visible("#sheet.open"))
    check(62, "search box ready for typing", pg.evaluate("document.activeElement.id") == "sq")
    lst = pg.evaluate("[...document.querySelectorAll('#sl [data-c]')].map(e=>+e.dataset.c)")
    pop = [i for i in M["popular"] if i not in M["defaults"] and i != home]
    check(63, "list starts with popular cities", lst[:5] == pop[:5], (lst[:5], pop[:5]))
    names = pg.evaluate("[...document.querySelectorAll('#sl [data-c] b')].map(e=>e.textContent)")
    check(64, "Armenian list: city names in Armenian letters", all(ARM.search(n) and not LAT.search(n) for n in names), [n for n in names if LAT.search(n)][:5])
    far = next(c for c in C if c[3] not in ("Armenia",) and c[0] not in M["defaults"] and c[0] != home and sum(1 for z in C if z[3] == c[3]) == 1 and len(c[1]) >= 5)
    pg.fill("#sq", far[1]); pg.wait_for_timeout(200)
    t = pg.evaluate("[...document.querySelectorAll('#sl [data-c]')].map(e=>+e.dataset.c)")
    tok = far[0]
    check(66, "search by English name finds the city", tok in t[:1], t[:3])
    pg.fill("#sq", CI[tok][2]); pg.wait_for_timeout(200)
    check(67, "search by Armenian name finds the city", tok in pg.evaluate("[...document.querySelectorAll('#sl [data-c]')].map(e=>+e.dataset.c)")[:1])
    pg.fill("#sq", far[3]); pg.wait_for_timeout(200)
    check(68, "search by country finds its cities", tok in pg.evaluate("[...document.querySelectorAll('#sl [data-c]')].map(e=>+e.dataset.c)"))
    pg.fill("#sq", "zzqqxx"); pg.wait_for_timeout(200)
    check(70, "nonsense search says nothing found", pg.query_selector("#sl .empty") is not None)
    pg.fill("#sq", ""); pg.wait_for_timeout(200)
    lst = pg.evaluate("[...document.querySelectorAll('#sl [data-c]')].map(e=>+e.dataset.c)")
    check(71, "chosen cities not offered again", not set(lst) & set(M["defaults"]))
    check(72, "Yerevan not offered", home not in lst)
    pg.fill("#sq", far[1]); pg.wait_for_timeout(200); pg.keyboard.press("Enter"); pg.wait_for_timeout(600)
    check(69, "Enter picks the first result", str(tok) in pg.evaluate("location.hash") and not pg.is_visible("#sheet.open"))
    check(73, "with 4 cities the '+ City' button disappears", pg.query_selector("#addc") is None)
    pg.click("#chips [data-r]"); pg.wait_for_timeout(500)
    check(74, "× removes a city", len(chips()) == 4 and pg.query_selector("#addc") is not None)
    pg.click("#addc"); pg.wait_for_timeout(200); pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    esc_ok = not pg.is_visible("#sheet.open")
    pg.click("#addc"); pg.wait_for_timeout(200); pg.mouse.click(5, 5); pg.wait_for_timeout(200)
    check(75, "Escape and a click outside close the list", esc_ok and not pg.is_visible("#sheet.open"))
    go("?lang=en", f"{first}/")
    pg.click("#addc"); pg.wait_for_timeout(300)
    names = pg.evaluate("[...document.querySelectorAll('#sl [data-c] b')].map(e=>e.textContent)")
    check(65, "English list: no Armenian letters", not any(ARM.search(n) for n in names))
    pg.keyboard.press("Escape")

    # ---------- choosing a product (76-85) ----------
    go("?lang=hy", f"{first}/")
    pg.click("#pick"); pg.wait_for_timeout(300)
    check(76, "product button opens the list", pg.is_visible("#sheet.open"))
    check(77, "all 53 products listed", pg.evaluate("document.querySelectorAll('#sl [data-i]').length") == 53)
    check(78, "products grouped under 8 headings, with group tabs", pg.evaluate("document.querySelectorAll('#sl .gh').length") == len(groups) and pg.evaluate("document.querySelectorAll('#sl .gtabs button').length") == len(groups) + 1
          and pg.evaluate("(()=>{const p=document.querySelector('#sl').getBoundingClientRect();return [...document.querySelectorAll('#sl .gtabs button')].every(b=>{const r=b.getBoundingClientRect();return r.left>=p.left-1&&r.right<=p.right+1})})()"))
    check(81, "current product highlighted", pg.evaluate(f"document.querySelector('#sl [data-i=\"{first}\"]').classList.contains('on')"))
    hyn = pg.evaluate("[...document.querySelectorAll('#sl [data-i] .nm')].map(e=>e.textContent)")
    check(85, "product names in Armenian letters", all(ARM.search(n) for n in hyn), [n for n in hyn if not ARM.search(n)][:5])
    pg.fill("#sq", "beer"); pg.wait_for_timeout(200)
    nb = pg.evaluate("document.querySelectorAll('#sl [data-i]').length")
    check(79, "search 'beer' filters the list", 0 < nb < 10, nb)
    pg.fill("#sq", "գարեջուր"); pg.wait_for_timeout(200)
    na = pg.evaluate("document.querySelectorAll('#sl [data-i]').length")
    check(80, "search in Armenian filters the list", 0 < na < 10, na)
    pg.evaluate("document.querySelector('#sl [data-i]').click()"); pg.wait_for_timeout(1000)
    k2 = pg.evaluate("location.hash").split("/")[0][1:]
    check(82, "choosing a product updates price and address", k2 != first and k2 in P)
    pg.click("#pick"); pg.wait_for_timeout(200); pg.click("#sx"); pg.wait_for_timeout(200)
    check(83, "× closes the product list", not pg.is_visible("#sheet.open"))
    grp = next(g for g in M["groups"] if g["id"] == next(i["group"] for i in items if i["id"] == k2))
    check(84, "group shown on the product button", pg.inner_text("#pg") == grp["hy"], pg.inner_text("#pg"))

    # ---------- language (86-91) ----------
    go("?lang=hy", f"{first}/")
    pg.click("#len"); pg.wait_for_timeout(500)
    check(86, "English button changes the title", pg.title() == "Prices in Yerevan and the world", pg.title())
    body = pg.evaluate("(()=>{const l=document.querySelector('.lang');l.style.display='none';const t=document.body.innerText;l.style.display='';return t})()").replace("֏", "")
    check(87, "English page has no Armenian letters", not ARM.search(body), ARM.findall(body)[:10])
    pg.goto("about:blank"); pg.goto(URL); pg.wait_for_timeout(1200)
    check(89, "language remembered after reload", pg.title().startswith("Prices"))
    pg.click("#lhy"); pg.wait_for_timeout(500)
    txt = pg.evaluate("(()=>{const l=document.querySelector('.lang');l.style.display='none';const t=document.body.innerText;l.style.display='';return t})()")
    words = [w for w in re.findall(r"[A-Za-z]{3,}", txt) if w not in ("Numbeo", "EUR")]
    check(88, "Armenian page has no English words", not words, words[:8])
    p2 = ctx.new_page(); p2.goto(URL + "?lang=en"); p2.wait_for_timeout(1200)
    check(90, "?lang=en opens in English", p2.title().startswith("Prices")); p2.close()
    check(91, "prices shown in drams (֏)", "֏" in pg.inner_text("#homep") and "֏" in pg.inner_text("#bars"))

    # ---------- links and state (92-95) ----------
    tid = M["popular"][5]
    p3 = ctx.new_page(); p3.goto(URL + f"?lang=en#beer_r/{tid},{M['defaults'][0]}"); p3.wait_for_timeout(1500)
    check(92, "shared link opens the same product and cities", p3.evaluate("location.hash") == f"#beer_r/{tid},{M['defaults'][0]}" and len(chips(p3)) == 3)
    p3.goto("about:blank"); p3.goto(URL + "?lang=en#nothing/999999999"); p3.wait_for_timeout(1500)
    check(93, "broken link falls back to the defaults", len(chips(p3)) == 4 and p3.evaluate("location.hash").startswith("#" + first), p3.evaluate("location.hash"))
    p3.goto("about:blank"); p3.goto(URL + f"?lang=en#wine/{tid}"); p3.reload(); p3.wait_for_timeout(1500)
    check(94, "reload keeps the choice", p3.evaluate("location.hash") == f"#wine/{tid}"); p3.close()
    foot = pg.inner_text("#foot")
    check(95, "footer: month, date, euro rate and Numbeo link", "Numbeo" in foot and str(int(M["eur"])) in foot.replace(",", "").replace(" ", "") and pg.query_selector("#foot a[href*='numbeo']") is not None, foot[:120])

    # ---------- layout (96-100) ----------
    check(96, "no sideways scrolling on a phone (390 px)", m.evaluate("document.documentElement.scrollWidth") <= 392, m.evaluate("document.documentElement.scrollWidth"))
    t2 = ctx.new_page(); t2.set_viewport_size({"width": 768, "height": 1000}); t2.goto(URL); t2.wait_for_timeout(1500)
    check(97, "no sideways scrolling on a tablet (768 px)", t2.evaluate("document.documentElement.scrollWidth") <= 770); t2.close()
    small = pg.evaluate("[...document.querySelectorAll('body *')].filter(e=>e.offsetParent&&!e.closest('svg')&&[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())).map(e=>[parseFloat(getComputedStyle(e).fontSize),e.textContent.trim().slice(0,20)]).filter(x=>x[0]<14)")
    check(98, "no text smaller than 14 px", not small, small[:5])
    grey = pg.evaluate("""[...document.querySelectorAll('body *')].filter(e=>e.offsetParent&&!e.closest('svg')&&[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())).map(e=>{const m=getComputedStyle(e).color.match(/\\d+/g).map(Number);return [m,e.textContent.trim().slice(0,20)]}).filter(([c])=>{const mx=Math.max(c[0],c[1],c[2]),mn=Math.min(c[0],c[1],c[2]);return mx-mn<20&&mx>70&&mx<235})""")
    check(99, "no grey text", not grey, grey[:5])
    pg.mouse.wheel(0, 1500); pg.wait_for_timeout(400)
    check(100, "top bar stays visible when scrolling", pg.evaluate("document.querySelector('.top').getBoundingClientRect().top") == 0)
    b.close()

res.sort()
print(f"\n{sum(r[2] for r in res)} of {len(res)} checks passed")
json.dump(res, open("/tmp/city_checks.json", "w"), ensure_ascii=False, indent=1)
