"""The handshake with rays on the page Support Our Work. Drawn flat, shape by shape, so that every finger can be seen; each shape
is then broken into facets and lit from the upper left like the other pictures. The hills behind it come from things.py.
Usage: python handshake.py band 2880 840 | python handshake.py tile 1200 900   (then: python export.py handshake)"""
import math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import Delaunay
from shapely.geometry import LineString, MultiPolygon, Point, Polygon
from shapely.ops import unary_union

INK = (0x16,) * 3
#        dark side, middle, light side
FAR = [(0x3B, 0x14, 0x66), (0x8A, 0x2B, 0xE2), (0xB0, 0x6C, 0xF0)]
THUMB = [(0x62, 0x1E, 0xA8), (0x92, 0x38, 0xE6), (0xBE, 0x84, 0xF5)]
NAIL = [(0xC0, 0x92, 0xF2), (0xDC, 0xC2, 0xFA), (0xEC, 0xDE, 0xFC)]
NEAR = [(0x9A, 0x58, 0xDD), (0xD3, 0xB2, 0xF8), (0xF8, 0xF4, 0xFF)]
CUFF = [(0xB9, 0x8B, 0xEC), (0xEC, 0xE0, 0xFB), (0xFF, 0xFF, 0xFF)]
SLEEVE_L = [(0x22, 0x12, 0x36), (0x3A, 0x19, 0x5C), (0x5A, 0x22, 0x92)]
SLEEVE_R = [(0x36, 0x16, 0x5A), (0x5C, 0x20, 0x98), (0x7E, 0x2A, 0xCE)]


def curve(pts, n=40):
    """A smooth line through the points (Catmull-Rom)."""
    p = [np.array(q, float) for q in pts]; p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]; out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for t in np.linspace(0, 1, n, endpoint=(i == len(p) - 3)):
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out


def finger(pts, widths):
    c = curve([(*p, w) for p, w in zip(pts, widths)])
    return unary_union([LineString([a[:2], b[:2]]).buffer((a[2] + b[2]) / 4) for a, b in zip(c, c[1:])] + [Point(a[:2]).buffer(a[2] / 2) for a in c[::8]])


def soft(pts, r=.16):
    """A shape with its corners rounded."""
    return Polygon(pts).buffer(-r).buffer(2 * r).buffer(-r)


def facets(shape, cols, step, round_, seed, amount=1.0):
    """Cut a shape into triangles; the edge falls away over the distance round_, and the light comes from the upper left."""
    r = np.random.default_rng(seed); out = []
    for g in (shape.geoms if isinstance(shape, MultiPolygon) else [shape]):
        ring = g.exterior; n = max(8, int(ring.length / (step * .8)))
        B = np.array([ring.interpolate(i / n, normalized=True).coords[0] for i in range(n)]); x0, y0, x1, y1 = g.bounds; I = []
        for c in r.uniform((x0, y0), (x1, y1), (3000, 2)):
            p = Point(c)
            if g.contains(p) and ring.distance(p) > step * .42 and all(np.hypot(*(c - q)) > step * .9 for q in I): I.append(c)
        P = np.vstack([B, I]) if I else B
        h = np.array([math.sqrt(max(0, 1 - (1 - min(1, ring.distance(Point(p)) / round_)) ** 2)) * round_ for p in P]) * amount
        for f in Delaunay(P).simplices:
            t = Polygon(P[f]); c = t.intersection(g)
            if c.area < 1e-5: continue
            a, b, d = (np.array([*P[i], h[i]]) for i in f); nn = np.cross(b - a, d - a); nn = nn / np.linalg.norm(nn); nn = nn if nn[2] > 0 else -nn
            s = float(nn @ np.array([-.48, .60, .64])) + r.uniform(-.07, .07); s = min(1, max(0, (s - .05) / .95))
            m = s / .6 if s < .6 else (s - .6) / .4; u, v = (cols[0], cols[1]) if s < .6 else (cols[1], cols[2])
            out.append((c, tuple(round(u[k] + (v[k] - u[k]) * m) for k in range(3))))
    rest = shape.difference(unary_union([c.buffer(.002) for c, _ in out]))      # the round rims take the colour of the facet beside them
    for q in getattr(rest, "geoms", [rest]):
        if not q.is_empty: out.append((q.buffer(.004), min(out, key=lambda o: -o[0].buffer(.02).intersection(q).area)[1]))
    return out


