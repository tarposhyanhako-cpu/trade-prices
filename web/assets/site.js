// Tools menu and mobile menu. Mouse, touch and keyboard.
(function () {
  // On a tool page the header sits in a shadow root (#pq-hd), so the tool's own CSS is not touched.
  var host = document.getElementById('pq-hd');
  var hd = (host && host.shadowRoot ? host.shadowRoot : document).querySelector('.hd');
  if (!hd) return;
  var dd = hd.querySelector('.dd'), btn = hd.querySelector('.dd-btn'), menuBtn = hd.querySelector('.menu-btn');
  if (!menuBtn) return;
  // With one tool, Tools is a plain link and there is no dropdown: the phone menu must still open.
  var hasDD = !!(dd && btn);
  var wide = window.matchMedia('(min-width: 1081px)');
  var hover = window.matchMedia('(hover: hover) and (min-width: 1081px)');
  var t;
  function inside(e, el) { return (e.composedPath ? e.composedPath() : [e.target]).indexOf(el) >= 0 || el.contains(e.target); }
  function setDD(open) { if (!hasDD) return; clearTimeout(t); dd.classList.toggle('open', open); hd.classList.toggle('dd-on', open && wide.matches); btn.setAttribute('aria-expanded', open); }
  function setNav(open) {
    hd.classList.toggle('nav-open', open); menuBtn.setAttribute('aria-expanded', open);
    menuBtn.textContent = open ? 'Close' : 'Menu';
    // The page behind an open phone menu stays where it is.
    document.documentElement.classList.toggle('nav-lock', open);
    // On a phone the tools are listed as soon as the menu opens: one tap less.
    setDD(open);
  }
  if (hasDD) {
  btn.addEventListener('click', function (e) {
    e.stopPropagation();
    // With a mouse, hovering already opened the menu: a click then keeps it open instead of closing it.
    setDD(hover.matches && e.detail > 0 ? true : !dd.classList.contains('open'));
  });
  btn.addEventListener('keydown', function (e) {
    if (e.key !== 'ArrowDown') return;
    e.preventDefault(); setDD(true);
    var first = dd.querySelector('.mm a'); if (first) first.focus();
  });
  // A short wait before opening and closing, so the menu does not flash when the mouse only passes over it.
  dd.addEventListener('mouseenter', function () { if (hover.matches) { clearTimeout(t); t = setTimeout(function () { setDD(true); }, 120); } });
  dd.addEventListener('mouseleave', function () { if (hover.matches) { clearTimeout(t); t = setTimeout(function () { setDD(false); }, 250); } });
  dd.addEventListener('focusout', function (e) { if (wide.matches && e.relatedTarget && !dd.contains(e.relatedTarget)) setDD(false); });
  }
  // Pointerdown, not click: an iPad sends no click for a tap on plain text.
  document.addEventListener('pointerdown', function (e) {
    if (wide.matches) { if (hasDD && !inside(e, dd)) setDD(false); }
    else if (!inside(e, hd) && hd.classList.contains('nav-open')) setNav(false);
  });
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    if (!wide.matches && hd.classList.contains('nav-open')) { setNav(false); menuBtn.focus(); }
    else if (hasDD && dd.classList.contains('open')) { setDD(false); btn.focus(); }
  });
  menuBtn.addEventListener('click', function () { setNav(!hd.classList.contains('nav-open')); });
  // Turning the screen or resizing the window starts from a closed menu.
  var reset = function () { setNav(false); };
  if (wide.addEventListener) wide.addEventListener('change', reset); else if (wide.addListener) wide.addListener(reset);
  // The pictures in the Tools menu load once the page itself is done, so the menu never opens with an empty one.
  var pics = function () { if (wide.matches) [].forEach.call(hd.querySelectorAll('.mm img'), function (i) { i.loading = 'eager'; }); };
  if (document.readyState === 'complete') pics(); else window.addEventListener('load', pics);
  // Coming back with the browser's Back button: the menu is closed.
  window.addEventListener('pageshow', function (e) { if (e.persisted) reset(); });
})();

