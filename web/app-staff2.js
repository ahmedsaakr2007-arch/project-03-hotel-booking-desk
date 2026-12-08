/* StayDesk web app, part 2b: rooms, housekeeping, guests, rates and promos, reports, reviews. */
(function () {
  'use strict';
  var h = K.h, A = K.api, T = SD.title, load = SD.load, money = K.money;
  var STAT = {available: 'Available', cleaning: 'Cleaning', maintenance: 'Maintenance'};

  function roomForm(r) {
    var f = {number: K.input({type: 'text', value: r ? r.number : ''}), type: K.select(['Single', 'Double', 'Suite'], r ? r.type : 'Double'), price: K.input({type: 'number', min: 1, value: r ? r.price_per_night : 90}),
      title: K.input({type: 'text', value: r ? r.title : ''}), floor: K.input({type: 'number', min: 0, value: r ? r.floor : 1}), capacity: K.input({type: 'number', min: 1, max: 8, value: r ? r.capacity : 2}),
      beds: K.input({type: 'text', value: r ? r.beds : '1 queen bed'}), size_m2: K.input({type: 'number', min: 10, value: r ? r.size_m2 : 28}), view: K.select(['Sea', 'Pool', 'Garden', 'City'], r ? r.view : 'City'),
      theme: K.select([['sea', 'Sea'], ['pool', 'Pool'], ['garden', 'Garden'], ['city', 'City'], ['desert', 'Sunset'], ['suite', 'Suite']], r ? r.theme : 'city')};
    var d = h('textarea', {'aria-label': 'Description'}); d.value = r ? r.description : '';
    var grid = h('div', {class: 'form-grid'}, K.field('Room number', f.number), K.field('Type', f.type), K.field('Price per night', f.price), K.field('Title', f.title), K.field('Floor', f.floor), K.field('Sleeps', f.capacity), K.field('Beds', f.beds), K.field('Size (m2)', f.size_m2), K.field('View', f.view), K.field('Picture', f.theme));
    if (r) f.number.disabled = f.type.disabled = true;
    var m = K.modal(r ? 'Room ' + r.number : 'New room', h('div', {class: 'stack'}, grid, K.field('Description', d)), [K.btn('Cancel', 'ghost', function () { m.close(); }), K.btn('Save', 'primary', function () {
      var b = {}; Object.keys(f).forEach(function (k) { b[k] = f[k].value; }); b.description = d.value; if (r) b.id = r.id;
      A(r ? 'room/update' : 'room/add', b).then(function () { m.close(); K.toast('Room saved'); K.refresh(); }).catch(K.fail); })], {wide: true});
  }
  function pageRooms(root) {
    root.appendChild(T('Rooms', 'Status, prices and details of every room', [K.btn('Add a room', 'primary', function () { roomForm(null); }, 'plus')]));
    var box = h('div', {class: 'room-admin'}); root.appendChild(box);
    load('explore').then(function (d) {
      d.rooms.forEach(function (r) {
        var st = K.select([['available', 'Available'], ['cleaning', 'Cleaning'], ['maintenance', 'Maintenance']], r.status); st.addEventListener('change', function () { SD.post('room/status', {id: r.id, status: st.value}, 'Room status saved'); });
        box.appendChild(h('div', {class: 'card'}, Scene.card(r.theme, r.id), h('div', {class: 'pad'}, h('div', {class: 'row between'}, h('b', null, r.number + ' - ' + r.title), K.badge(r.type, 'info')), h('p', {class: 'muted'}, r.beds + ' - ' + r.size_m2 + ' m2 - sleeps ' + r.capacity),
          h('div', {class: 'row between'}, h('b', null, money(r.price)), r.reviews ? h('span', {class: 'rate'}, h('b', null, r.rating.toFixed(1))) : null), st, K.btn('Edit room', 'soft sm', function () { roomForm({id: r.id, number: r.number, type: r.type, price_per_night: r.price, title: r.title, floor: r.floor, capacity: r.capacity, beds: r.beds, size_m2: r.size_m2, view: r.view, theme: r.theme, description: r.description}); }, 'edit'))));
      });
    });
  }

  function pageHousekeeping(root) {
    root.appendChild(T('Housekeeping', 'Cleaning, inspections and repairs'));
    load('tasks').then(function (d) {
      var room = K.select(d.rooms.map(function (r) { return [r.id, r.number + ' (' + STAT[r.status] + ')']; }), d.rooms[0].id), kind = K.select([['cleaning', 'Cleaning'], ['inspection', 'Inspection'], ['repair', 'Repair'], ['turndown', 'Turndown']], 'cleaning'), who = K.input({type: 'text', placeholder: 'Assigned to'}), note = K.input({type: 'text', placeholder: 'Note'});
      root.appendChild(K.card('New task', h('div', {class: 'form-grid'}, K.field('Room', room), K.field('Type', kind), K.field('Assignee', who), K.field('Note', note), h('div', {style: {alignSelf: 'end'}}, K.btn('Add task', 'primary', function () { SD.post('task/add', {room_id: +room.value, kind: kind.value, assignee: who.value, note: note.value}, 'Task added'); }, 'plus')))));
      root.appendChild(h('div', {class: 'roomchips', style: {margin: '16px 0'}}, d.rooms.map(function (r) { return h('span', {class: 'rchip ' + r.status, title: STAT[r.status]}, r.number); })));
      var kan = h('div', {class: 'kan'});
      [['open', 'To do'], ['doing', 'In progress'], ['done', 'Done']].forEach(function (c) {
        var col = h('div', {class: 'kan-col ' + c[0]}, h('h4', null, c[1], h('span', null, String(d.counts[c[0]]))));
        d.tasks.filter(function (t) { return t.status === c[0]; }).slice(0, 12).forEach(function (t) {
          var w = K.input({type: 'text', placeholder: 'Assign to', value: t.assignee}), nxt = c[0] === 'open' ? ['doing', 'Start'] : c[0] === 'doing' ? ['done', 'Finish'] : null;
          col.appendChild(h('div', {class: 'task ' + t.status}, h('b', null, 'Room ' + t.room_number, K.badge(t.kind, 'info')), h('small', null, t.note || 'No note'), c[0] === 'open' ? w : h('small', null, t.assignee ? 'By ' + t.assignee : ''),
            nxt ? K.btn(nxt[1], 'soft sm', function () { SD.post('task/set', {id: t.id, status: nxt[0], assignee: w.value || t.assignee}, nxt[1] === 'Finish' ? 'Task done' : 'Task started'); }) : null));
        });
        kan.appendChild(col);
      });
      root.appendChild(kan);
    });
  }

  function pageGuests(root) {
    root.appendChild(T('Guests', 'Everyone who booked, with loyalty level'));
    var box = h('section', {class: 'card'}); root.appendChild(box);
    load('guests').then(function (rows) { box.appendChild(K.table({search: true, pageSize: 12, rows: rows, cols: [{key: 'name', label: 'Guest', render: function (g) { return h('div', {class: 'cell'}, K.avatar(g.name, 32), h('div', null, h('b', null, g.name), h('small', null, g.email))); }},
      {key: 'country', label: 'Country'}, {key: 'phone', label: 'Phone'}, {key: 'stays', label: 'Stays', align: 'right'}, {key: 'spent', label: 'Spent', align: 'right', render: function (g) { return money(g.spent); }}, {key: 'points', label: 'Points', align: 'right'}, {key: 'tier', label: 'Level', render: function (g) { return K.badge(g.tier, g.tier === 'Silver' ? '' : 'ok'); }}]})); });
  }

  function pageRates(root) {
    root.appendChild(T('Rates and promos', 'Seasons, promo codes, rate plans and extra services'));
    load('rates').then(function (r) {
      var sn = K.input({type: 'text', placeholder: 'Season name'}), ss = K.input({type: 'date'}), se = K.input({type: 'date'}), sm = K.input({type: 'number', step: '0.05', min: 0.5, max: 3, value: 1.2});
      var pc = K.input({type: 'text', placeholder: 'CODE'}), pp = K.input({type: 'number', min: 1, max: 60, value: 10}), ps = K.input({type: 'date'}), pe = K.input({type: 'date'}), pn = K.input({type: 'number', min: 1, value: 2}), pu = K.input({type: 'number', min: 0, value: 50});
      var xn = K.input({type: 'text', placeholder: 'Service name'}), xp = K.input({type: 'number', min: 0, value: 10}), xs = K.select([['stay', 'per stay'], ['night', 'per night'], ['person', 'per person']], 'stay');
      root.appendChild(h('div', {class: 'grid cols-2'}, K.card('Seasons (price factor)', h('div', {class: 'stack'}, h('div', {class: 'list'}, r.seasons.map(function (s) { return h('div', {class: 'item'}, K.icon('sun', 18), h('div', {class: 'grow'}, h('b', null, s.name), h('small', null, s.start_day + ' to ' + s.end_day)), K.badge('x' + s.multiplier, s.multiplier > 1 ? 'warn' : 'ok'), h('button', {class: 'icon-btn', 'aria-label': 'Delete season', onclick: function () { SD.post('season/delete', {id: s.id}, 'Season removed'); }}, K.icon('trash', 16))); })),
        h('div', {class: 'form-grid'}, K.field('Name', sn), K.field('From', ss), K.field('To', se), K.field('Factor', sm)), K.btn('Add season', 'primary', function () { SD.post('season/add', {name: sn.value, start: ss.value, end: se.value, multiplier: sm.value}, 'Season added'); }, 'plus'))),
        K.card('Promo codes', h('div', {class: 'stack'}, h('div', {class: 'list'}, r.promos.map(function (p) { return h('div', {class: 'item'}, K.icon('tag', 18), h('div', {class: 'grow'}, h('b', null, p.code + ' - ' + p.percent + '% off'), h('small', null, p.valid_from + ' to ' + p.valid_to + ', min ' + p.min_nights + ' nights')), K.badge(p.uses_left + ' left', p.uses_left ? 'ok' : 'bad')); })),
          h('div', {class: 'form-grid'}, K.field('Code', pc), K.field('Percent', pp), K.field('From', ps), K.field('To', pe), K.field('Minimum nights', pn), K.field('Uses', pu)), K.btn('Add promo', 'primary', function () { SD.post('promo/add', {code: pc.value, percent: pp.value, start: ps.value, end: pe.value, min_nights: pn.value, uses: pu.value}, 'Promo added'); }, 'plus')))));
      root.appendChild(h('div', {class: 'grid cols-3', style: {marginTop: '18px'}}, K.card('Extra services', h('div', {class: 'stack'}, h('div', {class: 'list'}, r.extras.map(function (x) { return h('div', {class: 'item'}, K.icon(x.icon, 18), h('div', {class: 'grow'}, h('b', null, x.name)), K.badge(money(x.price) + ' per ' + x.per)); })),
        h('div', {class: 'form-grid'}, K.field('Name', xn), K.field('Price', xp), K.field('Charged', xs)), K.btn('Add service', 'primary', function () { SD.post('service/add', {name: xn.value, price: xp.value, per: xs.value}, 'Service added'); }, 'plus'))),
        K.card('Rate plans', h('div', {class: 'stack'}, h('div', {class: 'list'}, r.plans.map(function (p) { return h('div', {class: 'item'}, K.icon('tag', 18), h('div', {class: 'grow'}, h('b', null, p.name), h('small', null, p.includes)), K.badge(p.per_night ? '+' + money(p.per_night) + ' a night' : 'Room price', p.per_night ? 'info' : 'ok')); })),
          h('p', {class: 'muted'}, 'A stay is sold on one of these plans, and the plan it was sold on stays with the booking.'))),
        K.card('Standing rules', h('ul', {class: 'muted'}, h('li', null, 'Weekend nights: +' + Math.round(r.weekend * 100) + '%'), h('li', null, 'Stays over ' + r.long_stay_nights + ' nights: -' + Math.round(r.long_stay * 100) + '%'), h('li', null, 'Online deposit: ' + Math.round(r.deposit * 100) + '%'), h('li', null, 'Free cancellation until ' + r.late_cancel_hours + ' hours before check-in'),
          r.tiers.map(function (t) { return h('li', null, t.name + ' from ' + t.points + ' points: ' + t.percent + '% off'); })))));
    });
  }

  function pageReports(root) {
    var month = K.today().slice(0, 7), mi = K.input({type: 'month', value: month}), box = h('div');
    root.appendChild(T('Reports', 'Occupancy and revenue', [mi]));
    root.appendChild(box);
    function draw() { K.loading(box); load('report?month=' + month).then(function (r) { K.clear(box);
      box.appendChild(h('div', {class: 'tiles'}, h('div', {class: 'tile t1'}, h('div', null, h('b', null, r.occupancy + '%'), h('small', null, 'Occupancy'))), h('div', {class: 'tile t2'}, h('div', null, h('b', null, money(r.revenue)), h('small', null, 'Revenue'))),
        h('div', {class: 'tile t3'}, h('div', null, h('b', null, money(r.adr)), h('small', null, 'Average daily rate'))), h('div', {class: 'tile t4'}, h('div', null, h('b', null, money(r.revpar)), h('small', null, 'Revenue per room')))));
      box.appendChild(h('div', {class: 'grid cols-main'}, K.card('Occupancy by day (%)', K.bars(r.days.map(function (d) { return {label: d.date.slice(8), value: d.occupancy, color: '#1d5fe6'}; }))),
        h('div', {class: 'stack'}, K.card('Revenue by room type', K.donut(r.by_type.map(function (x, i) { return {label: x.label, value: Math.round(x.value), color: ['#0e7c86', '#4338ca', '#b45309'][i]}; }))), K.card('Bookings by source', K.donut(r.sources.map(function (x, i) { return {label: x.label, value: x.value, color: ['#be185d', '#15803d', '#1d4ed8', '#b45309'][i]}; }))))));
      box.appendChild(h('div', {style: {marginTop: '16px'}}, K.btn('Download CSV', 'ghost', function () { K.csv('staydesk-' + month + '.csv', ['date', 'rooms_sold', 'occupancy_pct', 'revenue'], r.days.map(function (d) { return [d.date, d.rooms_sold, d.occupancy, d.revenue]; })); }, 'download')));
    }); }
    mi.addEventListener('change', function () { if (mi.value) { month = mi.value; draw(); } }); draw();
  }

  function pageReviews(root) {
    root.appendChild(T('Reviews', 'What guests say about their stay'));
    load('reviews').then(function (d) {
      root.appendChild(h('div', {class: 'grid cols-main'}, K.card('All reviews', h('div', null, d.reviews.map(function (v) { return h('div', {class: 'review'}, K.avatar(v.guest_name, 38), h('div', null, h('b', null, v.guest_name + ' - ' + v.rating + '/10'), h('small', null, ' ' + v.room_title + ' (' + v.room_number + ')'), h('p', null, v.comment))); }))),
        K.card('Average score', h('div', {class: 'score-box'}, h('div', {class: 'big'}, d.average.toFixed(1)), h('p', {class: 'muted'}, d.count + ' reviews')))));
    });
  }
  Object.assign(SD.DESK, {rooms: pageRooms, housekeeping: pageHousekeeping, guests: pageGuests, rates: pageRates, reports: pageReports, reviews: pageReviews});
})();
