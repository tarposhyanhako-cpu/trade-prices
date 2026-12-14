/**
 * Yard: shipping containers stacked on a quay, five bays side by side, one to
 * three high. Each box has its doors and locking bars on the end and ribs
 * along its side. The bay under the pointer slides out along the quay, and
 * the bays beside it follow less, staggered outwards. At rest one bay already
 * stands a little out: the bright mark. The slider is the slide, in world units.
 */
const {
  Cam, facing, fit, hull, prism, proj, rings, seg,
  tween, tset, tval, tdone, mk, pointer, put, register, disposer, solid,
} = HL;

const TIERS = [2, 1, 3, 2, 1], N = TIERS.length, L = 48, WD = 14, HC = 14, G = 3, B = 1.2;
const REST = [0, 3, 1, 9, 2], FALL = [1, 0.4, 0.15, 0.05, 0], STAG = 45, LIT = 3;
const X0 = -8, X1 = L + 30, Y0 = -8, Y1 = N * (WD + G) + 5;

/** Point in a convex screen polygon. */
const inside = (pts, [x, y]) => {
  let s = 0;
  for (let i = 0; i < pts.length; i++) {
    const a = pts[i], b = pts[(i + 1) % pts.length], c = (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]);
    if (c !== 0) { if (s && Math.sign(c) !== s) return false; s = Math.sign(c); }
  }
  return true;
};

function mount({ stage, svg, read }, value) {
  const bag = disposer();
  let slide = value;
  const C = Cam(45, 0.5, 2.0);
  fit(C, [[X0, Y0, -5], [X1, Y1, -5], [X1, Y0, -5], [X0, Y1, -5], [0, 2 * (WD + G), 3 * HC + 4], [X1, 2 * (WD + G), 3 * HC]], 200, 168);
  const P = proj(C), front = facing(C);

  const g = mk("g", {}, svg);
  const [qr, qi] = rings(X0, Y0, X1, Y1, 6, 1.6);
  put(solid(g), prism(P, front, qr, qi, -5, 0));

  // back to front: bay 0 is the farthest; in each bay, the bottom box first
  const bays = TIERS.map((n, j) => {
    const y0 = j * (WD + G), boxes = [];
    for (let k = 0; k < n; k++) {
      const el = solid(g), marks = mk("path", { class: "nf lo" }, el.g);
      boxes.push({ k, el, marks });
    }
    return { j, n, y0, boxes, dx: tween(REST[j]), drawn: NaN };
  });

  function draw(b, dx) {
    if (dx === b.drawn) return;
    b.drawn = dx;
    const y0 = b.y0, y1 = y0 + WD, x0 = dx, x1 = dx + L, [ring, inner] = rings(x0, y0, x1, y1, 1.6, B);
    for (const { k, el, marks } of b.boxes) {
      const z0 = k * HC, z1 = z0 + HC - 0.6;
      put(el, prism(P, front, ring, inner, z0, z1));
      // the end: two doors, four locking bars; the side: ribs
      let d = seg(P(x1, y0 + WD / 2, z0 + 1.5), P(x1, y0 + WD / 2, z1 - 1.5));
      for (const f of [0.18, 0.36, 0.64, 0.82]) d += seg(P(x1, y0 + WD * f, z0 + 2.4), P(x1, y0 + WD * f, z1 - 2.4));
      for (let r = 1; r < 9; r++) d += seg(P(x0 + (L * r) / 9, y1, z0 + 1.8), P(x0 + (L * r) / 9, y1, z1 - 1.8));
      marks.setAttribute("d", d);
    }
  }

  const Lp = register(stage, (_dt, now) => {
    let m = false;
    for (const b of bays) { draw(b, tval(b.dx, now)); if (!tdone(b.dx, now)) m = true; }
    return m;
  });
  bag.add(Lp.unregister);

  // hit: each bay's rest outline on screen, the nearest bay first (rule 01: the rest pose, never the moving one)
  const outlines = bays.map((b) => {
    const pts = [];
    for (const x of [REST[b.j] - 2, REST[b.j] + L + 2]) for (const y of [b.y0 - 1, b.y0 + WD + 1]) for (const z of [0, b.n * HC]) pts.push(P(x, y, z));
    return hull(pts);
  });
  const hit = (p) => { for (let j = N - 1; j >= 0; j--) if (inside(outlines[j], p)) return j; return -1; };

  let act = -1, lit = null;
  function light(b) {
    if (lit) for (const x of lit.boxes) x.el.sil.classList.remove("hi");
    lit = b;
    for (const x of b.boxes) x.el.sil.classList.add("hi");
  }
  light(bays[LIT]);

  function setActive(a) {
    if (a === act) return;
    const now = performance.now(), from = a >= 0 ? a : act;
    act = a;
    for (const b of bays) tset(b.dx, a < 0 ? REST[b.j] : slide * FALL[Math.abs(b.j - a)], now, Math.abs(b.j - from) * STAG);
    light(bays[a < 0 ? LIT : a]);
    read.textContent = a < 0 ? "rest" : `bay ${a + 1}`;
    Lp.wake();
  }

  bag.add(pointer(stage, { move: (p) => setActive(hit(p)), leave: () => setActive(-1) }));
  bag.add(() => svg.replaceChildren());

  return {
    set: (v) => { slide = v; if (act >= 0) { const a = act; act = -1; setActive(a); } },
    destroy: bag.dispose,
  };
}

hairline({
  name: "yard",
  means: "Shipping containers stacked on a quay: the bay under the pointer slides out, its neighbours less.",
  rules: [1, 2, 6, 9],
  range: [12, 20, 28],
  tour: [[170, 120], [215, 175], [250, 215], null],
  mount,
});
