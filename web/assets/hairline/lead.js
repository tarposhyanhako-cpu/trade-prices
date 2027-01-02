/**
 * Lead: ten round pillars on a plate, in the shape of a wedge: one in front,
 * then two, three and four. The one in front is the tallest and carries the
 * bright edge. The pillar under the pointer rises out of the formation and
 * those around it rise less, staggered outwards. The slider is the rise, in
 * world units.
 */
const {
  Cam, clamp, facing, fit, prism, proj, rings, rrect, unproj,
  tween, tset, tval, tdone, pointer, put, register, disposer, solid, mk,
} = HL;

const D = 30, R = 11.5, B = 2, PB = 5, STAG = 45, TALL = [46, 31, 20, 11];
const X0 = -3 * D - 19, X1 = 19, Y0 = -1.5 * D - 19, Y1 = 1.5 * D + 19;
const FALL = (d) => clamp(1 - d / (2.4 * D), 0, 1) ** 1.6;   // gone two and a half pillars away

function mount({ stage, svg, read }, value) {
  const bag = disposer();
  let lift = value;
  const C = Cam(45, 0.5, 1.84);
  fit(C, [[X0, Y0, -PB], [X1, Y1, -PB], [X1, Y0, -PB], [X0, Y1, -PB], [0, 0, TALL[0] + 22], [-D, -D / 2, TALL[1] + 22]], 200, 170);
  const P = proj(C), front = facing(C);

  const g = mk("g", {}, svg);
  const [pr, pi] = rings(X0, Y0, X1, Y1, 9, 1.8);
  put(solid(g), prism(P, front, pr, pi, -PB, 0));

  // rest is composed: two pillars stand a little proud of their row
  const PROUD = { "1:0": 3, "3:2": 4 };
  const all = [];
  TALL.forEach((h, r) => { for (let j = 0; j <= r; j++) all.push({ r, j, x: -r * D, y: (j - r / 2) * D, h: h + (PROUD[`${r}:${j}`] || 0) }); });
  const round = (x, y, q) => rrect(x - q, y - q, x + q, y + q, q, 10);
  // back to front
  all.slice().sort((a, b) => a.x + a.y - b.x - b.y).forEach((s) => {
    s.ring = round(s.x, s.y, R); s.inner = round(s.x, s.y, R - B);
    s.el = solid(g); s.z = tween(0); s.drawn = NaN;
  });

  const L = register(stage, (_dt, now) => {
    let m = false;
    for (const s of all) {
      const z = tval(s.z, now);
      if (z !== s.drawn) { s.drawn = z; put(s.el, prism(P, front, s.ring, s.inner, 0, s.h + z)); }
      if (!tdone(s.z, now)) m = true;
    }
    return m;
  });
  bag.add(L.unregister);

  // hit: the pointer on each pillar's own rest top; the one that puts it nearest its middle (rule 01)
  function hit(p) {
    let best = -1, bd = D * 0.8;
    all.forEach((s, i) => {
      const [x, y] = unproj(C, p[0], p[1], s.h), d = Math.hypot(x - s.x, y - s.y);
      if (d < bd) { bd = d; best = i; }
    });
    return best;
  }

  let act = -1, lit = null;
  function light(s) {
    if (lit) lit.el.sil.classList.remove("hi");
    lit = s;
    s.el.sil.classList.add("hi");
  }
  light(all[0]);

  function setActive(a) {
    if (a === act) return;
    const now = performance.now(), from = all[a >= 0 ? a : act];
    act = a;
    for (const s of all) {
      const d = Math.hypot(s.x - from.x, s.y - from.y);
      tset(s.z, a < 0 ? 0 : lift * FALL(d), now, (d / D) * STAG);
    }
    light(all[a < 0 ? 0 : a]);
    read.textContent = a < 0 ? "rest" : `${from.r + 1}·${from.j + 1}`;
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
  name: "lead",
  means: "A formation in the shape of a wedge: one pillar leads, and the one under the pointer rises with those around it.",
  rules: [1, 2, 3, 5],
  range: [10, 16, 22],
  tour: [[251, 124], [200, 150], [130, 150], null],
  mount,
});
