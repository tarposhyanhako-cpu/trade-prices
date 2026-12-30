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
