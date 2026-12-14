/**
 * Towers: a row of six towers on a city block, each a shaft with a narrower
 * crown on top and its floors drawn along the side. The tower under the
 * pointer lifts off its plot, and dashed drops show where it stood; the towers
 * beside it lift less, staggered outwards. At rest the tallest is the bright
 * mark. The slider is the lift, in world units.
 */
const {
  Cam, extremes, facing, fit, hull, open, prism, proj, rings, seg,
  tween, tset, tval, tdone, mk, pointer, put, register, disposer, solid,
} = HL;

const H = [30, 48, 24, 66, 38, 28], N = H.length, W = 19, G = 6, CR = 7, B = 1.2;
const FALL = [1, 0.38, 0.12, 0.04, 0, 0], STAG = 45, LIT = 3, FLOOR = 7;
const X0 = -8, X1 = N * (W + G) + 2, Y0 = -8, Y1 = W + 8;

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
  let lift = value;
  const C = Cam(45, 0.5, 1.95);
  fit(C, [[X0, Y0, -5], [X1, Y1, -5], [X1, Y0, -5], [X0, Y1, -5], [3 * (W + G), 0, H[3] + CR + 22], [0, 0, H[0] + 30]], 200, 166);
  const P = proj(C), front = facing(C);

  const g = mk("g", {}, svg);
  const [br, bi] = rings(X0, Y0, X1, Y1, 6, 1.6);
  put(solid(g), prism(P, front, br, bi, -5, 0));

  const towers = H.map((h, i) => {
    const x0 = i * (W + G), [ring, inner] = rings(x0, 0, x0 + W, W, 2.4, B), [cring, cin] = rings(x0 + 4, 4, x0 + W - 4, W - 4, 2, 1);
    const grp = mk("g", {}, g), guide = mk("path", { class: "nf dash" }, grp);
    const shaft = solid(grp), floors = mk("path", { class: "nf lo" }, shaft.g), crown = solid(grp);
    return { i, h, x0, ring, inner, cring, cin, guide, shaft, floors, crown, z: tween(0), drawn: NaN };
  });

  function draw(t, z) {
    if (z === t.drawn) return;
    t.drawn = z;
    const top = z + t.h;
    put(t.shaft, prism(P, front, t.ring, t.inner, z, top));
    put(t.crown, prism(P, front, t.cring, t.cin, top, top + CR));
    let d = "";
    for (let f = FLOOR; f < t.h - 3; f += FLOOR) d += seg(P(t.x0 + W, 3, z + f), P(t.x0 + W, W - 4.5, z + f)) + seg(P(t.x0 + 3, W, z + f), P(t.x0 + W - 4.5, W, z + f));
    t.floors.setAttribute("d", d);
    // the drops: from the lifted foot down to the plot, painted behind the tower
    if (z > 0.5) {
      const [l, r, n] = extremes(P, t.ring);
      t.guide.setAttribute("d", [l, r, n].map((q) => seg(P(q.u, q.v, z), P(q.u, q.v, 0))).join("") + open(t.ring.map((q) => P(q.u, q.v, 0)).concat([P(t.ring[0].u, t.ring[0].v, 0)])));
    } else t.guide.setAttribute("d", "");
  }

  const L = register(stage, (_dt, now) => {
    let m = false;
    for (const t of towers) { draw(t, tval(t.z, now)); if (!tdone(t.z, now)) m = true; }
    return m;
  });
  bag.add(L.unregister);

  // hit: each tower's rest outline on screen, the nearest first (rule 01)
  const outlines = towers.map((t) => {
    const pts = [];
    for (const x of [t.x0 - 1, t.x0 + W + 1]) for (const y of [-1, W + 1]) for (const z of [0, t.h + CR]) pts.push(P(x, y, z));
    return hull(pts);
  });
  const hit = (p) => { for (let i = N - 1; i >= 0; i--) if (inside(outlines[i], p)) return i; return -1; };

  let act = -1, lit = null;
  function light(t) {
    if (lit) { lit.shaft.sil.classList.remove("hi"); lit.crown.sil.classList.remove("hi"); }
    lit = t;
    t.shaft.sil.classList.add("hi"); t.crown.sil.classList.add("hi");
  }
  light(towers[LIT]);

  function setActive(a) {
    if (a === act) return;
    const now = performance.now(), from = a >= 0 ? a : act;
    act = a;
    for (const t of towers) tset(t.z, a < 0 ? 0 : lift * FALL[Math.abs(t.i - a)], now, Math.abs(t.i - from) * STAG);
    light(towers[a < 0 ? LIT : a]);
    read.textContent = a < 0 ? "rest" : `tower ${a + 1}`;
    L.wake();
  }

  bag.add(pointer(stage, { move: (p) => setActive(hit(p)), leave: () => setActive(-1) }));
  bag.add(() => svg.replaceChildren());

  return {
    set: (v) => { lift = v; if (act >= 0) { const a = act; act = -1; setActive(a); } },
    destroy: bag.dispose,
  };
}

hairline({
  name: "towers",
  means: "A row of towers on a city block: the tower under the pointer lifts off its plot, its neighbours less.",
  rules: [1, 2, 6, 9],
  range: [8, 15, 22],
  tour: [[150, 110], [215, 120], [262, 175], null],
  mount,
});
