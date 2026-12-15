/**
 * Hall: an empty state. A lectern faces two rows of four chairs, and no one is
 * in them. The chair under the pointer turns out of its row, as if someone had
 * just stood up, and the chairs beside it turn less, staggered outwards. At
 * rest the lectern is the bright mark; a chair it gives the bright to when one
 * is chosen. The slider is the turn, in degrees.
 */
const {
  Cam, facing, fit, hull, prism, poly, open, proj, rad, ringAt, rings, rrect, run, seg,
  tween, tset, tval, tdone, mk, pointer, put, register, disposer, solid,
} = HL;

const ROWS = 2, COLS = 4, SP = 23, RS = 30, S2 = 7, SEAT = 12, BACK = 28, TK = 2.2, B = 0.9;
const REST = [0, 5, -4, 0, 3, 0, -7, 2], FALL = [1, 0.45, 0.18, 0.06, 0, 0, 0], STAG = 45;
const LX = (COLS - 1) * SP / 2, LY = 46;

/** Ring samples turned by a degrees round (cx, cy). */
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
  let ang = value;
  const C = Cam(45, 0.5, 2.05);
  fit(C, [[-16, -RS - 16, -4], [(COLS - 1) * SP + 16, LY + 16, -4], [(COLS - 1) * SP + 16, -RS - 16, -4], [-16, LY + 16, -4], [0, -RS, BACK + 4], [LX, LY, 36]], 200, 168);
  const P = proj(C), front = facing(C);

  const g = mk("g", {}, svg);
  const fr = rrect(-16, -RS - 16, (COLS - 1) * SP + 16, LY + 16, 8, 14), fi = rrect(-14.2, -RS - 14.2, (COLS - 1) * SP + 14.2, LY + 14.2, 6.2, 14);
  put(solid(g), prism(P, front, fr, fi, -4, 0));

  // local parts of a chair, facing +y (the lectern); its back on the -y side
  const [seatR, seatI] = rings(-S2, -S2, S2, S2, 2.2, B), [backR, backI] = rings(-S2, -S2, S2, -S2 + TK, 1, 0.5);
  const legs = [[-S2 + 1.5, -S2 + 1.5], [S2 - 1.5, -S2 + 1.5], [-S2 + 1.5, S2 - 1.5], [S2 - 1.5, S2 - 1.5]];

  const parts = [];
  for (let r = ROWS - 1; r >= 0; r--) for (let c = 0; c < COLS; c++) {
    const k = r * COLS + c, cx = c * SP, cy = -r * RS;
    parts.push({ kind: "chair", k, r, c, cx, cy, depth: cx + cy, a: tween(REST[k]), drawn: NaN });
  }
  parts.push({ kind: "lectern", depth: LX + LY });
  parts.sort((p, q) => p.depth - q.depth);

  let lectern = null;
  const chairs = [];
  for (const p of parts) {
    const grp = mk("g", {}, g);
    if (p.kind === "lectern") {
      // a lectern: a stand narrower at the top than at its foot, and a sloping desk on it
      const foot = rrect(LX - 9, LY - 6, LX + 9, LY + 6, 2.5, 4), top = rrect(LX - 5, LY - 3.5, LX + 5, LY + 3.5, 1.6, 4);
      const body = solid(grp), desk = solid(grp);
      body.sil.setAttribute("d", poly(hull(ringAt(P, foot, 0).concat(ringAt(P, top, 30)))));
      body.cr.setAttribute("d", open(ringAt(P, run(rrect(LX - 3.8, LY - 2.3, LX + 3.8, LY + 2.3, 1, 4), front), 30)));
      const d = (u, v, z) => P(LX + u, LY + v, z);
      desk.sil.setAttribute("d", poly(hull([d(-10, -6, 36.5), d(10, -6, 36.5), d(10, 6, 31), d(-10, 6, 31), d(-10, -6, 38.5), d(10, -6, 38.5), d(10, 6, 33), d(-10, 6, 33)])));
      desk.cr.setAttribute("d", open([d(-10, 6, 33), d(10, 6, 33), d(10, -6, 38.5)]));
      lectern = [body, desk];
      continue;
    }
    p.legs = mk("path", { class: "nf" }, grp);
    p.seat = solid(grp);
    p.back = solid(grp);
    chairs[p.k] = p;
  }

  function draw(p, a) {
    if (a === p.drawn) return;
    p.drawn = a;
    const T = (ring) => turn(ring, a, p.cx, p.cy);
    p.legs.setAttribute("d", T(legs.map(([u, v]) => ({ u, v, nu: 0, nv: 0 }))).map((q) => seg(P(q.u, q.v, 0), P(q.u, q.v, SEAT - 1))).join(""));
    put(p.seat, prism(P, front, T(seatR), T(seatI), SEAT - 1.6, SEAT));
    put(p.back, prism(P, front, T(backR), T(backI), SEAT, BACK));
  }

  const L = register(stage, (_dt, now) => {
    let m = false;
    for (const p of chairs) { draw(p, tval(p.a, now)); if (!tdone(p.a, now)) m = true; }
    return m;
  });
  bag.add(L.unregister);

  // hit: each chair's rest outline on screen, nearest first (rule 01)
  const order = parts.filter((p) => p.kind === "chair").reverse();
  const outline = (p) => { const pts = []; for (const u of [-S2 - 1, S2 + 1]) for (const v of [-S2 - 1, S2 + 1]) for (const z of [0, BACK]) pts.push(P(p.cx + u, p.cy + v, z)); return hull(pts); };
  order.forEach((p) => { p.hitbox = outline(p); });
  const hit = (pt) => { for (const p of order) if (inside(p.hitbox, pt)) return p.k; return -1; };

  const setHi = (el, on) => { el.sil.classList.toggle("hi", on); };
  lectern.forEach((el) => setHi(el, true));
  let act = -1;
  function setActive(a) {
    if (a === act) return;
    const now = performance.now(), from = a >= 0 ? a : act, fr = chairs[from];
    act = a;
    for (const p of chairs) {
      const d = Math.abs(p.r - fr.r) * 2 + Math.abs(p.c - fr.c);
      tset(p.a, a < 0 ? REST[p.k] : ang * FALL[Math.min(6, Math.abs(p.r - chairs[a].r) * 2 + Math.abs(p.c - chairs[a].c))], now, d * STAG);
      setHi(p.seat, p.k === a); setHi(p.back, p.k === a);
    }
    lectern.forEach((el) => setHi(el, a < 0));
    read.textContent = a < 0 ? "rest" : `row ${chairs[a].r + 1} seat ${chairs[a].c + 1}`;
    L.wake();
  }

  bag.add(pointer(stage, { move: (pt) => setActive(hit(pt)), leave: () => setActive(-1) }));
  bag.add(() => svg.replaceChildren());

  return {
    set: (v) => { ang = v; if (act >= 0) { const a = act; act = -1; setActive(a); } },
    destroy: bag.dispose,
  };
}

hairline({
  name: "hall",
  means: "A lectern facing two rows of empty chairs: the chair under the pointer turns out of its row.",
  rules: [1, 2, 5, 6],
  range: [20, 35, 55],
  tour: [[190, 150], [240, 125], [175, 200], null],
  mount,
});
