/**
 * Abacus: a counting frame on its foot, five wires of eight beads. The
 * wire under the pointer counts: its beads part where the pointer is, those
 * before it slide to one end and the rest to the other, one after the other.
 * At rest the wires hold five different counts, so the frame already reads as
 * a small table of numbers; the last bead counted on the middle wire is the
 * bright mark. The slider is the delay from bead to bead, in ms.
 */
const {
  Cam, circ, clamp, facing, fit, hull, poly, prism, proj, rings, seg,
  tween, tset, tval, tdone, mk, pointer, put, register, disposer, solid,
} = HL;

const N = 5, K = 8, SP = 20, T = 9, R = 9;              // wires, beads on each, their spacing; a bead's thickness and radius
const L = 118, H = N * SP + 4, BAR = 8, D = 8;            // the opening, and the bars: their width, and half their depth
const REST = [3, 6, 5, 2, 7], REACH = 12;                 // beads counted at rest, from the top wire down

const zOf = (i) => H - 2 - SP * (i + 0.5);
/** Where bead j of a wire lies when n beads are counted. */
const xOf = (j, n) => (j < n ? j * T : L - (K - j) * T);
/** The rim of a bead at x: a circle round the wire, in the plane across it. */
const RIM = circ(1, 28).map((q) => [q.u, q.v]);

function mount({ stage, svg, read }, value) {
  const bag = disposer();
  let lag = value;
  const C = Cam(38, 0.42, 1.62);
  fit(C, [[-BAR, -D - 5, -14], [L + BAR, -D - 5, -14], [L + BAR, D + 5, -14], [-BAR, D + 5, -14], [-BAR, -D, H + BAR], [L + BAR, D, H + BAR], [L + BAR, -D, H + BAR]], 200, 170);
  const P = proj(C), front = facing(C);
  const g = mk("g", {}, svg);
  const block = (x0, y0, x1, y1, z0, z1, r) => { const [a, b] = rings(x0, y0, x1, y1, r, 1.3); put(solid(g), prism(P, front, a, b, z0, z1)); };

  // the foot and the far post; the near post and the top bar come last, over the beads
  block(-BAR, -D - 5, L + BAR, D + 5, -14, -8, 4);
  block(-BAR, -D, L + BAR, D, -8, 0, 3);
  block(-BAR, -D, 0, D, 0, H, 3);

  const wires = [];
  for (let i = N - 1; i >= 0; i--) {
    const z = zOf(i);
    mk("path", { class: "nf", d: seg(P(0, 0, z), P(L, 0, z)) }, g);
    const beads = [];
    for (let j = 0; j < K; j++) beads.push({ j, z, el: solid(g), a: tween(xOf(j, REST[i])), drawn: NaN });
    wires[i] = { i, n: REST[i], beads };
  }
  block(L, -D, L + BAR, D, 0, H, 3);
  block(-BAR, -D, L + BAR, D, H, H + BAR, 3);

  function draw(b, x) {
    if (x === b.drawn) return;
    b.drawn = x;
    const ring = (at, r) => RIM.map(([u, v]) => P(at, u * r, b.z + v * r));
    // a turned bead: a wide belt and two narrower ends; the near end is the crease
    put(b.el, { sil: poly(hull([...ring(x + 0.5, R * 0.55), ...ring(x + T * 0.5, R), ...ring(x + T - 0.5, R * 0.55)])), crease: poly(ring(x + T - 0.5, R * 0.55)) });
  }

  const loop = register(stage, (_dt, now) => {
    let m = false;
    for (const w of wires) for (const b of w.beads) { draw(b, tval(b.a, now)); if (!tdone(b.a, now)) m = true; }
    return m;
  });
  bag.add(loop.unregister);

  let lit = null;
  function light(b) {
    if (lit === b) return;
    if (lit) lit.el.sil.classList.remove("hi");
    b.el.sil.classList.add("hi");
    lit = b;
  }
  function count(w, n) {
    if (n === w.n) return;
    const now = performance.now(), up = n > w.n;
    for (const b of w.beads) {
      const to = xOf(b.j, n);
      if (to !== xOf(b.j, w.n)) tset(b.a, to, now, (up ? b.j - w.n : w.n - 1 - b.j) * lag);
    }
    w.n = n;
  }
  light(wires[2].beads[REST[2] - 1]);

  // hit: the upright plane of the wires, which never moves; the wire is the nearest one, the count is where the pointer stands along it (rule 01)
  const O = P(0, 0, 0), X = P(1, 0, 0), Z = P(0, 0, 1);
  function move(p) {
    const x = (p[0] - O[0]) / (X[0] - O[0]), z = (p[1] - O[1] - x * (X[1] - O[1])) / (Z[1] - O[1]);
    if (x < -REACH || x > L + REACH || z < -REACH || z > H + REACH) return leave();
    const a = clamp(Math.floor((H - 2 - z) / SP), 0, N - 1), n = clamp(Math.round((x / L) * K + 0.5), 1, K);
    for (const w of wires) count(w, w.i === a ? n : REST[w.i]);
    light(wires[a].beads[n - 1]);
    read.textContent = `wire ${a + 1}, ${n} counted`;
    loop.wake();
  }
  function leave() {
    for (const w of wires) count(w, REST[w.i]);
    light(wires[2].beads[REST[2] - 1]);
    read.textContent = "rest";
    loop.wake();
  }
  bag.add(pointer(stage, { move, leave }));
  bag.add(() => svg.replaceChildren());

  return { set: (v) => { lag = v; }, destroy: bag.dispose };
}

hairline({
  name: "abacus",
  means: "A counting frame with five wires of beads: the wire under the pointer counts up to where the pointer stands.",
  rules: [1, 3, 5, 7],
  range: [0, 35, 80],
  tour: [[150, 130], [235, 165], [215, 215], null],
  mount,
});
