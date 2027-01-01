"""The handshake on the page Support Our Work: Jigyar's own picture (support-handshake.png, 1 January 2027), not redrawn. This only
cuts it out cleanly (stray dots and the pale edge go) and sets it on the hills of things.py.
Usage: python handshake.py band 2880 840 | python handshake.py tile 1200 900   (then: python export.py handshake)"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd

HERE = os.path.dirname(os.path.abspath(__file__))


def cutout():
    a = np.asarray(Image.open(os.path.join(HERE, "support-handshake.png")).convert("RGBA")).astype(float)
    a = np.pad(a, ((20, 20), (20, 20), (0, 0)))
    disk = lambda r: np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]) <= r + .3
    m = nd.binary_fill_holes(a[..., 3] > 200); m = nd.binary_opening(m, disk(7))           # whiskers off
    l, n = nd.label(m); m = l == 1 + np.argmax(nd.sum(m, l, range(1, n + 1)))              # loose dots off
    near = nd.distance_transform_edt(~nd.binary_erosion(m, disk(4)), return_distances=False, return_indices=True)
    rgb = a[..., :3][near[0], near[1]]                                                     # the rim takes the colour just inside it
    d = nd.distance_transform_edt(m) - nd.distance_transform_edt(~m)
    alpha = np.clip((nd.gaussian_filter(d, 1.6) - 2) / 1.6 + .5, 0, 1)
    im = Image.fromarray(np.dstack([rgb, alpha * 255]).round().astype("uint8"), "RGBA")
    return im.crop(im.getchannel("A").getbbox())


if __name__ == "__main__":
    mode, w, h = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    im = Image.open(os.path.join(HERE, "out", f"hills-{mode}.png")).convert("RGB").resize((w, h)).convert("RGBA")
    c = cutout(); W, cx, cy = (1060, w * .69, h * .57) if mode == "band" else (round(w * .9), w / 2, h * .54)
    p = np.asarray(c).astype(float); p[..., :3] *= p[..., 3:] / 255                        # scaled with the colours weighted, so no light edge comes back
    size = (W, round(c.height * W / c.width)); q = np.dstack([np.asarray(Image.fromarray(p[..., i].astype("float32")).resize(size, Image.LANCZOS)) for i in range(4)])
    x, y = round(cx - W / 2), round(cy - size[1] / 2); b = np.asarray(im.convert("RGB")).astype(float).copy()
    s = b[y:y + size[1], x:x + W]; s[:] = q[..., :3] + s * (1 - q[..., 3:].clip(0, 255) / 255)
    Image.fromarray(b.clip(0, 255).round().astype("uint8")).save(os.path.join(HERE, "out", f"handshake-{mode}.png"))
