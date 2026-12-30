/**
 * Typewriter: an empty state. A typewriter holds a blank sheet, and nothing has
 * been written on it. The key under the pointer goes down, the keys round it go
 * down less, and the carriage with its sheet travels along to where the hand
 * is. At rest the carriage stands off centre and the blank sheet is the bright
 * mark. The slider is the stagger between the keys, in ms.
 */
const {
  Cam, circ, clamp, facing, fillet, fit, hull, poly, prism, proj, ringAt, rings,
  spring, stepS, tween, tset, tval, tdone, mk, pointer, put, register, disposer, solid,
} = HL;

const W = 116, D = 98, H = 13;                      // the base
const RY = [48, 61, 74], RZ = [9, 6.5, 4], COLS = 8, KP = 12.6, KR = 4.7;   // three rows of keys, stepped
const RX = [12, 15, 18.5];
const PY = 21, PZ = 39, PR = 8.5, PX0 = -4, PX1 = 120;   // the roller
const SX0 = 24, SX1 = 88, S0 = [14, 38], S1 = [3, 86];   // the sheet: its foot and its head, as (y, z)
const REST = 11, RUN = 15, DOWN = 5, FALL = [1, 0.42, 0.15];

const at = (ring, x, y) => ring.map((q) => ({ ...q, u: q.u + x, v: q.v + y }));

function mount({ stage, svg, read }, value) {
  const bag = disposer();
  let stag = value;
  const C = Cam(45, 0.5, 1.7);
  fit(C, [[0, D, 0], [W, D, 0], [PX1 + 7 + RUN, PY, PZ], [PX0 - 7 - RUN, PY, PZ], [SX0 - RUN, S1[0], S1[1]], [SX1 + RUN, S1[0], S1[1]]], 200, 168);
  const P = proj(C), front = facing(C);

  const g = mk("g", {}, svg);
  const block = (x0, y0, x1, y1, r, b, z0, z1) => { const [o, i] = rings(x0, y0, x1, y1, r, b); put(solid(g), prism(P, front, o, i, z0, z1)); };
  block(0, 0, W, D, 9, 1.8, 0, H);                  // the base
  const sheet = mk("path", { class: "sil" }, g);    // behind the roller, so painted before it
  block(7, 5, W - 7, 38, 6, 1.6, H, H + 17);        // the housing the carriage rides on

  /** A round bar lying along x: its outline, and the rim of its near end. */
  const bar = (el, x0, x1, r, b) => {
    const end = (x, q) => circ(q, 22).map((s) => P(x, PY + s.u, PZ + s.v));
    put(el, { sil: poly(hull(end(x0, r).concat(end(x1, r)))), crease: poly(end(x1, r - b)) });
  };
  const far = solid(g), roll = solid(g), near = solid(g);
  g.insertBefore(sheet, far.g);                     // the sheet stands between the housing and the roller

  const keys = [];
  for (let r = 0; r < 3; r++) for (let c = 0; c < COLS; c++) {
    const x = RX[r] + KP * c, y = RY[r];
    keys.push({ r, c, x, y, top: H + RZ[r], el: null, a: tween(0), drawn: NaN });
  }
  keys.push({ r: 3, c: 0, x: W / 2, y: 87.5, top: H + 3.5, bar: true, el: null, a: tween(0), drawn: NaN });
  for (const k of [...keys].sort((a, b) => a.x + a.y - b.x - b.y)) k.el = solid(g);

  function drawKey(k, t) {
    if (t === k.drawn) return;
    k.drawn = t;
    const z = k.top - t * Math.min(DOWN, k.top - H - 1);
    const [o, i] = k.bar ? rings(k.x - 29, k.y - 3.2, k.x + 29, k.y + 3.2, 3.2, 1) : [at(circ(KR, 16), k.x, k.y), at(circ(KR - 1, 16), k.x, k.y)];
    put(k.el, prism(P, front, o, i, H, z));
  }

  const car = spring(REST);
  let drawn = NaN;
  function drawCar(s) {
    if (Math.abs(s - drawn) < 0.01) return;
    drawn = s;
    bar(far, PX0 - 7 + s, PX0 + 1 + s, 5, 1.2);
    bar(roll, PX0 + s, PX1 + s, PR, 1.5);
    bar(near, PX1 + s, PX1 + 7 + s, 5, 1.2);
    const q = [P(SX0 + s, ...S0), P(SX1 + s, ...S0), P(SX1 + s, ...S1), P(SX0 + s, ...S1)];
    sheet.setAttribute("d", poly(fillet(q, [2, 2, 5, 5], 4)));
  }

  const L = register(stage, (dt, now) => {
    let m = stepS(car, dt);
    drawCar(car.x);
    for (const k of keys) { drawKey(k, tval(k.a, now)); if (!tdone(k.a, now)) m = true; }
    return m;
  });
  bag.add(L.unregister);

  // hit: the key whose resting top is nearest the pointer (rule 01)
  const tops = keys.map((k) => P(k.x, k.y, k.top));
  function hit(p) {
    let best = -1, bd = 1e9;
    tops.forEach((q, i) => { const w = keys[i].bar ? 0.45 : 1, d = Math.hypot((p[0] - q[0]) * w, (p[1] - q[1]) * (w === 1 ? 1.4 : 1)); if (d < bd) { bd = d; best = i; } });
    return bd < 26 ? best : -1;
  }

  let act = -1, lit = null;
  function light(el) { if (lit) lit.classList.remove("hi"); el.classList.add("hi"); lit = el; }
  light(sheet);

  function setActive(a) {
    if (a === act) return;
    const now = performance.now(), from = keys[a >= 0 ? a : act];
    act = a;
    for (const k of keys) {
      const d = Math.round(Math.hypot((k.x - from.x) / KP, (k.y - from.y) / 13));
      tset(k.a, a < 0 ? 0 : k.bar !== from.bar ? 0 : FALL[d] || 0, now, Math.min(d, 6) * stag);
    }
    car.t = a < 0 ? REST : clamp((from.x - W / 2) * 0.3, -RUN, RUN);
    light(a < 0 ? sheet : from.el.sil);
    read.textContent = a < 0 ? "rest" : from.bar ? "space" : `key ${from.r + 1}·${from.c + 1}`;
    L.wake();
  }
  bag.add(pointer(stage, { move: (p) => setActive(hit(p)), leave: () => setActive(-1) }));
  bag.add(() => svg.replaceChildren());

  return { set: (v) => { stag = v; }, destroy: bag.dispose };
}

hairline({
  name: "typewriter",
  means: "A typewriter with a blank sheet: the key under the pointer goes down and the carriage follows the hand.",
  rules: [1, 2, 5, 9],
  range: [0, 35, 70],
  tour: [[168, 196], [214, 206], [262, 214], null],
  mount,
});
