"""Pictures of the tools for the Tools and Data pages (web/assets/tools/), taken from the live site.

Each picture is the top of the tool's page as a visitor sees it on a laptop: a 1160 x 870 window, without the site header and the title band, taken at
double resolution and scaled down to 1920 px. Phones get a picture of their own, taken in a window of 1100 x 825 and
saved at 1080 px, in which the words are a third larger. Two more pictures show the Price
Monitor at work, for its landing page: a part of the page with an even margin around it, in full double resolution. Run every month by .github/workflows/screenshots.yml; it only saves a picture whose content changed.

Run from the repository root:
  python3 web/screenshots.py [site address, default https://productica.org/] [output folder, default web/assets/tools] [names, default all]
Needs: pip install playwright pillow, and a Chrome or Chromium browser.
"""
import io, json, os, sys

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

SITE = (sys.argv[1] if len(sys.argv) > 1 else "https://productica.org/").rstrip("/") + "/"
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "tools")
ONLY = sys.argv[3:]
SHOTS = {   # picture file: (page in English, width and height of the window[, from the top of this element, to the foot of that one, margin])
    "price-monitor.webp": ("trade/?lang=en", 1160, 870),   # the tool itself: without its band, the landing page is text only
    "navigator.webp": ("tools/navigator/", 1160, 870),   # the landing page
    "edge.webp": ("tools/edge/", 1160, 870),
    "productivity.webp": ("productivity/?lang=en", 1160, 870),
    "rates.webp": ("rates/?lang=en", 1160, 870),
    "armenia.webp": ("data/armenia/", 1160, 870),   # only when the page is public, or when asked for by name
    "price-monitor-tool.webp": ("trade/?lang=en", 1440, 860, ".pm .in", "#map", 24),   # from the search box to the foot of the map
    "price-monitor-phone.webp": ("trade/?lang=en", 390, 844, ".pm .in", "#answer", 20),   # the search box and the price, for readers on a phone
}

BODY = ("price-monitor.webp", "navigator.webp", "edge.webp", "productivity.webp", "rates.webp", "armenia.webp")   # without the header and the title band (Jigyar, 1 and 2 Jan 2027)

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json"), encoding="utf-8") as f:
    if json.load(f).get("armenia_live") is not True and "armenia.webp" not in ONLY:
        del SHOTS["armenia.webp"]


def same(a, b):
    """True when two pictures differ only by the noise of the file format."""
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
        page = browser.new_page(viewport={"width": 1440, "height": 1080}, device_scale_factor=2, locale="en-GB")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        for name, (path, W, H, *part) in SHOTS.items():
            if ONLY and name not in ONLY:
                continue
            errors.clear()
            body_only = name in BODY
            try:
                page.set_viewport_size({"width": W, "height": H})
                page.goto(SITE + path, wait_until="networkidle", timeout=90_000)
                page.evaluate("document.fonts.ready")
                page.wait_for_timeout(2500)   # charts and maps finish drawing
                if body_only:   # the header and the dark band are the same on every page, so the picture starts below them and shows the first section only
                    page.add_style_tag(content="header.hd,main .ph,.nvx-dots,.nvx-next{display:none!important}main{padding-top:20px!important}main>.ph~.sec{min-height:100vh}main>.ph~.sec~.sec{display:none!important}")
                    page.wait_for_timeout(1000)
                clip = None
                if part:   # one part of the page, with the same margin on all sides
                    page.add_style_tag(content="header.hd{display:none!important}")
                    clip = page.evaluate("""([from, to, m]) => {
                        const a = document.querySelector(from).getBoundingClientRect(), b = document.querySelector(to).getBoundingClientRect(),
                            s = getComputedStyle(document.querySelector(from)), l = a.left + parseFloat(s.paddingLeft), r = a.right - parseFloat(s.paddingRight);
                        return {x: Math.max(0, Math.round(l - m)), y: Math.round(a.top + scrollY - m), width: Math.min(innerWidth, Math.round(r - l + 2 * m)), height: Math.round(b.bottom - a.top + 2 * m)};
                    }""", part)
                    page.wait_for_timeout(500)
                if errors:
                    raise RuntimeError("page error: " + errors[0][:200])
                if page.evaluate("document.body.innerText.trim().length") < 200:
                    raise RuntimeError("the page came back almost empty")
                img = Image.open(io.BytesIO(page.screenshot(full_page=bool(clip), clip=clip) if clip else page.screenshot())).convert("RGB")
                if not clip:
                    img = img.resize((1920, 1440), Image.LANCZOS)
            except Exception as e:
                failed.append(f"{name} ({SITE + path}): {e}")
                continue
            dst = os.path.join(OUT, name)
            if os.path.exists(dst) and same(img, Image.open(dst).convert("RGB")):
                print(f"{name}: unchanged")
                continue
            img.save(dst, quality=84, method=6)
            if not part:   # the one a phone loads
                page.set_viewport_size({"width": 1100, "height": 825})
                page.wait_for_timeout(1500)
                Image.open(io.BytesIO(page.screenshot())).convert("RGB").resize((1080, 810), Image.LANCZOS).save(dst.replace(".webp", "-1080.webp"), quality=84, method=6)
            changed.append(name)
            print(f"{name}: new picture saved")
        browser.close()
    for f in failed:
        print("FAILED", f)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
