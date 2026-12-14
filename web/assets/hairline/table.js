/**
 * Table: an empty state for a board with no names yet. A long table with
 * rounded ends, six chairs round it, each pushed in and empty. The chair under
 * the pointer is pulled out from the table, and the chairs beside it, round
 * the table, come out less, staggered outwards. At rest the chair at the head
 * of the table is the bright mark. The slider is the pull, in world units.
 */
const {
  Cam, facing, fit, hull, prism, proj, rad, rings, rrect, seg,
  tween, tset, tval, tdone, mk, pointer, put, register, disposer, solid,
} = HL;

const TL = 92, TW = 44, TH = 22, TOP = 3, S2 = 7, SEAT = 12, BACK = 28, TK = 2.2, B = 0.9, STAG = 45, HEAD = 0;
// round the table: [x, y, facing in degrees]; the chair's back is away from the table
const SEATS = [[-14, TW / 2, 0], [TL * 0.3, TW + 16, 270], [TL * 0.7, TW + 16, 270], [TL + 14, TW / 2, 180], [TL * 0.7, -16, 90], [TL * 0.3, -16, 90]];
const N = SEATS.length, REST = [0, 2, 0, 1, 3, 0], FALL = [1, 0.4, 0.12, 0.04];

const turn = (ring, a, cx, cy) => {
  const c = Math.cos(rad(a)), s = Math.sin(rad(a));
  return ring.map((q) => ({ u: cx + q.u * c - q.v * s, v: cy + q.u * s + q.v * c, nu: q.nu * c - q.nv * s, nv: q.nu * s + q.nv * c }));
};
const inside = (pts, [x, y]) => {
  let sg = 0;
  for (let i = 0; i < pts.length; i++) {
    const a = pts[i], b = pts[(i + 1) % pts.length], c = (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]);
    if (c !== 0) { if (sg && Math.sign(c) !== sg) return false; sg = Math.sign(c); }
  }
  return true;
};

function mount({ stage, svg, read }, value) {
  const bag = disposer();
  let pull = value;
  const C = Cam(45, 0.5, 2.35);
  fit(C, [[-36, -30, 0], [TL + 36, TW + 30, 0], [TL + 36, -30, 0], [-36, TW + 30, 0], [-20, -20, BACK]], 200, 166);
  const P = proj(C), front = facing(C);
  const g = mk("g", {}, svg);

  // local chair, facing +x (towards the table when turned by its seat's angle); back on the -x side
  const [seatR, seatI] = rings(-S2, -S2, S2, S2, 2.2, B), [backR, backI] = rings(-S2, -S2, -S2 + TK, S2, 1, 0.5);
  const legs = [[-S2 + 1.5, -S2 + 1.5], [S2 - 1.5, -S2 + 1.5], [-S2 + 1.5, S2 - 1.5], [S2 - 1.5, S2 - 1.5]];

  const chairs = SEATS.map(([x, y, f], k) => ({ k, x, y, f, depth: x + y, o: tween(REST[k]), drawn: NaN }));
  const table = { depth: TL / 2 + TW / 2 };
  const items = [...chairs, table].sort((p, q) => p.depth - q.depth);
  for (const it of items) {
    const grp = mk("g", {}, g);
    if (it === table) {
      // the table: a thick top on a plinth-like foot, rounded ends
      const [fr, fi] = rings(14, 8, TL - 14, TW - 8, 10, 1.2), tr = rrect(0, 0, TL, TW, TW / 2, 14), ti = rrect(1.8, 1.8, TL - 1.8, TW - 1.8, TW / 2 - 1.8, 14);
      put(solid(grp), prism(P, front, fr, fi, 0, TH - TOP));
      table.top = solid(grp);
      put(table.top, prism(P, front, tr, ti, TH - TOP, TH));
      continue;
    }
    it.legs = mk("path", { class: "nf" }, grp);
    it.seat = solid(grp);
    it.back = solid(grp);
  }

  function draw(c, o) {
    if (o === c.drawn) return;
    c.drawn = o;
    // pulled straight back, away from the table
    const cx = c.x - Math.cos(rad(c.f)) * o, cy = c.y - Math.sin(rad(c.f)) * o, a = c.f + o * 0.6;
    const T = (ring) => turn(ring, a, cx, cy);
    c.legs.setAttribute("d", T(legs.map(([u, v]) => ({ u, v, nu: 0, nv: 0 }))).map((q) => seg(P(q.u, q.v, 0), P(q.u, q.v, SEAT - 1))).join(""));
    put(c.seat, prism(P, front, T(seatR), T(seatI), SEAT - 1.6, SEAT));
    put(c.back, prism(P, front, T(backR), T(backI), SEAT, BACK));
  }

  const L = register(stage, (_dt, now) => {
    let m = false;
    for (const c of chairs) { draw(c, tval(c.o, now)); if (!tdone(c.o, now)) m = true; }
    return m;
  });
  bag.add(L.unregister);

  // hit: each chair's rest outline on screen, nearest first (rule 01)
  const order = items.filter((i) => i !== table).reverse();
  for (const c of order) {
    const pts = [];
    for (const u of [-S2 - 2, S2 + 2]) for (const v of [-S2 - 2, S2 + 2]) for (const z of [0, BACK]) pts.push(P(c.x + u, c.y + v, z));
    c.hitbox = hull(pts);
  }
  const hit = (pt) => { for (const c of order) if (inside(c.hitbox, pt)) return c.k; return -1; };

  const setHi = (c, on) => { c.seat.sil.classList.toggle("hi", on); c.back.sil.classList.toggle("hi", on); };
  setHi(chairs[HEAD], true);
  let act = -1;
  const ringDist = (a, b) => Math.min(Math.abs(a - b), N - Math.abs(a - b));
  function setActive(a) {
    if (a === act) return;
    const now = performance.now(), from = a >= 0 ? a : act;
    act = a;
    for (const c of chairs) {
      const d = a < 0 ? 0 : ringDist(c.k, a);
      tset(c.o, a < 0 ? REST[c.k] : pull * (FALL[d] || 0), now, ringDist(c.k, from) * STAG);
      setHi(c, c.k === (a < 0 ? HEAD : a));
    }
    read.textContent = a < 0 ? "rest" : `seat ${a + 1} · 0`;
    L.wake();
  }

  bag.add(pointer(stage, { move: (pt) => setActive(hit(pt)), leave: () => setActive(-1) }));
  bag.add(() => svg.replaceChildren());

  return {
    set: (v) => { pull = v; if (act >= 0) { const a = act; act = -1; setActive(a); } },
    destroy: bag.dispose,
  };
}

hairline({
  name: "table",
  means: "A board table with six empty chairs: the chair under the pointer is pulled out from the table.",
  rules: [1, 2, 5, 6],
  range: [8, 14, 20],
  tour: [[130, 140], [215, 215], [290, 175], null],
  mount,
});
