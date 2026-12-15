/*
 * The site's host for Hairline figures (lucasmarkes/hairline). It does what
 * the skill's bench page does, for every <figure class="fig" data-hl="name">
 * on the page: makes the svg, hands it to the figure, and shows the read-out
 * in the plate's corner. kernel.js is the skill's kernel, unchanged; each
 * figure file ends with hairline({...}), which this file collects.
 * At rest a figure's read-out is the word "rest": the site shows nothing then.
 */
(function () {
  var defs = {};
  // Figures are modules, so they run after the page is parsed: each mounts as soon as it is declared.
  window.hairline = function (f) { defs[f.name] = f; mountAll(); };
  function mountAll() {
    if (!window.HL) return;
    HL.inject(document);
    document.querySelectorAll('figure.fig[data-hl]').forEach(function (box) {
      var f = defs[box.getAttribute('data-hl')];
      if (!f || box.dataset.mounted) return;
      box.dataset.mounted = '1';
      var stage = box.querySelector('.fig-stage'), out = box.querySelector('.fig-read');
      stage.setAttribute('data-hairline', f.name);
      stage.setAttribute('role', 'img');
      stage.setAttribute('aria-label', f.means);
      var svg = HL.mk('svg', { viewBox: '0 0 400 320', 'aria-hidden': 'true' }, stage);
      var text = null;
      var read = {
        get textContent() { return text; },
        set textContent(v) { text = v == null ? '' : String(v); out.textContent = text === 'rest' ? '' : text; box.classList.toggle('chosen', text !== 'rest' && text !== ''); }
      };
      f.mount({ stage: stage, svg: svg, read: read }, f.range[1]);
      if (text === null) read.textContent = 'rest';
    });
  }
})();
