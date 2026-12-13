/* StayDesk web app, part 3: shells (guest top bar, front-desk sidebar), settings page, router and start-up. */
(function () {
  'use strict';
  var h = K.h, $ = K.$, A = K.api;
  function isGuestPage(n) { return !!SD.GUEST[n] || n === 'settings'; }
  function pageSettings(root) {
    root.appendChild(SD.title('Settings', 'Language, appearance and hotel rules'));
    var mode = localStorage.getItem('app_theme') || 'system', sel = K.select([['system', 'Follow my device'], ['light', 'Light'], ['dark', 'Dark']], mode);
    sel.addEventListener('change', function () { K.theme(sel.value); });
    var rules = ['Two bookings cannot overlap in one room (R1)', 'Stays longer than 5 nights get 10% off (R2)', 'Check-out must be after check-in (R3)', 'A stay lasts 1 to 30 nights (R4)',
      'Check-in only on or after the arrival date (R5)', 'Cancel free 48 hours before check-in, later costs one night (R6)', 'Weekend nights (Friday, Saturday) cost 20% more (R7)', 'Only available rooms can be booked (R8)',
      'Promo codes must match dates, length and uses left (R9)', 'Guests cannot exceed the room capacity (R10)', 'Only a finished stay can be reviewed, once (R11)', 'Extras can be added to a live stay (R12)',
      'A 20% deposit is paid online and payments never exceed the balance (R13)', 'The balance is settled before check-out (R14)', 'A room must be clean before check-in (R15)', 'Gold gives 5% and Platinum 10% off (R16)', 'Seasons change the nightly price (R17)'];
    root.appendChild(h('div', {class: 'grid cols-2'}, K.card('Appearance', h('div', {class: 'stack'}, K.field('Theme', sel), K.field('Language', K.langPicker()))), K.card('Hotel rules', h('ul', {class: 'muted'}, rules.map(function (t) { return h('li', null, t); })))));
  }
  function nav() { return SD.isDesk() ? SD.DESK_NAV : SD.GUEST_NAV; }
  function buildShell() {
    var desk = SD.isDesk(), p = $('#portal'), me = SD.session();
    p.className = 'portal ' + (desk ? 'desk' : 'guest');
    $('#top').hidden = desk; $('#sidebar').hidden = !desk; $('#deskbar').hidden = !desk;
    var palette = K.palette(nav().map(function (n) { return {label: n[2], icon: n[1], hint: 'Page', run: function () { SD.go(n[0]); }}; }));
    K.openPalette = palette;
    if (!desk) {
      var top = $('#top'); K.clear(top);
      top.appendChild(h('div', {class: 'top-in'}, h('span', {class: 'brandmark'}, h('i', null, K.icon('hotel', 18)), 'StayDesk'),
        h('nav', {class: 'nav'}, nav().filter(function (n) { return n[0] !== 'settings'; }).map(function (n) { return h('a', {'data-page': n[0], onclick: function () { SD.go(n[0]); }}, K.icon(n[1], 16), n[2]); })),
        K.langPicker(), K.themeButton(), h('div', {class: 'who'}, K.avatar(me.name, 32), h('span', null, me.name)),
        h('button', {class: 'icon-btn', 'aria-label': 'Sign out', title: 'Sign out', onclick: function () { SD.setSession(null); location.hash = ''; SD.showGate(); }}, K.icon('logout', 20))));
    } else {
      var sb = $('#sidebar'); K.clear(sb);
      sb.appendChild(h('span', {class: 'brandmark'}, h('i', null, K.icon('hotel', 20)), h('div', null, 'StayDesk', h('small', null, 'Front desk'))));
      nav().forEach(function (n) { sb.appendChild(h('a', {'data-page': n[0], onclick: function () { SD.go(n[0]); }}, K.icon(n[1], 18), n[2])); });
      sb.appendChild(h('div', {class: 'sp'}));
      sb.appendChild(h('div', {class: 'foot'}, K.langPicker(), h('div', {class: 'row between'}, K.themeButton(), h('button', {class: 'icon-btn', 'aria-label': 'Sign out', title: 'Sign out', onclick: function () { SD.setSession(null); location.hash = ''; SD.showGate(); }}, K.icon('logout', 20)))));
      var bar = $('#deskbar'); K.clear(bar);
      bar.appendChild(h('button', {class: 'find', type: 'button', onclick: SD.deskSearch}, K.icon('search', 16), h('span', null, 'Search guests, rooms, bookings'), h('kbd', null, 'Ctrl K')));
      bar.appendChild(h('span', {class: 'date-chip'}, K.date(K.today(), {weekday: 'long', month: 'long', day: 'numeric', year: 'numeric'})));
      /* The sidebar footer is below the fold on a phone, so the two ways out of
         the desk live in the bar, where they are reachable at any width. */
      bar.appendChild(h('button', {class: 'btn ghost sm', type: 'button', title: 'Leave the desk and go back to the guest site', onclick: function () { SD.setSession(null); location.hash = ''; SD.showGate(); }}, K.icon('home', 16), 'Guest site'));
      bar.appendChild(h('button', {class: 'icon-btn', 'aria-label': 'Sign out of the desk', title: 'Sign out', onclick: function () { SD.setSession(null); location.hash = ''; SD.showGate(); }}, K.icon('logout', 18)));
    }
  }
  var booted = false;
  SD.start = function () {
    if (!SD.session()) { SD.showGate(); return; }
    $('#gate').hidden = true; $('#portal').hidden = false; buildShell();
    var pages = {};
    var all = Object.assign({}, SD.GUEST, SD.DESK, {settings: pageSettings});
    Object.keys(all).forEach(function (k) {
      pages[k] = function (root) {
        if (!SD.session()) { SD.showGate(); return; }
        if (SD.isDesk() && SD.GUEST[k]) { SD.go('grid'); return; }
        if (!SD.isDesk() && SD.DESK[k]) { SD.go('explore'); return; }
        return all[k](root);
      };
    });
    if (!booted) {
      booted = true;
      K.router(pages, $('#main'), function (name) {
        K.$$('[data-page]').forEach(function (a) { a.classList.toggle('on', a.getAttribute('data-page') === name || (name === 'room' || name === 'checkout' || name === 'booked') && a.getAttribute('data-page') === 'explore'); });
        var n = nav().filter(function (x) { return x[0] === name; })[0]; document.title = 'StayDesk - ' + (n ? n[2] : 'Hotel booking');
      });
    } else K.refresh();
  };
  SD.deskSearch = function () {
    var inp = K.input({type: 'search', placeholder: 'Type a guest, room or booking code', 'aria-label': 'Search'}), list = h('ul', {class: 'pal-list'});
    var m = K.modal('Quick search', h('div', null, inp, list)); m.el.classList.add('pal');
    inp.addEventListener('input', function () { A('search?q=' + encodeURIComponent(inp.value)).then(function (rows) { K.clear(list);
      if (!rows.length) list.appendChild(h('li', {class: 'none'}, inp.value.length < 2 ? 'Keep typing' : 'No match'));
      rows.forEach(function (r) { list.appendChild(h('li', {onclick: function () { m.close(); if (r.kind === 'guest') SD.go('guests'); else if (r.kind === 'room') SD.go('rooms'); else SD.openReservation(r.id); }}, K.icon(r.kind === 'guest' ? 'user' : r.kind === 'room' ? 'bed' : 'file', 16), r.label, h('small', null, r.hint))); }); }); });
  };
  K.theme();
  if (!K.openPalette) K.openPalette = function () {};
  if (SD.session()) SD.start(); else SD.showGate();
})();
