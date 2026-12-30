# User test: 3 people use the productivity page the way real visitors would.
# Each one clicks, reads, downloads and opens the files, and takes screenshots.
# Every step that does not work as the person expects is written down as a problem.
# Run: python3 user_test.py http://localhost:PORT/productivity/ OUTPUT_FOLDER
import sys, os, csv, io, re, openpyxl
from playwright.sync_api import sync_playwright

URL, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
LOG, PROBLEMS = [], []


def note(who, step, ok, detail=""):
    LOG.append(f"{'OK     ' if ok else 'PROBLEM'} | {who} | {step}" + (f" | {detail}" if detail else ""))
    if not ok:
        PROBLEMS.append(f"{who}: {step} ({detail})")


def num(s):
    return float(re.sub(r"[^\d,.\-]", "", s).replace(" ", "").replace(" ", "").replace(",", "."))


def errors(pg):
    e = []
    pg.on("pageerror", lambda x: e.append(str(x)))
    return e


with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome")

    # ---------- User 1: Anna, economist at the Ministry, Armenian, laptop ----------
    who = "Anna (ministry, Armenian, laptop)"
    ctx = b.new_context(viewport={"width": 1366, "height": 800}, accept_downloads=True)
    pg = ctx.new_page(); err = errors(pg)
    pg.goto(URL); pg.wait_for_selector("#big b"); pg.wait_for_timeout(600)
    pg.screenshot(path=f"{OUT}/1_anna_first_screen.png")
    note(who, "sees the title in Armenian at once", pg.inner_text("#title").replace("\u00ad", "").startswith("Արտադրողականություն"))
    big = pg.inner_text("#big b")
    note(who, "sees Armenia's GDP per hour as the first number", "$" in big, big)
    note(who, "publishing and update dates shown only once (in the header)", pg.locator("#dates").count() == 0 and "Առաջին հրապարակում" not in pg.inner_text("body"))
    note(who, "sees that Armenia's numbers come from Armstat", "Հայաստանի տվյալների աղբյուրը Արմստատն է" in pg.inner_text("#text .sec:first-child"))
    note(who, "no label said twice in the header", pg.inner_text("header").count("Տվյալների բազա") <= 1, pg.inner_text("header")[:120])
    note(who, "sees one clear measure: labour productivity, GDP per hour worked", pg.locator("button[data-m]").count() == 0 and pg.inner_text("#tEx").replace("\u00ad", "") == "Աշխատանքի արտադրողականություն" and pg.inner_text("#big span").startswith("ՀՆԱ մեկ աշխատաժամում"), pg.inner_text("#big span"))
    note(who, "is told where the other measures are (Excel)", "Excel" in pg.inner_text("#stand"), pg.inner_text("#stand"))
    note(who, "wants to add Kazakhstan: the page tells her how", pg.locator("#add").count() == 1 or pg.is_visible("#addP"),
         pg.inner_text("#addP") if pg.locator("#addP").count() else "no Add button and no message")
    pg.click("#chips button[data-x=POL]"); pg.wait_for_timeout(200)
    titles_ok = pg.inner_text("#tLine") == "ՀՆԱ մեկ աշխատաժամում, 1990–2025" and pg.inner_text("#tRank").startswith("ՀՆԱ մեկ աշխատաժամում՝ ըստ երկրների,")
    note(who, "chart and ranking titles name the measure and years", titles_ok, pg.inner_text("#tLine") + " | " + pg.inner_text("#tRank"))
    note(who, "reads only Armenian terms: no 'TFP' on the Armenian page", "TFP" not in pg.inner_text("body"))
    pg.click("#add"); pg.wait_for_timeout(200)
    pg.click("#panel button[data-c=KAZ]"); pg.wait_for_timeout(300)
    note(who, "removes Poland, adds Kazakhstan, sees it in the chart", "KAZ" in pg.evaluate("location.hash") and pg.locator("#chips li:not(.yr)").count() == 4)
    pg.locator("#rank").scroll_into_view_if_needed(); pg.wait_for_timeout(200)
    pg.screenshot(path=f"{OUT}/2_anna_ranking.png")
    note(who, "no year filter above the ranking", pg.locator("#ry").count() == 0 and "Տարի" not in pg.inner_text("#rank").split("\n")[0])
    ranks = pg.eval_on_selector_all("#rank .br", "e=>e.map(x=>x.dataset.r)")
    note(who, "finds Armenia in the ranking", "ARM" in ranks, f"place {ranks.index('ARM') + 1} of {len(ranks)}" if "ARM" in ranks else "")
    with pg.expect_download() as d:
        pg.click("#btns a.zb")
    f = f"{OUT}/anna_download.xlsx"; d.value.save_as(f)
    wb = openpyxl.load_workbook(f, data_only=True)
    note(who, "Excel file opens", True, f"{len(wb.sheetnames)} sheets: " + ", ".join(wb.sheetnames))
    ws = wb["GDP per hour (US$)"]
    head = [c.value for c in ws[1]]
    arm = next(r for r in ws.iter_rows(values_only=True) if r[0] in ("Armenia", "ARM"))
    last_year = max(i for i, v in enumerate(arm) if isinstance(v, (int, float)) and i > 1)
    xl = arm[last_year]
    page_v = num(pg.inner_text("#big b").split("ժամ")[0])
    note(who, "Armenia's latest GDP per hour in Excel = the number on the page", abs(round(xl, 1) - page_v) < 0.051, f"Excel {head[last_year]}: {xl:.2f}, page: {page_v}")
    pg.click("#bCite"); pg.wait_for_timeout(200)
    note(who, "gets a citation to paste in her note", pg.is_visible("#citeBox") and len(pg.inner_text("#citeBox")) > 40, pg.inner_text("#citeBox")[:90])
    note(who, "no script errors", not err, "; ".join(err[:2]))
    ctx.close()

    # ---------- Same design in both languages ----------
    who = "Anna and Mark (same design in Armenian and English)"
    SEL_ = ["#title", "#crumb", "#title", "#stand", "#meta", "#btns a", "#text .sec:first-child p", "#text .sec:first-child li", "#tEx", "#big span", "#big b",
            "#chips li:not(.yr)", "#tLine", "#sLine", "svg text", "#tRank", "#sRank", "#rank .br span", "#rank .br b", "#text h2", "#text li"]
    def look(lang):
        c = b.new_context(viewport={"width": 1200, "height": 900}); q = c.new_page()
        q.goto(URL + ("?lang=en" if lang == "en" else "")); q.wait_for_selector("#big b"); q.wait_for_timeout(500)
        st = {k: q.eval_on_selector(k, "e=>{const c=getComputedStyle(e);return [c.fontFamily,c.fontSize,c.fontWeight,c.lineHeight,c.letterSpacing,c.textTransform,c.color].join(' | ')}") for k in SEL_}
        q.screenshot(path=f"{OUT}/7_design_{lang}.png"); c.close(); return st
    hy, en = look("hy"), look("en")
    diff = [k for k in SEL_ if hy[k] != en[k]]
    note(who, "every text element has the same font, size, weight and colour in both languages", not diff, "; ".join(f"{k}: {hy[k]} vs {en[k]}" for k in diff[:3]))
    fams = {v.split(" | ")[0].split(",")[0].strip('"') for v in list(hy.values()) + list(en.values())}
    note(who, "one font pair only (Newsreader Display and Inter)", fams == {"Newsreader Display", "Inter"}, fams)

    # ---------- User 2: Mark, journalist, English, phone ----------
    who = "Mark (journalist, English, phone)"
    ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, accept_downloads=True,
                        permissions=["clipboard-read", "clipboard-write"])
    pg = ctx.new_page(); err = errors(pg)
    pg.goto(URL); pg.wait_for_selector("#big b"); pg.wait_for_timeout(600)
    pg.click(".lang button[data-l=en]"); pg.wait_for_timeout(500)
    pg.screenshot(path=f"{OUT}/3_mark_phone_english.png")
    note(who, "page switches to English", "Productivity" in pg.inner_text("#title"), pg.inner_text("#title"))
    note(who, "no sideways scrolling on the phone", pg.evaluate("document.documentElement.scrollWidth") <= 390)
    note(who, "big number label matches the Armenian one (GDP per hour worked)", pg.inner_text("#big span").startswith("GDP per hour worked"), pg.inner_text("#big span"))
    note(who, "chart subtitle reads cleanly (no text glued in)", "Up to 4" not in pg.inner_text("#sLine") and not re.search(r"[a-z][A-Z]", pg.inner_text("#sLine")), pg.inner_text("#sLine"))
    note(who, "chart title keeps the years together (no line break inside 1990–2025)", pg.evaluate("(()=>{const s=document.querySelector('#tLine .nw');return !!s&&s.getClientRects().length===1})()"))
    q = ctx.new_page(); q.goto(URL + "?lang=hy"); q.wait_for_selector("#big b"); q.wait_for_timeout(400)
    hb = [q.evaluate("(()=>{const b=document.querySelector('#title');return b.scrollWidth<=b.clientWidth+1})()"), pg.evaluate("(()=>{const b=document.querySelector('#title');return b.scrollWidth<=b.clientWidth+1})()")]
    note(who, "page name in the phone top bar is not cut off (Armenian and English)", all(hb), q.inner_text("#title")); q.close()
    note(who, "no instruction line above the chart", "Move the mouse" not in pg.inner_text("#line") and "Մկնիկը" not in pg.inner_text("#line"))
    pg.locator("#line svg").scroll_into_view_if_needed(); bb = pg.locator("#line svg").bounding_box()
    pg.touchscreen.tap(bb["x"] + bb["width"] * 0.9, bb["y"] + bb["height"] * 0.5); pg.wait_for_timeout(300)
    pg.screenshot(path=f"{OUT}/4_mark_taps_chart.png")
    tip = pg.inner_text("#line .tip") if pg.is_visible("#line .tip") else ""
    note(who, "tapping the chart shows the year and values", bool(re.match(r"\d{4}", tip)), tip.replace("\n", " | ")[:100])
    shared = pg.evaluate("location.href")   # phones share the page's own address; the Share button is for wider screens
    note(who, "the address he can share holds the countries and the language", "#gdp_ph/" in shared and "lang=en" in shared, shared)
    pg2 = ctx.new_page(); pg2.goto(shared); pg2.wait_for_selector("#big b"); pg2.wait_for_timeout(500)
    note(who, "his editor opens the link and sees the same view", pg2.evaluate("location.hash") == pg.evaluate("location.hash") and "lang=en" in pg2.url)
    with pg.expect_download() as d:
        pg.click('#btns a[href="productivity.csv"]')
    f = f"{OUT}/mark_download.csv"; d.value.save_as(f)
    rows = list(csv.DictReader(io.open(f, encoding="utf-8")))
    note(who, "CSV opens and has rows", len(rows) > 1000, f"{len(rows)} rows, columns: {', '.join(list(rows[0])[:6])}")
    note(who, "no script errors", not err, "; ".join(err[:2]))
    ctx.close()

    # ---------- User 3: Lena, researcher, English, large screen ----------
    who = "Lena (researcher, English, big screen)"
    ctx = b.new_context(viewport={"width": 1920, "height": 1080}, accept_downloads=True)
    pg = ctx.new_page(); err = errors(pg)
    pg.goto(URL + "?lang=en#tfp_rel/EST,LVA,LTU"); pg.wait_for_selector("#big b"); pg.wait_for_timeout(600)
    note(who, "a link with countries opens with those countries", pg.locator("#chips li:not(.yr)").count() == 4, pg.inner_text("#chips").replace("\n", ", "))
    pg.screenshot(path=f"{OUT}/5_lena_baltics_tfp.png", full_page=False)
    pg.click("#rank .br[data-r=POL]"); pg.wait_for_timeout(300)
    note(who, "clicking Poland in the ranking adds it", "POL" in pg.evaluate("location.hash"))
    pg.goto(URL + "?lang=en#gdp_ph/GEO"); pg.reload(); pg.wait_for_timeout(800)
    ticks = pg.eval_on_selector_all("#line .ax", "e=>e.map(g=>[+g.querySelector('line').getAttribute('y1'),g.querySelector('text').textContent])")
    vals = [float(x[1].replace(",", "").replace("$", "")) for x in ticks]; steps = {round(vals[i + 1] - vals[i], 6) for i in range(len(vals) - 1)}
    note(who, "chart axis numbers are exact, evenly spaced, on a 1-2-5 step (no rounded 2.5s)", len(steps) == 1 and str(list(steps)[0]).rstrip("0").rstrip(".") in ("1", "2", "5", "10", "20", "50", "100"), [x[1] for x in ticks])
    pg.locator("#line svg").scroll_into_view_if_needed(); bb = pg.locator("#line svg").bounding_box()
    pg.mouse.move(bb["x"] + bb["width"] * 0.02, bb["y"] + bb["height"] * 0.5); pg.wait_for_timeout(200)
    note(who, "a year with no data says so in the hover box", "No data" in pg.inner_text("#line .tip"), pg.inner_text("#line .tip").replace("\n", " "))
    pg.mouse.move(2, 2)
    pg.evaluate("window.scrollTo(0,0);document.activeElement&&document.activeElement.blur()"); pg.wait_for_timeout(100)
    pg.keyboard.press("Tab"); pg.keyboard.press("Tab")
    note(who, "keyboard: Tab moves to a control", pg.evaluate("document.activeElement.tagName") in ("A", "BUTTON", "INPUT"))
    pg.locator("#text").scroll_into_view_if_needed(); pg.wait_for_timeout(200)
    mt = pg.inner_text("#text")
    note(who, "reads the method and the sources", "Method" in mt and "Sources" in mt and "How we checked" not in mt)
    note(who, "finds the Armstat tables she can cite", all(t in mt for t in ["Armstat", "PS-eu-13-2024", "PS-eu-17-2024", "EF-NA-08A"]))
    pg.screenshot(path=f"{OUT}/6_lena_method.png")
    with pg.expect_download() as d:
        pg.click("#btns a.zb")
    f = f"{OUT}/lena_download.xlsx"; d.value.save_as(f)
    wb = openpyxl.load_workbook(f, data_only=True)
    note(who, "Excel has a Read me sheet first", wb.sheetnames[0] == "Read me", wb.sheetnames[0])
    note(who, "Excel has the PPP sheet she needs for her paper", "PPP" in wb.sheetnames)
    ws = wb["TFP (United States = 100)"]
    est = next(r for r in ws.iter_rows(values_only=True) if r[0] in ("Estonia", "EST"))
    note(who, "Estonia has TFP values in Excel", sum(isinstance(v, (int, float)) for v in est[2:]) > 20)
    empty = [s for s in wb.sheetnames if wb[s].max_row < 2]
    note(who, "no empty sheets", not empty, ", ".join(empty))
    note(who, "no script errors", not err, "; ".join(err[:2]))
    ctx.close()
    b.close()

open(f"{OUT}/user_test_log.txt", "w").write("\n".join(LOG) + "\n")
print("\n".join(LOG))
print(f"\n{len(LOG) - len(PROBLEMS)} of {len(LOG)} steps worked. Problems: {len(PROBLEMS)}")
sys.exit(1 if PROBLEMS else 0)