// The header lies on the title band, clear; it turns solid once the page scrolls.
(function () {
  var hd = document.querySelector('.hd');
  if (!hd) return;
  // At once, without a fade: the bar has the colour of the band, and no line of text ever shows through it.
  function on() { hd.classList.toggle('hd-small', window.scrollY > 24); }
  window.addEventListener('scroll', on, { passive: true }); on();
})();

// Home: who our work serves. Tabs with arrow keys (WAI-ARIA tabs pattern); the list stands on its side on a wide screen.
(function () {
  var list = document.querySelector('.who-l');
  if (!list) return;
  var tabs = [].slice.call(list.querySelectorAll('[role=tab]'));
  function pick(t, focus) {
    tabs.forEach(function (b) {
      var on = b === t, p = document.getElementById(b.getAttribute('aria-controls'));
      b.setAttribute('aria-selected', on); b.tabIndex = on ? 0 : -1;
      p.hidden = !on;
    });
    if (focus) t.focus({ preventScroll: true });
    // On a phone the tabs are a strip that scrolls sideways: the chosen one is brought into view.
    if (list.scrollWidth > list.clientWidth) list.scrollTo({ left: t.offsetLeft - (list.clientWidth - t.offsetWidth) / 2, behavior: 'smooth' });
  }
  tabs.forEach(function (b, i) {
    b.addEventListener('click', function () { pick(b); });
    b.addEventListener('keydown', function (e) {
      var k = e.key, j = k === 'ArrowRight' || k === 'ArrowDown' ? i + 1 : k === 'ArrowLeft' || k === 'ArrowUp' ? i - 1 : k === 'Home' ? 0 : k === 'End' ? tabs.length - 1 : null;
      if (j === null) return;
      e.preventDefault(); pick(tabs[(j + tabs.length) % tabs.length], true);
    });
  });
})();

