// Tools menu, mobile menu, header on scroll, and gentle reveal animations.
document.documentElement.classList.add('js');
(function () {
  var hd = document.querySelector('.hd');
  if (!hd) return;
  var dd = hd.querySelector('.dd'), btn = hd.querySelector('.dd-btn'), menuBtn = hd.querySelector('.menu-btn');
  var hover = window.matchMedia('(hover: hover) and (min-width: 1021px)');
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
  });
  function onScroll() { hd.classList.toggle('scrolled', window.scrollY > 8); }
  window.addEventListener('scroll', onScroll, { passive: true }); onScroll();

  var els = document.querySelectorAll('.reveal');
  if (!('IntersectionObserver' in window)) { els.forEach(function (el) { el.classList.add('seen'); }); return; }
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('seen'); io.unobserve(en.target); } });
  }, { rootMargin: '0px 0px -8% 0px' });
  els.forEach(function (el) { io.observe(el); });
})();