def parts(reach=7):
    """From back to front: (shape, colours, size of a facet, roundness, what the dark line may not touch). Middle of the clasp at 0,0; y goes up."""
    L = []
    def mirror(pts): return [(-x, y) for x, y in pts][::-1]
    sleeve = [(6.9, 3.05), (2.85, 1.52), (2.28, -.02), (6.9, 1.05)]
    # far hand, from the left
    L.append((soft([(-2.95, 1.30), (-1.9, 1.42), (-.9, 1.52), (.2, 1.30), (.9, .2), (.1, -1.2), (-.75, -1.28), (-1.5, -.72), (-2.45, .02)], .22), FAR, .62, .5))
    far = L[0][0]
    hand = soft([(2.95, 1.30), (1.9, 1.28), (1.0, 1.08), (.42, .84), (.34, .40), (.50, -.12), (.62, -.56), (.82, -1.02), (1.25, -1.02), (1.9, -.55), (2.45, .02)], .20)
    # near hand, from the right: four fingers, parted by dark lines, that grow out of the back of the hand
    F = [finger(p, w) for p, w in ((((1.05, -.72), (.25, -1.14), (-.36, -1.52)), (.48, .46, .40)), (((.95, -.34), (-.08, -.77), (-.86, -1.22)), (.54, .52, .46)),
                                   (((.85, .08), (-.25, -.33), (-1.16, -.82)), (.56, .54, .48)), (((.80, .52), (-.35, .15), (-1.30, -.34)), (.56, .54, .48)))]
    cut = [f.difference(unary_union([g.buffer(.05) for g in F[i + 1:]])) if i < 3 else f for i, f in enumerate(F)]
    L.append((unary_union([hand, *cut]).buffer(.012).buffer(-.012), NEAR, .50, .30))
    # the thumb of the far hand lies over the near hand
    t = finger(((-1.30, .98), (-.70, 1.17), (.10, 1.21), (.62, .98), (.84, .70), (1.02, .34)), (.60, .68, .70, .68, .58, .50))
    L.append((t.intersection(Polygon([(-1.15, .5), (-.72, 2), (3, 2), (3, -1), (-.6, -1)])), THUMB, .50, .30, Polygon([(-4, -3), (-.75, -3), (-.55, 3), (-4, 3)]).intersection(far)))
    xs = np.linspace(-1.08, -.55, 24); low = [LineString([(x, -3), (x, 3)]).intersection(t).bounds[1] + .005 for x in xs]     # the crease under the thumb runs out
    L.append((Polygon([*zip(xs, low), *reversed([(x, y - .066 * (i + 1) / 24) for i, (x, y) in enumerate(zip(xs, low))])]), [INK] * 3, .3, .1, far))
    e = Point(0, 0).buffer(1); c, w = math.radians(-64), (.17, .105)
    L.append((Polygon([(1.035 + x * w[0] * math.cos(c) - y * w[1] * math.sin(c), .44 + x * w[0] * math.sin(c) + y * w[1] * math.cos(c)) for x, y in e.exterior.coords]), NAIL, .3, .1, t))
    for s, m in ((1, SLEEVE_R), (-1, SLEEVE_L)):
        f = (lambda q: q) if s > 0 else mirror
        L.append((Polygon(f(sleeve)).intersection(Polygon(f([(0, 5), (reach + .35, 5), (reach - .75, -3), (0, -3)]))), m, .95, .8)); L.append((soft(f([(3.16, 1.86), (2.72, 1.72), (2.02, -.26), (2.46, -.36)]), .07), CUFF, .5, .3))
    for i in range(7):                                     # rays
        a = math.radians(36 + 18 * i); d = np.array([math.cos(a), math.sin(a)]); q = np.array([-d[1], d[0]]); o = np.array([0, .5]); r0, r1 = 1.9, 2.75 if i % 2 else 2.45
        L.append((Polygon([o + d * r0 - q * .07, o + d * r1 - q * .12, o + d * r1 + q * .12, o + d * r0 + q * .07]), CUFF, .7, .2))
    return L


def draw(im, scale, cx, cy, gap=.055, reach=7):
    """Every shape gets a dark line round it, so that it stands apart from the one behind."""
    S = 3; big = Image.new("RGBA", (im.width * S, im.height * S)); d = ImageDraw.Draw(big); k = scale * S
    xy = lambda g: [(cx * S + x * k, cy * S - y * k) for x, y in g.exterior.coords]
    def fill(g, c):
        for q in getattr(g, "geoms", [g]):
            if isinstance(q, Polygon) and not q.is_empty: d.polygon(xy(q), fill=c)
    for i, (shape, cols, step, rnd, *free) in enumerate(parts(reach)):
        fill(shape.buffer(gap).difference(free[0]) if free else shape.buffer(gap), (*INK, 255))
        for g, c in facets(shape, cols, step, rnd, 20 + i):
            fill(g.buffer(.006).intersection(shape), (*c, 255))
    big = big.resize(im.size, Image.LANCZOS)
    out = im.convert("RGBA"); out.alpha_composite(big); return out.convert("RGB")


if __name__ == "__main__":
    HERE = os.path.dirname(os.path.abspath(__file__)); mode, w, h = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    hills = os.path.join(HERE, "out", f"hills-{mode}.png"); im = Image.open(hills).convert("RGB").resize((w, h)) if os.path.exists(hills) else Image.new("RGB", (w, h), INK)
    im = draw(im, h / 8.1 if mode == "band" else w / 9.2, w * .68 if mode == "band" else w / 2, h * .635 if mode == "band" else h * .62, reach=4.1 if mode == "band" else 7)
    im.save(os.path.join(HERE, "out", f"handshake-{mode}.png"))
