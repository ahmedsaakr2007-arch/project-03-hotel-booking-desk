/* Picture cards for the rooms: small illustrated scenes drawn as SVG (sea, pool, garden, city, desert, suite).
   Every scene is a window view above a bed, so the cards look like hotel photos without shipping image files. */
(function () {
  'use strict';
  var S = window.Scene = {};
  var PAL = {
    sea:    {sky: ['#7cc7ff', '#e6f6ff'], sun: '#ffd25e', far: '#3d8fd1', mid: '#1f6fb8', near: '#0f4f94', wall: '#f4efe6', bed: '#ffffff', cover: '#2f7fd0', floor: '#c9a678'},
    pool:   {sky: ['#8fe0ff', '#f0fbff'], sun: '#fff0a6', far: '#35c4c0', mid: '#12a5b5', near: '#0b7f98', wall: '#f7f3ea', bed: '#ffffff', cover: '#12a5b5', floor: '#d3b48a'},
    garden: {sky: ['#bfe7a8', '#f4ffe9'], sun: '#fff3a0', far: '#6fbf73', mid: '#3f9a54', near: '#2a7a43', wall: '#f8f4ec', bed: '#ffffff', cover: '#3f9a54', floor: '#c8a273'},
    city:   {sky: ['#b8c6ff', '#eef0ff'], sun: '#ffe08a', far: '#7c89d6', mid: '#5663c0', near: '#3a46a0', wall: '#f3f1ee', bed: '#ffffff', cover: '#5663c0', floor: '#bfa27e'},
    desert: {sky: ['#ffb27a', '#fff0dc'], sun: '#fff4c2', far: '#e58a4d', mid: '#cc6a35', near: '#a9502a', wall: '#f8efe2', bed: '#ffffff', cover: '#cc6a35', floor: '#c49a6c'},
    suite:  {sky: ['#7a6cf0', '#f1eeff'], sun: '#ffe9a0', far: '#5448c8', mid: '#3f33a8', near: '#2b2282', wall: '#f5f1ee', bed: '#ffffff', cover: '#4a3fd0', floor: '#b99568'}
  };
  var n = 0;
  function el(t, a, kids) {
    var e = document.createElementNS('http://www.w3.org/2000/svg', t);
    Object.keys(a || {}).forEach(function (k) { e.setAttribute(k, a[k]); });
    (kids || []).forEach(function (c) { e.appendChild(c); });
    return e;
  }
  /* theme: sea|pool|garden|city|desert|suite; variant 0-5 changes the bed side and the sun position */
  S.draw = function (theme, variant) {
    var p = PAL[theme] || PAL.sea, v = (variant || 0) % 6, id = 'sc' + (++n);
    var sunX = [88, 220, 150, 60, 240, 120][v], flip = v % 2 === 1;
    var svg = el('svg', {viewBox: '0 0 320 200', preserveAspectRatio: 'xMidYMid slice', class: 'scene', role: 'img', 'aria-label': 'Room picture'});
    svg.appendChild(el('defs', null, [el('linearGradient', {id: id, x1: 0, y1: 0, x2: 0, y2: 1}, [el('stop', {offset: '0', 'stop-color': p.sky[0]}), el('stop', {offset: '1', 'stop-color': p.sky[1]})])]));
    svg.appendChild(el('rect', {width: 320, height: 200, fill: p.wall}));
    var win = el('g');
    win.appendChild(el('rect', {x: 28, y: 14, width: 264, height: 108, rx: 6, fill: 'url(#' + id + ')'}));
    win.appendChild(el('circle', {cx: sunX, cy: 48, r: 15, fill: p.sun, opacity: .95}));
    if (theme === 'sea' || theme === 'suite') {
      win.appendChild(el('path', {d: 'M28 84 Q80 70 130 84 T230 84 T292 80 V122 H28Z', fill: p.far}));
      win.appendChild(el('path', {d: 'M28 98 Q90 86 150 98 T292 96 V122 H28Z', fill: p.mid}));
      win.appendChild(el('path', {d: 'M28 110 Q100 102 170 111 T292 108 V122 H28Z', fill: p.near}));
    } else if (theme === 'pool') {
      win.appendChild(el('path', {d: 'M28 82 Q70 62 120 80 T220 74 T292 80 V122 H28Z', fill: p.far}));
      win.appendChild(el('rect', {x: 28, y: 96, width: 264, height: 26, fill: p.mid}));
      win.appendChild(el('path', {d: 'M40 108 h50 M120 112 h60 M210 106 h56', stroke: '#e6fbff', 'stroke-width': 2, 'stroke-linecap': 'round'}));
    } else if (theme === 'garden') {
      win.appendChild(el('path', {d: 'M28 90 Q90 60 160 86 T292 78 V122 H28Z', fill: p.far}));
      win.appendChild(el('path', {d: 'M28 108 Q110 84 190 104 T292 98 V122 H28Z', fill: p.mid}));
      [70, 128, 210, 262].forEach(function (x, i) { win.appendChild(el('rect', {x: x, y: 82 + i % 2 * 6, width: 5, height: 24, fill: '#7a5a3a'})); win.appendChild(el('circle', {cx: x + 2.5, cy: 76 + i % 2 * 6, r: 15, fill: p.near})); });
    } else if (theme === 'city') {
      [[38, 70, 26], [68, 52, 22], [94, 76, 30], [128, 44, 24], [156, 66, 28], [188, 56, 22], [214, 78, 30], [248, 60, 26]].forEach(function (b, i) {
        win.appendChild(el('rect', {x: b[0], y: b[1], width: b[2], height: 122 - b[1], fill: i % 2 ? p.mid : p.near}));
        for (var y = b[1] + 8; y < 114; y += 12) win.appendChild(el('rect', {x: b[0] + 5, y: y, width: 4, height: 5, fill: p.sun, opacity: .8}));
      });
    } else {
      win.appendChild(el('path', {d: 'M28 100 Q80 62 140 96 T230 88 T292 96 V122 H28Z', fill: p.far}));
      win.appendChild(el('path', {d: 'M28 112 Q100 84 180 108 T292 104 V122 H28Z', fill: p.mid}));
      win.appendChild(el('path', {d: 'M250 122 l14 -40 l14 40z', fill: p.near, opacity: .8}));
    }
    win.appendChild(el('path', {d: 'M160 14 V122 M28 68 H292', stroke: p.wall, 'stroke-width': 5, opacity: .9}));
    win.appendChild(el('rect', {x: 28, y: 14, width: 264, height: 108, rx: 6, fill: 'none', stroke: p.wall, 'stroke-width': 6}));
    svg.appendChild(win);
    svg.appendChild(el('rect', {y: 140, width: 320, height: 60, fill: p.floor}));
    svg.appendChild(el('rect', {y: 134, width: 320, height: 8, fill: '#00000018'}));
    var g = el('g', {transform: flip ? 'translate(320 0) scale(-1 1)' : ''});
    g.appendChild(el('rect', {x: 70, y: 112, width: 14, height: 62, rx: 5, fill: '#6b4a2b'}));
    g.appendChild(el('rect', {x: 84, y: 128, width: 170, height: 26, rx: 8, fill: p.bed}));
    g.appendChild(el('rect', {x: 84, y: 142, width: 170, height: 30, rx: 7, fill: p.cover}));
    g.appendChild(el('rect', {x: 92, y: 122, width: 44, height: 16, rx: 7, fill: '#ffffff', stroke: '#00000022'}));
    g.appendChild(el('rect', {x: 250, y: 150, width: 10, height: 26, fill: '#6b4a2b'}));
    g.appendChild(el('rect', {x: 262, y: 128, width: 26, height: 46, rx: 4, fill: '#8a6238'}));
    g.appendChild(el('rect', {x: 268, y: 114, width: 14, height: 14, rx: 7, fill: p.sun}));
    svg.appendChild(g);
    return svg;
  };
  S.card = function (theme, variant, cls) {
    var d = document.createElement('div');
    d.className = 'photo ' + (cls || '');
    d.appendChild(S.draw(theme, variant));
    return d;
  };
})();
