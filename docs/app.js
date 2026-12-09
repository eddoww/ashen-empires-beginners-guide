// The menu on a narrow screen, the search, the picture viewer, the section you are reading in the menu, and the
// checklist that remembers its ticks.
(function () {
  var names = { index: 'Start here', character: 'Your character', valinor: 'Valinor', mainland: 'Mainland',
    patroncreatures: 'Patron creatures', krog: 'Krog', silvest: 'Silvest', whisperdale: 'Whisperdale', gear: 'What to wear',
    after: 'Level 25 to 50', level40: 'Level 40 and up', bosses: 'Bosses', events: 'Events', expansions: 'Expansions',
    requirements: 'Quest requirements', basics: 'How the game works', followers: 'Followers', magic: 'Magic',
    trades: 'Trades', tradesgear: 'Making gear', tradesrest: 'Potions and food', about: 'Credits' };
  var kinds = { boss: 'Boss', creature: 'Creature', spell: 'Spell', feat: 'Feat' };

  document.getElementById('menu').onclick = function () { document.body.classList.toggle('open'); };
  document.getElementById('nav').onclick = function (e) { if (e.target.tagName === 'A') document.body.classList.remove('open'); };

  // Search: names that begin with what was typed first, then quests, bosses and the like, then headings; every
  // word typed has to be in the name.
  var find = document.getElementById('find'), found = document.getElementById('found'), on = -1;
  function search() {
    var words = find.value.toLowerCase().split(/\s+/).filter(Boolean);
    found.innerHTML = ''; on = -1;
    if (!words.length) return;
    var typed = words.join(' ');
    function rank(q) { return (q.n.toLowerCase().indexOf(typed) === 0 ? 0 : 2) + (q.h ? 1 : 0); }
    var hits = QUESTS.filter(function (q) {
      var name = q.n.toLowerCase();
      return words.every(function (w) { return name.indexOf(w) >= 0; });
    }).sort(function (a, b) { return rank(a) - rank(b); }).slice(0, 16);
    hits.forEach(function (q) {
      var li = document.createElement('li'), a = document.createElement('a'), kind = document.createElement('i'),
        small = document.createElement('small');
      a.href = q.p + '.html#' + q.a;
      kind.textContent = q.h ? 'Section' : kinds[q.k] || 'Quest';
      a.appendChild(kind);
      a.appendChild(document.createTextNode(q.n));
      small.textContent = names[q.p] + (q.l ? ', level ' + q.l : '');
      a.appendChild(small); li.appendChild(a); found.appendChild(li);
    });
    if (!hits.length) {
      var none = document.createElement('li'), line = document.createElement('a');
      line.textContent = 'Nothing by that name'; none.appendChild(line); found.appendChild(none);
    }
  }
  find.oninput = search;
  find.onkeydown = function (e) {
    var links = found.querySelectorAll('a');
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      if (links[on]) links[on].classList.remove('on');
      on = (on + (e.key === 'ArrowDown' ? 1 : -1) + links.length) % links.length;
      if (links[on]) links[on].classList.add('on');
    } else if (e.key === 'Enter' && links.length && (links[on] || links[0]).href) {
      location.href = (links[on] || links[0]).href; find.value = ''; found.innerHTML = '';
    } else if (e.key === 'Escape') { find.value = ''; found.innerHTML = ''; }
  };
  document.addEventListener('click', function (e) { if (!e.target.closest('.find')) found.innerHTML = ''; });
  document.addEventListener('keydown', function (e) {
    if (e.key === '/' && document.activeElement !== find) { e.preventDefault(); find.focus(); }
  });

  // A row reached by its link (a quest, a boss, a spell): bring it to the middle of the window.
  function arrive() {
    var row = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (row && row.tagName === 'TR') row.scrollIntoView({ block: 'center' });
  }
  window.addEventListener('hashchange', arrive); arrive();

  // The picture viewer: the pictures of one group, with the arrow keys.
  var box = document.getElementById('box'), big = box.querySelector('img'), line = box.querySelector('p'), group = [], at = 0;
  function show(i) {
    at = (i + group.length) % group.length;
    var pic = group[at];
    big.src = pic.href;
    line.textContent = (pic.title || '') + ' ';
    var a = document.createElement('a');
    a.href = pic.dataset.page; a.textContent = pic.dataset.credit; a.target = '_blank'; a.rel = 'noopener';
    line.appendChild(document.createTextNode('(from ')); line.appendChild(a); line.appendChild(document.createTextNode(')'));
    box.hidden = false;
  }
  document.addEventListener('click', function (e) {
    var pic = e.target.closest('.pic');
    if (!pic) return;
    e.preventDefault();
    group = Array.prototype.slice.call(pic.parentNode.querySelectorAll('.pic'));
    show(group.indexOf(pic));
  });
  document.getElementById('shut').onclick = function () { box.hidden = true; };
  document.getElementById('prev').onclick = function () { show(at - 1); };
  document.getElementById('next').onclick = function () { show(at + 1); };
  box.onclick = function (e) { if (e.target === box) box.hidden = true; };
  document.addEventListener('keydown', function (e) {
    if (box.hidden) return;
    if (e.key === 'Escape') box.hidden = true;
    if (e.key === 'ArrowLeft') show(at - 1);
    if (e.key === 'ArrowRight') show(at + 1);
  });

  // The menu marks the section being read, and the way back to the top shows once you are far down.
  var heads = Array.prototype.slice.call(document.querySelectorAll('main h2[id], main h3[id]')), spots = {};
  Array.prototype.forEach.call(document.querySelectorAll('#nav li.here ul a'), function (a) {
    spots[decodeURIComponent(a.getAttribute('href').slice(1))] = a;
  });
  var waiting = false;
  function where() {
    waiting = false;
    document.body.classList.toggle('far', window.scrollY > 900);
    var now = null;
    for (var i = 0; i < heads.length; i++) {
      if (heads[i].getBoundingClientRect().top < 120) now = heads[i].id; else break;
    }
    for (var id in spots) spots[id].classList.toggle('now', id === now);
  }
  window.addEventListener('scroll', function () { if (!waiting) { waiting = true; requestAnimationFrame(where); } }, { passive: true });
  where();
  document.getElementById('top').onclick = function (e) { e.preventDefault(); window.scrollTo(0, 0); };

  // The checklist keeps its ticks in this browser.
  Array.prototype.forEach.call(document.querySelectorAll('li.tick input'), function (input, i) {
    var key = 'tick:' + location.pathname + ':' + i;
    try { input.checked = localStorage.getItem(key) === '1'; } catch (e) {}
    input.onchange = function () { try { localStorage.setItem(key, input.checked ? '1' : '0'); } catch (e) {} };
  });
})();
