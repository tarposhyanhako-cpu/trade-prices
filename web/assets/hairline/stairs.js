/**
 * Stairs: a flight of eight broad steps beside a stringer, climbing away
 * from the reader in even rises. Each tread has its nosing crease. The step
 * under the pointer rises out of the flight, and the steps beside it rise
 * less, staggered outwards. At rest the top step is the bright mark. The
 * slider is the rise, in world units.
 */
const {
  Cam, clamp, facing, fit, hull, open, poly, prism, proj, rings, unproj,
  tween, tset, tval, tdone, mk, pointer, put, register, disposer, solid,
} = HL;

const N = 8, H = Array.from({ length: N }, (_, i) => 6 + i * 5), W = 46, D = 15, B = 1.3;
const FALL = [1, 0.42, 0.16, 0.05, 0, 0, 0, 0], STAG = 45, PB = 5;
const X0 = -8, X1 = W + 12, Y0 = -(N - 1) * D - 8, Y1 = D + 8;

function mount({ stage, svg, read }, value) {
  const bag = disposer();
  let lift = value;
  const C = Cam(45, 0.5, 1.86);
  fit(C, [[X0, Y0, -PB], [X1, Y1, -PB], [X1, Y0, -PB], [X0, Y1, -PB], [0, Y0 + 8, H[N - 1] + 22], [X1, Y0, H[N - 1] + 22]], 200, 170);
  const P = proj(C), front = facing(C);

  const g = mk("g", {}, svg);
  const [pr, pi] = rings(X0, Y0, X1, Y1, 7, 1.8);
  put(solid(g), prism(P, front, pr, pi, -PB, 0));

  // rest is composed, not flat: two steps stand a little proud, with no trend
  const REST = [0, 0, 1.5, 0, 0, 3, 0, 0];
  // back to front: the top step is the farthest
  const steps = [];
  for (let i = N - 1; i >= 0; i--) {
    const y0 = -i * D, [ring, inner] = rings(0, y0, W, y0 + D, 2.2, B);
    steps[i] = { i, ring, inner, el: solid(g), z: tween(REST[i]), drawn: NaN };
  }

  // the near stringer: a thin board along the flight's open side, its top edge following the nosings
  const ST = 3, sx = (x) => [[D, 0], [D, 6 + 3], [-(N - 1) * D, H[N - 1] + 3], [-(N - 1) * D - 2, H[N - 1] + 3], [-(N - 1) * D - 2, 0]].map(([y, z]) => P(x, y, z));
  const str = solid(g);
  put(str, { sil: poly(hull(sx(W + 1).concat(sx(W + 1 + ST)))), crease: open(sx(W + 1 + ST - 1).slice(0, 4)) });

  function draw(s, z) {
    if (z === s.drawn) return;
    s.drawn = z;
    put(s.el, prism(P, front, s.ring, s.inner, 0, H[s.i] + z));
  }

  const L = register(stage, (_dt, now) => {
    let m = false;
    for (const s of steps) { draw(s, tval(s.z, now)); if (!tdone(s.z, now)) m = true; }
    return m;
  });
  bag.add(L.unregister);

  // hit: the pointer on each step's own rest top; the step that puts it nearest its middle (rule 01)
  function hit(p) {
    let best = -1, bd = 1e9;
    for (let i = 0; i < N; i++) {
      const [x, y] = unproj(C, p[0], p[1], H[i]);
      const dx = Math.max(0, Math.abs(x - W / 2) - W / 2), dy = Math.abs(y - (-i * D + D / 2));
      const d = dx * 2 + dy;
      if (dx < 10 && dy < D * 0.9 && d < bd) { bd = d; best = i; }
    }
    return best;
  }

  let act = -1, lit = null;
  function light(s) {
    if (lit) lit.el.sil.classList.remove("hi");
    lit = s;
    s.el.sil.classList.add("hi");
  }
  light(steps[N - 1]);

  function setActive(a) {
    if (a === act) return;
    const now = performance.now(), from = a >= 0 ? a : act;
    act = a;
    for (const s of steps) tset(s.z, a < 0 ? REST[s.i] : lift * FALL[Math.abs(s.i - a)], now, Math.abs(s.i - from) * STAG);
    light(steps[a < 0 ? N - 1 : a]);
    read.textContent = a < 0 ? "rest" : `step ${a + 1}`;
    L.wake();
  }

  bag.add(pointer(stage, { move: (p) => setActive(hit(p)), leave: () => setActive(-1) }));
  bag.add(() => svg.replaceChildren());

  return {
    set: (v) => { lift = clamp(v, 0, 22); if (act >= 0) { const a = act; act = -1; setActive(a); } },
    destroy: bag.dispose,
  };
}

hairline({
  name: "stairs",
  means: "A flight of steps climbing away: the step under the pointer rises out of it, its neighbours less.",
  rules: [1, 2, 3, 5],
  range: [10, 16, 22],
  tour: [[150, 210], [205, 165], [262, 120], null],
  mount,
});
