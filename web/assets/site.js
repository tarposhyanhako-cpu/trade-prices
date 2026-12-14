// Tools menu and mobile menu. Mouse, touch and keyboard.
(function () {
  var hd = document.querySelector('.hd');
  if (!hd) return;
  var dd = hd.querySelector('.dd'), btn = hd.querySelector('.dd-btn'), menuBtn = hd.querySelector('.menu-btn');
  if (!dd || !btn || !menuBtn) return;
  var wide = window.matchMedia('(min-width: 981px)');
  var hover = window.matchMedia('(hover: hover) and (min-width: 981px)');
  var t;
  function setDD(open) { clearTimeout(t); dd.classList.toggle('open', open); btn.setAttribute('aria-expanded', open); }
  function setNav(open) {
    hd.classList.toggle('nav-open', open); menuBtn.setAttribute('aria-expanded', open);
    menuBtn.textContent = open ? 'Close' : 'Menu';
    // On a phone the tools are listed as soon as the menu opens: one tap less.
    setDD(open);
  }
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
  document.addEventListener('click', function (e) {
    if (wide.matches) { if (!dd.contains(e.target)) setDD(false); }
    else if (!hd.contains(e.target) && hd.classList.contains('nav-open')) setNav(false);
  });
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    if (!wide.matches && hd.classList.contains('nav-open')) { setNav(false); menuBtn.focus(); }
    else if (dd.classList.contains('open')) { setDD(false); btn.focus(); }
  });
  dd.addEventListener('focusout', function (e) { if (wide.matches && e.relatedTarget && !dd.contains(e.relatedTarget)) setDD(false); });
  menuBtn.addEventListener('click', function () { setNav(!hd.classList.contains('nav-open')); });
  // Turning the screen or resizing the window starts from a closed menu.
  var reset = function () { setNav(false); };
  if (wide.addEventListener) wide.addEventListener('change', reset); else if (wide.addListener) wide.addListener(reset);
})();

// Home: the header sits on the photo; it turns white once the page scrolls.
(function () {
  var hd = document.querySelector('.hd'), hero = document.querySelector('.hero-ph');
  if (!hd) return;
  function on() { var s = window.scrollY > 24; hd.classList.toggle('hd-small', s); if (hero) hd.classList.toggle('hd-solid', s); }
  window.addEventListener('scroll', on, { passive: true }); on();
})();
