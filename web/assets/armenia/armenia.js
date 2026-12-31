/* Armenia's economy: the tables, the charts and the list of contents. The numbers come with the page (script#ae-d, written by web/armenia/make.py). No library.
   A chart shows one row of the table above it, and a second one beside it when the reader asks for it. Only published figures.
   Colours are read from the site's tokens, so a new palette in site.css recolours the charts too. */
(function () {
  'use strict';
  var box = document.getElementById('ae-d'), D = box ? JSON.parse(box.textContent) : { c: {}, s: [] };
  var css = getComputedStyle(document.documentElement);
  function tok(n, f) { return css.getPropertyValue(n).trim() || f; }
  var C = { ink: tok('--ink', '#161616'), main: tok('--blue', '#8A2BE2'), grid: '#DADDE7', am: tok('--blue', '#8A2BE2'), ge: tok('--ink', '#161616'), az: '#B87300', ir: '#0B8A83', tr: tok('--ink', '#161616') }, DASH = { tr: '7 5' };
  var MON = 'January February March April May June July August September October November December'.split(' ');
  var FREQ = { A: 'Annual', Q: 'Quarterly', M: 'Monthly' }, PER = { A: 1, Q: 4, M: 12 }, OPEN = { A: 10, Q: 20, M: 60 };      /* periods of a year; periods a chart opens with */
  var still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var pen = document.createElement('canvas').getContext('2d');
  function wide(t, b) { pen.font = (b ? '600' : '400') + ' 16px Inter, Arial, sans-serif'; return pen.measureText(String(t).replace(/\d/g, '0')).width; }   /* figures of equal width, as the page sets them */
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; }); }
  function f1(v) { return Math.round(v * 10) / 10; }
  function all(q, el) { return [].slice.call((el || document).querySelectorAll(q)); }
  var forms = {};
  function num(v, d) {
    var s = (forms[d] = forms[d] || new Intl.NumberFormat('en-US', { minimumFractionDigits: d, maximumFractionDigits: d })).format(Math.abs(v));
    return (v < 0 && +Math.abs(v).toFixed(d) !== 0 ? '\u2212' : '') + s;
  }
  function slug(t) { return t.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); }

  /* ---------- periods as whole numbers: 2025, quarters since year 0, months since year 0 ---------- */
  function no(t) { var f = t[0], y = +t.slice(2, 6); return y * PER[f] + (+(t.slice(7) || 1) - 1); }
  function name(p, f, short) {
    var k = PER[f], y = Math.floor(p / k), m = p - y * k;
    return f === 'A' ? '' + p : f === 'Q' ? 'Q' + (m + 1) + ' ' + y : (short ? MON[m].slice(0, 3) : MON[m]) + ' ' + y;
  }
  function points(s) { if (!s.p) { var a = no(s.t); s.p = s.v.map(function (v, i) { return { p: a + i, v: v }; }).filter(function (z) { return z.v !== null; }); } return s.p; }
  function span(V) { var a = Infinity, b = -Infinity; V.s.forEach(function (s) { var p = points(s); a = Math.min(a, p[0].p); b = Math.max(b, p[p.length - 1].p); }); return [a, b]; }

  function ticks(lo, hi, n) {   /* steps of 1, 2 or 5: the smallest that needs no more than n of them */
    var mag = Math.pow(10, Math.floor(Math.log((hi - lo) || Math.abs(hi) || 1) / Math.LN10) - 1), out = [], s, a, b, i = 0, k = [1, 2, 5, 10, 20, 50, 100];
    do { s = k[i] * mag; a = Math.floor(lo / s + 1e-9); b = Math.max(a + 1, Math.ceil(hi / s - 1e-9)); } while (b - a > n && ++i < k.length);
    for (i = a; i <= b; i++) out.push(+(i * s).toFixed(8));
    return { v: out, d: Math.max(0, -Math.floor(Math.log(s) / Math.LN10 + 1e-9)) };
  }

  /* ---------- the drawing: the lines of a view, a size, the first and last period; out come an SVG string and the points to read out ---------- */
  function draw(V, W, H, o) {
    var f = V.f, S = V.s.map(function (s) { return { s: s, c: C[s.c || 'ink'], w: points(s).filter(function (z) { return z.p >= o.a && z.p <= o.b; }) }; }), vals = [], s = '', busy = [];
    var one = S.length === 1; if (!S[0].s.c) S[0].c = C.main;
    S.forEach(function (q) { q.w.forEach(function (z) { vals.push(z.v); }); });
    var lo = vals.length ? Math.min.apply(0, vals) : 0, hi = vals.length ? Math.max.apply(0, vals) : 1, sf = V.sf;
    if (lo > 0 && lo < hi * .5) lo = 0; if (hi < 0 && hi > lo * .5) hi = 0;      /* zero belongs in the picture when it is near */
    var tk = ticks(lo, hi, H < 360 ? 5 : 7), a0 = tk.v[0], a1 = tk.v[tk.v.length - 1], lab = tk.v.map(function (v) { return num(v, tk.d) + sf; });
    /* room: the scale on the left, the newest values on the right, with the names of the lines when they are short */
    var tags = S.filter(function (q) { return q.w.length; }).map(function (q) { var z = q.w[q.w.length - 1]; return { q: q, z: z, t: num(z.v, V.d) + sf, n: '' }; });
    if (!one && W >= 620 && tags.every(function (t) { return wide(t.q.s.n) < 110; })) tags.forEach(function (t) { t.n = t.q.s.n; });
    var L = Math.ceil(Math.max.apply(0, lab.map(function (t) { return wide(t); }))) + 24, T = 22, B = 34, nw = Math.max.apply(0, tags.map(function (t) { return t.n ? wide(t.n) + 8 : 0; }).concat(0));
    var R = Math.max(26, Math.ceil(nw + Math.max.apply(0, tags.map(function (t) { return wide(t.t, 1); }).concat(0))) + 18), n = Math.max(1, o.b - o.a), dx = (W - L - R) / n;
    var X = function (p) { return L + (p - o.a) * dx; }, Y = function (v) { return T + (H - T - B) * (1 - (v - a0) / (a1 - a0)); };
    tk.v.forEach(function (v, i) {
      s += '<line x1="' + (L - 14) + '" x2="' + (W - R + 6) + '" y1="' + f1(Y(v)) + '" y2="' + f1(Y(v)) + '" stroke="' + (v === 0 && a0 < 0 ? C.ink : C.grid) + '"/><text x="' + (L - 22) + '" y="' + f1(Y(v) + 5.5) + '" text-anchor="end">' + lab[i] + '</text>';
    });
    /* periods along the foot: every one while there is room for its name, otherwise the years */
    var k = PER[f], st, i, foot = function (x, t, tick) { s += (tick ? '<line x1="' + f1(x) + '" x2="' + f1(x) + '" y1="' + (H - B) + '" y2="' + (H - B + 6) + '" stroke="' + C.ink + '"/>' : '') + '<text x="' + f1(x) + '" y="' + (H - 8) + '" text-anchor="middle">' + t + '</text>'; };
    if (f === 'A') { st = [1, 2, 3, 4, 5, 10].filter(function (q) { return q * dx >= 50; })[0] || 10; for (i = o.b; i >= o.a; i -= st) foot(X(i), i); }
    else if (n <= 2.5 * k) { st = (f === 'Q' ? [1, 2, 4] : [1, 2, 3, 6, 12]).filter(function (q) { return q * dx >= 82; })[0] || k; for (i = o.b; i >= o.a; i -= st) if (X(i) > L - 6) foot(X(i), name(i, f, 1), 1); }
    else { st = [1, 2, 5, 10].filter(function (q) { return q * k * dx >= 50; })[0] || 10; for (i = Math.ceil(o.a / k); i * k <= o.b; i++) if (i % st === 0) foot(X(i * k), i, 1); }

    /* where the figures change their source: a dashed line with two words */
    (V.br || []).forEach(function (a) {
      var p = a[0] * k; if (p <= o.a || p > o.b) return; var x = X(p) - dx / 2, w = wide(a[1]), left = x + 8 + w > W - R;
      s += '<line x1="' + f1(x) + '" x2="' + f1(x) + '" y1="4" y2="' + (H - B) + '" stroke="' + C.ink + '" stroke-dasharray="6 4"/><text class="halo" x="' + f1(left ? x - 8 : x + 8) + '" y="16"' + (left ? ' text-anchor="end"' : '') + '>' + esc(a[1]) + '</text>';
      busy.push([left ? x - 10 - w : x - 2, 0, left ? x + 2 : x + 10 + w, 22]);
    });
    /* the lines: the main one last, so that it lies on top. A period without a figure breaks a line. */
    var dots = dx >= 13, hot = {}, order = [];
    S.slice().reverse().forEach(function (q) {
      var d = '', was = -9, main = q === S[0]; q.w.forEach(function (z) { d += (z.p === was + 1 ? 'L' : 'M') + f1(X(z.p)) + ' ' + f1(Y(z.v)); was = z.p; });
      s += '<path d="' + d + '" fill="none" stroke="' + q.c + '" stroke-width="' + (main ? 3 : 2.25) + '" stroke-linejoin="round" stroke-linecap="round"' + (DASH[q.s.c] ? ' stroke-dasharray="' + DASH[q.s.c] + '"' : '') + '/>';
      q.w.forEach(function (z, i) { if (dots || i === q.w.length - 1 || q.w.length < 3) s += '<circle cx="' + f1(X(z.p)) + '" cy="' + f1(Y(z.v)) + '" r="' + (main ? 4.5 : 4) + '" fill="' + q.c + '" stroke="' + o.bg + '" stroke-width="1.5"/>'; });
    });
    S.forEach(function (q) { q.w.forEach(function (z) { var h = hot[z.p]; if (!h) { h = hot[z.p] = { p: z.p, n: name(z.p, f), r: [] }; order.push(h); } h.r.push({ n: q.s.n, v: z.v, t: num(z.v, V.d) + sf, c: q.c }); }); });
    order.sort(function (a, b) { return a.p - b.p; });

    /* names and newest values at the right end, moved apart when they would touch */
    tags.forEach(function (t) { t.y = Y(t.z.v); }); tags.sort(function (a, b) { return a.y - b.y; });
    for (i = 0; i < 40; i++) for (var m = 1; m < tags.length; m++) { var gap = 21 - (tags[m].y - tags[m - 1].y); if (gap > 0) { tags[m].y += gap / 2; tags[m - 1].y -= gap / 2; } }
    for (m = tags.length - 1, i = H - B - 3.5; m >= 0; m--) { tags[m].y = Math.min(i, tags[m].y); i = tags[m].y - 21; }
    tags.forEach(function (t) {
      var x = X(t.z.p) + 12, y = Math.max(14, t.y + 5.5), w = wide(t.t, 1) + (t.n ? wide(t.n) + 8 : 0);
      s += '<text x="' + f1(x) + '" y="' + f1(y) + '">' + (t.n ? esc(t.n) + ' ' : '') + '<tspan class="b">' + t.t + '</tspan></text>'; busy.push([x - 2, y - 14, x + w + 2, y + 4]);
    });

    /* words beside points: only where nothing else stands */
    function put(q, z, texts, bold) {
      var i = q.w.indexOf(z), up = !(q.w[i - 1] && q.w[i - 1].v > z.v && (!q.w[i + 1] || q.w[i + 1].v >= z.v)), x = X(z.p), y = Y(z.v), sides;
      var other = S.length === 2 && S[S[0] === q ? 1 : 0].w.filter(function (r) { return r.p === z.p; })[0];
      if (other && Math.abs(Y(other.v) - y) < 60) { up = z.v > other.v || (z.v === other.v && q === S[0]); sides = [up]; } else sides = [up, !up];      /* of two lines close to each other the upper one has its figures above, the lower one below */
      return texts.some(function (t) {
        var w = wide(t, bold);
        return sides.some(function (u) {
          var x1 = Math.max(L - 16, Math.min(W - w - 2, x - w / 2)), y1 = u ? y - 12 : y + 24, b = [x1 - 2, y1 - 13, x1 + w + 2, y1 + 3];
          if (b[1] < 0 || b[3] > H - B + 2 || busy.some(function (r) { return b[0] < r[2] && b[2] > r[0] && b[1] < r[3] && b[3] > r[1]; })) return false;
          busy.push(b); s += '<text class="halo' + (bold ? ' b' : '') + '" x="' + f1(x1) + '" y="' + f1(y1) + '">' + t + '</text>'; return true;
        });
      });
    }
    if (o.mm) (S[0].s.c ? S.slice(0, 1) : S).forEach(function (q) {      /* the highest and the lowest value shown, with their period */
      if (q.w.length < 2) return;
      [q.w.reduce(function (a, b) { return b.v > a.v ? b : a; }), q.w.reduce(function (a, b) { return b.v < a.v ? b : a; })].forEach(function (z) {
        s += '<circle cx="' + f1(X(z.p)) + '" cy="' + f1(Y(z.v)) + '" r="8" fill="none" stroke="' + q.c + '" stroke-width="2"/>';
        var t = num(z.v, V.d) + sf; if (z !== q.w[q.w.length - 1] && put(q, z, [t + ' in ' + name(z.p, f, 1), t], 1)) q.said = (q.said || []).concat(z);
      });
    });
    if (o.lab) (S[0].s.c ? S.slice(0, 1) : S).forEach(function (q) { q.w.slice(0, -1).reverse().forEach(function (z) { if (!q.said || q.said.indexOf(z) < 0) put(q, z, [num(z.v, V.d)]); }); });
    return { svg: s, X: X, Y: Y, B: B, hot: order };
  }

  /* ---------- saving a file (a plain download on the site; the private preview has its own way) ---------- */
  var saver = window.claude && window.claude.use ? window.claude.use('downloads') : null;
  function plain(name, blob) { var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 5000); }
  function save(name, blob) { if (!saver) return plain(name, blob); saver.then(function (d) { return d ? d.save({ filename: name, data: blob }) : plain(name, blob); }).catch(function () { say('The file was not saved.'); }); }
  if (saver) document.addEventListener('click', function (e) {
    var a = e.target.closest('a[download]'); if (!a || a.href.indexOf('blob:') === 0) return; e.preventDefault();
    fetch(a.href).then(function (r) { if (!r.ok) throw 0; return r.blob(); }).then(function (b) { save(a.getAttribute('download') || a.href.split('/').pop(), b); }).catch(function () { say('The file was not saved.'); });
  });
  var live = document.createElement('p'); live.className = 'vh'; live.setAttribute('aria-live', 'polite'); document.body.appendChild(live);
  function say(t) { live.textContent = ''; setTimeout(function () { live.textContent = t; }, 30); }

  /* ---------- small controls ---------- */
  function picker(label, items, on, fn) {      /* items: [[value, name, group]] */
    var w = document.createElement('span'), s = document.createElement('select'), g = null; w.className = 'ae-pk'; s.setAttribute('aria-label', label); w.appendChild(s);
    w.fill = function (items, on) {
      s.innerHTML = ''; g = null;
      items.forEach(function (a) { if (a[2] && (!g || g.label !== a[2])) { g = document.createElement('optgroup'); g.label = a[2]; s.appendChild(g); } (a[2] ? g : s).appendChild(new Option(a[1], a[0])); });
      s.value = on;
    };
    w.fill(items, on); s.addEventListener('change', function () { fn(s.value); }); w.menu = s; return w;
  }
  function icon(label, d, fn) {
    var b = document.createElement('button'); b.type = 'button'; b.className = 'ae-ic'; b.title = label; b.setAttribute('aria-label', label);
    b.innerHTML = '<svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' + d + '"/></svg>'; b.addEventListener('click', fn); return b;
  }
  function toggle(label, fn) {
    var b = document.createElement('button'); b.type = 'button'; b.className = 'ae-sw'; b.setAttribute('role', 'switch'); b.setAttribute('aria-checked', 'false'); b.innerHTML = '<i aria-hidden="true"></i>' + label;
    b.addEventListener('click', function () { var on = b.getAttribute('aria-checked') !== 'true'; b.setAttribute('aria-checked', on); fn(on); }); return b;
  }
  function legend(V) { return V.s.map(function (s, i) { return { c: C[s.c || (i ? 'ink' : 'main')], d: DASH[s.c], n: s.ln || s.n }; }); }
  function sign(l) { return '<path d="M1 7H25" stroke="' + l.c + '" stroke-width="3"' + (l.d ? ' stroke-dasharray="' + l.d + '"' : ' stroke-linecap="round"') + '/>' + (l.d ? '' : '<circle cx="13" cy="7" r="4" fill="' + l.c + '"/>'); }

  var uid = 0, asked = decodeURIComponent(location.hash.slice(1)).split('/');      /* an address can name a section, a row of its table and how often: #inflation/food-prices/monthly */
  function keep(address) { try { history.replaceState(null, '', '#' + address); } catch (e) { /* a preview inside a frame may not allow it */ } }
  var charts = {}, tables = {}, big = null;

  /* ---------- a chart on the page ---------- */
  function mount(fig) {
    var id = fig.getAttribute('data-c'), K = D.c[id]; if (!K || fig.classList.contains('on')) return;
    var A = K.v, near = id === 'region', first = tables[id] ? tables[id].now() : A[0].f;
    var host = fig.querySelector('.ae-plot'), bar = fig.querySelector('.ae-bar'), hd = fig.querySelector('.ae-hd'), unit = fig.querySelector('.ae-u'), src = fig.querySelector('.ae-src');
    var st = { v: near ? 0 : Math.max(0, A.findIndex(function (v) { return v.f === first; })), with: '', a: 0, b: 0, set: '', lab: false, mm: false }, V, g, cur = -1, W = 0, H = 0;
    host.innerHTML = '<svg aria-hidden="true"></svg><div class="tip ae-tip" hidden></div>'; host.tabIndex = 0; host.setAttribute('role', 'img');
    var svg = host.firstChild, tip = host.lastChild, key = document.createElement('ul'), sl = document.createElement('div'); key.className = 'ae-key'; sl.className = 'ae-sl';
    fig.insertBefore(key, src); fig.insertBefore(sl, src);

    /* the lines to draw: the chosen row and, when asked for, a second one with the same unit */
    function rivals() { var m = A[st.v]; return near ? [] : A.map(function (v, i) { return [i, v]; }).filter(function (a) { return a[0] !== st.v && a[1].f === m.f && a[1].k === m.k; }); }
    function extra(m, v) { return m.u === v.u || m.k === 'Drams' ? '' : v.u.slice(v.k.length).replace(/^,? /, ''); }      /* "end of month", where the two rows differ in it */
    function compose() {
      var m = A[st.v], w = rivals().filter(function (a) { return a[1].i === st.with; })[0]; if (!w) st.with = '';
      V = Object.assign({}, m); if (!w) return;
      var v = w[1], e = [extra(v, m), extra(m, v)];
      V.s = [Object.assign({}, m.s[0], { ln: m.i + (e[0] ? ', ' + e[0] : '') }), Object.assign({}, v.s[0], { ln: v.i + (e[1] ? ', ' + e[1] : '') })];
      V.s.forEach(function (s) { delete s.p; }); if (m.u !== v.u) V.u = m.k === 'Drams' ? 'Drams' : m.k; V.d = Math.max(m.d, v.d); V.pt = m.pt.replace(/, by \w+$/, '') + ' and ' + v.i.charAt(0).toLowerCase() + v.i.slice(1); V.more = v.src === m.src ? null : v.src;
      if (/^GDP|^IT /.test(v.i)) V.pt = m.pt.replace(/, by \w+$/, '') + ' and ' + v.i;
    }
    function open1() { var r = span(V), f = V.f; if (st.set === f) { st.a = Math.max(r[0], Math.min(st.a, r[1] - 1)); st.b = Math.min(r[1], Math.max(st.b, st.a + 1)); return; } st.set = ''; st.b = r[1]; st.a = Math.max(r[0], r[1] - OPEN[f]); }

    /* menus on the left, two buttons on the right, switches above the drawing */
    var names = []; A.forEach(function (v) { if (!names.some(function (a) { return a[0] === v.i; })) names.push([v.i, v.i, v.g]); });
    var pickI = picker('Indicator in the chart', names, A[st.v].i, function (n) { change(find(n, A[st.v].f)); }), pickW = picker('Compare with', [], '', function (n) { st.with = n; fresh(); show1(); }), pickF = picker('Figures by', [], '', function (f) { change(find(A[st.v].i, f)); });
    pickI.className += ' ae-pk-i'; pickW.className += ' ae-pk-w';
    [pickI, pickW, pickF].forEach(function (p) { bar.appendChild(p); });
    var tools = document.createElement('span'); tools.className = 'ae-ics'; bar.appendChild(tools);
    var grow = icon('Show the chart larger', 'M12 3h5v5M17 3l-6 6M8 17H3v-5M3 17l6-6', function () { enlarge(fig, grow, redraw); }); tools.appendChild(grow);
    tools.appendChild(icon('Save the chart as a picture', 'M10 2.8v10M5.8 8.9l4.2 4.2 4.2-4.2M3.2 16.8h13.6', function () { picture(V, st, id + '-' + slug(V.i) + (st.with ? '-and-' + slug(st.with) : ''), src.textContent); }));
    var sws = document.createElement('div'); sws.className = 'ae-sws'; hd.appendChild(sws);
    sws.appendChild(toggle('Data labels', function (on) { st.lab = on; redraw(); })); sws.appendChild(toggle('Min and max', function (on) { st.mm = on; redraw(); }));
    /* the years shown: two handles on one track */
    sl.innerHTML = '<span class="ae-sl-t"></span><input type="range" step="1" aria-label="First period shown"><input type="range" step="1" aria-label="Last period shown"><output class="ae-sl-a"></output><output class="ae-sl-b"></output>';
    var ra = sl.children[1], rb = sl.children[2];
    function handles() {
      var r = span(V), w = r[1] - r[0], at = function (p) { return (p - r[0]) / w; };
      [ra, rb].forEach(function (i, k) { i.min = r[0]; i.max = r[1]; i.value = k ? st.b : st.a; i.setAttribute('aria-valuetext', name(k ? st.b : st.a, V.f)); });
      sl.style.setProperty('--a', at(st.a)); sl.style.setProperty('--b', at(st.b));
      sl.children[3].textContent = name(st.a, V.f, 1); sl.children[4].textContent = name(st.b, V.f, 1);
      labels();
      ra.style.zIndex = at(st.a) > .5 ? 3 : 2;      /* where both handles stand close together at the right end, the left one stays within reach */
    }
    function labels() {      /* each handle carries its period below it; the two never touch and never leave the track */
      var w = sl.clientWidth, r = span(V), a = sl.children[3], b = sl.children[4], wa = a.offsetWidth, wb = b.offsetWidth, x = function (p, o) { return Math.max(-12, Math.min(w + 12 - o, w * (p - r[0]) / (r[1] - r[0]) - o / 2)); }, xa = x(st.a, wa), xb = x(st.b, wb), over = xa + wa + 14 - xb;
      if (over > 0) { xa = Math.max(-12, xa - over); xb = Math.max(xb, xa + wa + 14); }
      a.style.translate = Math.round(xa) + 'px 0'; b.style.translate = Math.round(xb) + 'px 0';
    }
    ra.addEventListener('input', function () { st.a = Math.min(+ra.value, st.b - 1); st.set = V.f; handles(); redraw(); });
    rb.addEventListener('input', function () { st.b = Math.max(+rb.value, st.a + 1); st.set = V.f; handles(); redraw(); });

    function find(n, f) { var a = -1, b = -1; A.forEach(function (v, i) { if (v.i === n) { if (b < 0) b = i; if (v.f === f) a = i; } }); return a < 0 ? b : a; }
    function fresh() {      /* everything around the drawing */
      compose(); open1();
      var m = A[st.v], r = rivals(), fs = A.filter(function (v) { return v.i === m.i; });
      pickI.menu.value = m.i;
      pickW.fill([['', 'Compare with']].concat(r.map(function (a) { return [a[1].i, a[1].i]; })), st.with); pickW.hidden = !r.length; if (st.with) pickW.menu.options[0].textContent = 'No comparison';
      pickF.fill(fs.map(function (v) { return [v.f, FREQ[v.f]]; }), m.f); pickF.hidden = fs.length < 2;
      unit.innerHTML = '<b>' + esc(m.i) + '</b> ' + esc(V.u.replace(/^Drams for one .*?, /, '').replace(/^[A-Z](?=[a-z])/, function (c) { return c.toLowerCase(); }));
      var l = legend(V); key.innerHTML = l.map(function (q) { return '<li><svg width="26" height="14" aria-hidden="true">' + sign(q) + '</svg>' + esc(q.n) + '</li>'; }).join('');
      src.innerHTML = D.s[V.src] + (V.more ? ' ' + esc(st.with) + ': ' + D.s[V.more].replace(/^Source: /, '') : '');
      handles(); redraw();
      all('[data-dt="' + id + '"] tr[data-i]').forEach(function (t) { t.classList.toggle('on', t.getAttribute('data-i') === slug(m.i)); });
    }
    function show1() { if (still) return; svg.classList.remove('ae-new'); void svg.getBoundingClientRect(); svg.classList.add('ae-new'); }      /* a line that was asked for is uncovered from the left, as the pictures of the site are */
    function change(i, silent) { if (i < 0) return; st.v = i; fresh(); show1(); if (near && tables[id]) tables[id].show(slug(A[i].i), true); if (!silent) keep(id + '/' + slug(A[i].i) + (near || A[i].f === A[0].f ? '' : '/' + FREQ[A[i].f].toLowerCase())); }
    charts[id] = {
      pick: function (k, f) { var v = A.filter(function (v) { return slug(v.i) === k; })[0]; if (v) change(find(v.i, f)); },
      often: function (f) { if (near) return charts[id].pick(f); var i = find(A[st.v].i, f); if (A[i].f !== f) i = A.findIndex(function (v) { return v.f === f; }); change(i, true); }
    };
    function redraw() {
      W = Math.round(host.clientWidth); if (!W) return; labels();
      H = big === fig ? Math.max(260, innerHeight - (fig.parentNode.offsetHeight - host.offsetHeight) - host.getBoundingClientRect().top + host.parentNode.getBoundingClientRect().top - 120) : W < 560 ? 300 : W < 760 ? 340 : 390;
      hide(); g = draw(V, W, H, { a: st.a, b: st.b, lab: st.lab, mm: st.mm, bg: ground });
      svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H); svg.setAttribute('height', H); svg.innerHTML = '<g>' + g.svg + '</g><g class="ae-cur" visibility="hidden"></g>'; host.style.minHeight = H + 'px';
      host.setAttribute('aria-label', 'Chart: ' + V.pt + '. ' + V.u + '. Use the left and right arrow keys to read the figures.');
    }
    function hide() { cur = -1; tip.hidden = true; var c = svg.querySelector('.ae-cur'); if (c) c.setAttribute('visibility', 'hidden'); }
    function show(i, speak) {
      var a = g.hot; i = Math.max(0, Math.min(a.length - 1, i)); if (i === cur || !a.length) return; cur = i;
      var h = a[i], c = svg.querySelector('.ae-cur'), x = f1(g.X(h.p)), ru = V.ru && !(V.s.length > 1 && V.u === 'Drams') ? ' ' + V.ru : '';
      c.innerHTML = '<line x1="' + x + '" x2="' + x + '" y1="8" y2="' + (H - g.B) + '" stroke="' + C.ink + '" stroke-dasharray="2 4"/>' + h.r.map(function (r) { return '<circle cx="' + x + '" cy="' + f1(g.Y(r.v)) + '" r="6" fill="' + r.c + '" stroke="' + ground + '" stroke-width="2"/>'; }).join('');
      c.setAttribute('visibility', 'visible');
      tip.innerHTML = '<b>' + esc(h.n) + '</b>' + h.r.map(function (r) { return '<span><i style="background:' + r.c + '"></i>' + esc(r.n) + '<strong>' + esc(r.t + ru) + '</strong></span>'; }).join(''); tip.hidden = false;
      var w = tip.offsetWidth, px = g.X(h.p) + 16; if (px + w > W) px = g.X(h.p) - w - 16; if (px < 0) px = Math.max(0, Math.min(W - w, g.X(h.p) - w / 2));
      tip.style.transform = 'translate(' + Math.round(px) + 'px,12px)';
      if (speak) say(h.n + '. ' + h.r.map(function (r) { return r.n + ' ' + r.t + ru; }).join('. '));
    }
    function nearest(e) { var x = e.clientX - svg.getBoundingClientRect().left, b = 0, bd = 1e9; g.hot.forEach(function (h, i) { var d = Math.abs(g.X(h.p) - x); if (d < bd) { bd = d; b = i; } }); show(b); }
    host.addEventListener('pointermove', nearest); host.addEventListener('pointerdown', nearest);
    host.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse') hide(); });
    host.addEventListener('blur', hide);
    document.addEventListener('pointerdown', function (e) { if (!host.contains(e.target)) hide(); });
    host.addEventListener('keydown', function (e) {
      var n = g.hot.length, i = e.key === 'ArrowRight' ? cur + 1 : e.key === 'ArrowLeft' ? (cur < 0 ? n - 1 : cur - 1) : e.key === 'Home' ? 0 : e.key === 'End' ? n - 1 : e.key === 'Escape' && cur >= 0 ? -9 : null;
      if (i === null) return; e.preventDefault(); if (i === -9) hide(); else show(i, true);
    });
    if (asked[0] === id && asked[1]) { var v0 = A.filter(function (v) { return slug(v.i) === asked[1]; })[0]; if (v0) st.v = find(v0.i, ({ annual: 'A', quarterly: 'Q', monthly: 'M' })[asked[2]] || A[st.v].f); }
    fig.classList.add('on'); fresh();
    var w0 = host.clientWidth; new ResizeObserver(function () { if (host.clientWidth !== w0) { w0 = host.clientWidth; redraw(); } }).observe(host);
    fig.redraw = redraw;
  }

  /* ---------- a chart in a window of its own, as large as the screen allows ---------- */
  var ground = '#fff', dlg = null, back = null;
  function enlarge(fig, button) {
    if (!dlg) {
      dlg = document.createElement('dialog'); dlg.className = 'ae-dlg ae-p';
      dlg.innerHTML = '<div class="ae-dlg-h"><h2></h2></div><div class="ae-dlg-b"></div>';
      dlg.firstChild.appendChild(icon('Close', 'M4 4l12 12M16 4L4 16', function () { dlg.close(); }));
      dlg.addEventListener('click', function (e) { if (e.target === dlg) dlg.close(); });
      dlg.addEventListener('close', function () { var f = big; big = null; back.replaceWith(f); f.redraw(); back.button.focus({ preventScroll: true }); });
      document.body.appendChild(dlg);
    }
    back = document.createElement('div'); back.style.height = fig.offsetHeight + 'px'; back.button = button; back.className = 'ae-c';
    dlg.querySelector('h2').textContent = (document.getElementById(fig.getAttribute('data-c') + '-h') || {}).textContent || '';
    fig.replaceWith(back); dlg.lastChild.appendChild(fig); big = fig; dlg.showModal(); fig.redraw();
  }
  window.addEventListener('resize', function () { if (big) big.redraw(); });

  /* ---------- a picture of the chart with its title, unit and source, for a slide or an article ---------- */
  var fonts = null;
  function fontCss() {
    if (fonts) return fonts;
    var href = (document.querySelector('link[href$="assets/site.css"]') || {}).href;
    function one(file, name) { return fetch(new URL('fonts/' + file, href)).then(function (r) { if (!r.ok) throw 0; return r.blob(); }).then(function (b) { return new Promise(function (ok) { var f = new FileReader(); f.onload = function () { ok('@font-face{font-family:' + name + ';font-weight:200 900;src:url(' + f.result + ')}'); }; f.readAsDataURL(b); }); }); }
    return (fonts = Promise.all([one('inter-latin-wght-normal.woff2', 'Inter'), one('newsreader-display-latin.woff2', 'Newsreader Display')]).then(function (a) { return a.join(''); }).catch(function () { return ''; }));
  }
  function wrap(t, max) { var out = [], l = ''; t.split(' ').forEach(function (w) { if (wide(l + ' ' + w) > max && l) { out.push(l); l = w; } else l = l ? l + ' ' + w : w; }); return out.concat(l); }
  function picture(V, st, file, source) {
    fontCss().then(function (font) {
      var W = 1136, P = 32, H = 480, src = wrap(source, W), sub = V.u.charAt(0).toUpperCase() + V.u.slice(1), top = 100, keys = '', kx = P, li = legend(V), ttl = V.pt.replace(/, by \w+$/, '');
      var g = draw(V, W, H, { a: st.a, b: st.b, lab: st.lab, mm: st.mm, bg: '#fff' }), y = top + H + 34;
      if (li.length > 1) { li.forEach(function (l) { keys += '<g transform="translate(' + kx + ',' + (y - 13) + ')">' + sign(l) + '</g><text x="' + (kx + 34) + '" y="' + y + '">' + esc(l.n) + '</text>'; kx += wide(l.n) + 64; }); y += 34; }
      var full = y + 22 * src.length + 30;
      var svg = '<svg xmlns="http://www.w3.org/2000/svg" width="' + (W + 2 * P) * 2 + '" height="' + full * 2 + '" viewBox="0 0 ' + (W + 2 * P) + ' ' + full + '"><style>' + font + 'text{font:400 16px Inter,Arial,sans-serif;fill:' + C.ink + '}.b{font-weight:600}.halo{stroke:#fff;stroke-width:5px;paint-order:stroke;stroke-linejoin:round}</style><rect width="100%" height="100%" fill="#fff"/>'
        + '<text x="' + P + '" y="50" style="font:460 32px \'Newsreader Display\',Georgia,serif">' + esc(ttl) + '</text><text x="' + P + '" y="80">' + esc(sub) + '</text>'
        + '<g transform="translate(' + P + ',' + top + ')">' + g.svg + '</g>' + keys + src.map(function (t, i) { return '<text x="' + P + '" y="' + (y + 22 * i) + '">' + esc(t) + '</text>'; }).join('')
        + '<text class="b" x="' + P + '" y="' + (full - 18) + '">Productica, Institute for Competitiveness and Productivity, productica.org</text></svg>';
      var im = new Image(); im.onload = function () { var c = document.createElement('canvas'); c.width = im.width; c.height = im.height; c.getContext('2d').drawImage(im, 0, 0); c.toBlob(function (b) { save('productica-armenia-' + file + '.png', b); }, 'image/png'); };
      im.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
    });
  }

  /* ---------- the table of a section: years, quarters or months; for the neighbours one indicator at a time ---------- */
  all('[data-dt]').forEach(function (box) {
    var id = box.getAttribute('data-dt'), ts = all('[data-f]', box), at = ts[0].getAttribute('data-f'), near = id === 'region', fig = document.querySelector('[data-c="' + id + '"]'), menu = null;
    function show(f) { at = f; ts.forEach(function (t) { t.hidden = t.getAttribute('data-f') !== f; }); if (menu) menu.menu.value = f; }
    if (ts.length > 1) {
      menu = picker(near ? 'Indicator' : 'Figures by', ts.map(function (t) { return [t.getAttribute('data-f'), t.getAttribute('data-n')]; }), at, function (f) { show(f); fit(); mount(fig); charts[id].often(f); });
      box.querySelector('.ae-dt-c').appendChild(menu);
    }
    tables[id] = { now: function () { return at; }, show: function (f) { show(f); fit(); } };
    all('tr[data-i] .ae-rn', box).forEach(function (n) {      /* the name of a row draws that row in the chart below */
      var b = document.createElement('button'); b.type = 'button'; b.className = n.className; b.innerHTML = n.innerHTML; b.title = 'Show in the chart'; n.parentNode.replaceChild(b, n);
      b.addEventListener('click', function () {
        mount(fig); charts[id].pick(b.closest('tr').getAttribute('data-i'), at);
        var r = fig.getBoundingClientRect(), top = bars(); if (r.bottom > innerHeight || r.top < top) glide(function () { return fig.getBoundingClientRect().top - top - 16; });
      });
    });
    show(at);
  });

  /* ---------- where the economy stands: five texts behind tabs ---------- */
  all('.ae-st').forEach(function (w) {
    var ps = all('.ae-st-p', w), list = document.createElement('div'); list.className = 'ae-st-t'; list.setAttribute('role', 'tablist'); list.setAttribute('aria-label', 'Where the economy stands');
    var line = document.createElement('i'); line.setAttribute('aria-hidden', 'true');
    var ts = ps.map(function (p, i) {
      var b = document.createElement('button'); b.type = 'button'; b.setAttribute('role', 'tab'); b.id = 'ae-st-' + i; b.textContent = p.getAttribute('data-n'); p.id = 'ae-st-p' + i; b.setAttribute('aria-controls', p.id); p.setAttribute('role', 'tabpanel'); p.setAttribute('aria-labelledby', b.id); p.tabIndex = 0;
      b.addEventListener('click', function () { pick(i); }); list.appendChild(b); return b;
    });
    function pick(i) {
      ts.forEach(function (b, k) { b.setAttribute('aria-selected', k === i); b.tabIndex = k === i ? 0 : -1; ps[k].classList.toggle('on', k === i); });
      line.style.width = ts[i].offsetWidth + 'px'; line.style.translate = ts[i].offsetLeft + 'px 0';
      var l = ts[i].offsetLeft, r = l + ts[i].offsetWidth; if (l < list.scrollLeft + 24) list.scrollLeft = l - 24; else if (r > list.scrollLeft + list.clientWidth - 24) list.scrollLeft = r - list.clientWidth + 24;
    }
    list.addEventListener('keydown', function (e) { var i = ts.indexOf(document.activeElement), k = e.key === 'ArrowRight' ? i + 1 : e.key === 'ArrowLeft' ? i - 1 : e.key === 'Home' ? 0 : e.key === 'End' ? ts.length - 1 : null; if (k === null || i < 0) return; e.preventDefault(); k = (k + ts.length) % ts.length; pick(k); ts[k].focus({ preventScroll: true }); });
    list.appendChild(line); w.insertBefore(list, ps[0]); w.classList.add('on'); pick(0);
    window.addEventListener('resize', function () { pick(ts.findIndex(function (b) { return b.tabIndex === 0; })); });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { pick(ts.findIndex(function (b) { return b.tabIndex === 0; })); });
  });

  /* ---------- a table that does not fit shows whole columns only and opens at the newest figures ---------- */
  function fit() {      /* all tables are measured first and set afterwards: the browser then lays out the page once and not once per table */
    all('.ae-t').map(function (w) { w.querySelector('.a').style.width = ''; return w; }).map(function (w) {
      var W = w.clientWidth, t = w.querySelector('table'), row = t.rows[0].cells, n = row.length - 1, first = row[0].offsetWidth, slim = W < 560, min = slim ? 60 : 66, k = Math.min(n, Math.floor((W - first) / min)), own = '';
      if (!w.long) w.long = Math.max.apply(null, all('td', t).map(function (c) { return c.textContent.trim().length; }));      /* the longest number of the table, as 303,140 */
      var need = Math.max(min, w.long * 9.4 + (slim ? 6 : 13)); if (need * k > W - first) { first = Math.min(first, Math.max(slim ? 134 : 180, W - k * need)); own = first + 'px'; k = Math.min(n, Math.floor((W - first) / need + .01)); }      /* long numbers take their place from the column with the names */
      var room = W - first, whole = k === n;
      return function () {
        if (w.tip) w.tip.hidden = !W || whole;
        if (!W) { w.at = 0; return; }      /* a hidden table forgets its place */
        t.querySelector('.a').style.width = own; if (w.at === room) return; w.at = room;
        t.style.minWidth = whole ? '100%' : first + n * room / k + 'px';
        if (!w.tip) { w.tip = document.createElement('p'); w.tip.className = 'ae-slide'; w.tip.textContent = 'Slide the table sideways to see earlier figures.'; w.parentNode.insertBefore(w.tip, w); }
        w.tip.hidden = whole;
        return function () { w.scrollLeft = whole ? 0 : w.scrollWidth; };
      };
    }).map(function (set) { return set(); }).forEach(function (go) { if (go) go(); });
  }
  fit(); window.addEventListener('resize', fit);

  /* ---------- the list of contents: it marks the section that is being read, and jumps to the one that is chosen ---------- */
  var toc = document.querySelector('.ae-toc'), links = toc ? [].slice.call(toc.querySelectorAll('a')) : [], wedge = toc && toc.querySelector('.ae-toc-w'), tb = toc && toc.querySelector('.ae-toc-b');
  var parts = links.map(function (a) { return document.getElementById(a.getAttribute('href').slice(1)); }), here = -1, going = 0, was = 0;
  function bars() {      /* what stands over the top of the page: the header, and on a phone the bar with the name of the section */
    var h = document.querySelector('.hd'), p = toc && toc.parentNode;
    return (h ? h.getBoundingClientRect().height : 0) + (tb && tb.offsetHeight ? p.offsetHeight : 0);
  }
  function mark(i) {
    if (i === here) return; here = i;
    links.forEach(function (a, k) { if (k === i) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); });
    var a = links[i]; if (!a) return;
    tb.firstChild.textContent = i ? a.textContent : 'Contents';
    if (a.className) wedge.classList.remove('on');      /* the button below the list carries its own mark */
    else { wedge.style.translate = '0 ' + (a.getBoundingClientRect().top - wedge.parentNode.getBoundingClientRect().top) + 'px'; wedge.style.height = a.offsetHeight + 'px'; wedge.classList.add('on'); }
    if (toc.scrollHeight > toc.clientHeight + 1 && !tb.offsetHeight) {      /* a low window: the list itself scrolls, so the marked name stays in sight */
      var r = a.getBoundingClientRect(), t = toc.getBoundingClientRect();
      if (r.top < t.top + 40) toc.scrollTop -= t.top + 40 - r.top; else if (r.bottom > t.bottom - 40) toc.scrollTop += r.bottom - t.bottom + 40;
    }
  }
  function follow() {
    if (top1) { top1.classList.toggle('on', scrollY > 900 && (innerWidth > 1400 || scrollY < was)); was = scrollY; }      /* where it has no margin of its own it comes only on the way up, so that it does not cover what is being read */
    if (going || !toc) return;
    var line = bars() + Math.min(180, innerHeight * .25), k = 0;
    parts.forEach(function (p, i) { if (p && p.getBoundingClientRect().top <= line) k = i; });
    if (innerHeight + scrollY >= document.documentElement.scrollHeight - 4) parts.forEach(function (p, i) { if (p && p.getBoundingClientRect().top < innerHeight * .6) k = i; });      /* the last sections are shorter than the window */
    mark(k);
  }
  /* The way to a place on the page. Its distance is asked again on arrival, because a chart drawn on the way may have moved it. */
  function glide(dist, done) {
    var d = dist(), id = ++uid; going = id;
    function end() { if (going !== id) return; var r = dist(); if (Math.abs(r) > 2) window.scrollBy({ top: r, behavior: 'instant' }); going = 0; follow(); if (done) done(); }
    if (still || Math.abs(d) < 3) { window.scrollBy({ top: d, behavior: 'instant' }); return setTimeout(end, 90); }      /* the header gets lower once the page has moved: only then is the place final */
    var from = scrollY, long = Math.min(650, 380 + Math.abs(d) / 20), t0 = 0;      /* the browser's own smooth scrolling needs a second and a half for a long way: too slow for a click in a list */
    requestAnimationFrame(function step(now) {
      if (going !== id) return; if (!t0) t0 = now;
      var t = Math.min(1, (now - t0) / long), way = t < .5 ? 4 * t * t * t : 1 - Math.pow(2 - 2 * t, 3) / 2;
      window.scrollTo({ top: from + (scrollY + dist() - from) * way, behavior: 'instant' });
      if (t < 1) requestAnimationFrame(step); else end();
    });
  }
  ['wheel', 'touchstart', 'pointerdown', 'keydown'].forEach(function (e) { window.addEventListener(e, function () { if (going) { going = 0; requestAnimationFrame(follow); } }, { passive: true }); });      /* the reader takes over */
  function reach(id) {      /* a section, or a row of its table in the chart: #growth/population, #inflation/food-prices/monthly */
    var a = decodeURIComponent(id).split('/'), sec = document.getElementById(a[0]); if (!sec) return false;
    var k = parts.indexOf(sec), fig = a[1] && sec.querySelector('[data-c]'), el = fig || sec, late = figs.filter(function (f) { return f.compareDocumentPosition(el) & 4 && !f.classList.contains('on'); }), id_ = going = ++uid;
    if (fig) { mount(fig); charts[a[0]].pick(a[1], ({ annual: 'A', quarterly: 'Q', monthly: 'M' })[a[2]] || D.c[a[0]].v[0].f); }
    open1(false); if (k >= 0) mark(k);
    function go() {
      if (going !== id_) return;
      late.forEach(function (f) { mount(f); });
      glide(function () { return k === 0 ? -scrollY : el.getBoundingClientRect().top - bars() - (fig ? 16 : 24); }, function () { if (!fig && !sec.classList.contains('ae-s')) return; if (!fig) { var h = sec.querySelector('h1,h2'); h.tabIndex = -1; h.focus({ preventScroll: true }); } });
    }
    if (late.length) requestAnimationFrame(function () { setTimeout(go); }); else go();      /* right after opening some charts above the place are not drawn yet. Drawn on the way they would push it further down, so they come first; the list has already answered */
    return true;
  }
  function open1(o) { if (!toc) return; toc.classList.toggle('open', o); tb.setAttribute('aria-expanded', o); }
  var top1 = null;
  if (toc) {
    document.addEventListener('click', function (e) {
      var a = e.target.closest('a[href^="#"]'); if (!a || e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || a.classList.contains('skip')) return;
      var id = a.getAttribute('href').slice(1); if (!id || !reach(id)) return;
      if (toc.contains(a)) toc.classList.add('held');      /* the list may move a little under the pointer: the name that comes to lie there does not light up until the pointer moves */
      e.preventDefault(); try { history.pushState(null, '', '#' + id); } catch (x) { /* a preview inside a frame may not allow it */ }
    });
    window.addEventListener('popstate', function () { if (location.hash.length > 1) reach(location.hash.slice(1)); });
    toc.addEventListener('pointermove', function () { toc.classList.remove('held'); });
    tb.addEventListener('click', function () { open1(!toc.classList.contains('open')); });
    toc.addEventListener('keydown', function (e) { if (e.key === 'Escape' && toc.classList.contains('open')) { open1(false); tb.focus(); } });
    document.addEventListener('click', function (e) { if (!toc.contains(e.target)) open1(false); });
    top1 = document.createElement('button'); top1.type = 'button'; top1.className = 'ae-top'; top1.setAttribute('aria-label', 'Back to the top');
    top1.innerHTML = '<svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 12.5l6-6 6 6"/></svg>';
    top1.addEventListener('click', function () { glide(function () { return -scrollY; }, function () { links[0].focus({ preventScroll: true }); }); });
    document.body.appendChild(top1);
    var due = 0; window.addEventListener('scroll', function () { if (!due) due = requestAnimationFrame(function () { due = 0; follow(); }); }, { passive: true });
    window.addEventListener('resize', function () { here = -1; follow(); }); follow();
  }


  /* ---------- find an indicator in the list ---------- */
  var q = document.getElementById('ae-q');
  if (q) {
    var rows = [].slice.call(document.querySelectorAll('[data-find]')), out = document.getElementById('ae-n'), groups = [].slice.call(document.querySelectorAll('[data-group]')), small = window.innerWidth < 980;
    if (small) groups.forEach(function (g) { g.open = false; });
    var filter = function () {
      var t = q.value.trim().toLowerCase().split(/\s+/), n = 0;
      rows.forEach(function (r) { var ok = t.every(function (w) { return r.getAttribute('data-find').indexOf(w) >= 0; }); r.hidden = !ok; n += ok; });
      groups.forEach(function (g) { g.hidden = !g.querySelector('[data-find]:not([hidden])'); g.open = q.value.trim() ? true : !small; });
      out.textContent = q.value.trim() ? (n ? n + ' of ' + rows.length + ' found' : 'Nothing found. Try a shorter word, for example "wage" or "debt".') : rows.length + ' indicators';
    };
    q.addEventListener('input', filter);
  }

  /* copy the citation */
  [].forEach.call(document.querySelectorAll('[data-copy]'), function (b) { b.hidden = false;
    b.addEventListener('click', function () {
      var t = document.getElementById(b.getAttribute('data-copy')).textContent.trim(), was = b.textContent;
      b.style.minWidth = b.offsetWidth + 'px';      /* the button keeps its size while it says "Copied" */
      function done(ok) { b.textContent = ok ? 'Copied' : 'Press Ctrl+C to copy'; say(b.textContent); setTimeout(function () { b.textContent = was; }, 2000); }
      function old() { var r = document.createRange(); r.selectNodeContents(document.getElementById(b.getAttribute('data-copy'))); var s = getSelection(); s.removeAllRanges(); s.addRange(r); var ok = false; try { ok = document.execCommand('copy'); } catch (e) { ok = false; } done(ok); }
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(t).then(function () { done(true); }, old); else old();
    });
  });

  /* The first chart is drawn at once, one that comes near the screen before it is seen, and the others while the browser has nothing else to do.
     So the page has its full height soon, and a jump ends where it should. */
  var figs = all('[data-c]'), idle = window.requestIdleCallback || function (f) { setTimeout(f, 30); };
  function start() {
    if (!figs.length) return; ground = getComputedStyle(figs[0]).getPropertyValue('--ae-bg').trim() || '#fff';
    var io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { io.unobserve(e.target); mount(e.target); } }); }, { rootMargin: '600px 0px' }), left = figs.slice();
    left.forEach(function (f) { io.observe(f); });
    var next = function () { var f = left.shift(); if (!f) return; if (!going) mount(f); else left.push(f); idle(next, { timeout: 1500 }); };
    if (asked[0] && toc) { figs.forEach(mount); if (document.readyState === 'complete') reach(asked.join('/')); else window.addEventListener('load', function () { reach(asked.join('/')); }); }
    else if (document.readyState === 'complete') idle(next); else window.addEventListener('load', function () { idle(next); });
  }
  window.addEventListener('beforeprint', function () { figs.forEach(mount); });
  if (document.fonts && document.fonts.load) Promise.race([Promise.all([document.fonts.load('400 16px Inter'), document.fonts.load('600 16px Inter')]), new Promise(function (r) { setTimeout(r, 900); })]).then(start, start); else start();
})();
