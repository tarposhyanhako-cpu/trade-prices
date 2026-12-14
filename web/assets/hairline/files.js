/**
 * Files: an empty state. Five magazine files stand on a shelf, each a box with
 * a tall back and a low front, cut open along the slope between them, and not
 * one holds a paper. The file under the pointer tips forward on its front foot
 * so its open mouth turns to the reader, and its neighbours tip less, staggered
 * outwards. At rest the middle file already leans a little: the bright mark.
 * The slider is the stagger, in ms.
 */
const {
  Cam, facing, fillet, fit, hull, poly, proj, rad, rings, prism,
  tween, tset, tval, tdone, mk, pointer, put, register, disposer, solid,
} = HL;

const N = 5, W = 17, GAP = 7, D = 28, HB = 44, HF = 15, B = 1.7, TIP = 30;
const X0 = -8, X1 = N * W + (N - 1) * GAP + 8, REST = [0, 3, 7, 1, 4];
const FALL = [1, 0.4, 0.15, 0.05, 0];

/** The file's side profile in (y, z): back at y 0, front at y D, rounded. */
const PROF = fillet([[0, 0], [D, 0], [D, HF], [0, HB]], [2.2, 2.2, 2.4, 2.4], 4);
/** The open mouth on the sloping top, as (t along the slope, inset across) corners. */
const MOUTH = [[0.12, B + 1.2], [0.88, B + 1.2]];

function mount({ stage, svg, read }, value) {
  const bag = disposer();
  let stag = value;
  const C = Cam(45, 0.5, 1.95);
  fit(C, [[X0, -8, -5], [X1, D + 18, -5], [X1, -8, -5], [X0, D + 18, -5], [X0, 8, HB + 6], [X1, 8, HB + 6]], 200, 172);
  const P = proj(C);

  const g = mk("g", {}, svg);
  // the shelf: one long board
  const [sr, si] = rings(X0, -8, X1, D + 8, 4, 1.4);
  put(solid(g), prism(P, facing(C), sr, si, -5, 0));

  /** World point of a file at x, from its profile point (y, z), tipped th degrees forward on its front foot. */
  const tip = (x, y, z, th) => {
    const s = Math.sin(rad(th)), c = Math.cos(rad(th)), dy = y - D;
    return P(x, D + dy * c + z * s, -dy * s + z * c);
  };

  const files = [];
  for (let i = 0; i < N; i++) {
    const x0 = i * (W + GAP), el = solid(g), mouth = mk("path", { class: "nf" }, el.g);
    files.push({ i, x0, el, mouth, a: tween(REST[i]), drawn: NaN });
  }

  function draw(f, th) {
    if (th === f.drawn) return;
    f.drawn = th;
    const { x0 } = f, x1 = x0 + W;
    const pts = [];
    for (const [y, z] of PROF) { pts.push(tip(x0, y, z, th)); pts.push(tip(x1, y, z, th)); }
    // the crease: the near end of the box, inset, as one line round it
    const cy = D / 2, cz = (HB + HF) / 4;
    const near = PROF.map(([y, z]) => {
      const dy = y - cy, dz = z - cz, L = Math.hypot(dy, dz) || 1;
      return tip(x1, y - (dy / L) * B, z - (dz / L) * B, th);
    });
    put(f.el, { sil: poly(hull(pts)), crease: poly(near) });
    // the mouth: an opening along the slope, from the back top to the front top, inset from both sides
    const along = (t, x) => tip(x, D * t, HB + (HF - HB) * t - 0.4, th);
    const [a, b] = MOUTH;
    f.mouth.setAttribute("d", poly([along(a[0], x0 + a[1]), along(b[0], x0 + b[1]), along(b[0], x1 - b[1]), along(a[0], x1 - a[1])]));
  }

  const L = register(stage, (_dt, now) => {
    let m = false;
    for (const f of files) { draw(f, tval(f.a, now)); if (!tdone(f.a, now)) m = true; }
    return m;
  });
  bag.add(L.unregister);

  // hit: the file whose rest centre is nearest the pointer's screen x, within reach of it in y (rule 01)
  const centres = files.map((f) => P(f.x0 + W / 2, D / 2, HB / 2));
  function hit(p) {
    let best = -1, bd = 1e9;
    centres.forEach((c, i) => { const d = Math.abs(p[0] - c[0]); if (d < bd) { bd = d; best = i; } });
    return best >= 0 && bd < 34 && Math.abs(p[1] - centres[best][1]) < 62 ? best : -1;
  }

  let act = -1, hiAt = -1;
  function light(i) {
    if (hiAt >= 0) { files[hiAt].el.sil.classList.remove("hi"); files[hiAt].mouth.classList.remove("hi"); }
    files[i].el.sil.classList.add("hi"); files[i].mouth.classList.add("hi");
    hiAt = i;
  }
  light(2);

  function setActive(a) {
    if (a === act) return;
    const now = performance.now(), from = a >= 0 ? a : act;
    act = a;
    for (const f of files) {
      const d = Math.abs(f.i - from);
      tset(f.a, a < 0 ? REST[f.i] : TIP * FALL[Math.abs(f.i - a)], now, d * stag);
    }
    light(a < 0 ? 2 : a);
    read.textContent = a < 0 ? "rest" : `file ${a + 1} · 0`;
    L.wake();
  }

  bag.add(pointer(stage, { move: (p) => setActive(hit(p)), leave: () => setActive(-1) }));
  bag.add(() => svg.replaceChildren());

  return { set: (v) => { stag = v; }, destroy: bag.dispose };
}

hairline({
  name: "files",
  means: "Five empty magazine files on a shelf: the one under the pointer tips forward to show it holds nothing.",
  rules: [1, 2, 5, 9],
  range: [0, 45, 90],
  tour: [[150, 150], [230, 190], [290, 215], null],
  mount,
});
