"""Pictures of the tools for the Tools and Data pages (web/assets/tools/*.jpg), taken from the live site.

Each picture is the top of the tool's page as a visitor sees it on a laptop: a 1440 x 1080 window, taken at
double resolution and scaled down so text stays sharp. One more picture shows the Price Monitor at work, for its
landing page. Run every month by .github/workflows/screenshots.yml; it only saves a picture whose content changed.

Run from the repository root:
  python3 web/screenshots.py [site address, default https://productica.org/] [output folder, default web/assets/tools] [names, default all]
Needs: pip install playwright pillow, and a Chrome or Chromium browser.
"""
import io, os, sys

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

SITE = (sys.argv[1] if len(sys.argv) > 1 else "https://productica.org/").rstrip("/") + "/"
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "tools")
ONLY = sys.argv[3:]
SHOTS = {   # picture file: (page in English, height of the window, start the picture at this element instead of the top, so many pixels lower, a phone's width)
    "price-monitor.jpg": ("tools/trade/", 1080, None),   # the landing page: what opens from the Tools page
    "navigator.jpg": ("tools/navigator/", 1080, None),   # the landing page, as above
    "edge.jpg": ("tools/edge/", 1080, None),
    "productivity.jpg": ("productivity/?lang=en", 1080, None),
    "rates.jpg": ("rates/?lang=en", 1080, None),
    "price-monitor-tool.jpg": ("trade/?lang=en", 1010, ".pm", 20),   # from the search box to the foot of the map
    "price-monitor-phone.jpg": ("trade/?lang=en", 644, "#answer", -24, 390),   # the price and the map, for readers on a phone
}
WIDE = 1440


def same(a, b):
    """True when two pictures differ only by JPEG noise."""
    if a.size != b.size:
        return False
    red, green, blue = ImageChops.difference(a, b).split()   # the largest difference of the three, so a new colour counts too
    diff = ImageChops.lighter(ImageChops.lighter(red, green), blue).point(lambda v: 255 if v > 24 else 0)
    return diff.histogram()[255] < 0.002 * a.size[0] * a.size[1]


def main():
    os.makedirs(OUT, exist_ok=True)
    changed, failed = [], []
    with sync_playwright() as p:
        exe = next((x for x in ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser") if os.path.exists(x)), None)
        browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        page = browser.new_page(viewport={"width": WIDE, "height": 1080}, device_scale_factor=2, locale="en-GB")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        for name, (path, H, start, *more) in SHOTS.items():
            if ONLY and name not in ONLY:
                continue
            W, k = (more[1], 2) if len(more) > 1 else (WIDE, 1)   # a phone picture keeps its double resolution
            errors.clear()
            try:
                page.set_viewport_size({"width": W, "height": H})
                page.goto(SITE + path, wait_until="networkidle", timeout=90_000)
                page.evaluate("document.fonts.ready")
                page.wait_for_timeout(2500)   # charts and maps finish drawing
                if start:
                    page.add_style_tag(content="header.hd{display:none!important}")
                    page.evaluate("([s, d]) => scrollTo(0, document.querySelector(s).getBoundingClientRect().top + scrollY + d)", [start, more[0]])
                    page.wait_for_timeout(500)
                if errors:
                    raise RuntimeError("page error: " + errors[0][:200])
                if page.evaluate("document.body.innerText.trim().length") < 200:
                    raise RuntimeError("the page came back almost empty")
                img = Image.open(io.BytesIO(page.screenshot())).convert("RGB").resize((W * k, H * k), Image.LANCZOS)
            except Exception as e:
                failed.append(f"{name} ({SITE + path}): {e}")
                continue
            dst = os.path.join(OUT, name)
            if os.path.exists(dst) and same(img, Image.open(dst).convert("RGB")):
                print(f"{name}: unchanged")
                continue
            img.save(dst, "JPEG", quality=85, progressive=True)
            changed.append(name)
            print(f"{name}: new picture saved")
        browser.close()
    for f in failed:
        print("FAILED", f)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
