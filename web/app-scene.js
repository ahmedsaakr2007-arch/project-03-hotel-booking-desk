/* Room photography: real hotel photographs, downloaded into this repository (never hotlinked).
   See img/rooms/CREDITS.md. Each room theme maps to a small set, so a detail gallery shows a room,
   a second room angle, a bathroom and the lobby rather than the same frame repeated. */
(function () {
  'use strict';
  var S = window.Scene = {};
  var SETS = {
    sea:    ['room-double', 'room-guest', 'bathroom', 'lobby'],
    pool:   ['room-guest', 'room-classic', 'bathroom', 'lobby'],
    garden: ['room-classic', 'room-double', 'bathroom', 'lobby'],
    suite:  ['room-suite', 'room-city', 'bathroom', 'lobby'],
    city:   ['room-city', 'room-suite', 'bathroom', 'lobby'],
    desert: ['room-desert', 'room-classic', 'bathroom', 'lobby']
  };
  var BASE = 'img/rooms/';
  var ALT = {bathroom: 'Bathroom photograph', lobby: 'Hotel lobby photograph'};
  S.src = function (theme, variant) {
    var set = SETS[theme] || SETS.sea;
    return BASE + set[Math.abs(variant || 0) % set.length] + '.jpg';
  };
  S.draw = function (theme, variant) {
    var set = SETS[theme] || SETS.sea, name = set[Math.abs(variant || 0) % set.length];
    var img = document.createElement('img');
    img.className = 'scene';
    img.src = BASE + name + '.jpg';
    img.alt = ALT[name] || 'Room photograph';
    img.decoding = 'async';
    img.addEventListener('error', function () {
      var box = img.parentNode;
      if (!box) return;
      img.remove();
      if (box.querySelector('.scene-empty')) return;
      var panel = document.createElement('div');
      panel.className = 'scene-empty';
      panel.textContent = { bathroom: 'Bathroom', lobby: 'Lobby' }[name] || 'Room';
      box.appendChild(panel);
    });
    return img;
  };
  S.card = function (theme, variant, cls) {
    var d = document.createElement('div');
    d.className = 'photo ' + (cls || '');
    d.appendChild(S.draw(theme, variant));
    return d;
  };
})();
