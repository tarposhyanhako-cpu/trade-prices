/**
 * Coins: six stacks of coins on a counter, none the same height. The stack
 * under the pointer opens up, its coins parting so each can be counted, and
 * the stacks beside it part less, staggered outwards. At rest the tallest
 * stack's top coin is the bright mark. The slider is the gap, in world units.
 */
const {
  Cam, circ, facing, fit, poly, prism, proj, ringAt, rings,
  tween, tset, tval, tdone, mk, pointer, put, register, disposer, solid,
} = HL;

const H = [5, 8, 4, 11, 7, 3], N = H.length, R = 11, T = 3.4, SP = 31, B = 1.4;
const FALL = [1, 0.35, 0.12, 0.04, 0, 0], STAG = 45, TALL = 3;
const X0 = -R - 8, X1 = (N - 1) * SP + R + 8, Y0 = -R - 8, Y1 = R + 8;

function mount({ stage, svg, read }, value) {
  const bag = disposer();
  let gap = value;
  const C = Cam(45, 0.5, 1.9);
  const top = 11 * T + 10 * 8;
  fit(C, [[X0, Y0, -5], [X1, Y1, -5], [X1, Y0, -5], [X0, Y1, -5], [TALL * SP, 0, top], [0, 0, 40]], 200, 166);
  const P = proj(C), front = facing(C);

  const g = mk("g", {}, svg);
  const [cr, ci] = rings(X0, Y0, X1, Y1, 9, 1.8);
  put(solid(g), prism(P, front, cr, ci, -5, 0));

  const ring = circ(R, 32), inner = circ(R - B, 32);
  const at = (rg, x) => rg.map((q) => ({ u: q.u + x, v: q.v, nu: q.nu, nv: q.nv }));
  const stacks = H.map((n, i) => {
    const x = i * SP, rg = at(ring, x), inn = at(inner, x), coins = [];
    for (let k = 0; k < n; k++) coins.push(solid(g));
    const rim = mk("path", { class: "nf lo" }, coins[n - 1].g);
    return { i, n, rg, inn, coins, rim, face: at(circ(R - 3.2, 32), x), open: tween(0), drawn: NaN };
  });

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

  // hit: the stack whose rest centre is nearest the pointer's screen x, near it in y (rule 01)
  const centres = stacks.map((s) => P(s.i * SP, 0, (s.n * T) / 2));
  function hit(p) {
    let best = -1, bd = 1e9;
    centres.forEach((c, i) => { const d = Math.abs(p[0] - c[0]); if (d < bd) { bd = d; best = i; } });
    return best >= 0 && bd < 26 && Math.abs(p[1] - centres[best][1]) < 60 ? best : -1;
  }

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
    for (const s of stacks) tset(s.open, a < 0 ? 0 : gap * FALL[Math.abs(s.i - a)], now, Math.abs(s.i - from) * STAG);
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
  means: "Six stacks of coins on a counter: the stack under the pointer parts so its coins can be counted.",
  rules: [1, 2, 3, 5],
  range: [3, 5.5, 8],
  tour: [[150, 120], [220, 150], [280, 190], null],
  mount,
});
