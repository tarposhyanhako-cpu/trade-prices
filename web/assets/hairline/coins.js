/**
 * Coins: six stacks of coins left loose on a counter, at no particular place
 * and of no particular height, as change is. The stack under the pointer opens
 * up, its coins parting so each can be counted, and the stacks near it part
 * less, staggered by distance. At rest one stack's top coin is the bright
 * mark. The slider is the gap, in world units.
 */
const {
  Cam, circ, facing, fit, hull, poly, prism, proj, ringAt, rings,
  tween, tset, tval, tdone, mk, pointer, put, register, disposer, solid,
} = HL;

const H = [7, 9, 6, 8, 6, 7], N = H.length, R = 11, T = 3.4, B = 1.4;
const POS = [[0, 4], [32, -6], [12, 34], [48, 26], [76, 4], [70, 50]];
const STAG = 45, TALL = 1;
/** Share of the gap at d world units from the chosen stack: 1, then falling to nothing past two spacings. */
const fall = (d) => (d < 1 ? 1 : Math.max(0, 0.42 - d / 160));
const X0 = -R - 9, X1 = 76 + R + 9, Y0 = -6 - R - 9, Y1 = 50 + R + 9;

function mount({ stage, svg, read }, value) {
  const bag = disposer();
  let gap = value;
  const C = Cam(45, 0.5, 2.15);
  const top = 9 * T + 8 * 8;
  fit(C, [[X0, Y0, -5], [X1, Y1, -5], [X1, Y0, -5], [X0, Y1, -5], [32, -6, top], [0, 4, 40]], 200, 166);
  const P = proj(C), front = facing(C);

  const g = mk("g", {}, svg);
  const [cr, ci] = rings(X0, Y0, X1, Y1, 9, 1.8);
  put(solid(g), prism(P, front, cr, ci, -5, 0));

  const ring = circ(R, 32), inner = circ(R - B, 32);
  const at = (rg, x, y) => rg.map((q) => ({ u: q.u + x, v: q.v + y, nu: q.nu, nv: q.nv }));
  // back to front: by x + y, from the far corner
  const order = H.map((_, i) => i).sort((a, b) => POS[a][0] + POS[a][1] - POS[b][0] - POS[b][1]);
  const stacks = [];
  for (const i of order) {
    const n = H[i], [x, y] = POS[i], rg = at(ring, x, y), inn = at(inner, x, y), coins = [];
    for (let k = 0; k < n; k++) coins.push(solid(g));
    const rim = mk("path", { class: "nf lo" }, coins[n - 1].g);
    stacks[i] = { i, n, x, y, rg, inn, coins, rim, face: at(circ(R - 3.2, 32), x, y), open: tween(0), drawn: NaN };
  }

  function draw(s, o) {
    if (o === s.drawn) return;
    s.drawn = o;
    s.coins.forEach((el, k) => {
      const z0 = k * (T + o);
      put(el, prism(P, front, s.rg, s.inn, z0, z0 + T));
    });
    // the top coin's face: its raised rim
    s.rim.setAttribute("d", poly(ringAt(P, s.face, (s.n - 1) * (T + o) + T)));
  }

  const L = register(stage, (_dt, now) => {
    let m = false;
    for (const s of stacks) { draw(s, tval(s.open, now)); if (!tdone(s.open, now)) m = true; }
    return m;
  });
  bag.add(L.unregister);

  // hit: each stack's rest outline on screen, the nearest stack first (rule 01)
  const boxes = stacks.map((s) => { const pts = []; for (const z of [0, s.n * T]) for (const q of s.rg) pts.push(P(q.u, q.v, z)); return hull(pts); });
  const inside = (pts, [x, y]) => { let sg = 0; for (let i = 0; i < pts.length; i++) { const a = pts[i], b = pts[(i + 1) % pts.length], c = (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]); if (c !== 0) { if (sg && Math.sign(c) !== sg) return false; sg = Math.sign(c); } } return true; };
  const hit = (p) => { for (let k = order.length - 1; k >= 0; k--) if (inside(boxes[order[k]], p)) return order[k]; return -1; };

  let act = -1, lit = null;
  function light(s) {
    if (lit) lit.sil.classList.remove("hi");
    lit = s.coins[s.n - 1];
    lit.sil.classList.add("hi");
  }
  light(stacks[TALL]);

  function setActive(a) {
    if (a === act) return;
    const now = performance.now(), from = a >= 0 ? a : act;
    act = a;
    const dist = (s, j) => Math.hypot(s.x - POS[j][0], s.y - POS[j][1]);
    for (const s of stacks) tset(s.open, a < 0 ? 0 : gap * fall(dist(s, a)), now, (dist(s, from) / 30) * STAG);
    light(stacks[a < 0 ? TALL : a]);
    read.textContent = a < 0 ? "rest" : `stack ${a + 1}`;
    L.wake();
  }

  bag.add(pointer(stage, { move: (p) => setActive(hit(p)), leave: () => setActive(-1) }));
  bag.add(() => svg.replaceChildren());

  return {
    set: (v) => { gap = v; if (act >= 0) { const a = act; act = -1; setActive(a); } },
    destroy: bag.dispose,
  };
}

hairline({
  name: "coins",
  means: "Stacks of coins loose on a counter: the stack under the pointer parts so its coins can be counted.",
  rules: [1, 2, 3, 5],
  range: [3, 5.5, 8],
  tour: [[150, 120], [220, 150], [280, 190], null],
  mount,
});