// Email links. A plain mailto link does nothing in a browser that has no mail program behind it (most people read their mail
// on a web page), so a click opens a small window instead: the address to copy, and Gmail, Outlook or the mail program with
// address and subject filled in. Nothing is sent and no other site is called until the visitor picks one.
// The window sits in a shadow root: it looks the same on the institute pages and on the tools with their own CSS.
(function () {
  if (!window.HTMLDialogElement || !document.documentElement.attachShadow) return;   // very old browser: the link stays a mailto link
  var root, dlg, t;
  function $(id) { return root.getElementById(id); }
  function build() {
    var host = document.createElement('div');
    host.id = 'pq-write'; host.lang = 'en';
    document.body.appendChild(host);
    root = host.attachShadow({ mode: 'open' });
    root.innerHTML = '<style>' +
      ':host{all:initial}*{box-sizing:border-box}' +
      'dialog{width:min(560px,calc(100% - 32px));max-height:calc(100dvh - 32px);overflow:auto;margin:auto;padding:32px;border:0;border-radius:16px;background:#fff;color:#161616;font:400 18px/1.55 Inter,system-ui,sans-serif;-webkit-font-smoothing:antialiased}' +
      'dialog::backdrop{background:rgba(22,22,22,.72)}' +
      '.top{display:flex;justify-content:space-between;align-items:center;gap:16px}' +
      'h2{margin:0;font:460 34px/1.12 "Newsreader Display",Georgia,serif;letter-spacing:-.012em}' +
      'p{margin:20px 0 0}.adr{margin-top:4px;font-weight:600;font-size:22px;overflow-wrap:anywhere;user-select:all;-webkit-user-select:all}' +
      '.b{display:flex;align-items:center;justify-content:center;min-height:52px;padding:12px 20px;border:1.5px solid #161616;border-radius:10px;background:none;color:#161616;font:600 17px/1.3 Inter,system-ui,sans-serif;text-align:center;text-decoration:none;cursor:pointer}' +
      '.b:hover{background:#161616;color:#fff}' +
      '.v{width:100%;margin-top:16px;border-color:#8A2BE2;background:#8A2BE2;color:#fff}.v:hover{border-color:#6A1BB5;background:#6A1BB5}' +
      '.x{min-height:44px;padding:8px 16px}' +
      '.w{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:12px}' +
      ':focus-visible{outline:3px solid #8A2BE2;outline-offset:3px}' +
      '@media (max-width:520px){dialog{padding:24px 20px}.w{grid-template-columns:1fr}}' +
      '</style><dialog aria-labelledby="h"><div class="top"><h2 id="h">Write to us</h2><button type="button" class="b x" id="x">Close</button></div>' +
      '<p>Send your message to</p><p class="adr" id="a"></p>' +
      '<button type="button" class="b v" id="c" aria-live="polite">Copy the address</button>' +
      '<p>Or start the email in</p><div class="w"><a class="b" id="g" target="_blank" rel="noopener noreferrer">Gmail</a>' +
      '<a class="b" id="o" target="_blank" rel="noopener noreferrer">Outlook</a><a class="b" id="m">Mail program</a></div></dialog>';
    dlg = root.querySelector('dialog');
    $('x').addEventListener('click', function () { dlg.close(); });
    dlg.addEventListener('click', function (e) {   // a click beside the window closes it
      var r = dlg.getBoundingClientRect();
      if (e.target === dlg && (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)) dlg.close();
    });
    $('c').addEventListener('click', function () {
      function say(s) { clearTimeout(t); $('c').textContent = s; t = setTimeout(function () { $('c').textContent = 'Copy the address'; }, 2000); }
      function select() {   // no access to the clipboard: the address is marked, ready to copy by hand
        var r = document.createRange(), s = window.getSelection(); r.selectNodeContents($('a')); s.removeAllRanges(); s.addRange(r); say('Address selected');
      }
      if (navigator.clipboard) navigator.clipboard.writeText($('a').textContent).then(function () { say('Copied'); }, select); else select();
    });
  }
  document.addEventListener('click', function (e) {
    if (e.defaultPrevented || e.button || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    // composedPath: on some tool pages the footer sits in a shadow root.
    var a = e.composedPath().filter(function (n) { return n.tagName === 'A' && /^mailto:/i.test(n.getAttribute('href') || ''); })[0];
    if (!a || (root && a === $('m'))) return;
    e.preventDefault();
    if (!root) build();
    var u = new URL(a.href), to = decodeURIComponent(u.pathname), s = u.searchParams.get('subject') || '', q = encodeURIComponent;
    $('a').textContent = to; $('c').textContent = 'Copy the address';
    $('g').href = 'https://mail.google.com/mail/?view=cm&fs=1&to=' + q(to) + (s ? '&su=' + q(s) : '');
    $('o').href = 'https://outlook.live.com/mail/0/deeplink/compose?to=' + q(to) + (s ? '&subject=' + q(s) : '');
    $('m').href = a.href;
    dlg.showModal();
  });
})();

// The page of a report: Cite and Share open a window (a dialog in the page). On a phone, Share opens the phone's own share sheet.
(function () {
  document.querySelectorAll('[data-win]').forEach(function (b) {
    var w = document.getElementById(b.dataset.win);
    b.addEventListener('click', function () {
      if (b.dataset.url && navigator.share && matchMedia('(pointer:coarse)').matches)
        navigator.share({ title: b.dataset.title, url: b.dataset.url }).catch(function (e) { if (e.name !== 'AbortError') w.showModal(); });
      else w.showModal();
    });
    w.addEventListener('click', function (e) {   // a click beside the window closes it
      var r = w.getBoundingClientRect();
      if (e.target === w && (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)) w.close();
    });
    var c = w.querySelector('[data-copy]'), x = w.querySelector('.win-x'), label = c.textContent, t;
    c.addEventListener('click', function () {
      function say(s) { clearTimeout(t); c.textContent = s; t = setTimeout(function () { c.textContent = label; }, 2000); }
      function select() {   // no access to the clipboard: the text is marked, ready to copy by hand
        var r = document.createRange(), s = getSelection(); r.selectNodeContents(x); s.removeAllRanges(); s.addRange(r); say('Text selected');
      }
      if (navigator.clipboard) navigator.clipboard.writeText(x.textContent).then(function () { say('Copied'); }, select); else select();
    });
  });
})();
