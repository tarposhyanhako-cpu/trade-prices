// Data page: the productivity chart draws itself once when it comes into view; the pointer reads each year.
(function () {
  var fig = document.querySelector('.pchart');
  if (!fig) return;
  var S = JSON.parse(fig.getAttribute('data-series')), N = JSON.parse(fig.getAttribute('data-names'));
  var svg = fig.querySelector('svg'), tip = fig.querySelector('.pc-tip');
  var COL = { ARM: '#3346F5', GEO: '#8A94A3', POL: '#14294A' }, ORDER = ['GEO', 'POL', 'ARM'];
  var still = window.matchMedia('(prefers-reduced-motion: reduce)');
  var yrs = S.ARM.map(function (p) { return p[0]; }), y0 = yrs[0], y1 = yrs[yrs.length - 1];
  var max = 0; ORDER.forEach(function (k) { S[k].forEach(function (p) { if (p[1] > max) max = p[1]; }); });
  var top = Math.ceil(max / 10) * 10, geo = null, seen = false;
  function val(k, y) { for (var i = 0; i < S[k].length; i++) if (S[k][i][0] === y) return S[k][i][1]; return null; }
  function draw(anim) {
    var W = svg.clientWidth || 600, H = svg.clientHeight || 360, narrow = W < 520;
    var L = 34, R = narrow ? 64 : 80, T = 10, B = 28;
    var X = function (y) { return L + (y - y0) / (y1 - y0) * (W - L - R); }, Y = function (v) { return T + (1 - v / top) * (H - T - B); };
    var s = '';
    for (var v = 0; v <= top; v += 10) s += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + Y(v) + '" y2="' + Y(v) + '" stroke="#E3E6EA"/><text x="' + (L - 8) + '" y="' + (Y(v) + 4) + '" text-anchor="end" font-size="12" fill="#5B6573">' + v + '</text>';
    var step = narrow ? 8 : 4;
    for (var y = y0; y <= y1; y += step) s += '<text x="' + X(y) + '" y="' + (H - 8) + '" text-anchor="middle" font-size="12" fill="#5B6573">' + y + '</text>';
    ORDER.forEach(function (k) {
      var d = S[k].map(function (p, i) { return (i ? 'L' : 'M') + X(p[0]).toFixed(1) + ',' + Y(p[1]).toFixed(1); }).join('');
      var last = S[k][S[k].length - 1];
      s += '<path class="pc-ln" d="' + d + '" fill="none" stroke="' + COL[k] + '" stroke-width="' + (k === 'ARM' ? 3 : 2) + '" stroke-linejoin="round"/>';
      s += '<text x="' + (X(last[0]) + 6) + '" y="' + (Y(last[1]) + 4) + '" font-size="13" font-weight="700" fill="' + COL[k] + '">' + esc(N[k]) + '</text>';
    });
    s += '<line class="pc-x" y1="' + T + '" y2="' + (H - B) + '" stroke="#1D2733" stroke-dasharray="3 3" opacity="0"/>';
    svg.innerHTML = s;
    geo = { X: X, L: L, R: R, W: W };
    Array.prototype.forEach.call(svg.querySelectorAll('.pc-ln'), function (p) {
      var len = p.getTotalLength();
      p.style.strokeDasharray = len;
      if (anim && !still.matches) {
        p.style.strokeDashoffset = len; p.getBoundingClientRect();
        p.style.transition = 'stroke-dashoffset 1.6s cubic-bezier(.2,.7,.2,1)'; p.style.strokeDashoffset = 0;
      } else p.style.strokeDashoffset = 0;
    });
  }
  function esc(t) { return String(t).replace(/[&<>"']/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; }); }
  // Drawn finished first; it draws itself once, the first time it comes into view.
  draw(false);
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (es) { if (es[0].isIntersecting && !seen) { seen = true; draw(true); io.disconnect(); } }, { threshold: 0.4 });
    io.observe(fig);
  }
  if ('ResizeObserver' in window) { var w0 = svg.clientWidth, ro = new ResizeObserver(function () { if (svg.clientWidth !== w0) { w0 = svg.clientWidth; draw(false); } }); ro.observe(svg); }
  function read(e) {
    if (!geo) return;
    var r = svg.getBoundingClientRect(), y = Math.round(y0 + (e.clientX - r.left - geo.L) / (geo.W - geo.L - geo.R) * (y1 - y0));
    y = Math.max(y0, Math.min(y1, y));
    var x = svg.querySelector('.pc-x'); x.setAttribute('x1', geo.X(y)); x.setAttribute('x2', geo.X(y)); x.setAttribute('opacity', 1);
    tip.innerHTML = '<b>' + y + '</b>' + ['ARM', 'GEO', 'POL'].map(function (k) { var v = val(k, y); return '<br>' + esc(N[k]) + ': ' + (v == null ? 'no data' : '$' + v.toFixed(1)); }).join('');
    var fr = fig.getBoundingClientRect(), lx = e.clientX - fr.left + 14;
    if (lx > fr.width - 170) lx -= 190;
    tip.style.left = Math.max(0, lx) + 'px'; tip.style.top = Math.max(0, e.clientY - fr.top - 70) + 'px'; tip.style.opacity = 1;
  }
  svg.addEventListener('pointermove', read);
  svg.addEventListener('pointerdown', read);
  svg.addEventListener('pointerleave', function () { tip.style.opacity = 0; var x = svg.querySelector('.pc-x'); if (x) x.setAttribute('opacity', 0); });
})();

// Covers: the blue line draws once when the tile comes into view (straight away when motion is off or unsupported).
(function () {
  var tiles = document.querySelectorAll('.cvw');
  if (!tiles.length) return;
  var still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (still || !('IntersectionObserver' in window)) { tiles.forEach(function (t) { t.classList.add('seen'); }); return; }
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('seen'); io.unobserve(e.target); } });
  }, { threshold: 0.35 });
  tiles.forEach(function (t) { io.observe(t); });
})();

