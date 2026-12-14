/**
 * Dial: the Productica mark built as a solid. A thick ring, and inside it a wedge, the mark's blue sector, stands taller than the
 * ring. The ring stands on the ground. The pointer's angle round the centre, read on the ground plane, turns
 * the wedge on a spring; the hour mark under the wedge's middle goes medium.
 * At rest the wedge sits where it sits in the logo, just past twelve. The
 * slider is the wedge's sweep, in degrees.
 */
const {
  Cam, circ, facing, fillet, fit, open, poly, prism, proj, rad, ringAt, rings, run, unproj,
  spring, stepS, flatDot, mk, place, pointer, put, register, disposer, solid,
} = HL;

const RO = 50, RI = 40, RB = 50, HR = 10, HW = 20, WR = 34, B = 1.6, REST = 16;

/** Ground direction for an angle in degrees, clockwise from twelve on screen. */
const dir = (a) => {
  const c = Math.cos(rad(a)), s = Math.sin(rad(a)), k = Math.SQRT1_2;
  return [(-c + s) * k, (-c - s) * k];
};
/** The angle of a ground point, the inverse of dir. */
const ang = (x, y) => {
  const k = Math.SQRT1_2, up = (-x - y) * k, right = (x - y) * k;
  return (Math.atan2(right, up) * 180) / Math.PI;
};

/** A closed ground polygon as ring samples, each with its outward normal. */
function samples(pts) {
  const n = pts.length, cx = pts.reduce((a, p) => a + p[0], 0) / n, cy = pts.reduce((a, p) => a + p[1], 0) / n;
  return pts.map((p, i) => {
    const a = pts[(i - 1 + n) % n], b = pts[(i + 1) % n];
    let nu = b[1] - a[1], nv = -(b[0] - a[0]);
    const L = Math.hypot(nu, nv) || 1;
    nu /= L; nv /= L;
    if (nu * (p[0] - cx) + nv * (p[1] - cy) < 0) { nu = -nu; nv = -nv; }
    return { u: p[0], v: p[1], nu, nv };
  });
}

/** The wedge from a0 sweeping sw degrees, at radius r, its apex pulled out by e. */
function sector(a0, sw, r, e) {
  const mid = dir(a0 + sw / 2), pts = [[mid[0] * e, mid[1] * e]], k = 8;
  for (let i = 0; i <= k; i++) { const d = dir(a0 + (sw * i) / k); pts.push([d[0] * r, d[1] * r]); }
  const radii = pts.map((_, i) => (i === 0 ? 2.4 : i === 1 || i === k + 1 ? 3 : 0.4));
  return samples(fillet(pts, radii, 4));
}

function mount({ stage, svg, read }, value) {
  const bag = disposer();
  const C = Cam(45, 0.5, 2.6);
  fit(C, [[-RB, -RB, 0], [RB, RB, 0], [RB, -RB, 0], [-RB, RB, 0], [-24, -24, HW]], 200, 166);
  const P = proj(C), front = facing(C);
  let sweep = value;

  const g = mk("g", {}, svg);
  // the ring's body: silhouette and the crease along its top
  const outer = circ(RO, 64), oin = circ(RO - B, 64), inner = circ(RI, 64);
  put(solid(g), prism(P, front, outer, oin, 0, HR));
  // the hole: the ring's inner rim at the top, and the far foot of its inner wall
  mk("path", { d: poly(ringAt(P, inner, HR)) }, g);
  mk("path", { d: open(ringAt(P, run(inner, (q) => !front(q)), 0)), class: "nf lo" }, g);
  // twelve hour marks on the ring's top
  const hours = [];
  for (let h = 0; h < 12; h++) {
    const d = dir(h * 30), el = flatDot(g, C, 0.9, "dot off");
    place(el, P(d[0] * (RO + RI) / 2, d[1] * (RO + RI) / 2, HR));
    hours.push(el);
  }
  // the wedge, which turns
  const wedge = solid(g);
  wedge.sil.classList.add("hi");
  // the ring's near band, painted again over the wedge's foot so the wedge stands inside the hole
  const iF = ringAt(P, run(inner, front), HR), oF = ringAt(P, run(outer, front), 0);
  mk("path", { d: poly(iF.concat(oF.slice().reverse())), class: "fo" }, g);
  mk("path", { d: open(iF), class: "nf" }, g);
  mk("path", { d: open(oF), class: "nf sil" }, g);
  mk("path", { d: open(ringAt(P, run(oin, front), HR)), class: "nf lo" }, g);
  const oS = ringAt(P, run(outer, front), HR);
  mk("path", { d: open([oS[0], oF[0]]) + open([oS[oS.length - 1], oF[oF.length - 1]]), class: "nf sil" }, g);

  const sp = spring(REST);
  let drawn = NaN, mark = -1;
  function draw() {
    const a = sp.x, key = a + "|" + sweep;
    if (key === drawn) return;
    drawn = key;
    const a0 = a - sweep / 2, ring = sector(a0, sweep, WR, 3), inn = sector(a0, sweep, WR - B, 3 + B * 1.4);
    put(wedge, prism(P, front, ring, inn, 0, HW));
    const h = (((Math.round(a / 30) % 12) + 12) % 12);
    if (h !== mark) {
      if (mark >= 0) hours[mark].setAttribute("class", "dot off");
      hours[h].setAttribute("class", "dot m");
      mark = h;
    }
  }

  const L = register(stage, (dt) => { const m = stepS(sp, dt); draw(); return m; });
  bag.add(L.unregister);

  const clock = (a) => String((((Math.round(a / 30) % 12) + 12) % 12) || 12).padStart(2, "0");
  bag.add(pointer(stage, {
    move: (p) => {
      const [x, y] = unproj(C, p[0], p[1], 0);
      if (Math.hypot(x, y) < 6 || Math.hypot(x, y) > RB + 30) return;
      let t = ang(x, y);
      while (t - sp.t > 180) t -= 360;
      while (t - sp.t < -180) t += 360;
      sp.t = t;
      read.textContent = clock(t);
      L.wake();
    },
    leave: () => {
      let t = REST;
      while (t - sp.x > 180) t -= 360;
      while (t - sp.x < -180) t += 360;
      sp.t = t;
      read.textContent = "rest";
      L.wake();
    },
  }));
  bag.add(() => svg.replaceChildren());

  return {
    set: (v) => { sweep = v; drawn = NaN; L.wake(); },
    destroy: bag.dispose,
  };
}

hairline({
  name: "dial",
  means: "The Productica mark as a dial: the wedge inside the ring turns to face the pointer.",
  rules: [1, 4, 5, 8],
  range: [22, 34, 60],
  tour: [[300, 170], [200, 250], [110, 150], null],
  mount,
});
