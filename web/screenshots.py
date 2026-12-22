"""Pictures of the tools for the Tools and Data pages (web/assets/tools/*.jpg), taken from the live site.

Each picture is the top of the tool's page as a visitor sees it on a laptop: a 1200 x 800 window, taken at
double resolution and scaled down so text stays sharp. Run every month by .github/workflows/screenshots.yml;
it only saves a picture whose content changed.

Run from the repository root:
  python3 web/screenshots.py [site address, default https://productica.org/] [output folder, default web/assets/tools]
Needs: pip install playwright pillow, and a Chrome or Chromium browser.
"""
import io, os, sys

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

SITE = (sys.argv[1] if len(sys.argv) > 1 else "https://productica.org/").rstrip("/") + "/"
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "tools")
SHOTS = {   # picture file: (page in English, hide the site menu bar (#pq-hd) so the picture shows the tool itself)
    "price-monitor.jpg": ("tools/trade/", False),   # the landing page: what opens from the Tools page
    "navigator.jpg": ("tools/navigator/", False),   # the landing page, as above
    "edge.jpg": ("tools/edge/", False),   # an institute page: its menu bar is part of it
    "productivity.jpg": ("productivity/?lang=en", True),
    "rates.jpg": ("rates/?lang=en", True),
}
W, H = 1200, 800


def same(a, b):
    """True when two pictures differ only by JPEG noise."""
    if a.size != b.size:
        return False
    diff = ImageChops.difference(a.convert("L"), b.convert("L")).point(lambda v: 255 if v > 24 else 0)
    return diff.histogram()[255] < 0.002 * a.size[0] * a.size[1]


def main():
    os.makedirs(OUT, exist_ok=True)
    changed, failed = [], []
    with sync_playwright() as p:
        exe = next((x for x in ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser") if os.path.exists(x)), None)
        browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=2, locale="en-GB")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        for name, (path, bare) in SHOTS.items():
            errors.clear()
            try:
                page.goto(SITE + path, wait_until="networkidle", timeout=90_000)
                if bare:
                    page.add_style_tag(content="#pq-hd,header.hd{display:none!important} body{padding-top:0!important}")
                page.evaluate("document.fonts.ready")
                page.wait_for_timeout(2500)   # charts and maps finish drawing
                if errors:
                    raise RuntimeError("page error: " + errors[0][:200])
                if page.evaluate("document.body.innerText.trim().length") < 200:
                    raise RuntimeError("the page came back almost empty")
                img = Image.open(io.BytesIO(page.screenshot())).convert("RGB").resize((W, H), Image.LANCZOS)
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
