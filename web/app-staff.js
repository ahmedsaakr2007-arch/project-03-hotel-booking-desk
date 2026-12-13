/* StayDesk web app, part 2: the front-desk pages (dashboard, reservation grid, new reservation, reservations, rooms, housekeeping, guests, rates, reports, reviews). */
(function () {
  'use strict';
  var h = K.h, A = K.api, T = SD.title, load = SD.load;
  var COL = ['#0e7c86', '#4338ca', '#b45309', '#15803d', '#be185d', '#1d4ed8'];
  function tile(cls, icon, v, label) { return h('div', {class: 'tile ' + cls}, h('span', {class: 'ti'}, K.icon(icon, 24)), h('div', null, h('b', null, v), h('small', null, label))); }
  function money(n) { return K.money(n); }

  /* ---- reservation window (used from every page) */
  SD.openReservation = function (id) {
    A('reservation?id=' + id).then(function (r) {
      var body = h('div', {class: 'stack'});
      function act(label, cls, path, body2, ok, icon) { return K.btn(label, cls, function () { A(path, body2).then(function () { m.close(); K.toast(ok); K.refresh(); }).catch(K.fail); }, icon); }
      var amt = K.input({type: 'number', min: 0, step: '0.01', value: r.balance > 0 ? r.balance : ''}), meth = K.select([['cash', 'Cash'], ['card', 'Card'], ['transfer', 'Transfer']], 'cash');
      var ex = K.select([['', 'Add an extra service']], ''), live = r.status === 'booked' || r.status === 'checked_in';
      A('rates').then(function (z) { z.extras.forEach(function (x) { ex.appendChild(h('option', {value: x.id}, x.name + ' - ' + money(x.price))); }); });
      ex.addEventListener('change', function () { if (ex.value) A('extra', {id: r.id, extra_id: +ex.value, quantity: 1}).then(function () { m.close(); K.toast('Extra added to the bill'); SD.openReservation(id); K.refresh(); }).catch(K.fail); });
      body.appendChild(h('div', {class: 'row between'}, h('div', null, h('b', null, r.guest_name), h('p', {class: 'muted'}, r.guest_email + ' - ' + r.guest_phone)), SD.status(r.status)));
      body.appendChild(h('div', {class: 'kv'}, h('div', null, h('small', null, 'Code'), h('b', null, r.code)), h('div', null, h('small', null, 'Room'), h('b', null, r.room_number + ' (' + r.room_type + ')')), h('div', null, h('small', null, 'Stay'), h('b', null, SD.d(r.check_in) + ' - ' + SD.d(r.check_out) + ', ' + r.nights + 'n')),
        h('div', null, h('small', null, 'Guests'), h('b', null, r.adults + ' + ' + r.children)), h('div', null, h('small', null, 'Plan'), h('b', null, r.plan_name || 'Room only')),
        h('div', null, h('small', null, 'Source'), h('b', null, r.source)), h('div', null, h('small', null, 'Promo'), h('b', null, r.promo_code || '-'))));
      if (r.plan_includes) body.appendChild(h('p', {class: 'muted'}, r.plan_includes));
      if (r.requests) body.appendChild(h('p', {class: 'muted'}, 'Request: ' + r.requests));
      body.appendChild(h('div', {class: 'list'}, h('div', {class: 'sum-line'}, h('span', null, 'Room'), h('span', null, money(r.total))),
        r.plan_name ? h('div', {class: 'sum-line'}, h('span', null, 'Rate plan: ' + r.plan_name), h('span', null, money(r.plan_total))) : null,
        r.extras.map(function (x) { return h('div', {class: 'sum-line'}, h('span', null, x.name + ' x' + x.quantity), h('span', null, money(x.amount))); }),
        h('div', {class: 'sum-line total'}, h('span', null, 'Total'), h('span', null, money(r.grand))), r.payments.map(function (p) { return h('div', {class: 'sum-line off'}, h('span', null, p.kind + ' (' + p.method + ') ' + p.paid_at.slice(0, 10)), h('span', null, (p.kind === 'refund' ? '-' : '') + money(p.amount))); }),
        h('div', {class: 'sum-line'}, h('b', null, 'Balance'), h('b', null, money(r.balance)))));
      if (live) body.appendChild(h('div', {class: 'form-grid'}, K.field('Take a payment', h('div', {class: 'row', style: {flexWrap: 'nowrap'}}, amt, meth, K.btn('Pay', 'green sm', function () { A('pay', {id: r.id, amount: amt.value, method: meth.value}).then(function () { m.close(); K.toast('Payment saved'); SD.openReservation(id); K.refresh(); }).catch(K.fail); }))), K.field('Extras', ex)));
      var acts = [K.btn('Close', 'ghost', function () { m.close(); })];
      if (r.status === 'booked') { acts.push(act('Cancel', 'ghost', 'cancel', {id: r.id}, 'Reservation cancelled', 'x')); acts.push(act('Check in', 'primary', 'checkin', {id: r.id}, 'Guest checked in', 'check')); }
      if (r.status === 'checked_in') acts.push(act('Check out', 'primary', 'checkout', {id: r.id}, 'Guest checked out, cleaning task created', 'logout'));
      var m = K.modal('Reservation ' + r.code, body, acts, {wide: true});
    }).catch(K.fail);
  };

  /* ---- dashboard */
  function arrivalTable(rows, kind) {
    return K.table({cols: [{key: 'room', label: 'Room'}, {key: 'guest', label: 'Guest', render: function (r) { return h('div', {class: 'cell'}, K.avatar(r.guest, 30), h('div', null, h('b', null, r.guest), h('small', null, r.nights + ' nights - ' + r.source))); }},
      {key: 'balance', label: 'Balance', align: 'right', render: function (r) { return r.balance > 0.009 ? K.badge(money(r.balance), 'warn') : K.badge('Paid', 'ok'); }}], rows: rows, pageSize: 5, onRow: function (r) { SD.openReservation(r.id); }, empty: 'No ' + kind + ' today'});
  }
  function pageDashboard(root) {
    root.appendChild(T('Dashboard', 'Hotel status for today'));
    load('overview').then(function (o) {
      root.appendChild(h('div', {class: 'tiles'}, tile('t1', 'users', String(o.arrivals.length), 'Expected arrivals'), tile('t2', 'logout', String(o.departures.length), 'Expected departures'), tile('t3', 'bed', String(o.occupied), 'Rooms occupied'),
        tile('t4', 'check', String(o.free), 'Rooms vacant'), tile('t5', 'broom', String(o.open_tasks), 'Open tasks'), tile('t6', 'dollar', money(o.revenue_today), 'Collected today')));
      root.appendChild(h('div', {class: 'grid cols-2'}, h('section', {class: 'card flush'}, h('div', {class: 'card-title-bar'}, 'Expected arrivals'), arrivalTable(o.arrivals, 'arrivals')),
        h('section', {class: 'card flush'}, h('div', {class: 'card-title-bar'}, 'Expected departures'), arrivalTable(o.departures, 'departures'))));
      if (o.overdue.length) root.appendChild(h('div', {class: 'note-red', style: {margin: '16px 0'}}, o.overdue.length + ' reservation(s) are late: check them on the Reservations page.'));
      root.appendChild(h('div', {class: 'grid cols-3', style: {marginTop: '18px'}}, K.card('Occupancy now', h('div', null, K.ring(o.occupancy, ''), h('p', {class: 'right', style: {textAlign: 'center', fontSize: '28px', fontWeight: 800}}, o.occupancy + '%'), K.legend([{label: 'Available', value: o.by_status.available, color: '#15803d'}, {label: 'Cleaning', value: o.by_status.cleaning, color: '#d97706'}, {label: 'Maintenance', value: o.by_status.maintenance, color: '#c0262d'}]))),
        K.card('Revenue, last 14 days', K.bars(o.revenue.map(function (x) { return {label: x.label, value: x.value, color: '#1d5fe6'}; }))), K.card('Occupancy trend (%)', K.line(o.trend.map(function (x) { return {label: x.label, value: x.value}; })))));
      root.appendChild(h('div', {class: 'grid cols-3', style: {marginTop: '18px'}}, K.card('Revenue this month by room type', K.donut(o.month_by_type.map(function (x, i) { return {label: x.label, value: Math.round(x.value), color: COL[i]}; }))),
        K.card('Booking sources', K.donut(o.sources.map(function (x, i) { return {label: x.label, value: x.value, color: COL[i + 2]}; }))), K.card('Latest reviews (' + o.rating + ' average)', h('div', {class: 'list'}, o.reviews.map(function (v) { return h('div', {class: 'item'}, h('span', {class: 'rate'}, h('b', null, v.rating)), h('div', {class: 'grow'}, h('b', null, v.guest_name), h('small', null, v.comment))); })))));
    });
  }

  /* ---- reservation grid */
  function pageGrid(root) {
    var start = K.addDays(K.today(), -2), days = 14, box = h('div');
    function draw() {
      K.loading(box);
      A('grid?start=' + start + '&days=' + days).then(function (g) {
        /* One merge for the desk too: a booking this browser made is on no
           instance's grid, so it is folded in here rather than shown nowhere. */
        (SD.bookings() || []).forEach(function (b) {
          var room = (g.rooms || []).filter(function (r) { return r.id === b.room_id; })[0];
          if (!room || (room.bars || []).some(function (x) { return x.id === b.id; })) return;
          var a = Math.round((new Date(b.check_in) - new Date(g.start)) / 86400000);
          var z = Math.round((new Date(b.check_out) - new Date(g.start)) / 86400000);
          if (z <= 0 || a >= g.days) return;
          room.bars.push({id: b.id, guest: (b.guest_name || (SD.session() && SD.session().name) || 'You'), from: Math.max(0, a), to: Math.min(g.days, z), status: b.status,
            check_in: b.check_in, check_out: b.check_out, nights: b.nights, open_left: a < 0, open_right: z > g.days, mine: true});
        });
        K.clear(box); var cols = 'repeat(' + g.days + ', minmax(52px, 1fr))', tpl = '140px ' + cols, table = h('div', {class: 'tl-table'});
        var head = h('div', {class: 'tl-row tl-head', style: {gridTemplateColumns: tpl}}, h('div', {class: 'tl-name'}, 'Room'));
        g.heads.forEach(function (d) { head.appendChild(h('div', {class: 'tl-day' + (d.weekend ? ' we' : '') + (d.today ? ' today' : ''), title: d.sold + ' rooms sold'}, K.date(d.day, {weekday: 'short'}), h('b', null, +d.day.slice(8)), d.pct + '%')); });
        table.appendChild(head);
        g.rooms.forEach(function (r) {
          var row = h('div', {class: 'tl-row' + (r.status !== 'available' ? ' occ' : ''), style: {gridTemplateColumns: tpl}}, h('div', {class: 'tl-name'}, r.number, h('small', null, r.type + (r.status !== 'available' ? ' - ' + r.status : ''))));
          g.heads.forEach(function (d, i) { row.appendChild(h('div', {class: 'tl-cell' + (d.weekend ? ' we' : ''), style: {gridColumn: i + 2, gridRow: 1}, title: 'New booking', onclick: function () { sessionStorage.setItem('sd_new', JSON.stringify({room: r.id, ci: d.day})); SD.go('newres'); }})); });
          r.bars.forEach(function (b) { row.appendChild(h('button', {type: 'button', class: 'tl-bar ' + b.status + (b.open_left ? ' open-l' : '') + (b.open_right ? ' open-r' : ''), style: {gridColumn: (b.from + 2) + ' / ' + (b.to + 2), gridRow: 1}, title: b.guest + ' ' + b.check_in + ' to ' + b.check_out, onclick: function () { SD.openReservation(b.id); }}, b.guest)); });
          table.appendChild(row);
        });
        box.appendChild(h('div', {class: 'tl'}, table));
      });
    }
    var date = K.input({type: 'date', value: start}); date.addEventListener('change', function () { if (date.value) { start = date.value; draw(); } });
    var span = K.select([[7, '7 days'], [14, '14 days'], [21, '21 days'], [31, '31 days']], 14); span.addEventListener('change', function () { days = +span.value; draw(); });
    root.appendChild(T('Reservation grid', 'Every room, every night. Click a bar to open the booking, click an empty day to book.', [K.btn('Previous week', 'ghost sm', function () { start = K.addDays(start, -7); date.value = start; draw(); }, 'chevl'), date, span, K.btn('Next week', 'ghost sm', function () { start = K.addDays(start, 7); date.value = start; draw(); }, 'chevr')]));
    root.appendChild(h('div', {class: 'legend-row', style: {marginBottom: '12px'}}, h('span', null, h('i', {style: {background: '#1f5fd6'}}), 'Booked'), h('span', null, h('i', {style: {background: '#0f7a3a'}}), 'In house'), h('span', null, h('i', {style: {background: '#566180'}}), 'Checked out')));
    root.appendChild(box); draw();
  }

  /* ---- reservations list */
  function pageReservations(root) {
    root.appendChild(T('Reservations', 'Search, filter and open any booking'));
    var st = K.select([['', 'All statuses'], ['booked', 'Booked'], ['checked_in', 'In house'], ['checked_out', 'Checked out'], ['cancelled', 'Cancelled']], ''), box = h('div');
    function draw() { A('reservations?status=' + st.value).then(function (rows) { K.clear(box); box.appendChild(K.table({search: true, pageSize: 12, rows: rows, onRow: function (r) { SD.openReservation(r.id); }, cols: [
      {key: 'code', label: 'Code'}, {key: 'guest_name', label: 'Guest', render: function (r) { return h('div', {class: 'cell'}, K.avatar(r.guest_name, 30), h('div', null, h('b', null, r.guest_name), h('small', null, r.source))); }},
      {key: 'room_number', label: 'Room'}, {key: 'check_in', label: 'Stay', render: function (r) { return SD.d(r.check_in) + ' - ' + SD.d(r.check_out); }}, {key: 'status', label: 'Status', render: function (r) { return SD.status(r.status); }},
      {key: 'grand', label: 'Total', align: 'right', render: function (r) { return money(r.grand); }}, {key: 'balance', label: 'Balance', align: 'right', render: function (r) { return r.balance > 0.009 && r.status !== 'cancelled' ? K.badge(money(r.balance), 'warn') : K.badge('Paid', 'ok'); }}]})); }); }
    st.addEventListener('change', draw); root.appendChild(h('div', {class: 'row', style: {marginBottom: '12px'}}, st)); root.appendChild(h('section', {class: 'card'}, box)); draw();
  }

  /* ---- new reservation (hotelier form) */
  function pageNew(root) {
    var pre = {}; try { pre = JSON.parse(sessionStorage.getItem('sd_new') || '{}'); } catch (e) { pre = {}; } sessionStorage.removeItem('sd_new');
    root.appendChild(T('New reservation', 'Book a room for a walk-in or phone guest'));
    Promise.all([A('guests'), A('explore'), A('rates')]).then(function (res) {
      var guests = res[0], rooms = res[1].rooms, rates = res[2], isNew = false;
      var gsel = K.select([['', 'New guest']].concat(guests.map(function (g) { return [g.id, g.name + ' - ' + g.email]; })), ''), newBox = h('div', {class: 'form-grid'});
      var f = {name: K.input({type: 'text'}), email: K.input({type: 'email'}), phone: K.input({type: 'tel'}), idn: K.input({type: 'text'}), country: K.input({type: 'text', value: 'Egypt'})};
      newBox.appendChild(K.field('Full name', f.name)); newBox.appendChild(K.field('Email', f.email)); newBox.appendChild(K.field('Phone', f.phone)); newBox.appendChild(K.field('ID or passport', f.idn)); newBox.appendChild(K.field('Country', f.country));
      gsel.addEventListener('change', function () { newBox.hidden = !!gsel.value; });
      var ci = K.input({type: 'date', value: pre.ci || K.today()}), co = K.input({type: 'date', value: K.addDays(pre.ci || K.today(), 2)}), ad = K.select([1, 2, 3, 4, 5, 6], 2), ch = K.select([0, 1, 2, 3], 0);
      var room = K.select(rooms.map(function (r) { return [r.id, r.number + ' - ' + r.title + ' (' + money(r.price) + ')']; }), pre.room || rooms[0].id);
      var src = K.select([['desk', 'Front desk'], ['phone', 'Phone'], ['agency', 'Agency'], ['web', 'Website']], 'desk'), promo = K.input({type: 'text', placeholder: 'Promo code'}), dep = K.input({type: 'number', min: 0, step: '0.01', placeholder: '0'}), meth = K.select([['cash', 'Cash'], ['card', 'Card'], ['transfer', 'Transfer']], 'cash');
      var req = K.input({type: 'text', placeholder: 'Special requests'}), sum = h('div'), exs = {}, exBox = h('div', {class: 'chips'});
      var planSel = K.select([['', 'Room only']], ''), planNote = h('p', {class: 'muted', style: {marginTop: '4px'}}, 'The room and taxes.');
      rates.plans.forEach(function (p) { planSel.appendChild(h('option', {value: p.id}, p.name + (p.per_night ? ' (+' + money(p.per_night) + ' a night)' : ''))); });
      planSel.addEventListener('change', function () {
        var p = rates.plans.filter(function (x) { return String(x.id) === planSel.value; })[0];
        planNote.textContent = p ? p.includes : 'The room and taxes.'; quote();
      });
      rates.extras.forEach(function (x) { var c = h('button', {type: 'button', class: 'chip', onclick: function () { if (exs[x.id]) delete exs[x.id]; else exs[x.id] = 1; c.classList.toggle('on', !!exs[x.id]); quote(); }}, x.name); exBox.appendChild(c); });
      function quote() { K.clear(sum); A('quote', {room_id: +room.value, check_in: ci.value, check_out: co.value, promo: promo.value.trim(), guest_id: gsel.value ? +gsel.value : null, adults: +ad.value, children: +ch.value, plan_id: planSel.value, extras: Object.keys(exs).map(function (k) { return {id: +k, quantity: 1}; })}).then(function (z) {
        sum.appendChild(h('div', {class: 'sum-line'}, h('span', null, z.nights + ' nights'), h('span', null, money(z.subtotal)))); if (z.discount) sum.appendChild(h('div', {class: 'sum-line off'}, h('span', null, 'Discounts'), h('span', null, '-' + money(z.discount)))); if (z.extras_total) sum.appendChild(h('div', {class: 'sum-line'}, h('span', null, 'Extras'), h('span', null, money(z.extras_total))));
        if (z.plan) sum.appendChild(h('div', {class: 'sum-line'}, h('span', null, 'Rate plan: ' + z.plan.name), h('span', null, money(z.plan_total))));
        sum.appendChild(h('div', {class: 'sum-line total'}, h('span', null, 'Total'), h('span', null, money(z.grand)))); sum.appendChild(h('p', {class: 'muted'}, 'Suggested deposit ' + money(z.deposit))); }).catch(function (e) { sum.appendChild(h('p', {class: 'note-red'}, e.message)); }); }
      [ci, co, ad, ch, room, promo, gsel].forEach(function (x) { x.addEventListener('change', quote); });
      root.appendChild(h('div', {class: 'grid cols-main'}, h('div', {class: 'stack'}, K.card('Guest', h('div', {class: 'stack'}, K.field('Guest', gsel), newBox)), K.card('Stay', h('div', {class: 'form-grid'}, K.field('Check-in', ci), K.field('Check-out', co), K.field('Room', room), K.field('Adults', ad), K.field('Children', ch), K.field('Source', src), K.field('Rate plan', h('div', null, planSel, planNote)))),
        K.card('Extras and notes', h('div', {class: 'stack'}, exBox, K.field('Requests', req)))), K.card('Price', h('div', {class: 'stack'}, sum, K.field('Promo code', promo), K.field('Deposit now', dep), K.field('Paid by', meth),
        K.btn('Create reservation', 'primary', function () { var b = {room_id: +room.value, check_in: ci.value, check_out: co.value, adults: +ad.value, children: +ch.value, source: src.value, promo: promo.value.trim(), deposit: dep.value, method: meth.value, requests: req.value, plan_id: planSel.value, extras: Object.keys(exs)};
          if (gsel.value) b.guest_id = +gsel.value; else { b.name = f.name.value; b.email = f.email.value; b.phone = f.phone.value; b.id_number = f.idn.value; b.country = f.country.value; }
          A('desk/book', b).then(function (r) { K.toast('Reservation ' + r.code + ' created'); SD.go('grid'); setTimeout(function () { SD.openReservation(r.id); }, 400); }).catch(K.fail); }, 'check')))));
      quote();
    });
  }
  SD.DESK = {dashboard: pageDashboard, grid: pageGrid, newres: pageNew, reservations: pageReservations};
})();
