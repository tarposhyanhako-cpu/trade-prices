// Motion that answers scrolling and the pointer. Styles and the idea behind each part: motion.css.
// Runs only when <html> has the class "flow": the head script sets it unless the visitor has switched motion off.
// Everything is readable without this file. Nothing on the first screen is ever hidden by it.
(function () {
  var H = document.documentElement;
  if (!H.classList.contains('flow')) return;
  var $ = function (s, r) { return [].slice.call((r || document).querySelectorAll(s)); };
  var clamp = function (v) { return v < 0 ? 0 : v > 1 ? 1 : v; };
  var fine = matchMedia('(hover:hover) and (pointer:fine)').matches;
  var wide = matchMedia('(min-width:1081px)');
  // Tools and the Navigator's opening have their own scrolling and long tables: they get the page change, the light and the buttons only.
  var tool = !!document.querySelector('link[href*="assets/tool.css"],.nvx-s');
  var main = document.getElementById('main'), foot = document.querySelector('body>.ft');
  var band = main && main.querySelector(':scope>.hero,:scope>.ph');

  /* ---------- 1. what moves with the scroll ---------- */
  var jobs = [];   // each: {el, read(rect, vh) -> value, name}
  function job(el, name, read) { jobs.push({ el: el, name: name, read: read, v: null }); }
  if (!tool && main) {
    H.classList.add('flow-on');
    if (band) job(band, '--p', function (r) { var p = clamp(window.scrollY / r.height); band.classList.toggle('gone', p === 1); return p; });
    $(':scope>.sec.paper', main).forEach(function (s) {
      if (s.previousElementSibling !== band) job(s, '--q', function (r, vh) { return clamp((vh - r.top) / (vh * .55)); });
    });
    $(':scope>.close', main).forEach(function (s) { job(s, '--q', function (r, vh) { return clamp((vh - r.top) / Math.min(r.height, vh * .6)); }); });
    $('.do .pic').forEach(function (s) { job(s, '--y', function (r, vh) { return Math.max(-1, Math.min(1, (r.top + r.height / 2 - vh / 2) / (vh / 2 + r.height / 2))); }); });
    $('.row>.shot').forEach(function (s) {
      var row = s.parentNode;   // measured on the row, which itself does not move
      job(s, '--q', function (r, vh) { r = row.getBoundingClientRect(); return clamp((vh - r.top) / (vh * .62)); });
    });
    $('.big,.mv-t').forEach(function (p) {
      var s = document.createElement('span'); s.className = 'inked';
      while (p.firstChild) s.appendChild(p.firstChild);
      p.appendChild(s);
      job(p, '--q', function (r, vh) { return clamp((vh * .86 - r.top) / (vh * .36 + r.height * .5)); });
    });
  }
  var ticking = false;
  function frame() {
    ticking = false;
    var vh = window.innerHeight, i, j, out = [];
    for (i = 0; i < jobs.length; i++) { j = jobs[i]; out.push([j, Math.round(j.read(j.el.getBoundingClientRect(), vh) * 1000) / 1000]); }
    for (i = 0; i < out.length; i++) { j = out[i][0]; if (j.v !== out[i][1]) { j.v = out[i][1]; j.el.style.setProperty(j.name, j.v); } }
  }
  function ask() { if (!ticking) { ticking = true; requestAnimationFrame(frame); } }
  function size() {
    var vh = window.innerHeight;
    // A band taller than the window is read to its end before the next section slides over it.
    if (band) band.style.setProperty('--st', Math.min(0, vh - band.offsetHeight) + 'px');
    // The footer waits under the page only where all of it fits in the window.
    H.classList.toggle('flow-ft', !tool && !!foot && wide.matches && foot.offsetHeight < vh - 90);
    ask();
  }
  if (jobs.length) {
    window.addEventListener('scroll', ask, { passive: true });
    window.addEventListener('resize', size); window.addEventListener('load', size);
    size(); frame();
  }
  // Keyboard: whatever gets the focus while it lies under another section is brought out.
  document.addEventListener('focusin', function (e) {
    if (!H.classList.contains('flow-on') || !e.target.matches(':focus-visible')) return;
    if (band && band.contains(e.target) && e.target.getBoundingClientRect().bottom > band.nextElementSibling.getBoundingClientRect().top) window.scrollTo({ top: 0, behavior: 'instant' });
    if (foot && H.classList.contains('flow-ft') && foot.contains(e.target)) window.scrollTo({ top: H.scrollHeight, behavior: 'instant' });
  });

  /* ---------- 2. what enters once, when it is reached ---------- */
  if (!tool && main && 'IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        // Also when a jump has already gone past it.
        if (!e.isIntersecting && e.boundingClientRect.top > 0) return;
        io.unobserve(e.target); e.target.classList.remove('w'); e.target.classList.add('go');
      });
    }, { rootMargin: '0px 0px -12% 0px' });
    $('.sh h2,.close h2,.do .pic,.who-p:not([hidden]) .pic,.wl>li,.bd li,.row+.row,.mv+.mv,.two+.two,.cols3>div,.ways>div', main).forEach(function (el) {
      if (el.getBoundingClientRect().top < window.innerHeight * .9) return;   // already on the first screen: leave it
      el.style.setProperty('--i', Math.min([].indexOf.call((el.matches('.pic') ? el.closest('.do,.who-p') : el).parentNode.children, el.matches('.pic') ? el.closest('.do,.who-p') : el), 5));
      el.classList.add('w'); io.observe(el);
    });
    window.addEventListener('beforeprint', function () { $('.w').forEach(function (el) { el.classList.remove('w'); }); });
  }

  /* ---------- 3. what answers the pointer ---------- */
  if (fine) {
    // A light on the landscape: a brighter copy of the picture, seen only around the pointer.
    if (band) (function () {
      var art = band.querySelector('.hero-art,.ph-art');
      if (!art) return;
      var torch = art.cloneNode(true); torch.classList.add('torch'); torch.setAttribute('aria-hidden', 'true');
      $('img', torch).forEach(function (i) { i.alt = ''; i.removeAttribute('fetchpriority'); });
      art.parentNode.insertBefore(torch, art.nextSibling);
      var x = 0, y = 0, tx = 0, ty = 0, run = false, first = true;
      function step() {
        x += (tx - x) * .14; y += (ty - y) * .14;
        var b = band.getBoundingClientRect(), t = torch.getBoundingClientRect();
        torch.style.setProperty('--mx', (x - t.left).toFixed(1) + 'px'); torch.style.setProperty('--my', (y - t.top).toFixed(1) + 'px');
        band.style.setProperty('--cx', ((x - b.left) / b.width - .5).toFixed(4)); band.style.setProperty('--cy', ((y - b.top) / b.height - .5).toFixed(4));
        if (Math.abs(tx - x) + Math.abs(ty - y) > .3) requestAnimationFrame(step); else run = false;
      }
      band.addEventListener('pointermove', function (e) {
        tx = e.clientX; ty = e.clientY;
        if (first) { x = tx; y = ty; first = false; }
        torch.classList.add('on');
        if (!run) { run = true; requestAnimationFrame(step); }
      });
      band.addEventListener('pointerleave', function () { torch.classList.remove('on'); });
    })();
    // Cards lean towards the pointer.
    $('a.do').forEach(function (a) {
      var pic = a.querySelector('.pic'); if (!pic) return;
      a.addEventListener('pointermove', function (e) {
        var r = a.getBoundingClientRect(), p = pic.offsetHeight;
        pic.style.setProperty('--ry', ((e.clientX - r.left) / r.width - .5).toFixed(3));
        pic.style.setProperty('--rx', (Math.min(1, (e.clientY - r.top) / p) - .5).toFixed(3));
      });
      a.addEventListener('pointerleave', function () { pic.style.setProperty('--ry', 0); pic.style.setProperty('--rx', 0); });
    });
    // "Open the tool" goes with the pointer over a screenshot.
    $('.shot').forEach(function (s) {
      var go = s.querySelector('.shot-go'); if (!go) return;
      s.addEventListener('pointermove', function (e) {
        var r = s.getBoundingClientRect(), w = go.offsetWidth / 2 + 12, h = go.offsetHeight / 2 + 12;
        go.style.left = Math.max(w, Math.min(r.width - w, e.clientX - r.left)) + 'px';
        go.style.top = Math.max(h, Math.min(r.height - h, e.clientY - r.top)) + 'px';
      });
    });
    // Buttons fill from the point where the pointer comes in, and empty towards where it leaves.
    var spot = function (e) {
      var b = e.target.closest && e.target.closest('.zb'); if (!b || b.contains(e.relatedTarget)) return;
      var r = b.getBoundingClientRect(); b.style.setProperty('--bx', (e.clientX - r.left) + 'px'); b.style.setProperty('--by', (e.clientY - r.top) + 'px');
    };
    document.addEventListener('pointerover', spot); document.addEventListener('pointerout', spot);
  }

  /* ---------- 4. Home, who our work serves: the wedge slides to the chosen name ---------- */
  (function () {
    var list = document.querySelector('.who-l'); if (!list) return;
    var w = document.createElement('span'); w.className = 'who-w'; w.setAttribute('aria-hidden', 'true');
    list.parentNode.insertBefore(w, list.nextSibling);
    function put() {
      var b = list.querySelector('[aria-selected=true]'); if (!b) return;
      var o = list.parentNode.getBoundingClientRect(), r = b.getBoundingClientRect();
      w.style.translate = (r.right - o.left - 22) + 'px ' + (r.top - o.top + r.height / 2 - 11) + 'px';
    }
    put(); H.classList.add('flow-who');
    window.addEventListener('resize', put); if (document.fonts) document.fonts.ready.then(put);
    new MutationObserver(function (ms) {
      put();
      ms.forEach(function (m) {
        if (m.target.getAttribute('aria-selected') !== 'true') return;
        var p = document.getElementById(m.target.getAttribute('aria-controls'));
        p.classList.remove('turn'); void p.offsetWidth; p.classList.add('turn');
      });
    }).observe(list, { subtree: true, attributes: true, attributeFilter: ['aria-selected'] });
  })();

  /* ---------- 5. from page to page: what was clicked goes along (the other half is in the head of each page) ---------- */
  var link = null, named = null;
  document.addEventListener('click', function (e) { var p = e.composedPath ? e.composedPath() : [e.target]; link = p.filter(function (n) { return n.tagName === 'A' && n.href; })[0] || null; }, true);
  window.addEventListener('pageswap', function (e) {
    if (!e.viewTransition || !link || !e.activation || e.activation.navigationType === 'traverse') return;
    if (e.activation.entry.url.split(/[?#]/)[0] !== link.href.split(/[?#]/)[0]) return;
    var pic = link.querySelector('.pic img,.mm-i img'), row = link.closest('.row'), sh = row && row.querySelector('.shot');
    if (!pic && sh && sh.href === link.href) pic = sh;
    if (!pic) return;
    var r = pic.getBoundingClientRect();
    if (r.bottom < 0 || r.top > window.innerHeight) return;
    named = pic; pic.style.viewTransitionName = pic === sh ? 'pq-shot' : 'pq-pic';
  });
  window.addEventListener('pageshow', function () { if (named) { named.style.viewTransitionName = ''; named = null; } link = null; });
})();
