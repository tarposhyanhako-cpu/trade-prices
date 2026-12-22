/* Armenia's Economy (data/armenia/). Reads window.PQ_ARMENIA, written by web/armenia/build_data.py. No library.
   One function draws every chart (draw), one builds every section (section); the text beside the numbers is worked
   out from the numbers, so it cannot disagree with them. */
(function () {
  'use strict';
  var D = window.PQ_ARMENIA, main = document.getElementById('ae-main');
  if (!D || !main) return;
  var $ = function (id) { return document.getElementById(id); };
  var by = {}; D.ind.forEach(function (i) { by[i.id] = i; });
  var MON = 'January February March April May June July August September October November December'.split(' ');
  var FREQ = { A: 'Annual', Q: 'Quarterly', M: 'Monthly' };
  var C = { act: '#00053D', fc: '#0B5CFF', band: '#C9DBFF', zone: '#F3F8FF', grid: '#D3DBEA', ink: '#00053D', imf: '#C2410C' };
  var FCW = D.sample ? 'Sample forecast' : 'Forecast', REF = 'IMF';   /* REF: the institution a reader can add to a yearly chart */
  function other(name, id, y) { return D.others.filter(function (o) { return o[0] === name && o[1] === id && o[2] === String(y); })[0]; }
  function diamond(x, y) { return '<path d="M' + x + ' ' + (y - 8) + 'l8 8l-8 8l-8 -8z" fill="' + C.imf + '" stroke="#fff" stroke-width="2"/>'; }

  /* ---------- words and numbers ---------- */
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; }); }
  function num(v, dec) {
    if (v === null || v === undefined) return '–';
    var s = Math.abs(v).toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec });
    return (v < 0 && +Math.abs(v).toFixed(dec) !== 0 ? '\u2212' : '') + s;
  }
  function decs(ind, f) { return f !== 'A' && /^USD billion/.test(ind.unit) ? 2 : ind.dec; }
  function short(ind) { return /^%/.test(ind.unit) ? '%' : /^USD billion/.test(ind.unit) ? 'USD bn' : /^AMD billion/.test(ind.unit) ? 'AMD bn' : /^AMD thousand/.test(ind.unit) ? 'AMD thousand' : /^AMD/.test(ind.unit) ? 'dram' : /^USD/.test(ind.unit) ? 'USD' : 'thousand'; }
  function amount(ind, v, dec) {   /* a number with its unit, as it reads in a sentence */
    var n = num(v, dec === undefined ? ind.dec : dec), u = ind.unit;
    if (/^%/.test(u)) return n + '%' + (/of GDP/.test(u) ? ' of GDP' : '');
    var cur = /^AMD per/.test(u) ? '' : (/^(AMD|USD)/.exec(u) || [''])[0];
    return (cur ? (v < 0 ? '\u2212' : '') + cur + ' ' + n.replace('\u2212', '') : n) + (/^\w+ billion/.test(u) ? ' billion' : /^AMD thousand/.test(u) ? ' thousand' : /^Thousand/.test(u) ? ' thousand' : /^AMD per/.test(u) ? ' dram' : '');
  }
  function per(p, long) {
    if (/Q/.test(p)) return 'Q' + p[5] + ' ' + p.slice(0, 4);
    if (/-/.test(p)) return (long ? MON[+p.slice(5) - 1] : MON[+p.slice(5) - 1].slice(0, 3)) + ' ' + p.slice(0, 4);
    return p;
  }
  function day(s) { var m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(s); return m ? +m[3] + ' ' + MON[+m[2] - 1] + ' ' + m[1] : s; }
  function at(ind, y) { var r = (ind.d.A || []).filter(function (v) { return v[0] === String(y); })[0]; return r ? r[1] : null; }
  function isF(ind, f, p) { return p >= ind.ff[f]; }
  function lastEd(id, y) { var r = D.prev.filter(function (v) { return v[1] === id && v[2] === String(y); }); return r.length ? r[r.length - 1] : null; }
  function made(ind, f) { return D.sample && !(ind.hs && f === 'A'); }   /* an invented outcome, in the mockup only */
  function sed(e) { return e.replace(/^(\w{3})\w* /, '$1 '); }
  function diff(a, b, dec) { return +(a - b).toFixed(dec); }
  var pp = function (ind) { return /^%/.test(ind.unit) ? ' points' : ''; };

  /* ---------- saving files (a plain download on the site; the preview uses its own way) ---------- */
  var saver = window.claude && window.claude.use ? window.claude.use('downloads') : null;
  function save(name, blob) {
    function plain() { var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000); }
    if (!saver) return plain();
    saver.then(function (d) { return d ? d.save({ filename: name, data: blob }) : plain(); }).catch(function () { say('The file was not saved.'); });
  }
  var live = document.createElement('p'); live.className = 'vh'; live.setAttribute('aria-live', 'polite'); document.body.appendChild(live);
  function say(t) { live.textContent = ''; setTimeout(function () { live.textContent = t; }, 30); }
  var tag = D.sample ? '_SAMPLE' : '';

  /* ---------- the chart ---------- */
  function ticks(lo, hi, n) {
    var span = (hi - lo) || 1, raw = span / n, mag = Math.pow(10, Math.floor(Math.log(raw) / Math.LN10)), s = [1, 2, 2.5, 5, 10].filter(function (k) { return k * mag >= raw; })[0] * mag;
    var a = Math.floor(lo / s) * s, out = []; for (var v = a; v < hi + s * .999; v += s) out.push(+v.toFixed(6));
    return { v: out, dec: s < .1 ? 2 : s % 1 ? (s * 10 % 1 ? 2 : 1) : 0 };
  }
  /* o: {pts:[{p,label,v,lo,hi,f}], type, dec, range, labels, name, unit, W, H} ; returns {svg, x, step} */
  function draw(o) {
    var W = o.W, H = o.H, T = 34, B = 34, n = o.pts.length, vals = [];
    o.pts.forEach(function (q) { if (q.v !== null) vals.push(q.v); if (o.range && q.lo !== undefined) vals.push(q.lo, q.hi); if (q.c !== undefined) vals.push(q.c); });
    if (o.out !== undefined) vals.push(o.out);
    var lo = Math.min.apply(0, vals), hi = Math.max.apply(0, vals), bar = o.type === 'bar';
    if (o.evo) { var need = 10 / Math.pow(10, o.dec) - (hi - lo); if (need > 0) { lo -= need / 2; hi += need / 2; } }   /* a change of 0.1 must not look like a cliff */
    if (bar) { lo = Math.min(0, lo); hi = Math.max(0, hi); } else { var pad = (hi - lo) * .08 || 1; if (lo >= 0 && lo - pad < 0) lo = 0; else lo -= pad; hi += pad; }
    var tk = ticks(lo, hi, H < 320 ? 4 : 5), y0 = tk.v[0], y1 = tk.v[tk.v.length - 1];
    var wide = Math.max.apply(0, tk.v.map(function (v) { return num(v, tk.dec).length; }));
    var L = wide * 9.6 + 12, R = 12, step = (W - L - R) / n;
    var x = function (i) { return L + step * (i + .5); }, y = function (v) { return T + (H - T - B) * (1 - (v - y0) / (y1 - y0)); };
    var s = '<rect width="' + W + '" height="' + H + '" fill="#fff"/>', ff = o.pts.map(function (q) { return q.f; }).indexOf(true);
    if (o.made && (ff < 0 || step * ff > 250 || step * (n - ff) >= FCW.length * 9 + 10 && step * ff > 120)) s += '<text class="b" x="' + (L + 4) + '" y="20">Sample data</text>';
    if (ff >= 0) {
      s += '<rect x="' + (L + step * ff) + '" y="' + 0 + '" width="' + (step * (n - ff)) + '" height="' + (H - B) + '" fill="' + C.zone + '"/>';
      s += '<text class="b" x="' + (step * (n - ff) < FCW.length * 9 + 10 ? W - R - 6 : L + step * ff + 10) + '" y="20"' + (step * (n - ff) < FCW.length * 9 + 10 ? ' text-anchor="end"' : '') + '>' + FCW + '</text>';
    }
    tk.v.forEach(function (v) {
      s += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + y(v) + '" y2="' + y(v) + '" stroke="' + (v === 0 ? C.ink : C.grid) + '" stroke-width="1"/>'
        + '<text x="' + (L - 10) + '" y="' + (y(v) + 5.5) + '" text-anchor="end">' + num(v, tk.dec) + '</text>';
    });
    /* as many period labels as fit; the last one always shows */
    var dense = !o.evo && /[Q-]/.test(o.pts[0].p) && Math.max.apply(0, o.pts.map(function (q) { return q.label.length; })) * 9 + 14 > step;
    var lw = Math.max.apply(0, o.pts.map(function (q) { return q.label.length; })) * 9 + 14, ev = Math.max(1, Math.ceil(lw / step));
    o.pts.forEach(function (q, i) {
      var lb = q.label; if (dense) { if (!/(Q1|-01)$/.test(q.p) || (step * (/Q/.test(q.p) ? 4 : 12) < 50 && +q.p.slice(0, 4) % 2)) return; lb = q.p.slice(0, 4); s += '<line x1="' + x(i) + '" x2="' + x(i) + '" y1="' + (H - B) + '" y2="' + (H - B + 6) + '" stroke="' + C.ink + '"/>'; } else if ((n - 1 - i) % ev) return;
      var w = lb.length * 4.6, px = Math.min(W - w - 2, Math.max(w, x(i)));
      s += '<text x="' + px + '" y="' + (H - 9) + '" text-anchor="middle">' + esc(lb) + '</text>';
    });
    var line = function (a, col, dash) { return a.length < 2 ? '' : '<polyline points="' + a.map(function (q) { return x(q[0]).toFixed(1) + ',' + y(q[1]).toFixed(1); }).join(' ') + '" fill="none" stroke="' + col + '" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"' + (dash ? ' stroke-dasharray="1 6"' : '') + '/>'; };
    var cm = []; o.pts.forEach(function (q, i) { if (q.c !== undefined) cm.push([i, q.c]); });
    var last = -1; o.pts.forEach(function (q, i) { if (!q.f && q.v !== null) last = i; });
    if (bar) {
      var bw = Math.min(44, Math.max(3, step * .62));
      o.pts.forEach(function (q, i) {
        if (q.v === null) return;
        var a = y(Math.max(0, q.v)), h = Math.max(1, Math.abs(y(q.v) - y(0)));
        s += '<rect x="' + (x(i) - bw / 2) + '" y="' + a + '" width="' + bw + '" height="' + h + '" rx="' + Math.min(2, bw / 4) + '" fill="' + (q.f ? C.fc : C.act) + '"/>';
        if (o.range && q.lo !== undefined) {
          var c = Math.min(7, bw * .32), wx = x(i) - (q.c === undefined ? 0 : bw * .25), w = 'M' + wx + ' ' + y(q.lo) + 'V' + y(q.hi) + 'M' + (wx - c) + ' ' + y(q.lo) + 'h' + 2 * c + 'M' + (wx - c) + ' ' + y(q.hi) + 'h' + 2 * c;
          s += (bw > 24 ? '<path d="' + w + '" stroke="#fff" stroke-width="5" fill="none"/>' : '') + '<path d="' + w + '" stroke="' + C.ink + '" stroke-width="2" fill="none"/>';
        }
      });
    } else {
      if (o.range && last >= 0) {
        var up = [[last, o.pts[last].v]], dn = [[last, o.pts[last].v]];
        o.pts.forEach(function (q, i) { if (q.f && q.lo !== undefined) { up.push([i, q.hi]); dn.push([i, q.lo]); } });
        if (up.length > 1) s += '<polygon points="' + up.concat(dn.reverse()).map(function (q) { return x(q[0]).toFixed(1) + ',' + y(q[1]).toFixed(1); }).join(' ') + '" fill="' + C.band + '"/>';
      }
      var A = [], F = last >= 0 && !o.evo ? [[last, o.pts[last].v]] : [];
      o.pts.forEach(function (q, i) { if (q.v !== null) (q.f || o.evo ? F : A).push([i, q.v]); });
      if (cm.length && last >= 0) { s += line([[last, o.pts[last].v]].concat(cm), C.imf); cm.forEach(function (q) { s += diamond(x(q[0]), y(q[1])); }); }
      s += line(A, C.act) + line(F, C.fc);
      if (step > 16) o.pts.forEach(function (q, i) { if (q.v !== null) s += '<circle cx="' + x(i) + '" cy="' + y(q.v) + '" r="4.5" fill="' + (q.f || o.evo ? '#fff' : C.act) + '" stroke="' + (q.f || o.evo ? C.fc : C.act) + '" stroke-width="2.5"/>'; });
    }
    if (bar) cm.forEach(function (q) { s += diamond(x(q[0]) + (o.range ? bw * .25 : 0), y(q[1])); });
    if (o.out !== undefined) s += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + y(o.out) + '" y2="' + y(o.out) + '" stroke="' + C.act + '" stroke-width="2.5" stroke-dasharray="8 5"/>';
    /* numbers on the chart: every point when asked for, otherwise the last known one and the last forecast */
    var every = Math.ceil((Math.max.apply(0, vals.map(function (v) { return num(v, o.dec).length; })) * 9.6 + 8) / step), from = o.evo ? n - 1 : last;
    o.pts.forEach(function (q, i) {
      var end = i === last || i === n - 1, far = function (j) { return Math.abs(i - j) >= every; };
      if (q.v === null || !(end ? i === from || far(from) || !o.labels : o.labels && (i - from) % every === 0 && far(n - 1))) return;
      var neg = bar && q.v < 0, t = num(q.v, o.dec), rg = o.range && q.lo !== undefined, px = Math.min(W - t.length * 4.8, x(i)), py = y(q.v) + (neg ? 21 : -12), halo = ' stroke="#fff" stroke-width="4" paint-order="stroke" stroke-linejoin="round"';
      if (bar && !rg && !neg && step < t.length * 10) [i - 1, i + 1].forEach(function (j) { if (o.pts[j] && o.pts[j].v !== null) py = Math.min(py, y(o.pts[j].v) - 12); });
      if (!bar) {   /* on the side of the point where the line is not */
        var nb = [o.pts[i - 1], o.pts[i + 1]].filter(function (p) { return p && p.v !== null; }); if (nb.length && nb.reduce(function (a, p) { return a + p.v; }, 0) / nb.length > q.v && y(q.v) + 26 < H - B) py = y(q.v) + 24;
      }
      if (bar && rg) {   /* the range sits at the end of the bar, so the number goes inside, at the foot */
        if (bw < t.length * 10 || Math.abs(y(neg ? q.hi : q.lo) - y(0)) < 30) { py = neg ? y(q.lo) + 21 : y(q.hi) - 10; }
        else { py = y(0) + (neg ? 22 : -10); halo = ' style="fill:#fff"'; }
      }
      if (neg && py > H - B - 4) py = y(0) - 10;
      s += '<text class="b" x="' + px + '" y="' + Math.max(py, 14) + '" text-anchor="middle"' + halo + '>' + t + '</text>';
    });
    return { svg: s, x: x, y: y, L: L, step: step, n: n };
  }

  /* a chart that fits its box and answers the pointer, a finger and the arrow keys */
  function plot(host, get) {
    host.innerHTML = '<svg aria-hidden="true"></svg><div class="ae-tip" hidden></div>';
    host.tabIndex = 0; host.setAttribute('role', 'img');
    var svg = host.firstChild, tip = host.lastChild, g, o, cur = -1;
    function render() {
      var W = Math.round(host.clientWidth); if (!W) return;
      o = get(); o.W = W; o.H = document.fullscreenElement && document.fullscreenElement.contains(host) ? Math.max(360, window.innerHeight - 320) : W < 560 ? 300 : 400;
      g = draw(o); svg.setAttribute('viewBox', '0 0 ' + W + ' ' + o.H); svg.setAttribute('height', o.H);
      host.setAttribute('aria-label', o.alt); svg.innerHTML = g.svg + '<line class="ae-cur" y1="26" y2="' + (o.H - 34) + '" stroke="' + C.ink + '" stroke-width="1" visibility="hidden"/>';
      hide();
    }
    function hide() { cur = -1; tip.hidden = true; var c = svg.querySelector('.ae-cur'); if (c) c.setAttribute('visibility', 'hidden'); }
    function show(i, speak) {
      i = Math.max(0, Math.min(g.n - 1, i)); if (i === cur) return; cur = i;
      var q = o.pts[i], c = svg.querySelector('.ae-cur'), t = '<b>' + esc(q.long || q.label) + '</b><br>' + (q.v === null ? 'No number' : (o.evo || q.f ? FCW + ' ' : o.made ? 'Sample ' : '') + '<b>' + esc(o.say(q.v)) + '</b>');
      if (o.range && q.lo !== undefined) t += '<br>Range ' + num(q.lo, o.dec) + ' to ' + num(q.hi, o.dec);
      if (q.c !== undefined) t += '<br>' + REF + ' forecast <b>' + esc(o.say(q.c)) + '</b>';
      tip.innerHTML = t; tip.hidden = false;
      c.setAttribute('x1', g.x(i)); c.setAttribute('x2', g.x(i)); c.setAttribute('visibility', 'visible');
      var w = tip.offsetWidth, px = g.x(i) + 14; if (px + w > o.W) px = g.x(i) - w - 14;
      tip.style.transform = 'translate(' + Math.max(0, px) + 'px,' + 40 + 'px)';
      if (speak) say(tip.innerText.replace(/\n/g, ', '));
    }
    host.addEventListener('pointermove', function (e) { var r = svg.getBoundingClientRect(); show(Math.floor((e.clientX - r.left - g.L) / g.step)); });
    host.addEventListener('pointerdown', function (e) { var r = svg.getBoundingClientRect(); show(Math.floor((e.clientX - r.left - g.L) / g.step)); });
    host.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse') hide(); });
    host.addEventListener('blur', hide);
    host.addEventListener('keydown', function (e) {
      var i = e.key === 'ArrowRight' ? cur + 1 : e.key === 'ArrowLeft' ? (cur < 0 ? g.n - 1 : cur - 1) : e.key === 'Home' ? 0 : e.key === 'End' ? g.n - 1 : e.key === 'Escape' ? -9 : null;
      if (i === null) return; e.preventDefault(); if (i === -9) hide(); else show(i, true);
    });
    var w0 = 0; new ResizeObserver(function () { if (host.clientWidth !== w0) { w0 = host.clientWidth; render(); } }).observe(host);
    return { render: render, opts: function () { return o; } };
  }

  /* ---------- PNG of a chart, with its title, unit and source ---------- */
  var fontCss = null;
  function font() {
    if (fontCss) return fontCss;
    var src = (document.querySelector('link[href$="assets/site.css"]') || {}).href;
    fontCss = !src ? Promise.resolve('') : fetch(new URL('fonts/inter-latin-wght-normal.woff2', src)).then(function (r) { if (!r.ok) throw 0; return r.blob(); }).then(function (b) {
      return new Promise(function (ok) { var f = new FileReader(); f.onload = function () { ok('@font-face{font-family:Inter;font-weight:100 900;src:url(' + f.result + ')}'); }; f.readAsDataURL(b); });
    }).catch(function () { return ''; });
    return fontCss;
  }
  function png(o, title, unit, src, name, key) {   /* key: the chart's legend list, drawn into the picture too */
    font().then(function (css) {
      var kx = 32, leg = [].map.call(key.children, function (li) { var i = li.querySelector('svg'), w = +i.getAttribute('width'), h = +i.getAttribute('height'), t = '<g transform="translate(' + kx + ',' + (570 - h / 2) + ')">' + i.innerHTML + '</g><text x="' + (kx + w + 8) + '" y="575">' + esc(li.textContent) + '</text>'; kx += w + 40 + li.textContent.length * 8.4; return t; }).join('');
      var W = 1000, H = 460, q = Object.assign({}, o, { W: W, H: H }), g = draw(q), K = 2;
      var svg = '<svg xmlns="http://www.w3.org/2000/svg" width="' + (W + 64) * K + '" height="' + (H + 206) * K + '" viewBox="0 0 ' + (W + 64) + ' ' + (H + 206) + '"><style>' + css + 'text{font:400 16px Inter,Arial,sans-serif;fill:#00053D}.b{font-weight:600}</style><rect width="100%" height="100%" fill="#fff"/>'
        + '<text x="32" y="48" style="font-size:24px;font-weight:600">' + esc(title) + '</text><text x="32" y="76">' + esc(unit) + '</text><g transform="translate(32,92)">' + g.svg + '</g>' + leg
        + '<text x="32" y="' + (H + 162) + '">' + esc(src) + '</text><text x="32" y="' + (H + 186) + '" class="b">Productica, Institute for Competitiveness and Productivity</text></svg>';
      var im = new Image(); im.onload = function () {
        var c = document.createElement('canvas'); c.width = im.width; c.height = im.height; c.getContext('2d').drawImage(im, 0, 0);
        c.toBlob(function (b) { save(name, b); }, 'image/png');
      };
      im.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
    });
  }
  function csv(name, rows) {
    var q = function (v) { v = v === null || v === undefined ? '' : String(v); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
    save(name, new Blob(['\ufeff' + rows.map(function (r) { return r.map(q).join(','); }).join('\r\n')], { type: 'text/csv' }));
  }

  function seg(items, on, label, pick) {
    var d = document.createElement('div'); d.className = 'ae-seg'; d.setAttribute('role', 'group'); d.setAttribute('aria-label', label);
    items.forEach(function (it) {
      var b = document.createElement('button'); b.type = 'button'; b.textContent = it[1]; b.setAttribute('aria-pressed', it[0] === on);
      b.addEventListener('click', function () { [].forEach.call(d.children, function (c) { c.setAttribute('aria-pressed', c === b); }); pick(it[0]); });
      d.appendChild(b);
    });
    return d;
  }

  /* ---------- key forecasts in the page head ---------- */
  var keys = D.ind.filter(function (i) { return i.key; }).sort(function (a, b) { return a.key - b.key; });
  var firstF = Math.min.apply(0, D.ind.map(function (i) { return +i.ff.A; })), FY = D.ind[0].d.A.map(function (v) { return +v[0]; }).filter(function (y) { return y >= firstF; }).slice(0, 3), kYear = +(D.keyYear || FY[1]);
  $('ae-ed').innerHTML = '<b>' + esc(D.edition) + ' edition</b> ' + (D.updated ? 'Updated ' + esc(day(D.updated)) : '');
  $('ae-sample').hidden = $('ae-mini').hidden = !D.sample;
  function keyCards() {
    var ul = document.createElement('ul'); ul.className = 'ae-kg';
    ul.innerHTML = keys.map(function (i) {
      var v = at(i, kYear), p = at(i, kYear - 1), e = lastEd(i.id, kYear), when = e ? e[0].slice(-4) === D.edition.slice(-4) ? e[0].split(' ')[0] : e[0] : '';
      return '<li><a href="#' + i.sec + '" data-i="' + i.id + '"><span class="ae-kn">' + esc(i.name) + '</span><span class="ae-kv">' + num(v, i.dec) + '<small>' + esc(short(i) === '%' ? (/GDP/.test(i.unit) ? '% of GDP' : '%') : short(i)) + '</small></span>'
        + '<span class="ae-kd">' + num(p, i.dec) + ' in ' + (kYear - 1) + (kYear === firstF && made(i, 'A') ? ' (sample)' : '') + (!e ? '' : '<br>' + (diff(v, e[3], i.dec) === 0 ? 'Unchanged since ' + esc(when) : 'Was ' + num(e[3], i.dec) + ' in ' + esc(when))) + '</span></a></li>';
    }).join('');
    var h = $('ae-keys'), old = h.querySelector('.ae-kg'); if (old) old.replaceWith(ul); else h.appendChild(ul);
    h.querySelector('h2').textContent = (D.sample ? 'Key sample forecasts for ' : 'Key forecasts for ') + kYear;
  }
  (function () {
    var hd = document.createElement('div'); hd.className = 'ae-kh'; hd.innerHTML = '<h2></h2>';
    hd.appendChild(seg(FY.map(function (y) { return [y, String(y)]; }), kYear, 'Forecast year', function (y) { kYear = y; keyCards(); }));
    $('ae-keys').appendChild(hd); keyCards();
    $('ae-keys').addEventListener('click', function (e) { var a = e.target.closest('a[data-i]'); if (a) { e.preventDefault(); go(a.dataset.i); } });
  })();

  /* ---------- outlook: a headline worked out from the numbers, the change since the last edition, Jigyar's text ---------- */
  function sec(id, name) { var s = document.createElement('section'); s.className = 'ae-s'; s.id = id; s.innerHTML = '<h2>' + esc(name) + '</h2>'; main.appendChild(s); return s; }
  var OUT = [['gdp_g', 'Growth', 'GDP growth'], ['cpi', 'Inflation', 'Inflation'], ['rate', 'Interest rate', 'The policy rate'], ['usd', 'Exchange rate', 'The dram'], ['bal', 'Public finances', 'The budget deficit']].filter(function (o) { return by[o[0]]; });
  function headline(o) {
    var i = by[o[0]], y = firstF + 1, a = at(i, y - 1), b = at(i, y), d = diff(b, a, i.dec);
    if (o[0] === 'usd') return d === 0 ? 'The dram is expected to hold at ' + num(b, 0) + ' per US dollar in ' + y : 'The dram is expected to ' + (d > 0 ? 'weaken' : 'strengthen') + ' to ' + num(b, 0) + ' per US dollar in ' + y;
    if (o[0] === 'bal') return 'The budget ' + (b < 0 ? 'deficit' : 'surplus') + ' is expected to ' + (Math.abs(b) === Math.abs(a) ? 'stay at ' : Math.abs(b) > Math.abs(a) ? 'widen to ' : 'narrow to ') + num(Math.abs(b), i.dec) + '% of GDP in ' + y;
    return o[2] + ' is expected to ' + (d === 0 ? 'stay at ' : d > 0 ? 'rise to ' : 'slow to '.replace('slow', o[0] === 'rate' ? 'fall' : 'slow')) + num(b, i.dec) + '% in ' + y;
  }
  (function () {
    var s = sec('outlook', 'Outlook'), tl = document.createElement('div'); tl.className = 'ae-tabs'; tl.setAttribute('role', 'tablist'); tl.setAttribute('aria-label', 'Outlook topics');
    s.appendChild(tl); var bs = [], ps = [];
    OUT.forEach(function (o, k) {
      var i = by[o[0]], b = document.createElement('button'), p = document.createElement('div');
      b.type = 'button'; b.id = 'ot-' + o[0]; b.textContent = o[1]; b.setAttribute('role', 'tab'); b.setAttribute('aria-controls', 'op-' + o[0]);
      p.id = 'op-' + o[0]; p.setAttribute('role', 'tabpanel'); p.setAttribute('aria-labelledby', b.id); p.tabIndex = 0; p.className = 'ae-out';
      var t = D.text[o[0]], ys = [firstF - 1].concat(FY), e = lastEd(o[0], firstF + 1);
      p.innerHTML = '<div><h3>' + (D.sample ? 'Sample: ' + esc(headline(o)).replace(/^The /, 'the ') : esc(headline(o))) + '</h3>' + (t ? t.split(/\n+/).map(function (x) { return '<p>' + esc(x) + '</p>'; }).join('')
          : !D.sample ? '' : '<p class="ae-slot">Your commentary goes here: what drives the forecast, what could change it and what it means for companies and policy.</p>') + '</div>'
        + '<div class="ae-tw"><table class="ae-t"><caption>' + esc(i.name) + '<span>' + esc(i.unit) + (D.sample ? ', sample forecasts' : '') + '</span></caption><thead><tr><th scope="col">Year</th><th scope="col">' + esc(e ? sed(e[0]) : 'Before') + '</th><th scope="col">Now</th><th scope="col">Change</th></tr></thead><tbody>'
        + ys.map(function (y) { var v = at(i, y), q = y >= firstF ? lastEd(o[0], y) : null, d = q ? diff(v, q[3], i.dec) : null; return '<tr><th scope="row">' + y + (y < firstF ? made(i, 'A') ? ' (sample)' : ' (outcome)' : '') + '</th><td>' + (q ? num(q[3], i.dec) : '–') + '</td><td' + (y >= firstF ? ' class="f"' : '') + '>' + num(v, i.dec) + '</td><td>' + (d === null ? '–' : (d > 0 ? '+' : '') + num(d, i.dec)) + '</td></tr>'; }).join('') + '</tbody></table></div>';
      b.addEventListener('click', function () { pick(k); });
      b.addEventListener('keydown', function (ev) { var j = ev.key === 'ArrowRight' ? k + 1 : ev.key === 'ArrowLeft' ? k - 1 : ev.key === 'Home' ? 0 : ev.key === 'End' ? OUT.length - 1 : null; if (j === null) return; ev.preventDefault(); pick((j + OUT.length) % OUT.length); bs[(j + OUT.length) % OUT.length].focus(); });
      tl.appendChild(b); s.appendChild(p); bs.push(b); ps.push(p);
    });
    function pick(k) { bs.forEach(function (b, j) { b.setAttribute('aria-selected', j === k); b.tabIndex = j === k ? 0 : -1; ps[j].hidden = j !== k; }); }
    pick(0);
  })();

  /* ---------- one section for each group of indicators ---------- */
  var secs = {};
  function lead(ind) {
    var act = ind.d.A.filter(function (v) { return !isF(ind, 'A', v[0]); }).pop(), y = String(firstF + 1), f = at(ind, y), n = amount(ind, act[1]), t, e = amount(ind, f);
    var fx = /^AMD per/.test(ind.unit), end = fx && /end/.test(ind.name), chg = /^% change/.test(ind.unit) && !/growth|inflation/i.test(ind.say);
    if (fx) { n = num(act[1], ind.dec) + ' per ' + ind.say; t = end ? 'The dram ended ' + act[0] + ' at ' + n + '.' : 'The dram averaged ' + n + ' in ' + act[0] + '.'; e = num(f, ind.dec); }
    else if (chg) { t = ind.say + (act[1] < 0 ? ' fell ' : ' rose ') + amount(ind, Math.abs(act[1])) + ' in ' + act[0] + '.'; }
    else if (/balance/i.test(ind.name)) { var gap = function (v) { return 'a ' + (v < 0 ? 'deficit' : 'surplus') + ' of ' + amount(ind, Math.abs(v)); }; t = ind.say + ' was ' + gap(act[1]) + ' in ' + act[0] + '.'; e = gap(f); }
    else t = ind.say + ' stood at ' + n + ' in ' + act[0] + '.';
    if (D.sample) return (ind.hs ? '' : 'Sample: ') + t + ' The sample forecast for ' + y + ' is ' + e + '.';
    return t + ' Productica expects ' + (chg ? 'a ' + (f < 0 ? 'fall' : 'rise') + ' of ' + amount(ind, Math.abs(f)) : e) + (end ? ' at the end of ' : ' in ') + y + '.';
  }
  function section(sc) {
    var list = D.ind.filter(function (i) { return i.sec === sc.id; }); if (!list.length) return;
    var s = sec(sc.id, sc.name), S = { ind: list[0], f: 'A', view: 'now', yr: String(firstF + 1), range: true, ref: false, labels: false, from: {}, off: 0 };
    s.insertAdjacentHTML('beforeend', '<p class="ae-lead"></p><div class="ae-bar"></div><figure class="ae-fig"><div class="ae-ft"><div><h3></h3><p></p></div><div class="ae-chk"></div></div><div class="ae-plot"></div><ul class="ae-key"></ul><figcaption class="ae-src"></figcaption></figure><div class="ae-act"></div><div class="ae-th"><h3></h3><div></div></div><div class="ae-tw" tabindex="0" role="region"></div><p class="ae-tn ae-src"></p>');
    var q = function (c) { return s.querySelector(c); }, bar = q('.ae-bar'), chk = q('.ae-chk'), act = q('.ae-act');
    var freqs = ['A', 'Q', 'M'].filter(function (f) { return list.some(function (i) { return i.d[f]; }); });

    var sel = document.createElement('select'), lab = document.createElement('label'); lab.className = 'ae-ind'; lab.innerHTML = '<span class="vh">Indicator</span>';
    sel.innerHTML = list.map(function (i) { return '<option value="' + i.id + '">' + esc(i.name) + '</option>'; }).join(''); lab.appendChild(sel);
    sel.addEventListener('change', function () { set(sel.value); });
    var fr = document.createElement('select'), frl = document.createElement('label'); frl.innerHTML = '<span class="vh">Show from</span>'; frl.appendChild(fr);
    fr.addEventListener('change', function () { S.from[S.f] = fr.value; chart(); });

    function box(name, key) { var l = document.createElement('label'); l.innerHTML = '<input type="checkbox"' + (S[key] ? ' checked' : '') + '><span>' + name + '</span>'; l.firstChild.addEventListener('change', function () { S[key] = this.checked; chart(); }); chk.appendChild(l); return l; }
    var rb = box('Forecast range', 'range'), cb = box(REF + ' forecast', 'ref'), nb = box('All numbers', 'labels');
    chk.insertBefore(frl, chk.firstChild);
    function link(name, fn) { var b = document.createElement('button'); b.type = 'button'; b.className = 'ae-lk'; b.textContent = name; b.addEventListener('click', fn); return b; }
    act.appendChild(link('Download chart', function () { png(P.opts(), q('.ae-ft h3').textContent, q('.ae-ft p').textContent, q('.ae-src').textContent, 'productica_' + S.ind.id + '_' + (S.view === 'rev' ? 'revisions-' + S.yr : FREQ[S.f].toLowerCase()) + tag + '.png', q('.ae-key')); }));
    act.appendChild(link('Download table (CSV)', table_csv));
    if (document.fullscreenEnabled) act.appendChild(link('Full screen', function () { q('.ae-fig').requestFullscreen().catch(function () {}); }));

    function ref(y) { var r = S.ref && S.f === 'A' && isF(S.ind, 'A', y) && other(REF, S.ind.id, y); return r ? r[3] : undefined; }
    function pts() {
      if (S.view === 'rev') {
        var r = D.prev.filter(function (v) { return v[1] === S.ind.id && v[2] === S.yr; }).map(function (v) { var m = v[0].split(' '); return { p: v[0], label: m[0].slice(0, 3) + ' ' + m[1], long: v[0] + ' edition', v: v[3] }; });
        var m = D.edition.split(' '); if (+S.yr >= firstF) r.push({ p: D.edition, label: m[0].slice(0, 3) + ' ' + m[1], long: D.edition + ' edition', v: at(S.ind, S.yr) }); return r;
      }
      return S.ind.d[S.f].filter(function (v) { return !S.from[S.f] || v[0].slice(0, 4) >= S.from[S.f]; }).map(function (v) { return { p: v[0], label: per(v[0]), long: per(v[0], true), v: v[1], lo: v[2], hi: v[3], f: isF(S.ind, S.f, v[0]), c: ref(v[0]) }; });
    }
    function title() { return S.view === 'rev' ? (/^AMD per/.test(S.ind.unit) ? S.ind.name : S.ind.say) + ' in ' + S.yr + ': how the forecast changed' : S.ind.name; }
    var P = plot(q('.ae-plot'), function () {
      var p = pts(), a = p[0], z = p[p.length - 1], rng = S.range && p.some(function (k) { return k.lo !== undefined; });
      return { pts: p, type: S.view === 'rev' ? 'line' : S.ind.chart, made: S.view === 'rev' ? D.sample : made(S.ind, S.f), out: S.view === 'rev' && +S.yr < firstF ? at(S.ind, S.yr) : undefined, evo: S.view === 'rev', dec: decs(S.ind, S.view === 'rev' ? 'A' : S.f), range: rng, labels: S.labels || S.view === 'rev', say: function (v) { return amount(S.ind, v, decs(S.ind, S.view === 'rev' ? 'A' : S.f)); },
        alt: title() + ', ' + S.ind.unit + ', from ' + num(a.v, decs(S.ind, S.view === 'rev' ? 'A' : S.f)) + ' (' + a.long + ') to ' + num(z.v, decs(S.ind, S.view === 'rev' ? 'A' : S.f)) + ' (' + z.long + '). ' + (D.sample ? 'Sample data. ' : '') + 'Use the left and right arrow keys to read each number.' };
    });

    function controls() {
      bar.innerHTML = ''; bar.appendChild(lab); sel.value = S.ind.id;
      var hasRev = D.prev.some(function (v) { return v[1] === S.ind.id; });
      if (hasRev) bar.appendChild(seg([['now', 'Current forecast'], ['rev', 'Past forecasts']], S.view, 'What the chart shows', function (v) { S.view = v; controls(); chart(); bar.querySelector('.ae-seg [aria-pressed=true]').focus(); }));
      if (S.view === 'rev') bar.appendChild(seg(D.prev.filter(function (v) { return v[1] === S.ind.id; }).map(function (v) { return v[2]; }).filter(function (v, i, a) { return a.indexOf(v) === i; }).sort().slice(-4).map(function (y) { return [y, y]; }), S.yr, 'Forecast year', function (v) { S.yr = v; chart(); }));
      else {
        var fs = ['A', 'Q', 'M'].filter(function (f) { return S.ind.d[f]; });
        if (fs.length > 1) bar.appendChild(seg(fs.map(function (f) { return [f, FREQ[f]]; }), S.f, 'Frequency', function (f) { S.f = f; S.off = 0; from(); chart(); table(); }));
        from();
      }
    }
    function from() {
      var ys = S.ind.d[S.f].map(function (v) { return v[0].slice(0, 4); }).filter(function (v, i, a) { return a.indexOf(v) === i; }), top = S.ind.d[S.f].filter(function (v) { return !isF(S.ind, S.f, v[0]); }).pop()[0].slice(0, 4);
      ys = ys.filter(function (y) { return y <= top; }); if (S.f === 'A') ys = ys.slice(0, -1);
      if (ys.indexOf(S.from[S.f]) < 0) S.from[S.f] = S.f === 'A' ? ys[Math.max(0, ys.length - 10)] : ys[0];
      fr.innerHTML = ys.map(function (y) { return '<option value="' + y + '"' + (y === S.from[S.f] ? ' selected' : '') + '>From ' + y + '</option>'; }).join('');
    }
    function chart() {
      q('.ae-lead').textContent = lead(S.ind);
      q('.ae-ft h3').textContent = title(); q('.ae-ft p').textContent = S.ind.unit;
      var hasF = S.view === 'rev' || S.f !== 'M', rf = D.others.filter(function (o) { return o[0] === REF && o[1] === S.ind.id; })[0];
      q('.ae-src').textContent = (!D.sample ? 'Source: ' + S.ind.src + (hasF ? '; forecasts by Productica.' : '.') : S.view === 'rev' ? 'Forecasts: sample data.' + (+S.yr < firstF ? ' Outcome: ' + (S.ind.hs || 'sample data') + '.' : '') : S.f === 'A' && S.ind.hs ? 'Outcomes: ' + S.ind.hs + '. Forecasts: sample data.' : 'Sample data. Planned source: ' + S.ind.src + '.')
        + (S.ref && rf && S.view === 'now' && S.f === 'A' ? ' ' + REF + ' forecast: ' + rf[6] + '.' : '');
      frl.style.display = S.view === 'rev' ? 'none' : ''; rb.hidden = S.view === 'rev' || S.f !== 'A'; rb.style.display = rb.hidden ? 'none' : ''; nb.style.display = S.view === 'rev' ? 'none' : ''; cb.style.display = S.view === 'now' && S.f === 'A' && rf ? '' : 'none';
      P.render(); legend();
    }
    function legend() {
      var o = P.opts(); if (!o) return;
      var sw = function (f) { return o.type === 'bar' ? '<svg width="16" height="16"><rect width="16" height="16" rx="2" fill="' + f + '"/></svg>' : '<svg width="28" height="14"><line x1="0" x2="28" y1="7" y2="7" stroke="' + f + '" stroke-width="2.5"/><circle cx="14" cy="7" r="4.5" fill="' + (f === C.fc ? '#fff' : f) + '" stroke="' + f + '" stroke-width="2.5"/></svg>'; };
      var k = []; if (o.pts.some(function (p) { return !p.f; }) && !o.evo) k.push(sw(C.act) + (o.made ? 'Sample outcome' : 'Outcome')); if (o.evo) k.push(sw(C.fc) + 'Forecast in each edition'); else if (o.pts.some(function (p) { return p.f; })) k.push(sw(C.fc) + (D.sample ? 'Sample forecast' : 'Productica forecast'));
      if (o.out !== undefined) k.push('<svg width="28" height="14"><line x1="0" x2="28" y1="7" y2="7" stroke="' + C.act + '" stroke-width="2.5" stroke-dasharray="8 5"/></svg>' + (made(S.ind, 'A') ? 'Sample outcome: ' : 'Outcome: ') + amount(S.ind, o.out));
      if (o.range) k.push((o.type === 'bar' ? '<svg width="16" height="18"><path d="M8 2v14M2 2h12M2 16h12" stroke="' + C.ink + '" stroke-width="2"/></svg>' : '<svg width="28" height="14"><rect width="28" height="14" rx="2" fill="' + C.band + '"/></svg>') + 'Forecast range');
      if (o.pts.some(function (p) { return p.c !== undefined; })) k.push('<svg width="20" height="20">' + diamond(10, 10) + '</svg>' + REF + ' forecast');
      q('.ae-key').innerHTML = k.map(function (h) { return '<li>' + h + '</li>'; }).join('');
    }
    function cols() {
      var all = {}; list.forEach(function (i) { (i.d[S.f] || []).forEach(function (v) { all[v[0]] = 1; }); }); return Object.keys(all).sort();
    }
    var N = 8;
    function refocus(k) { var b = q('.ae-th div').children; b = b[k] || b[0]; if (b) b.focus(); }
    function table() {
      var all = cols(), end = all.length - S.off, c = all.slice(Math.max(0, end - N), end), rows = list.filter(function (i) { return i.d[S.f]; });
      var fcol = c.map(function (p) { return rows.some(function (i) { return isF(i, S.f, p); }); }), k = fcol.indexOf(true);
      var h = '<table class="ae-t"><thead>' + (k < 0 ? '' : '<tr class="ae-r0"><th></th>' + (k ? '<td colspan="' + k + '" style="border:0"></td>' : '') + '<th class="ae-fh f" scope="colgroup" colspan="' + (c.length - k) + '">' + FCW + '</th></tr>')
        + '<tr><th scope="col">Indicator</th>' + c.map(function (p, j) { return '<th scope="col"' + (fcol[j] ? ' class="f"' : '') + '>' + per(p).replace(' ', '<br>') + '</th>'; }).join('') + '</tr></thead><tbody>';
      rows.forEach(function (i) {
        var m = {}; i.d[S.f].forEach(function (v) { m[v[0]] = v[1]; });
        h += '<tr' + (i === S.ind ? ' class="on"' : '') + '><th scope="row"><button type="button" data-i="' + i.id + '" aria-pressed="' + (i === S.ind) + '">' + esc(i.name) + '<span>' + esc(i.unit) + '</span></button></th>' + c.map(function (p, j) { return '<td' + (fcol[j] ? ' class="f"' : '') + '>' + num(p in m ? m[p] : null, decs(i, S.f)) + '</td>'; }).join('') + '</tr>';
      });
      q('.ae-tw').innerHTML = h + '</tbody></table>'; q('.ae-tw').setAttribute('aria-label', sc.name + ', ' + FREQ[S.f].toLowerCase() + ' table');
      q('.ae-th h3').textContent = FREQ[S.f] + ' numbers';
      var made = rows.filter(function (i) { return !i.hs; }).map(function (i) { return i.name; });
      q('.ae-tn').hidden = !D.sample; q('.ae-tn').textContent = S.f !== 'A' || made.length === rows.length ? 'Every number in this table is sample data.' : 'Published figures up to ' + (firstF - 1) + (made.length ? ', except ' + made.join(', ') + ', which are sample data' : '') + '. All forecasts are sample data.';
      var tw = q('.ae-tw'), hc = tw.querySelectorAll('thead tr:last-child th'), at0 = k > 1 ? hc[k] : k < 0 ? hc[hc.length - 1] : null;
      tw.scrollLeft = at0 && tw.scrollWidth > tw.clientWidth + 8 ? at0.offsetLeft - hc[0].offsetWidth : 0;   /* on a phone, start at the last outcome */
      var nav = q('.ae-th div'); nav.innerHTML = '';
      var e = link('Earlier', function () { S.off = Math.min(all.length - N, S.off + 4); table(); refocus(0); }), l = link('Later', function () { S.off = Math.max(0, S.off - 4); table(); refocus(1); });
      if (S.off < all.length - N) nav.appendChild(e); if (S.off > 0) nav.appendChild(l);
    }
    function table_csv() {
      var all = cols(), out = [];
      out.push(['Indicator', 'Unit', 'Source'].concat(all.map(function (p) { return per(p) + (list.some(function (i) { return isF(i, S.f, p); }) ? D.sample ? ' (sample forecast)' : ' (forecast)' : ''); })));
      list.forEach(function (i) { if (!i.d[S.f]) return; var m = {}; i.d[S.f].forEach(function (v) { m[v[0]] = v[1]; }); out.push([i.name, i.unit, !D.sample ? i.src : S.f === 'A' && i.hs ? i.hs : 'Sample data'].concat(all.map(function (p) { return m[p]; }))); });
      csv('productica_' + sc.id + '_' + FREQ[S.f].toLowerCase() + tag + '.csv', out);
    }
    q('.ae-tw').addEventListener('click', function (e) { var b = e.target.closest('button[data-i]'); if (b) { set(b.dataset.i); var n = q('.ae-tw button[data-i="' + b.dataset.i + '"]'); if (n) n.focus({ preventScroll: true }); say(S.ind.name + ' is now in the chart.'); } });
    function set(id) {
      S.ind = by[id]; if (!S.ind.d[S.f]) { S.f = 'A'; S.off = 0; }
      if (!D.prev.some(function (v) { return v[1] === id; })) S.view = 'now';
      controls(); chart(); table();
    }
    secs[sc.id] = { set: set, el: s };
    set(list[0].id);
  }
  D.sections.forEach(section);

  /* ---------- comparison with other forecasters ---------- */
  if (D.others.length) (function () {
    var s = sec('compare', 'Compared with other forecasters'), ys = FY.slice(0, 2).map(String), ids = D.others.map(function (o) { return o[1]; }).filter(function (v, i, a) { return a.indexOf(v) === i && ORG(v).length > 2; }), id = ids[0];
    function ORG(k) { return D.others.filter(function (o) { return o[1] === k && ys.indexOf(o[2]) >= 0; }).map(function (o) { return o[0]; }).filter(function (v, i, a) { return a.indexOf(v) === i; }); }
    s.insertAdjacentHTML('beforeend', '<p class="ae-lead">The latest public forecasts of other institutions, next to Productica&rsquo;s.' + (D.sample ? ' Productica&rsquo;s numbers are samples; the others are published.' : '') + '</p>');
    var bar = document.createElement('div'); bar.className = 'ae-bar'; bar.classList.add('ae-two'); bar.appendChild(seg(ids.map(function (i) { return [i, by[i].name.replace(', average', '')]; }), id, 'Indicator', function (v) { id = v; render(); })); s.appendChild(bar);
    var box = document.createElement('div'); s.appendChild(box);
    function render() {
      var i = by[id], rows = ORG(id).map(function (n) { return [n].concat(ys.map(function (y) { return other(n, id, y) || null; })); });
      var avg = ys.map(function (y, k) { var v = rows.map(function (r) { return r[k + 1]; }).filter(Boolean).map(function (o) { return o[3]; }); return v.length ? v.reduce(function (a, b) { return a + b; }, 0) / v.length : null; });
      var me = ys.map(function (y) { return at(i, y); }), us = 'Productica' + (D.sample ? ' (sample)' : '');
      var cell = function (o) { return !o ? '–' : o[4] !== null && o[5] !== null ? num(o[4], i.dec) + ' to ' + num(o[5], i.dec) : num(o[3], i.dec); };
      var tr = function (cls, name, cs, when) { return '<tr' + cls + '><th scope="row">' + name + '</th>' + cs.map(function (v) { return '<td>' + v + '</td>'; }).join('') + '<td>' + when + '</td></tr>'; };
      box.innerHTML = '<h3 class="ae-ch">' + esc(i.name) + '</h3><p class="ae-cu">' + esc(i.unit) + '</p><div class="ae-plot ae-dots"></div><ul class="ae-key"><li><svg width="6" height="22"><path d="M3 0v22" stroke="' + C.act + '" stroke-width="2" stroke-dasharray="6 2"/></svg>Average of the others</li></ul>'
        + '<div class="ae-tw" style="margin-top:28px" tabindex="0" role="region" aria-label="' + esc(i.name) + ', forecasts by institution"><table class="ae-t ae-ct"><thead><tr><th scope="col">Forecaster</th>' + ys.map(function (y) { return '<th scope="col">' + y + '</th>'; }).join('') + '<th scope="col">Published, read at</th></tr></thead><tbody>'
        + tr(' class="on"', us, me.map(function (v) { return num(v, i.dec); }), esc(D.edition)) + tr(' class="av"', 'Average of the others', avg.map(function (v) { return num(v, i.dec); }), '')
        + rows.map(function (r) { var o = r.slice(1).filter(Boolean)[0]; return tr('', esc(r[0]), r.slice(1).map(cell), esc(o[6]) + (o[7] ? ', <a href="' + esc(o[7]) + '">' + esc(o[8] || 'source') + '</a>' : '')); }).join('') + '</tbody></table></div>'
        + '<p class="ae-src">A dash means that no public number was found. Where an institution gives a range, the average uses its middle. Institutions may define an indicator slightly differently.</p>';
      var h = box.querySelector('.ae-dots'), all = me.concat([].concat.apply([], rows.map(function (r) { return [].concat.apply([], r.slice(1).filter(Boolean).map(function (o) { return [o[3], o[4] === null ? o[3] : o[4], o[5] === null ? o[3] : o[5]]; })); })));
      function dots() {   /* one named row for each institution, one panel for each year */
        var W = h.clientWidth; if (!W) return; var slim = W < 640, L = slim ? 0 : 232, G = 36, PW = slim ? W : (W - L - G * (ys.length - 1)) / ys.length, RH = slim ? 54 : 38, T0 = 34;
        var lo = Math.min.apply(0, all), hi = Math.max.apply(0, all), p = (hi - lo) * .18 || .5, tk = ticks(lo - p, hi + p, slim ? 4 : 3), a = tk.v[0], b = tk.v[tk.v.length - 1], n = rows.length + 1, PH = T0 + n * RH + 34, t = '';
        ys.forEach(function (y, k) {
          var X = slim ? 0 : L + k * (PW + G), Y = slim ? k * (PH + 28) : 0, x = function (v) { return X + 22 + (PW - 74) * (v - a) / (b - a); }, bot = Y + T0 + n * RH;
          t += '<text class="b" x="' + (slim ? 0 : x(a)) + '" y="' + (Y + 18) + '">' + y + '</text>';
          tk.v.forEach(function (v) { t += '<line x1="' + x(v) + '" x2="' + x(v) + '" y1="' + (Y + T0) + '" y2="' + bot + '" stroke="' + C.grid + '"/><text x="' + x(v) + '" y="' + (bot + 22) + '" text-anchor="middle">' + num(v, tk.dec) + '</text>'; });
          if (avg[k] !== null) t += '<line x1="' + x(avg[k]) + '" x2="' + x(avg[k]) + '" y1="' + (Y + T0) + '" y2="' + bot + '" stroke="' + C.act + '" stroke-width="2" stroke-dasharray="6 4"/>';
          [[us, [0, 0, 0, me[k], null, null]]].concat(rows.map(function (r) { return [r[0], r[k + 1]]; })).forEach(function (r, j) {
            var cy = Y + T0 + j * RH + (slim ? 40 : RH / 2), o = r[1], own = !j;
            if (slim || !k) t += '<text' + (own ? ' class="b"' : '') + ' x="0" y="' + (slim ? cy - 20 : cy + 6) + '"' + (slim ? ' stroke="#fff" stroke-width="5" paint-order="stroke"' : '') + '>' + esc(r[0]) + '</text>';
            if (!o) { t += '<text x="' + x(a) + '" y="' + (cy + 6) + '" stroke="#fff" stroke-width="5" paint-order="stroke">No number</text>'; return; }
            var rg = o[4] !== null && o[5] !== null;
            t += rg ? '<line x1="' + x(o[4]) + '" x2="' + x(o[5]) + '" y1="' + cy + '" y2="' + cy + '" stroke="' + C.act + '" stroke-width="8" stroke-linecap="round"/>'
              : '<circle cx="' + x(o[3]) + '" cy="' + cy + '" r="' + (own ? 9 : 7) + '" fill="' + (own ? C.fc : C.act) + '" stroke="#fff" stroke-width="2"/>';
            t += '<text' + (own ? ' class="b"' : '') + ' x="' + (x(rg ? o[5] : o[3]) + 14) + '" y="' + (cy + 6) + '" stroke="#fff" stroke-width="5" paint-order="stroke">' + cell(o) + '</text>';
          });
        });
        var H = slim ? ys.length * (PH + 28) : PH;
        h.innerHTML = '<svg role="img" viewBox="0 0 ' + W + ' ' + H + '" height="' + H + '" aria-label="' + esc(i.name + ': Productica and other forecasters. The table below has every number.') + '">' + t + '</svg>';
      }
      var w0 = 0; new ResizeObserver(function () { if (h.clientWidth !== w0) { w0 = h.clientWidth; dots(); } }).observe(h);
    }
    render();
  })();

  /* ---------- credit ratings ---------- */
  if (D.ratings.length) {
    var rs = sec('ratings', 'Credit ratings');
    rs.insertAdjacentHTML('beforeend', '<p class="ae-lead">How the three main agencies rate the government&rsquo;s long-term debt in foreign currency.</p><div class="ae-tw"><table class="ae-t ae-rt"><thead><tr><th scope="col">Agency</th><th scope="col">Rating</th><th scope="col">Outlook</th><th scope="col">Last decision, read at</th></tr></thead><tbody>'
      + D.ratings.map(function (r) { return '<tr><th scope="row">' + esc(r[0]) + '</th>' + r.slice(1, 4).map(function (v, k) { return '<td>' + (v ? esc(k === 2 ? day(v) : v).replace('-', '\u2212') : 'To be added') + (k === 2 && r[4] ? ', <a href="' + esc(r[4]) + '">' + esc(r[5] || 'source') + '</a>' : '') + '</td>'; }).join('') + '</tr>'; }).join('') + '</tbody></table></div>');
  }

  /* ---------- sources and notes ---------- */
  (function () {
    var s = sec('notes', 'Sources and definitions'), url = 'https://productica.org/data/armenia/', y = (D.updated || '').slice(0, 4);
    var cite = (D.sample ? 'MOCKUP, DO NOT CITE. ' : '') + 'Productica (' + y + '). Armenia\u2019s Economy, ' + D.edition + ' edition. ' + url;
    s.insertAdjacentHTML('beforeend', '<p class="ae-lead">' + (D.sample ? 'In this mockup, yearly outcomes come from the IMF and the World Bank where the chart says so. All other outcomes and all Productica forecasts are sample data. The sources below are planned for the final page.' : 'Outcomes come from Armenia&rsquo;s official statistics. Forecasts are Productica&rsquo;s own.') + (D.next ? ' The next edition is due on ' + esc(day(D.next)) + '.' : '') + '</p><div class="ae-def">'
      + D.sections.map(function (c) { return '<details><summary>' + esc(c.name) + '</summary><dl>' + D.ind.filter(function (i) { return i.sec === c.id; }).map(function (i) { return '<dt>' + esc(i.name) + '</dt><dd>' + esc(i.def) + ' ' + (D.sample ? 'Planned source: ' : 'Source: ') + esc(i.src) + '.</dd>'; }).join('') + '</dl></details>'; }).join('')
      + '</div><h3 class="ae-h3">How to cite</h3><p class="ae-cite">' + esc(cite) + '</p>');
    var b = document.createElement('button'); b.type = 'button'; b.className = 'ae-lk'; b.textContent = 'Copy citation';
    b.addEventListener('click', function () { navigator.clipboard.writeText(cite).then(function () { b.textContent = 'Copied'; setTimeout(function () { b.textContent = 'Copy citation'; }, 2000); }).catch(function () { say('Select the text to copy it.'); }); });
    s.appendChild(b);
    s.insertAdjacentHTML('beforeend', '<p>Free to use under the <a href="https://creativecommons.org/licenses/by/4.0/" rel="license">Creative Commons Attribution 4.0 licence</a>, with credit to Productica.</p><p><button type="button" class="ae-lk ae-all2">Download all data (Excel)</button></p>');
  })();

  /* ---------- side menu, search, links ---------- */
  var all = [].slice.call(main.querySelectorAll('.ae-s'));
  $('ae-nav').innerHTML = all.map(function (s) { return '<li><a href="#' + s.id + '">' + s.querySelector('h2').innerHTML + '</a></li>'; }).join('');
  var links = [].slice.call($('ae-nav').querySelectorAll('a')), find = $('ae-find');
  find.innerHTML = '<option value="">' + (window.matchMedia('(max-width:980px)').matches ? 'Go to an indicator' : 'Choose one') + '</option>' + D.sections.map(function (c) { return '<optgroup label="' + esc(c.name) + '">' + D.ind.filter(function (i) { return i.sec === c.id; }).map(function (i) { return '<option value="' + i.id + '">' + esc(i.name) + '</option>'; }).join('') + '</optgroup>'; }).join('')
    + '<optgroup label="More"><option value="#outlook">Outlook</option>' + ['compare', 'ratings', 'notes'].filter($).map(function (k) { return '<option value="#' + k + '">' + $(k).querySelector('h2').textContent + '</option>'; }).join('') + '</optgroup>';
  function jump(el) { el.scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth', block: 'start' }); }
  function go(id) { var i = by[id]; if (!i) return; secs[i.sec].set(id); jump(secs[i.sec].el); try { history.replaceState(null, '', '#' + id); } catch (e) {} }
  find.addEventListener('change', function () { var v = find.value; if (v[0] === '#') jump($(v.slice(1))); else if (v) go(v); find.value = ''; });
  function spy() {
    var k = 0; all.forEach(function (s, j) { if (s.getBoundingClientRect().top < 220) k = j; });
    if (window.innerHeight + window.scrollY > document.documentElement.scrollHeight - 4) k = all.length - 1;
    links.forEach(function (a, j) { if (j === k) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); });
  }
  window.addEventListener('scroll', spy, { passive: true }); spy();
  function hash() { var h = location.hash.slice(1); if (by[h]) go(h); else if (h && $(h)) $(h).scrollIntoView(); }
  window.addEventListener('hashchange', hash); if (location.hash) hash();
  [$('ae-all'), main.querySelector('.ae-all2')].forEach(function (b) { b.addEventListener('click', function () { fetch(D.book).then(function (r) { if (!r.ok) throw 0; return r.blob(); }).then(function (b) { save(D.book, b); }).catch(function () { say('The file could not be loaded.'); }); }); });
})();
