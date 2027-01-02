// Pages open at once. Two things happen before a click, so that the click itself has nothing to wait for:
// 1. when a page has finished loading, the pages of the menu and the picture on top of each are fetched quietly, one at a time;
// 2. when the pointer rests on a link (or a finger touches it), that page is made ready. Chrome and Edge build the whole page
//    in the background: the "speculationrules" in the head of each page (FAST in web/build.py). Safari and Firefox do not know
//    those rules, so there this file fetches the page.
// Everything goes into the browser's normal ten-minute cache; nothing else is stored. Off when the visitor saves data.
(function () {
  var net = navigator.connection || {};
  if (net.saveData || /2g/.test(net.effectiveType || '') || !window.fetch) return;
  var KEEP = 9 * 60 * 1000;   // a little less than the ten minutes for which the browser keeps a file
  var wide = matchMedia('(min-width:1081px)').matches;
  var got = {}, last = 0;
  function here(u) { return u.origin === location.origin && /\/$/.test(u.pathname) && u.pathname !== location.pathname; }
  function page(href) {
    var u = new URL(href, location.href); u.hash = '';
    if (!here(u) || Date.now() - (got[u.href] || 0) < KEEP) return Promise.resolve('');
    got[u.href] = Date.now();
    return fetch(u.href, { priority: 'low' }).then(function (r) { return r.ok ? r.text() : ''; }).catch(function () { got[u.href] = 0; return ''; });
  }
  // The picture on top of a page, in the size this screen will ask for.
  function picture(html, href) {
    var m = html.match(/<picture class="(?:ph|hero)-art">[\s\S]*?(<img[^>]*>)/);
    if (!m) return Promise.resolve();
    var of = function (n) { return (m[1].match(new RegExp('\\s' + n + '="([^"]*)"')) || [])[1] || ''; };
    var full = function (s) { return new URL(s, href).href; };
    return new Promise(function (done) {
      var i = new Image();
      i.onload = i.onerror = done; i.fetchPriority = 'low'; i.sizes = of('sizes');
      i.srcset = of('srcset').split(/,\s*/).filter(Boolean).map(function (c) { var p = c.split(/\s+/); return full(p[0]) + ' ' + p[1]; }).join(', ');
      i.src = full(of('src'));
    });
  }
  function head() { var h = document.getElementById('pq-hd'); return (h && h.shadowRoot || document).querySelector('.hd'); }
  function menu() {
    var hd = head();
    if (!hd || Date.now() - last < KEEP) return;
    last = Date.now();
    [].filter.call(hd.querySelectorAll('a[href]'), function (a) { return !a.target; }).reduce(function (before, a) {
      return before.then(function () { return page(a.href); }).then(function (html) { return html && picture(html, a.href); });
    }, Promise.resolve());
  }
  // A phone gets a page when it is touched, not the whole menu in advance: its line may be counted.
  if (wide) {
    var later = function () { (window.requestIdleCallback || setTimeout)(menu, { timeout: 2000 }); };
    var start = function () { if (document.readyState === 'complete') later(); else addEventListener('load', later); };
    if (document.prerendering) document.addEventListener('prerenderingchange', start, { once: true }); else start();
    var hd = head(); if (hd) hd.addEventListener('pointerenter', menu);   // the page has been open for longer than the cache lasts
  }
  if (!(window.HTMLScriptElement && HTMLScriptElement.supports && HTMLScriptElement.supports('speculationrules'))) {
    var soon;
    var ask = function (e) {
      var a = e.composedPath().filter(function (n) { return n.tagName === 'A' && n.href; })[0];
      clearTimeout(soon);
      if (a) soon = setTimeout(function () { page(a.href).then(function (html) { return html && picture(html, a.href); }); }, e.type === 'pointerover' ? 65 : 0);
    };
    document.addEventListener('pointerover', ask, { passive: true }); document.addEventListener('touchstart', ask, { passive: true });
  }
})();
