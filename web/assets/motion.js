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
