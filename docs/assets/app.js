/* Small, hand-written script. The page reads fully without it: text, comments and tables are in the HTML.
   With it: comments line up with their phrase, the index follows your reading, and the filters work. */
(function () {
  'use strict';
  var doc = document, root = doc.documentElement;
  root.className += ' js';
  var cfg = JSON.parse(doc.getElementById('cfg').textContent);
  var wideMq = window.matchMedia('(min-width:1000px)');
  var wide = function () { return wideMq.matches; };
  var $ = function (s, r) { return (r || doc).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || doc).querySelectorAll(s)); };

  var units = $$('.unit');
  var idx = $('#idx');

  /* --- 1. comments next to their phrase (wide screens only) */
  function place() {
    var on = wide();
    units.forEach(function (u) {
      var mg = $('.mg', u);
      if (!mg) return;
      var cards = $$('.cm', mg);
      if (!cards.length) return;
      if (!on) { mg.classList.remove('pos'); mg.style.height = ''; cards.forEach(function (c) { c.style.top = ''; }); return; }
      mg.classList.add('pos');
      var base = mg.getBoundingClientRect().top;
      var floor = 0;
      cards.forEach(function (c) {
        var sp = $('[data-k~="' + c.getAttribute('data-k') + '"]', u);
        var want = sp ? sp.getBoundingClientRect().top - base - 4 : floor;
        var top = Math.max(want, floor);
        c.style.top = top + 'px';
        floor = top + c.offsetHeight + 8;
      });
      mg.style.height = floor + 'px';
    });
    var h = idx && on ? idx.offsetHeight : 0;
    root.style.setProperty('--idx-h', (h + 8) + 'px');
    var sh = $('.sh');
    if (!on && sh) root.style.setProperty('--sh-h', (sh.offsetHeight + 8) + 'px');
  }

  /* --- 2. the index follows the reading */
  var frame = $('.frame', idx), fig = $('.fig1i', idx), where = $('#idx-where');
  var cur = 0;
  function reading() {
    var top = on_idx_bottom(), vh = window.innerHeight, first = 0, last = 0;
    for (var i = 0; i < units.length; i++) {
      var r = units[i].getBoundingClientRect();
      if (r.bottom > top + 6 && r.top < vh - 40) {
        var pn = +units[i].id.slice(1);
        if (!first) first = pn;
        last = pn;
      } else if (first) break;
    }
    if (!first) return;
    if (wide() && frame) {
      var x0 = +fig.getAttribute('data-x0'), pitch = +fig.getAttribute('data-pitch'), tw = +fig.getAttribute('data-tw');
      var a = Math.max(first, 1), b = Math.max(last, first);
      var xa = x0 + (a - 1) * pitch - 3, xb = x0 + (b - 1) * pitch + tw + 3;
      frame.setAttribute('x', xa); frame.setAttribute('width', xb - xa);
      where.textContent = cfg.where.replace('{a}', a === b ? a : a + '–' + b);
    }
    if (!wide()) {
      var u = doc.getElementById('p' + first), sec = u.closest('.sec'), sh = $('.sh', sec);
      if (sh) {
        var sa = +sh.getAttribute('data-a'), svg = $('.secline', sh), fr = $('.frame', svg);
        var pitch2 = +svg.getAttribute('data-pitch'), tw2 = +svg.getAttribute('data-tw');
        var p = Math.min(Math.max(first, sa), +sh.getAttribute('data-b'));
        fr.setAttribute('x', 3 + (p - sa) * pitch2 - 3); fr.setAttribute('width', tw2 + 6);
        $('.where', sh).textContent = cfg.one.replace('{a}', p) + ' ' + cfg.of;
      }
    }
    cur = first;
  }
  function on_idx_bottom() {
    if (wide() && idx) return idx.getBoundingClientRect().bottom;
    var best = 0;
    $$('.sh').forEach(function (s) { var r = s.getBoundingClientRect(); if (r.top <= 1 && r.bottom > 0) best = r.bottom; });
    return best;
  }
  var tick = false;
  function onScroll() { if (!tick) { tick = true; requestAnimationFrame(function () { tick = false; reading(); }); } }

  /* --- 3. filters */
  var holder = $('#filters');
  var state = { which: 'd', status: '', pred: false };
  function match(n) {
    var c = cfg.claims[n];
    if (!c) return true;
    if (state.pred && !c[2]) return false;
    if (state.status && c[state.which === 'd' ? 0 : 1] !== state.status) return false;
    return true;
  }
  function apply() {
    var active = !!(state.status || state.pred), shown = 0;
    $$('.fig1 rect[data-c], .fig1i rect[data-c], .secline rect[data-c]').forEach(function (r) {
      r.classList.toggle('off', active && !match(r.getAttribute('data-c')));
    });
    $$('.cm').forEach(function (c) { c.classList.toggle('off', active && !match(c.getAttribute('data-claim'))); });
    $$('.ent').forEach(function (e) {
      var ok = !active || match(e.getAttribute('data-claim'));
      e.hidden = !ok;
      if (ok) shown++;
    });
    var fs = $('#fstat');
    if (fs) {
      fs.hidden = !active;
      var what = [];
      if (state.status) what.push((state.which === 'd' ? cfg.out1 : cfg.out2) + ': ' + cfg.states[state.status]);
      if (state.pred) what.push(cfg.pred.toLowerCase());
      fs.textContent = cfg.active.replace('{what}', what.join(', ')) + ' ' + cfg.status.replace('{k}', shown).replace('{n}', cfg.n) + '.';
    }
    var st = $('.fs', holder);
    if (st) st.textContent = active ? cfg.status.replace('{k}', shown).replace('{n}', cfg.n) : '';
    place();
  }
  function buildFilters() {
    if (!holder) return;
    var opts = '<option value="">' + cfg.any + '</option>';
    ['T', 'P', 'N', 'X', 'C', 'E', '0'].forEach(function (k) { opts += '<option value="' + k + '">' + cfg.states[k] + '</option>'; });
    holder.innerHTML =
      '<label>' + cfg.outcome + ' <select id="f-status">' + opts + '</select></label>' +
      '<label>' + cfg.applies + ' <select id="f-which"><option value="d">' + cfg.out1 + '</option><option value="e">' + cfg.out2 + '</option></select></label>' +
      '<label><input type="checkbox" id="f-pred"> ' + cfg.pred + '</label>' +
      '<button type="button" id="f-clear">' + cfg.clear + '</button><span class="fs" aria-live="polite"></span>';
    holder.hidden = false;
    $('#f-status').addEventListener('change', function (e) { state.status = e.target.value; apply(); });
    $('#f-which').addEventListener('change', function (e) { state.which = e.target.value; apply(); });
    $('#f-pred').addEventListener('change', function (e) { state.pred = e.target.checked; apply(); });
    $('#f-clear').addEventListener('click', function () {
      state = { which: state.which, status: '', pred: false };
      $('#f-status').value = ''; $('#f-pred').checked = false; apply();
    });
  }
  function reveal() {
    var id = decodeURIComponent(location.hash.slice(1)), t = id && doc.getElementById(id);
    if (t && t.hidden) { var b = $('#f-clear'); if (b) b.click(); t.scrollIntoView(); }
  }

  /* --- 4. the section list is open on phones, closed on wide screens */
  function lists() { var d = $('#seclist'); if (d && wide() && !d.getAttribute('data-touched')) d.open = false; }
  var sl = $('#seclist');
  if (sl) sl.addEventListener('toggle', function () { sl.setAttribute('data-touched', '1'); });

  /* --- 5. a comment lights up its phrase */
  doc.addEventListener('mouseover', function (e) {
    var c = e.target.closest && e.target.closest('.cm');
    $$('.hl').forEach(function (x) { x.classList.remove('hl'); });
    if (c && wide()) {
      c.classList.add('hl');
      $$('[data-k~="' + c.getAttribute('data-k') + '"]').forEach(function (s) { s.classList.add('hl'); });
    }
  });

  buildFilters();
  lists();
  var ready = function () { place(); reading(); };
  ready();
  if (doc.fonts && doc.fonts.ready) doc.fonts.ready.then(ready);
  window.addEventListener('load', function () { ready(); reveal(); });
  window.addEventListener('resize', function () { lists(); place(); reading(); });
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('hashchange', reveal);
  if (wideMq.addEventListener) wideMq.addEventListener('change', function () { lists(); place(); reading(); });
})();
