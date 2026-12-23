/**
 * Faders: an empty state. A small sound desk with five channels, and all of
 * them are down: nothing is on air. The fader nearest the pointer slides up its
 * slot to meet it, its dial turns with it, and the neighbours follow less, so a
 * hand draws a curve across the desk. At rest the faders lie low and uneven,
 * and the middle one is the bright mark. The slider is how far the neighbours
 * follow.
 */
const {
  Cam, circ, clamp, facing, fit, lerp, poly, prism, proj, ringAt, rings, rrect, seg, unproj,
  spring, stepS, mk, pointer, put, register, disposer, solid,
} = HL;

const N = 5, SP = 25, M = 5, W = N * SP + 2 * M, D = 104, H = 9;
const DY = 17, DR = 6.6, DH = 5.5;                  // the dials: their row, radius and height
const Y0 = 41, Y1 = 91, CW = 5.6, CD = 10, CH = 7;   // the slots, and the fader caps on them
const REST = [85, 79, 88, 74, 83], REACH = 16;

const xOf = (i) => M + SP * (i + 0.5);
/** A ring moved to stand at (x, y). */
const at = (ring, x, y) => ring.map((q) => ({ ...q, u: q.u + x, v: q.v + y }));

function mount({ stage, svg, read }, value) {
  const bag = disposer();
  let follow = value;
  const C = Cam(45, 0.5, 1.75);
  fit(C, [[0, 0, -H], [W, 0, -H], [W, D, -H], [0, D, -H], [0, 0, DH], [W, 0, DH], [W, Y0, CH]], 200, 170);
  const P = proj(C), front = facing(C);

  const g = mk("g", {}, svg);
  const [dr, di] = rings(0, 0, W, D, 9, 1.8);
  put(solid(g), prism(P, front, dr, di, -H, 0));
  // the slots, cut into the top
  for (let i = 0; i < N; i++) mk("path", { class: "nf lo", d: poly(ringAt(P, rrect(xOf(i) - 1.5, Y0 - 5, xOf(i) + 1.5, Y1 + 5, 1.5, 6), 0)) }, g);

  const ch = [];
  for (let i = 0; i < N; i++) {
    const x = xOf(i), dial = solid(g);
    put(dial, prism(P, front, at(circ(DR, 20), x, DY), at(circ(DR - 1.3, 20), x, DY), 0, DH));
    const notch = mk("path", { class: "nf" }, dial.g), cap = solid(g), line = mk("path", { class: "nf lo" }, cap.g);
    ch.push({ i, x, notch, cap, line, y: spring(REST[i]), drawn: NaN });
  }

  function draw(c, y) {
    if (Math.abs(y - c.drawn) < 0.01) return;
    c.drawn = y;
    const [r, n] = rings(c.x - CW, y - CD, c.x + CW, y + CD, 3, 1.4);
    put(c.cap, prism(P, front, r, n, 0, CH));
    c.line.setAttribute("d", seg(P(c.x - CW + 1.4, y, CH), P(c.x + CW - 1.4, y, CH)));   // the grip across the cap
    const a = lerp(2.5, -0.4, (Y1 - y) / (Y1 - Y0)), u = Math.cos(a), v = Math.sin(a);
    c.notch.setAttribute("d", seg(P(c.x + u * 1.6, DY + v * 1.6, DH), P(c.x + u * (DR - 1.6), DY + v * (DR - 1.6), DH)));
  }

  const L = register(stage, (dt) => {
    let m = false;
    for (const c of ch) { if (stepS(c.y, dt)) m = true; draw(c, c.y.x); }
    return m;
  });
  bag.add(L.unregister);

  let lit = null;
  function light(c) {
    if (lit === c) return;
    if (lit) lit.cap.sil.classList.remove("hi");
    c.cap.sil.classList.add("hi");
    lit = c;
  }
  light(ch[2]);

  // hit: the ground plane under the pointer; the channel is the nearest slot (rule 01)
  function move(p) {
    const [x, y] = unproj(C, p[0], p[1], 0);
    if (x < -REACH || x > W + REACH || y < -REACH || y > D + REACH) return leave();
    const a = clamp(Math.floor((x - M) / SP), 0, N - 1), to = clamp(y, Y0, Y1);
    for (const c of ch) c.y.t = lerp(REST[c.i], to, Math.pow(follow, Math.abs(c.i - a)));
    light(ch[a]);
    read.textContent = `channel ${a + 1}`;
    L.wake();
  }
  function leave() {
    for (const c of ch) c.y.t = REST[c.i];
    light(ch[2]);
    read.textContent = "rest";
    L.wake();
  }
  bag.add(pointer(stage, { move, leave }));
  bag.add(() => svg.replaceChildren());

  return { set: (v) => { follow = v; }, destroy: bag.dispose };
}

hairline({
  name: "faders",
  means: "A small sound desk with every channel down: the fader under the pointer slides up to meet it.",
  rules: [1, 3, 5, 8],
  range: [0.2, 0.55, 0.85],
  tour: [[176, 150], [232, 168], [262, 206], null],
  mount,
});
