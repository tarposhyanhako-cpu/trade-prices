"""The picture that LinkedIn, Telegram and others show when somebody shares the link of a page: logo, title and the thing
that stands in the page's own band. Writes web/assets/share/NAME.jpg (1200 x 630). Run: python3 web/art-src/share.py [NAME ...]"""
import io, os, sys
from PIL import Image
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, "..", "assets", "")
# name of the file: (title, band picture, where the middle of the thing stands, 0 to 1200[, size of the picture if the thing is too wide])
PAGES = {
    "tools": ("Tools", "tools", 880), "reports": ("Reports", "report", 860), "data": ("Data", "data", 850),
    "events": ("Events", "events", 850), "podcasts": ("Podcasts", "podcast", 880), "blog": ("Blog", "blog", 880),
    "about": ("About Productica", "about", 890), "careers": ("Careers", "careers", 880), "support": ("Support Our Work", "support", 826, .80),
    "price-monitor": ("Export and Import Price Monitor", "price", 876), "navigator": ("Go-to-Market Navigator", "tools", 900),
    "export-edge": ("Armenia’s Export Edge", "edge", 880), "productivity": ("Productivity Monitor", "output", 852),
    "dram": ("Dram Strength Monitor", "dram", 880),
    "complexity-report": ("Armenia’s Economic Complexity Report 2026", "report", 890),
    "event-productivity": ("Labour Productivity in Armenia: Recent Trends and Shifting Drivers of Growth", "hour", 930),
    "event-complexity": ("Using Economic Complexity for Policymaking: the Case of Armenia", "network", 950),
    "event-competitiveness": ("Policy Actions for Strengthening Armenia’s Competitiveness", "steps", 950),
}
MARK = ('<svg viewBox="0 0 60 60" width="76" height="76"><path d="M50.57,18.64 A24,24 0 1 1 28.95,7.02" fill="none" stroke="#fff" stroke-width="5.5"/>'
        '<path d="M30.74,29.58 L32.41,2.28 A27.35,27.35 0 0 1 52.14,12.56 Z" fill="#C79BF5"/></svg>')
CSS = f"""@font-face{{font-family:N;src:url(file://{A}fonts/newsreader-display-latin.woff2);font-weight:400 600}}
*{{margin:0;box-sizing:border-box}}body{{width:1200px;height:630px;background:#161616;color:#fff;position:relative;overflow:hidden;font-family:N}}
img{{position:absolute;top:0;height:630px;width:2160px}}
.f{{position:absolute;inset:0;background:linear-gradient(90deg,#161616 30%,rgba(22,22,22,0) 56%)}}
.l{{position:absolute;left:64px;top:56px;display:flex;align-items:center;gap:20px;font-weight:500;font-size:52px;line-height:1;letter-spacing:-.01em}}
h1{{position:absolute;left:64px;bottom:60px;width:600px;font-weight:460;font-size:80px;line-height:1.04;letter-spacing:-.018em;text-wrap:balance}}"""

os.makedirs(A + "share", exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME"), args=["--no-sandbox", "--allow-file-access-from-files"])   # CHROME: path of a browser, if Playwright has none
    g = b.new_page(viewport={"width": 1200, "height": 630})
    tmp = os.path.join(HERE, "out", "_share.html")
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    for name in sys.argv[1:] or PAGES:
        title, art, mid, *size = PAGES[name]; k = size[0] if size else 1
        # in every band the thing stands 17% of the width right of the middle: .67 x 2160 = 1447
        open(tmp, "w", encoding="utf-8").write(
            f'<!doctype html><meta charset="utf-8"><style>{CSS}</style><img src="file://{A}art/{art}-band-2880.webp" style="left:{mid - 1447 * k:.0f}px;width:{2160 * k:.0f}px;height:{630 * k:.0f}px;top:{315 * (1 - k):.0f}px"><div class="f"></div>'
            f'<div class="l">{MARK}Productica</div><h1{" style=font-size:56px;line-height:1.1" if len(title) > 50 else ""}>{title}</h1>')
        g.goto("file://" + os.path.abspath(tmp)); g.evaluate("document.fonts.ready"); g.wait_for_timeout(150)
        im = Image.open(io.BytesIO(g.screenshot())).convert("RGB")
        out = f"{A}share/{name}.jpg"
        im.save(out, quality=86, optimize=True, progressive=True)
        print(name, os.path.getsize(out) // 1024, "KB")
    b.close()