// Tools page: the dotted globe of Armenia's buyers. It turns once a minute, stops off screen,
// stays still when motion is off, and has a Pause button (a loop longer than 5 seconds must be stoppable).
(function () {
  var fig = document.querySelector('.globe');
  if (!fig) return;
  var cv = fig.querySelector('canvas'), btn = fig.querySelector('.globe-p'), ctx = cv.getContext('2d');
  var lit = JSON.parse(fig.getAttribute('data-lit')), land = null;
  var still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var ARM = [44.5, 40.2], rad = Math.PI / 180;
  var lam = ARM[0] - 15, phi = 28, playing = !still, visible = true, last = 0;
  var maxV = 0; for (var k in lit) if (lit[k] > maxV) maxV = lit[k];
  var top = Object.keys(lit).sort(function (a, b) { return lit[b] - lit[a]; }).slice(0, 10);
  var cent = {};   // a centre point for each lit country, from its dots
  function size() { var r = cv.getBoundingClientRect(), d = Math.min(window.devicePixelRatio || 1, 2); cv.width = r.width * d; cv.height = r.height * d; }
  function proj(lon, lat, R, cx, cy) {
    var l = (lon - lam) * rad, p = lat * rad, p0 = phi * rad;
    var cosc = Math.sin(p0) * Math.sin(p) + Math.cos(p0) * Math.cos(p) * Math.cos(l);
    return [cx + R * Math.cos(p) * Math.sin(l), cy - R * (Math.cos(p0) * Math.sin(p) - Math.sin(p0) * Math.cos(p) * Math.cos(l)), cosc];
  }
  function arc(a, b, n) {   // points along the great circle from a to b
    var A = [Math.cos(a[1] * rad) * Math.cos(a[0] * rad), Math.cos(a[1] * rad) * Math.sin(a[0] * rad), Math.sin(a[1] * rad)];
    var B = [Math.cos(b[1] * rad) * Math.cos(b[0] * rad), Math.cos(b[1] * rad) * Math.sin(b[0] * rad), Math.sin(b[1] * rad)];
    var d = Math.acos(Math.max(-1, Math.min(1, A[0] * B[0] + A[1] * B[1] + A[2] * B[2]))), out = [];
    for (var i = 0; i <= n; i++) {
      var t = i / n, s1 = Math.sin((1 - t) * d) / Math.sin(d), s2 = Math.sin(t * d) / Math.sin(d);
      var x = s1 * A[0] + s2 * B[0], y = s1 * A[1] + s2 * B[1], z = s1 * A[2] + s2 * B[2];
      out.push([Math.atan2(y, x) / rad, Math.asin(z) / rad, Math.sin(Math.PI * t)]);
    }
    return out;
  }
  function draw() {
    var W = cv.width, H = cv.height, R = Math.min(W, H) * 0.46, cx = W / 2, cy = H / 2, u = W / 600;
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = '#132A4D'; ctx.beginPath(); ctx.arc(cx, cy, R, 0, 2 * Math.PI); ctx.fill();
    if (!land) return;
    for (var i = 0; i < land.length; i++) {
      var d = land[i], q = proj(d[0], d[1], R, cx, cy);
      if (q[2] <= 0) continue;
      var v = lit[d[2]];
      var k = v ? Math.min(1, Math.log10(v * 10 + 1) / Math.log10(maxV * 10 + 1)) : 0;
      if (k > 0.25) ctx.fillStyle = 'rgba(141,155,255,' + (0.25 + 0.75 * k).toFixed(2) + ')';
      else ctx.fillStyle = 'rgba(175,192,220,' + (0.14 + 0.2 * q[2]).toFixed(2) + ')';
      v = k > 0.25;
      ctx.beginPath(); ctx.arc(q[0], q[1], (v ? 2.1 : 1.6) * u * (0.6 + 0.4 * q[2]), 0, 2 * Math.PI); ctx.fill();
    }
    ctx.lineWidth = 1.6 * u; ctx.strokeStyle = 'rgba(255,255,255,.75)';
    top.forEach(function (c) {
      if (!cent[c]) return;
      var pts = arc(ARM, cent[c], 40), on = false;
      ctx.beginPath();
      pts.forEach(function (p) {
        var q = proj(p[0], p[1], R * (1 + 0.06 * p[2]), cx, cy);
        if (q[2] > -0.15) { on ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]); on = true; } else on = false;
      });
      ctx.stroke();
    });
    var a = proj(ARM[0], ARM[1], R, cx, cy);
    if (a[2] > 0) {
      ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(a[0], a[1], 5 * u, 0, 2 * Math.PI); ctx.fill();
      ctx.strokeStyle = '#fff'; ctx.lineWidth = 1.5 * u; ctx.beginPath(); ctx.arc(a[0], a[1], 11 * u, 0, 2 * Math.PI); ctx.stroke();
      ctx.font = 600 + ' ' + (15 * u) + 'px "Source Sans 3", sans-serif'; ctx.fillText('Armenia', a[0] + 16 * u, a[1] + 5 * u);
    }
  }
  function tick(t) {
    if (playing && visible) { if (last) lam -= (t - last) * 0.006; last = t; draw(); } else last = 0;
    requestAnimationFrame(tick);
  }
  fetch(fig.getAttribute('data-land')).then(function (r) { return r.json(); }).then(function (j) {
    land = j;
    var acc = {};
    j.forEach(function (d) { if (lit[d[2]]) { var a = acc[d[2]] || (acc[d[2]] = [0, 0, 0]); a[0] += d[0]; a[1] += d[1]; a[2]++; } });
    for (var c in acc) cent[c] = [acc[c][0] / acc[c][2], acc[c][1] / acc[c][2]];
    cent['840'] = [-98, 39]; cent['643'] = [60, 58];   // the mean of a country this wide would fall in the wrong place
    size(); draw(); requestAnimationFrame(tick);
  });
  if ('IntersectionObserver' in window) new IntersectionObserver(function (es) { visible = es[0].isIntersecting; }).observe(cv);
  window.addEventListener('resize', function () { size(); draw(); });
  if (still) { btn.hidden = true; }
  btn.addEventListener('click', function () { playing = !playing; btn.textContent = playing ? 'Pause' : 'Play'; btn.setAttribute('aria-pressed', !playing); });
})();
