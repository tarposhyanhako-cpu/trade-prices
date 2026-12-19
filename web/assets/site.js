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
  var wide = window.matchMedia('(min-width: 981px)');
  var hover = window.matchMedia('(hover: hover) and (min-width: 981px)');
  var t;
  function inside(e, el) { return (e.composedPath ? e.composedPath() : [e.target]).indexOf(el) >= 0 || el.contains(e.target); }
  function setDD(open) { if (!hasDD) return; clearTimeout(t); dd.classList.toggle('open', open); btn.setAttribute('aria-expanded', open); }
  function setNav(open) {
    hd.classList.toggle('nav-open', open); menuBtn.setAttribute('aria-expanded', open);
    menuBtn.textContent = open ? 'Close' : 'Menu';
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
  document.addEventListener('click', function (e) {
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
})();

// Home: the header sits on the photo; it turns white once the page scrolls.
(function () {
  var hd = document.querySelector('.hd'), hero = document.querySelector('.hero-ph, .ph, .ab-hd');
  if (!hd) return;
  function on() { var s = window.scrollY > 24; hd.classList.toggle('hd-small', s); if (hero) hd.classList.toggle('hd-solid', s); }
  window.addEventListener('scroll', on, { passive: true }); on();
})();

// Home: tabs that show one data tool at a time. Arrow keys move between tabs (WAI-ARIA tabs pattern).
(function () {
  var list = document.querySelector('.zt-l');
  if (!list) return;
  var tabs = [].slice.call(list.querySelectorAll('[role=tab]'));
  function pick(t, focus) {
    tabs.forEach(function (b) {
      var on = b === t, p = document.getElementById(b.getAttribute('aria-controls'));
      b.setAttribute('aria-selected', on); b.tabIndex = on ? 0 : -1;
      p.hidden = !on; p.classList.toggle('on', on);
    });
    if (focus) t.focus();
  }
  tabs.forEach(function (b, i) {
    b.addEventListener('click', function () { pick(b); });
    b.addEventListener('keydown', function (e) {
      var j = e.key === 'ArrowRight' ? i + 1 : e.key === 'ArrowLeft' ? i - 1 : e.key === 'Home' ? 0 : e.key === 'End' ? tabs.length - 1 : null;
      if (j === null) return;
      e.preventDefault(); pick(tabs[(j + tabs.length) % tabs.length], true);
    });
  });
})();
