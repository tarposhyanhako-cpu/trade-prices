"""Draws web/assets/share/armenia.jpg, the picture people see when they share a link to Armenia's Economy. Logo and
title stand where web/art-src/share.py puts them on the pictures of all other pages.

    python3 web/armenia/share.py

The lines are data of the page: published inflation (white) and food prices (violet) by month since 2018. Run it again
when new months are loaded. Needs Playwright and Pillow, as web/screenshots.py does."""
import io
import os
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

import data as d

WEB = Path(__file__).resolve().parent.parent
OUT = WEB / "assets" / "share" / "armenia.jpg"
W, H = 1200, 630
LEFT, RIGHT, TOP, BOTTOM = 400, 1130, 96, 540   # where the lines sit on the picture


def when(period):
    """2026-11 as a decimal year."""
    return int(period[:4]) + (int(period[5:]) - .5) / 12


def drawing():
    cpi, food = ([(when(p), v) for p, v in s.cut("2018-01").v.items() if v is not None] for s in (d.CPI, d.FOOD))
    start, end = cpi[0][0], cpi[-1][0]
    low, high = min(v for _, v in cpi + food), max(v for _, v in cpi + food)

    def at(t, v):
        return f"{LEFT + (t - start) / (end - start) * (RIGHT - LEFT):.1f} {BOTTOM - (v - low) / (high - low) * (BOTTOM - TOP):.1f}"

    def line(points, colour, width):
        x, y = at(*points[-1]).split()
        return f'<path d="M{"L".join(at(t, v) for t, v in points)}" stroke="{colour}" stroke-width="{width}"/><circle cx="{x}" cy="{y}" r="{width + 4}" fill="{colour}"/>'

    return line(food, "#A65CF0", 5) + line(cpi, "#fff", 5)


def page():
    fonts = (WEB / "assets" / "fonts").as_uri()
    return f"""<!DOCTYPE html><meta charset="utf-8"><style>
@font-face{{font-family:N;src:url({fonts}/newsreader-display-latin.woff2);font-weight:400 600}}
*{{margin:0}} body{{width:{W}px;height:{H}px;background:#161616;color:#fff;position:relative;overflow:hidden;font-family:N}}
.lines{{position:absolute;inset:0}}
.f{{position:absolute;inset:0;background:linear-gradient(90deg,#161616 36%,rgba(22,22,22,0) 56%)}}
.logo{{position:absolute;left:64px;top:56px;display:flex;align-items:center;gap:20px;font-weight:500;font-size:52px;line-height:1;letter-spacing:-.01em}} .logo svg{{width:76px;height:76px}}
h1{{position:absolute;left:64px;bottom:60px;width:600px;font-weight:460;font-size:80px;line-height:1.04;letter-spacing:-.018em;text-wrap:balance}}</style>
<svg class="lines" width="{W}" height="{H}" fill="none" stroke-linejoin="round" stroke-linecap="round">{drawing()}</svg><div class="f"></div>
<div class="logo"><svg viewBox="0 0 60 60"><path d="M50.57,18.64 A24,24 0 1 1 28.95,7.02" fill="none" stroke="#fff" stroke-width="5.5"/><path d="M30.74,29.58 L32.41,2.28 A27.35,27.35 0 0 1 52.14,12.56 Z" fill="#C79BF5"/></svg>Productica</div>
<h1>Armenia\u2019s economy</h1>"""


def main():
    with sync_playwright() as pw:
        exe = next((x for x in ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser") if os.path.exists(x)), None)
        browser = pw.chromium.launch(executable_path=exe) if exe else pw.chromium.launch()
        tab = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=2).new_page()
        html = WEB / "armenia" / "share.tmp.html"   # a file, so that the browser may read the fonts beside it
        html.write_text(page(), encoding="utf-8")
        try:
            tab.goto(html.as_uri())
            tab.evaluate("document.fonts.ready")
            shot = tab.screenshot()
        finally:
            html.unlink()
        browser.close()
    Image.open(io.BytesIO(shot)).convert("RGB").resize((W, H), Image.LANCZOS).save(OUT, quality=88, optimize=True, progressive=True)
    print(f"{OUT.relative_to(WEB.parent)}: {OUT.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
