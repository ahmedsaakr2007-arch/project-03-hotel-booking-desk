/* StayDesk web app, part 1: shared helpers, sign-in and the guest side (explore, room, checkout, trips, saved, profile). */
(function () {
  'use strict';
  var h = K.h, A = K.api, $ = K.$;
  var SD = window.SD = {};
  var SKEY = 'sd_session', QKEY = 'sd_search';
  var ICO = {wifi: 'M2 9a15 15 0 0120 0M5 12.5a10 10 0 0114 0M8.5 16a5 5 0 017 0M12 19.5h.01', snow: 'M12 2v20M4.2 7l15.6 10M4.2 17L19.8 7M9 3.5l3 2.5 3-2.5M9 20.5l3-2.5 3 2.5',
    coffee: 'M4 8h13v6a5 5 0 01-5 5H9a5 5 0 01-5-5zM17 9h2a2 2 0 010 5h-2M7 3v2M11 3v2', tv: 'M3 6h18v12H3zM8 21h8', lock: 'M6 11h12v9H6zM8 11V8a4 4 0 018 0v3',
    tub: 'M3 12h18v3a4 4 0 01-4 4H7a4 4 0 01-4-4zM6 12V6a2 2 0 014 0M7 19l-1 2M17 19l1 2', pool: 'M3 17c2 0 2-1.5 4.5-1.5S10 17 12 17s2.5-1.5 4.5-1.5S19 17 21 17M7 14V5a2 2 0 014 0M15 14V5a2 2 0 014 0M7 8h8',
    wave: 'M2 8c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2M2 14c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2M2 20c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2',
    spa: 'M12 21c-5 0-8-3-8-8 5 0 8 3 8 8zM12 21c5 0 8-3 8-8-5 0-8 3-8 8zM12 13c-3-2-3-7 0-10 3 3 3 8 0 10z', hotel: 'M4 21V5l8-3 8 3v16M9 21v-5h6v5M8 9h2M14 9h2M8 13h2M14 13h2',
    grid: 'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z', broom: 'M14 3l7 7-5 3-5-5zM11 8L3 20l5-2 7-7', tag: 'M3 12V4h8l10 10-8 8z', sparkle: 'M12 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2z'};
  Object.keys(ICO).forEach(function (k) { K.registerIcon(k, ICO[k]); });
  var GUEST_NAV = [['explore', 'search', 'Explore'], ['trips', 'bed', 'My trips'], ['saved', 'heart', 'Saved'], ['profile', 'user', 'Profile'], ['settings', 'cog', 'Settings']];
  var DESK_NAV = [['grid', 'calendar', 'Reservation grid'], ['dashboard', 'grid', 'Dashboard'], ['newres', 'plus', 'New reservation'], ['reservations', 'list', 'Reservations'],
    ['rooms', 'bed', 'Rooms'], ['housekeeping', 'broom', 'Housekeeping'], ['guests', 'users', 'Guests'], ['rates', 'tag', 'Rates and promos'], ['reports', 'chart', 'Reports'], ['reviews', 'star', 'Reviews'], ['settings', 'cog', 'Settings']];
  SD.GUEST_NAV = GUEST_NAV; SD.DESK_NAV = DESK_NAV;

  SD.session = function () { try { return JSON.parse(localStorage.getItem(SKEY) || 'null'); } catch (e) { return null; } };
  SD.setSession = function (s) { if (s) localStorage.setItem(SKEY, JSON.stringify(s)); else localStorage.removeItem(SKEY); };
  SD.gid = function () { var s = SD.session(); return s && s.id; };
  SD.isDesk = function () { var s = SD.session(); return !!(s && s.role === 'desk'); };
  SD.go = function (p) { location.hash = '#/' + p; };
  SD.arg = function () { return (location.hash || '').replace(/^#\/?/, '').split('/')[1] || ''; };
  SD.load = function (path) { return A(path).catch(function (e) { K.fail(e); throw e; }); };
  SD.post = function (path, body, ok) { return A(path, body).then(function (r) { if (ok) K.toast(ok); K.refresh(); return r; }).catch(function (e) { K.fail(e); }); };
  /* A booking the visitor made is kept in this browser: the demo server keeps a
     database per instance, so a reservation can land on an instance that never
     saw it. SD.myReservations is the one read path that merges the two. */
  var BKEY = 'sd_bookings';
  SD.bookings = function () { try { return JSON.parse(localStorage.getItem(BKEY) || '[]'); } catch (e) { return []; } };
  SD.putBooking = function (b) {
    var all = SD.bookings().filter(function (x) { return x.id !== b.id; });
    all.unshift(b);
    try { localStorage.setItem(BKEY, JSON.stringify(all.slice(0, 30))); } catch (e) {}
    return b;
  };
  SD.patchBooking = function (id, patch) {
    var all = SD.bookings(), hit = null;
    all.forEach(function (x) { if (x.id === Number(id)) { Object.keys(patch).forEach(function (k) { x[k] = patch[k]; }); hit = x; } });
    if (hit) { try { localStorage.setItem(BKEY, JSON.stringify(all)); } catch (e) {} }
    return hit;
  };
  SD.findBooking = function (id) { var hit = null; SD.bookings().forEach(function (x) { if (x.id === Number(id)) hit = x; }); return hit; };
  SD.myReservations = function (rows) {
    var seen = {}, out = (rows || []).slice();
    out.forEach(function (t) { seen[t.id] = 1; });
    SD.bookings().forEach(function (b) { if (!seen[b.id]) out.push(b); });
    return out;
  };
  SD.title = function (t, sub, actions) { return h('div', {class: 'page-title'}, h('div', null, h('h2', null, t), sub ? h('p', null, sub) : null), actions ? h('div', {class: 'row'}, actions) : null); };
  SD.d = function (iso) { return K.date(iso.slice(0, 10), {month: 'short', day: 'numeric'}); };
  SD.dl = function (iso) { return K.date(iso.slice(0, 10), {weekday: 'short', month: 'short', day: 'numeric', year: 'numeric'}); };
  SD.status = function (s) { var l = {booked: 'Booked', checked_in: 'In house', checked_out: 'Checked out', cancelled: 'Cancelled'}; return h('span', {class: 'status ' + s}, l[s] || s); };
  SD.search = function () {
    var q = null; try { q = JSON.parse(localStorage.getItem(QKEY) || 'null'); } catch (e) { q = null; }
    if (!q || !q.ci || q.ci < K.today()) q = {ci: K.addDays(K.today(), 2), co: K.addDays(K.today(), 5), adults: 2, children: 0};
    return q;
  };
  SD.saveSearch = function (q) { localStorage.setItem(QKEY, JSON.stringify(q)); };
  function nights(q) { return Math.round((new Date(q.co) - new Date(q.ci)) / 86400000); }
  function qs(o) { return Object.keys(o).filter(function (k) { return o[k] !== '' && o[k] !== undefined && o[k] !== null && o[k] !== 0; }).map(function (k) { return k + '=' + encodeURIComponent(o[k]); }).join('&'); }
  function amenIcon(a) { return h('div', null, K.icon(a.icon, 18), a.name); }

  /* ------------------------------------------------------------ sign in */
  /* The front desk is a staff entrance, so it asks for the desk passcode. The
     demo prints the code on the same screen: it is a demo, not a security
     boundary, and pretending otherwise would be worse than saying so. */
  function deskGate(enter) {
    var pin = K.input({type: 'password', placeholder: 'Passcode', 'aria-label': 'Desk passcode', autocomplete: 'off'});
    var m = K.modal('Front desk', h('div', {class: 'stack'}, K.field('Passcode', pin),
      h('p', {class: 'muted'}, 'The demo passcode is 2468. The real system signs staff in with their own account.')),
      [h('button', {class: 'btn ghost', type: 'button', onclick: function () { m.close(); }}, 'Cancel'),
       h('button', {class: 'btn primary', type: 'button', onclick: function () {
         if (pin.value.trim() === '2468') { m.close(); enter({role: 'desk', id: 0, name: 'Front desk'}); }
         else K.toast('That passcode is not right', 'error');
       }}, 'Open the desk')]);
    setTimeout(function () { try { pin.focus(); } catch (e) {} }, 60);
  }
  SD.showGate = function () {
    $('#portal').hidden = true; var g = $('#gate'); g.hidden = false; K.clear(g);
    var mode = 'login', form = h('div', {class: 'stack'}), tabs = h('div', {class: 'tabs'});
    function enter(s) { SD.setSession(s); g.hidden = true; location.hash = s.role === 'desk' ? '#/grid' : '#/explore'; SD.start(); }
    function tabBtn(id, label) { return h('button', {type: 'button', class: mode === id ? 'on' : '', onclick: function () { mode = id; draw(); }}, label); }
    function draw() {
      K.clear(tabs); tabs.appendChild(tabBtn('login', 'Login')); tabs.appendChild(tabBtn('signup', 'Sign up')); K.clear(form);
      var email = K.input({type: 'email', placeholder: 'name@example.com', 'aria-label': 'Email address'});
      if (mode === 'login') {
        var chips = h('div', {class: 'demo'});
        function login() { A('login', {email: email.value}).then(function (u) { enter({role: 'guest', id: u.id, name: u.name}); }).catch(K.fail); }
        email.addEventListener('keydown', function (e) { if (e.key === 'Enter') login(); });
        A('guests').then(function (all) { all.slice(0, 5).forEach(function (u) { chips.appendChild(h('button', {type: 'button', onclick: function () { enter({role: 'guest', id: u.id, name: u.name}); }}, u.name)); }); });
        form.appendChild(K.field('Email address', email)); form.appendChild(h('button', {class: 'btn login', type: 'button', onclick: login}, 'LOGIN'));
        form.appendChild(h('div', null, h('p', {class: 'muted', style: {marginBottom: '8px'}}, 'Try a demo guest'), chips));
      } else {
        var name = K.input({type: 'text'}), phone = K.input({type: 'tel'}), idn = K.input({type: 'text'}), ctry = K.input({type: 'text', value: 'Egypt'});
        form.appendChild(h('div', {class: 'form-grid'}, K.field('Full name', name), K.field('Email address', email), K.field('Phone', phone), K.field('ID or passport number', idn), K.field('Country', ctry)));
        form.appendChild(h('button', {class: 'btn login', type: 'button', onclick: function () {
          A('register', {name: name.value, email: email.value, phone: phone.value, id_number: idn.value, country: ctry.value}).then(function (u) { K.toast('Welcome to StayDesk'); enter({role: 'guest', id: u.id, name: u.name}); }).catch(K.fail); }}, 'CREATE ACCOUNT'));
      }
    }
    draw();
    var shots = h('div', {class: 'shots'}, Scene.card('sea', 0), Scene.card('pool', 3));
    g.appendChild(h('section', {class: 'gate-art'}, h('i', {class: 'blob a'}), h('i', {class: 'blob b'}), shots, h('h1', null, 'Find your next stay'),
      h('p', null, 'Rooms with real prices for your dates, secure booking and points on every stay.'),
      h('div', {class: 'perks'}, h('span', null, 'Best price for your dates'), h('span', null, 'Free cancellation 48h before'), h('span', null, 'Loyalty points'))));
    g.appendChild(h('section', {class: 'gate-form'}, h('div', {class: 'gate-tools'}, K.langPicker(), K.themeButton()),
      h('span', {class: 'brandmark'}, h('i', null, K.icon('hotel', 22)), 'StayDesk'), h('h2', null, 'Welcome'), h('p', {class: 'sub'}, 'Sign in to book rooms and manage your trips.'), tabs, form,
      h('div', {class: 'desk-link'}, h('div', null, h('b', null, 'Hotel staff?'), h('small', null, 'Open the front desk: arrivals, grid, housekeeping')),
        h('button', {class: 'btn soft', type: 'button', onclick: function () { deskGate(enter); }}, 'Open front desk'))));
  };

  /* ------------------------------------------------------------ explore */
  function searchBar(q, onGo) {
    var ci = K.input({type: 'date', value: q.ci, 'aria-label': 'Check-in'}), co = K.input({type: 'date', value: q.co, 'aria-label': 'Check-out'});
    var ad = K.select([1, 2, 3, 4, 5, 6].map(function (n) { return [n, n + (n === 1 ? ' adult' : ' adults')]; }), q.adults);
    var ch = K.select([0, 1, 2, 3].map(function (n) { return [n, n + (n === 1 ? ' child' : ' children')]; }), q.children);
    function f(label, el) { return h('div', {class: 'cell-f'}, h('label', null, label), el); }
    return h('div', {class: 'searchbar'}, f('Check-in', ci), f('Check-out', co), f('Adults', ad), f('Children', ch),
      h('button', {class: 'btn primary', type: 'button', onclick: function () { onGo({ci: ci.value, co: co.value, adults: +ad.value, children: +ch.value}); }}, K.icon('search', 18), 'Search'));
  }
  function roomRow(r, q) {
    var ph = Scene.card(r.theme, r.id);
    ph.appendChild(h('button', {class: 'heart' + (r.favorite ? ' on' : ''), type: 'button', 'aria-label': 'Save room', onclick: function (e) { e.stopPropagation(); SD.post('favorite', {gid: SD.gid(), room_id: r.id}, r.favorite ? 'Removed from saved' : 'Saved'); }}, K.icon('heart', 18)));
    ph.appendChild(h('span', {class: 'badge-f ' + (r.available ? 'ok' : 'no')}, r.available ? 'Free for your dates' : 'Not available'));
    return h('article', {class: 'res'}, ph, h('div', {class: 'info'}, h('div', {class: 'tags'}, h('span', {class: 'tag b'}, r.type), h('span', {class: 'tag'}, r.view + ' view'), h('span', {class: 'tag'}, 'Floor ' + r.floor)),
      h('h3', null, h('a', {onclick: function () { SD.go('room/' + r.id); }}, r.title)),
      h('p', {class: 'muted'}, r.beds + ' - ' + r.size_m2 + ' m2 - sleeps ' + r.capacity),
      h('div', {class: 'tags'}, r.amenities.slice(0, 5).map(function (a) { return h('span', {class: 'tag'}, K.icon(a.icon, 13), a.name); })),
      r.reviews ? h('div', {class: 'rate'}, h('b', null, r.rating.toFixed(1)), h('span', null, r.reviews + ' reviews')) : h('span', {class: 'muted'}, 'No reviews yet')),
      h('div', {class: 'side-r'}, h('div', {class: 'price'}, r.total ? h('small', null, r.nights + ' nights') : null, h('b', null, K.money(r.total || r.price)), h('small', null, r.total ? 'total, taxes included' : 'per night')),
        h('button', {class: 'btn primary', type: 'button', onclick: function () { SD.go('room/' + r.id); }}, 'View room')));
  }
  function pageExplore(root) {
    var q = SD.search(), f = {type: '', max: 0, q: '', sort: 'recommended', amenity: 0, free: true};
    var list = h('div'), count = h('span', {class: 'muted'});
    function run() {
      SD.saveSearch(q); K.loading(list);
      A('explore?' + qs({gid: SD.gid(), ci: q.ci, co: q.co, type: f.type, guests: q.adults + q.children, max: f.max, q: f.q, sort: f.sort, amenity: f.amenity, free: f.free ? 1 : ''})).then(function (d) {
        K.clear(list); count.textContent = d.count + ' rooms found - ' + nights(q) + ' nights';
        if (!d.rooms.length) list.appendChild(h('p', {class: 'empty'}, 'No room matches. Try other dates or fewer filters.'));
        d.rooms.forEach(function (r) { list.appendChild(roomRow(r, q)); });
      }).catch(function (e) { K.clear(list); list.appendChild(h('p', {class: 'note-red'}, e.message)); });
    }
    var type = K.select([['', 'Any type'], ['Single', 'Single'], ['Double', 'Double'], ['Suite', 'Suite']], '');
    type.addEventListener('change', function () { f.type = type.value; run(); });
    var price = h('input', {type: 'range', min: 0, max: 200, step: 10, value: 0, 'aria-label': 'Maximum price'}), pl = h('small', {class: 'muted'}, 'Any price');
    price.addEventListener('input', function () { f.max = +price.value; pl.textContent = f.max ? 'Up to ' + K.money(f.max) + ' per night' : 'Any price'; });
    price.addEventListener('change', run);
    var sort = K.select([['recommended', 'Recommended'], ['price_low', 'Price, low to high'], ['price_high', 'Price, high to low'], ['rating', 'Guest rating'], ['size', 'Room size']], 'recommended');
    sort.addEventListener('change', function () { f.sort = sort.value; run(); });
    var txt = K.input({type: 'search', placeholder: 'Sea, pool, suite...', 'aria-label': 'Search rooms'}); txt.addEventListener('change', function () { f.q = txt.value; run(); });
    var free = h('input', {type: 'checkbox', checked: true}); free.addEventListener('change', function () { f.free = free.checked; run(); });
    var amen = h('div', {class: 'group'});
    A('explore?' + qs({gid: SD.gid()})).then(function (d) { d.amenities.slice(0, 8).forEach(function (a) { var c = h('input', {type: 'checkbox'}); c.addEventListener('change', function () { f.amenity = c.checked ? a.id : 0; K.$$('input', amen).forEach(function (x) { if (x !== c) x.checked = false; }); run(); }); amen.appendChild(h('label', {class: 'check'}, c, a.name)); }); });
    var me = SD.session();
    root.appendChild(h('div', {class: 'hero-line'}, h('div', null, h('h2', null, 'Hi ' + me.name.split(' ')[0] + ', where to next?'), h('p', {class: 'muted'}, 'Pick dates and see real prices, seasons and your loyalty discount.'))));
    root.appendChild(searchBar(q, function (n) { q = n; run(); }));
    root.appendChild(h('div', {class: 'hero-line'}, h('h2', null, 'Rooms'), count));
    root.appendChild(h('div', {class: 'ex'}, h('aside', {class: 'filters card'}, h('div', {class: 'group'}, h('h4', null, 'Sort by'), sort), h('div', {class: 'group'}, h('h4', null, 'Search'), txt),
      h('div', {class: 'group'}, h('h4', null, 'Room type'), type), h('div', {class: 'group'}, h('h4', null, 'Price per night'), price, pl),
      h('div', {class: 'group'}, h('h4', null, 'Amenities'), amen), h('label', {class: 'check'}, free, 'Only rooms free for my dates')), list));
    run();
  }

  /* ------------------------------------------------------------ room page */
  function pageRoom(root) {
    var id = SD.arg(), q = SD.search();
    SD.load('room?' + qs({id: id, gid: SD.gid(), ci: q.ci, co: q.co})).then(function (d) {
      var r = d.room, box = h('div', {class: 'stack'}), ci = K.input({type: 'date', value: q.ci}), co = K.input({type: 'date', value: q.co});
      var ad = K.select([1, 2, 3, 4, 5, 6].map(function (n) { return [n, String(n)]; }), q.adults), ch = K.select([0, 1, 2, 3].map(function (n) { return [n, String(n)]; }), q.children);
      var promo = K.input({type: 'text', placeholder: 'Promo code', 'aria-label': 'Promo code'}), quoteBox = h('div'), cal = h('div'), go = K.btn('Book now', 'primary', function () {
        q = {ci: ci.value, co: co.value, adults: +ad.value, children: +ch.value}; SD.saveSearch(q); sessionStorage.setItem('sd_promo', promo.value.trim());
        sessionStorage.setItem('sd_plan', planSel.value);
        var chosen = plans.filter(function (x) { return String(x.id) === String(planSel.value); })[0];
        sessionStorage.setItem('sd_plan_name', chosen ? (chosen.name + ' ' + (chosen.includes || '')) : '');
        SD.go('checkout/' + r.id); });
      var plans = [], planSel = K.select([['', 'Room only']], ''), planNote = h('p', {class: 'muted', style: {marginTop: '4px'}}, 'The room and taxes.');
      A('rates').then(function (z) {
        plans = z.plans || [];
        plans.forEach(function (p) { planSel.appendChild(h('option', {value: p.id}, p.name + (p.per_night ? ' (+' + K.money(p.per_night) + ' a night)' : ''))); });
      });
      planSel.addEventListener('change', function () {
        var p = plans.filter(function (x) { return String(x.id) === planSel.value; })[0];
        planNote.textContent = p ? p.includes : 'The room and taxes.'; quote();
      });
      function quote() {
        K.clear(quoteBox);
        A('quote', {room_id: r.id, check_in: ci.value, check_out: co.value, promo: promo.value.trim(), guest_id: SD.gid(), adults: +ad.value, children: +ch.value, plan_id: planSel.value}).then(function (z) {
          go.disabled = !r.available && r.status !== 'available';
          z.per_night.length < 8 && z.per_night.forEach(function (n) { quoteBox.appendChild(h('div', {class: 'sum-line'}, h('span', null, SD.d(n.day) + (n.tags.length ? ' - ' + n.tags.join(', ') : '')), h('span', null, K.money(n.price)))); });
          if (z.per_night.length >= 8) quoteBox.appendChild(h('div', {class: 'sum-line'}, h('span', null, z.nights + ' nights'), h('span', null, K.money(z.subtotal))));
          if (z.long_stay) quoteBox.appendChild(h('div', {class: 'sum-line off'}, h('span', null, 'Long stay discount'), h('span', null, '-' + K.money(z.long_stay))));
          if (z.tier_off) quoteBox.appendChild(h('div', {class: 'sum-line off'}, h('span', null, z.tier + ' member discount'), h('span', null, '-' + K.money(z.tier_off))));
          if (z.promo_off) quoteBox.appendChild(h('div', {class: 'sum-line off'}, h('span', null, 'Promo ' + z.promo), h('span', null, '-' + K.money(z.promo_off))));
          if (z.plan) quoteBox.appendChild(h('div', {class: 'sum-line'}, h('span', null, 'Rate plan: ' + z.plan.name), h('span', null, K.money(z.plan_total))));
          quoteBox.appendChild(h('div', {class: 'sum-line total'}, h('span', null, 'Total'), h('span', null, K.money(z.grand))));
        }).catch(function (e) { quoteBox.appendChild(h('p', {class: 'note-red'}, e.message)); go.disabled = true; });
      }
      [ci, co, ad, ch].forEach(function (x) { x.addEventListener('change', quote); }); promo.addEventListener('change', quote);
      function drawCal(month) {
        A('room/prices?id=' + r.id + '&month=' + month).then(function (days) {
          K.clear(cal); var first = new Date(month + '-01T00:00:00').getDay(), head = h('div', {class: 'row between', style: {marginBottom: '8px'}},
            h('b', null, K.date(month + '-01', {month: 'long', year: 'numeric'})), h('div', null, h('button', {class: 'icon-btn', 'aria-label': 'Previous month', onclick: function () { drawCal(K.iso(new Date(new Date(month + '-01T00:00:00').setMonth(new Date(month + '-01T00:00:00').getMonth() - 1))).slice(0, 7)); }}, K.icon('chevl', 16)),
              h('button', {class: 'icon-btn', 'aria-label': 'Next month', onclick: function () { drawCal(K.iso(new Date(new Date(month + '-01T00:00:00').setMonth(new Date(month + '-01T00:00:00').getMonth() + 1))).slice(0, 7)); }}, K.icon('chevr', 16))));
          var g = h('div', {class: 'minical'}); ['S', 'M', 'T', 'W', 'T', 'F', 'S'].forEach(function (x) { g.appendChild(h('span', {class: 'dow'}, x)); });
          for (var i = 0; i < first; i++) g.appendChild(h('span'));
          days.forEach(function (dd) { var inr = dd.day >= ci.value && dd.day < co.value; g.appendChild(h('div', {class: 'd' + (dd.busy ? ' busy' : '') + (inr ? ' in' : ''), title: dd.season || ''}, h('b', null, +dd.day.slice(8)), '$' + dd.price)); });
          cal.appendChild(head); cal.appendChild(g);
        });
      }
      var ph = Scene.card(r.theme, r.id), gal = h('div', {class: 'gallery'}, ph, Scene.card(r.theme, r.id + 1), Scene.card(r.theme, r.id + 2), Scene.card(r.theme, r.id + 3), Scene.card(r.theme, r.id + 4));
      var dist = Object.keys(d.distribution).reverse().map(function (k) { var mx = Math.max.apply(null, Object.keys(d.distribution).map(function (x) { return d.distribution[x]; })) || 1; return h('div', null, h('span', null, k), h('div', {class: 'progress'}, h('i', {style: {width: d.distribution[k] / mx * 100 + '%'}})), h('span', null, d.distribution[k])); });
      root.appendChild(h('div', {class: 'crumbs'}, h('a', {onclick: function () { SD.go('explore'); }}, 'Explore'), '/', r.type, '/', r.title));
      root.appendChild(gal);
      root.appendChild(h('div', {class: 'detail'}, h('div', {class: 'stack'},
        h('div', null, h('div', {class: 'tags', style: {marginBottom: '8px'}}, h('span', {class: 'tag b'}, r.type), h('span', {class: 'tag'}, r.view + ' view'), h('span', {class: 'tag g'}, 'Free cancellation 48h before')), h('h1', null, r.title),
          h('p', {class: 'muted', style: {marginTop: '6px'}}, 'Room ' + r.number + ' - floor ' + r.floor + ' - ' + r.beds + ' - ' + r.size_m2 + ' m2 - sleeps ' + r.capacity)),
        K.card('About this room', h('p', null, r.description)), K.card('Amenities', h('div', {class: 'amen'}, r.amenities.map(amenIcon))),
        K.card('Prices by night', h('div', null, h('p', {class: 'muted', style: {marginBottom: '10px'}}, 'Weekend nights cost 20% more. Crossed out days are taken.'), cal)),
        K.card('Guest reviews', h('div', null, r.reviews ? h('div', {class: 'score-box'}, h('div', {class: 'big'}, r.rating.toFixed(1)), h('div', {class: 'bars-r'}, dist)) : h('p', {class: 'empty'}, 'No reviews yet'),
          d.reviews.map(function (v) { return h('div', {class: 'review'}, K.avatar(v.guest_name, 38), h('div', null, h('b', null, v.guest_name + ' - ' + v.rating + '/10'), h('small', null, ' ' + v.country), h('p', null, v.comment))); })))),
        h('aside', {class: 'book-box'}, K.card(null, h('div', {class: 'stack'}, h('div', {class: 'row between'}, h('div', {class: 'price'}, h('b', null, K.money(r.price)), h('small', null, 'per night')), r.reviews ? h('div', {class: 'rate'}, h('b', null, r.rating.toFixed(1))) : null),
          h('div', {class: 'form-grid'}, K.field('Check-in', ci), K.field('Check-out', co), K.field('Adults', ad), K.field('Children', ch)),
          K.field('Rate plan', h('div', null, planSel, planNote)), K.field('Promo code', promo, 'Try WELCOME10'), quoteBox, go,
          h('button', {class: 'btn ghost', type: 'button', onclick: function () { SD.post('favorite', {gid: SD.gid(), room_id: r.id}, r.favorite ? 'Removed from saved' : 'Saved'); }}, K.icon('heart', 16), r.favorite ? 'Saved' : 'Save for later'))))));
      quote(); drawCal(ci.value.slice(0, 7));
    });
  }

  /* ------------------------------------------------------------ checkout */
  function pageCheckout(root) {
    var id = SD.arg(), q = SD.search(), pick = {}, method = 'card', promo = sessionStorage.getItem('sd_promo') || '',
      planId = sessionStorage.getItem('sd_plan') || '';
    SD.load('room?' + qs({id: id, gid: SD.gid(), ci: q.ci, co: q.co})).then(function (d) {
      var r = d.room, sumBox = h('div'), notes = h('textarea', {placeholder: 'Late arrival, quiet room, baby cot...', 'aria-label': 'Special requests'}), payBox = h('div', {class: 'pay-opts'}), exBox = h('div', {class: 'list'});
      var pc = K.input({type: 'text', value: promo, placeholder: 'Promo code'});
      function items() { return Object.keys(pick).map(function (k) { return {id: +k, quantity: 1}; }); }
      function sum() {
        K.clear(sumBox);
        A('quote', {room_id: r.id, check_in: q.ci, check_out: q.co, promo: pc.value.trim(), guest_id: SD.gid(), extras: items(), adults: q.adults, children: q.children, plan_id: planId}).then(function (z) {
          sumBox.appendChild(h('div', {class: 'sum-line'}, h('span', null, 'Room charges, ' + z.nights + ' nights'), h('span', null, K.money(z.subtotal))));
          [['Long stay discount', z.long_stay], [z.tier + ' member discount', z.tier_off], ['Promo ' + z.promo, z.promo_off]].forEach(function (x) { if (x[1]) sumBox.appendChild(h('div', {class: 'sum-line off'}, h('span', null, x[0]), h('span', null, '-' + K.money(x[1])))); });
          z.extras.forEach(function (x) { sumBox.appendChild(h('div', {class: 'sum-line'}, h('span', null, x.name), h('span', null, K.money(x.amount)))); });
          if (z.plan) sumBox.appendChild(h('div', {class: 'sum-line'}, h('span', null, 'Rate plan: ' + z.plan.name), h('span', null, K.money(z.plan_total))));
          sumBox.appendChild(h('div', {class: 'sum-line total'}, h('span', null, 'Total'), h('span', null, K.money(z.grand))));
          sumBox.appendChild(h('div', {class: 'sum-line'}, h('span', null, 'Pay now (20% deposit)'), h('b', null, K.money(z.deposit))));
        }).catch(function (e) { sumBox.appendChild(h('p', {class: 'note-red'}, e.message)); });
      }
      pc.addEventListener('change', sum);
      /* A rate plan that already includes breakfast must not offer breakfast
         again as an add-on: a guest cannot be charged for it twice. */
      var planIncludes = function () {
        var p = (d.plans || []).filter(function (x) { return String(x.id) === String(planId); })[0];
        if (p) return String(p.name + ' ' + (p.includes || '')).toLowerCase();
        return String(sessionStorage.getItem('sd_plan_name') || '').toLowerCase();
      };
      d.extras.forEach(function (x) {
        if (/breakfast/i.test(x.name) && /breakfast/.test(planIncludes())) return;
        var row = h('div', {class: 'extra-row'}, K.icon(x.icon, 20), h('div', {class: 'grow'}, h('b', null, x.name), h('small', null, K.money(x.price) + ' per ' + x.per)),
        K.btn('Add', 'ghost sm', function () { if (pick[x.id]) delete pick[x.id]; else pick[x.id] = 1; row.classList.toggle('on', !!pick[x.id]); this.textContent = pick[x.id] ? 'Added' : 'Add'; sum(); })); exBox.appendChild(row); });
      [['card', 'Card', 'wallet'], ['cash', 'Cash at desk', 'dollar'], ['transfer', 'Bank transfer', 'globe']].forEach(function (m) { var b = h('button', {type: 'button', class: 'pay-opt' + (m[0] === method ? ' on' : ''), onclick: function () { method = m[0]; K.$$('.pay-opt', payBox).forEach(function (x) { x.classList.remove('on'); }); b.classList.add('on'); }}, K.icon(m[2], 20), m[1]); payBox.appendChild(b); });
      root.appendChild(h('div', {class: 'steps'}, h('span', {class: 'done'}, h('i', null, '1'), 'Choose room'), h('hr'), h('span', {class: 'on'}, h('i', null, '2'), 'Your details'), h('hr'), h('span', null, h('i', null, '3'), 'Confirmation')));
      var me = SD.session();
      root.appendChild(h('div', {class: 'detail'}, h('div', {class: 'stack'},
        K.card('Guest', h('div', {class: 'row'}, K.avatar(me.name, 44), h('div', null, h('b', null, me.name), h('p', {class: 'muted'}, q.adults + ' adults, ' + q.children + ' children - ' + SD.dl(q.ci) + ' to ' + SD.dl(q.co))))),
        K.card('Make your stay better', exBox), K.card('Special requests', notes), K.card('Pay the deposit with', payBox)),
        h('aside', {class: 'book-box'}, K.card(null, h('div', {class: 'stack'}, Scene.card(r.theme, r.id), h('div', null, h('h3', null, r.title), h('p', {class: 'muted'}, r.beds + ' - ' + r.size_m2 + ' m2')), K.field('Promo code', pc), sumBox,
          K.btn('Confirm booking', 'primary', function () {
            A('book', {room_id: r.id, guest_id: SD.gid(), check_in: q.ci, check_out: q.co, adults: q.adults, children: q.children, promo: pc.value.trim(), extras: items(), method: method, requests: notes.value, plan_id: planId})
              .then(function (res) { SD.putBooking(res); sessionStorage.removeItem('sd_promo'); sessionStorage.removeItem('sd_plan'); sessionStorage.removeItem('sd_plan_name'); SD.go('booked/' + res.id); }).catch(K.fail); }, 'check'), h('p', {class: 'muted'}, 'This booking is not real: no room will be held.'), h('p', {class: 'muted'}, 'Free cancellation until 48 hours before check-in.'))))));
      sum();
    });
  }

  function ticket(res, extra) {
    return h('div', {class: 'ticket'}, Scene.card(res.theme, res.room_id), h('div', {class: 'body'}, h('div', {class: 'row between'}, h('h3', null, res.room_title || ('Room ' + res.room_number)), SD.status(res.status)),
      h('div', {class: 'kv'}, h('div', null, h('small', null, 'Check-in'), h('b', null, SD.dl(res.check_in))), h('div', null, h('small', null, 'Check-out'), h('b', null, SD.dl(res.check_out))), h('div', null, h('small', null, 'Guests'), h('b', null, res.adults + ' + ' + res.children)),
        h('div', null, h('small', null, 'Room'), h('b', null, res.room_number + ' - floor ' + res.floor)), h('div', null, h('small', null, 'Total'), h('b', null, K.money(res.grand))), h('div', null, h('small', null, 'Paid'), h('b', null, K.money(res.paid))),
        h('div', null, h('small', null, 'Balance'), h('b', null, K.money(res.balance))), h('div', null, h('small', null, 'Rate plan'), h('b', null, res.plan_name || 'Room only')),
        res.code ? h('div', null, h('small', null, 'Booking code'), h('b', null, res.code)) : null),
        res.plan_name && res.plan_includes ? h('p', {class: 'muted', style: {marginTop: '6px'}}, res.plan_includes) : null, extra));
  }
  function pageBooked(root) {
    var rid = SD.arg();
    /* A() rather than SD.load(): the fallback below is the answer, so the
       failure must not raise its own error toast over the booking we can show. */
    A('reservation?id=' + rid).catch(function () {
      var s2 = SD.findBooking(rid);
      if (!s2) throw new Error('That booking is not on the demo server any more, and this browser has no copy of it.');
      return s2;
    }).then(function (res) {
      root.appendChild(h('div', {class: 'steps'}, h('span', {class: 'done'}, h('i', null, '1'), 'Choose room'), h('hr'), h('span', {class: 'done'}, h('i', null, '2'), 'Your details'), h('hr'), h('span', {class: 'on'}, h('i', null, '3'), 'Confirmation')));
      root.appendChild(h('div', {class: 'confirm'}, h('div', {class: 'tick'}, K.icon('check', 44)), h('h2', null, 'Your booking is now confirmed!'), h('p', {class: 'muted'}, 'Booking code '), h('span', {class: 'codebox'}, res.code),
        h('p', {class: 'muted'}, 'In this demo the booking is kept in this browser, so it is still here after a reload. The real system holds the room and emails the confirmation.')));
      root.appendChild(h('div', {style: {maxWidth: '860px', margin: '22px auto'}, class: 'stack'}, ticket(res), K.card('Your trip starts ' + SD.dl(res.check_in), h('div', {class: 'list'}, h('div', {class: 'item'}, K.icon('clock', 18), 'Check-in from 3 PM'), h('div', {class: 'item'}, K.icon('clock', 18), 'Check-out until 11 AM'),
        res.extras.map(function (x) { return h('div', {class: 'item'}, K.icon(x.icon, 18), x.name + ' x' + x.quantity); }))),
        h('div', {class: 'row'}, K.btn('See my trips', 'primary', function () { SD.go('trips'); }), K.btn('Print', 'ghost', function () { window.print(); }, 'printer'), K.btn('Keep exploring', 'ghost', function () { SD.go('explore'); }))));
    });
  }

  /* ------------------------------------------------------------ trips, saved, profile */
  function tripCard(t) {
    var acts = h('div', {class: 'row'});
    if (t.status === 'booked') acts.appendChild(K.btn('Cancel booking', 'ghost sm', function () { K.confirm('Cancel this booking?', 'Free before 48 hours of check-in, otherwise one night is charged.', 'Cancel booking', function () {
      A('cancel', {id: t.id}).then(function (z) { SD.patchBooking(t.id, {status: 'cancelled'}); K.toast(z.message); K.refresh(); })
        .catch(function () {
          var s3 = SD.patchBooking(t.id, {status: 'cancelled'});
          if (s3) { K.toast('Cancelled in this browser: the demo server never had this booking'); K.refresh(); }
          else K.toast('That booking is not on the demo server any more', 'error');
        });
    }, true); }, 'x'));
    if (t.status === 'checked_out' && !t.review) acts.appendChild(K.btn('Rate your stay', 'primary sm', function () { reviewModal(t); }, 'star'));
    if (t.review) acts.appendChild(K.badge('You rated it ' + t.review.rating + '/10', 'ok'));
    acts.appendChild(K.btn('Details', 'soft sm', function () { SD.go('booked/' + t.id); }));
    return ticket(t, acts);
  }
  function reviewModal(t) {
    var val = 8, box = h('div', {class: 'stars'}), cm = h('textarea', {placeholder: 'What did you like?', 'aria-label': 'Comment'});
    function draw() { K.clear(box); for (var i = 1; i <= 10; i++) (function (n) { box.appendChild(h('button', {type: 'button', class: n <= val ? 'on' : '', onclick: function () { val = n; draw(); }}, n)); })(i); } draw();
    var m = K.modal('Rate your stay', h('div', {class: 'stack'}, box, K.field('Comment', cm)), [K.btn('Cancel', 'ghost', function () { m.close(); }), K.btn('Send review', 'primary', function () { A('review', {id: t.id, rating: val, comment: cm.value}).then(function () { m.close(); K.toast('Thanks! You earned 25 points'); K.refresh(); }).catch(K.fail); })]);
  }
  function pageTrips(root) {
    root.appendChild(SD.title('My trips', 'Upcoming, past and cancelled bookings'));
    var tabs = h('div', {class: 'chips', style: {marginBottom: '16px'}}), list = h('div', {class: 'stack'}), cur = 'up';
    SD.load('profile?gid=' + SD.gid()).then(function (p) {
      var sets = {up: ['Upcoming', function (t) { return t.status === 'booked' || t.status === 'checked_in'; }], past: ['Past', function (t) { return t.status === 'checked_out'; }], gone: ['Cancelled', function (t) { return t.status === 'cancelled'; }]};
      function draw() { K.clear(tabs); K.clear(list); Object.keys(sets).forEach(function (k) { tabs.appendChild(h('button', {type: 'button', class: 'chip' + (k === cur ? ' on' : ''), onclick: function () { cur = k; draw(); }}, sets[k][0])); });
        var rows = SD.myReservations(p.trips).filter(sets[cur][1]); if (!rows.length) list.appendChild(h('p', {class: 'empty'}, 'Nothing here yet')); rows.forEach(function (t) { list.appendChild(tripCard(t)); }); }
      draw(); root.appendChild(tabs); root.appendChild(list);
      if (SD.bookings().length) root.appendChild(h('p', {class: 'muted'}, 'Bookings made in this browser stay here even when the demo server has forgotten them: it keeps its database per instance.'));
    });
  }
  function pageSaved(root) {
    root.appendChild(SD.title('Saved rooms', 'Rooms you liked, with prices for your dates'));
    var q = SD.search(), list = h('div'); root.appendChild(list);
    SD.load('saved?gid=' + SD.gid()).then(function (rows) { if (!rows.length) list.appendChild(h('p', {class: 'empty'}, 'Tap the heart on a room to save it')); rows.forEach(function (r) { list.appendChild(roomRow(r, q)); }); });
  }
  function pageProfile(root) {
    SD.load('profile?gid=' + SD.gid()).then(function (p) {
      var t = p.tier, g = p.guest, pct = t.next ? Math.min(100, Math.round(g.points / (g.points + t.to_next) * 100)) : 100;
      root.appendChild(SD.title('Profile', g.email + ' - ' + g.country));
      root.appendChild(h('div', {class: 'grid cols-2'}, h('div', {class: 'tier ' + t.name}, h('small', null, 'Loyalty member'), h('h3', null, t.name), h('div', {class: 'row between'}, h('b', {style: {fontSize: '30px'}}, K.num(g.points) + ' pts'), h('span', null, t.percent + '% off every stay')),
        h('div', {class: 'bar'}, h('i', {style: {width: pct + '%'}})), h('small', null, t.next ? t.to_next + ' points to ' + t.next : 'Top level reached')),
        h('div', {class: 'grid cols-2'}, K.stat('bed', 'Nights stayed', String(p.nights), '', 'var(--t-blue)'), K.stat('wallet', 'Spent', K.money(p.spent), '', 'var(--t-green)'), K.stat('star', 'Reviews written', String(p.reviews.length), '', 'var(--t-amber)'), K.stat('heart', 'Saved rooms', String(p.favorites.length), '', 'var(--t-rose)'))));
      root.appendChild(h('div', {style: {marginTop: '18px'}}, K.card('Points and levels', h('p', {class: 'muted'}, 'You earn 1 point for each dollar of a finished stay and 25 points for a review. Gold gives 5% off from 500 points, Platinum 10% off from 1500 points.'))));
    });
  }
  SD.GUEST = {explore: pageExplore, room: pageRoom, checkout: pageCheckout, booked: pageBooked, trips: pageTrips, saved: pageSaved, profile: pageProfile};
  SD.searchBar = searchBar; SD.ticket = ticket;
})();
