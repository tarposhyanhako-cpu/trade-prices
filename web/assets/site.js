// Tools menu and mobile menu. Mouse, touch and keyboard.
(function () {
  var hd = document.querySelector('.hd');
  if (!hd) return;
  var dd = hd.querySelector('.dd'), btn = hd.querySelector('.dd-btn'), menuBtn = hd.querySelector('.menu-btn');
  var hover = window.matchMedia('(hover: hover) and (min-width: 981px)');
  function setDD(open) { dd.classList.toggle('open', open); btn.setAttribute('aria-expanded', open); }
  btn.addEventListener('click', function (e) {
    e.stopPropagation();
    // With a mouse, hovering already opened the menu: a click then keeps it open instead of closing it.
    setDD(hover.matches && e.detail > 0 ? true : !dd.classList.contains('open'));
  });
  var t;
  dd.addEventListener('mouseenter', function () { if (hover.matches) { clearTimeout(t); setDD(true); } });
  dd.addEventListener('mouseleave', function () { if (hover.matches) t = setTimeout(function () { setDD(false); }, 200); });
  document.addEventListener('click', function (e) { if (!dd.contains(e.target)) setDD(false); });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && dd.classList.contains('open')) { setDD(false); btn.focus(); }
  });
  dd.addEventListener('focusout', function (e) { if (e.relatedTarget && !dd.contains(e.relatedTarget)) setDD(false); });
  menuBtn.addEventListener('click', function () {
    var open = !hd.classList.contains('nav-open');
    hd.classList.toggle('nav-open', open); menuBtn.setAttribute('aria-expanded', open);
    menuBtn.textContent = open ? 'Close' : 'Menu';
  });
})();
