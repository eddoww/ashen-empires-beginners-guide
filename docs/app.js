// The menu, the search, the picture viewer, the section you are reading in the menu, and the checklist that
// remembers its ticks. quests.js (written by tools/build.py) brings PAGES, the pages' names, and QUESTS, all that
// the search can find.
(function () {
  var kinds = { boss: 'Boss', creature: 'Creature', spell: 'Spell', feat: 'Feat', item: 'Item', build: 'Build', event: 'Event' };
  var nav = document.getElementById('nav'), menu = document.getElementById('menu');

  // The menu on a narrow screen: the button opens it; a choice, a tap beside it or Escape closes it.
  function open(yes) {
    document.body.classList.toggle('open', yes);
    menu.setAttribute('aria-expanded', yes ? 'true' : 'false');
  }
  menu.onclick = function () { open(!document.body.classList.contains('open')); };
  nav.onclick = function (e) { if (e.target.tagName === 'A') open(false); };
  document.addEventListener('click', function (e) {
    if (document.body.classList.contains('open') && !e.target.closest('#nav, #menu')) open(false);
  });

  // Keep a line of the menu in sight, moving the menu only.
  function keep(el) {
    if (!el) return;
    var r = el.getBoundingClientRect(), n = nav.getBoundingClientRect();
    if (r.top < n.top + 8 || r.bottom > n.bottom - 8) nav.scrollTop += r.top - n.top - nav.clientHeight / 3;
  }
  keep(document.querySelector('#nav li.here > a'));

  // Search. Every word typed has to be in the name; apostrophes and punctuation do not count. First the names
  // that are what was typed or begin with it, then those in which a word begins with it; a match in the middle
  // of a word is shown only when there is nothing better. Among equals: a page, a row of its home table, a
  // section, and last a row of a table that only repeats it.
  var find = document.getElementById('find'), found = document.getElementById('found'), on = -1;
  function plain(text) {
    return text.toLowerCase().replace(/['’`]/g, '').replace(/[^a-z0-9]+/g, ' ').trim().replace(/^(the|a|an) /, '');
  }
  function tier(q) { return q.x ? 4 : q.h ? (q.h <= 2 ? 0 : 3) : 2; }
  function clear() { found.innerHTML = ''; on = -1; find.setAttribute('aria-expanded', 'false'); }
  function search() {
    var typed = plain(find.value), words = typed.split(' ').filter(Boolean);
    clear();
    if (!words.length) return;
    var hits = [];
    QUESTS.forEach(function (q, at) {
      var name = q.s || (q.s = plain(q.n)), spaced = ' ' + name;
      if (!words.every(function (w) { return name.indexOf(w) >= 0; })) return;
      var rank = name === typed ? 0 : name.indexOf(typed) === 0 ? 1 :
        words.every(function (w) { return spaced.indexOf(' ' + w) >= 0; }) ? 2 : 3;
      if (rank === 1 && q.h && q.h <= 2) rank = 0;
      hits.push({ q: q, rank: rank, order: rank * 10 + tier(q), at: at });
    });
    if (hits.some(function (h) { return h.rank < 3; })) hits = hits.filter(function (h) { return h.rank < 3; });
    hits.sort(function (a, b) { return a.order - b.order || a.q.s.length - b.q.s.length || a.at - b.at; });
    hits.slice(0, 16).forEach(function (hit) {
      var q = hit.q, li = document.createElement('li'), a = document.createElement('a'), kind = document.createElement('i'),
        small = document.createElement('small');
      li.setAttribute('role', 'option');
      a.href = q.p + '.html' + (q.a ? '#' + q.a : '');
      kind.textContent = q.h ? (q.h <= 2 ? 'Page' : 'Section') : kinds[q.k] || 'Quest';
      a.appendChild(kind);
      a.appendChild(document.createTextNode(q.n));
      small.textContent = (q.h && q.h <= 2 && PAGES[q.p] === q.n ? '' : PAGES[q.p]) + (q.l ? ', level ' + q.l : '');
      a.appendChild(small);
      a.onclick = function () { find.value = ''; clear(); find.blur(); };
      li.appendChild(a); found.appendChild(li);
    });
    if (!hits.length) {
      var none = document.createElement('li'), line = document.createElement('a');
      line.textContent = 'Nothing by that name'; none.appendChild(line); found.appendChild(none);
    }
    find.setAttribute('aria-expanded', 'true');
  }
  find.oninput = search;
  find.onkeydown = function (e) {
    var links = found.querySelectorAll('a');
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      if (!links.length) return;
      if (links[on]) links[on].classList.remove('on');
      on = (on + (e.key === 'ArrowDown' ? 1 : -1) + links.length) % links.length;
      links[on].classList.add('on');
      links[on].scrollIntoView({ block: 'nearest' });
    } else if (e.key === 'Enter' && links.length && (links[on] || links[0]).href) {
      location.href = (links[on] || links[0]).href; find.value = ''; clear(); find.blur();
    } else if (e.key === 'Escape') { find.value = ''; clear(); }
  };
  document.addEventListener('click', function (e) { if (!e.target.closest('.find')) clear(); });

  // A row reached by its link (a quest, a boss, a spell): bring it to the middle of the window.
  function target() {
    try { return location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1))); } catch (e) { return null; }
  }
  function arrive() {
    var row = target();
    if (row && row.tagName === 'TR') row.scrollIntoView({ block: 'center' });
  }
  window.addEventListener('hashchange', arrive);
  window.addEventListener('load', arrive);

  // A section with a last day (a calendar of what is coming) is not shown after it.
  Array.prototype.forEach.call(document.querySelectorAll('.until'), function (mark) {
    if (new Date(mark.dataset.until + 'T23:59:59') >= new Date()) return;
    var head = mark.previousElementSibling, line = head && head.id && nav.querySelector('a[href="#' + head.id + '"]');
    if (!head || !/^H[234]$/.test(head.tagName)) return;
    var level = head.tagName, el = head;
    while (el) {
      var next = el.nextElementSibling;
      el.hidden = true;
      if (!next || (/^H[1234]$/.test(next.tagName) && next.tagName <= level)) break;
      el = next;
    }
    if (line) line.parentNode.hidden = true;
  });

  // The picture viewer: the pictures of one group, with the arrow keys.
  var box = document.getElementById('box'), big = box.querySelector('img'), line = box.querySelector('p'), group = [], at = 0,
    shut = document.getElementById('shut'), prev = document.getElementById('prev'), next = document.getElementById('next'), from = null;
  function show(i) {
    at = (i + group.length) % group.length;
    var pic = group[at];
    big.onload = function () { big.classList.toggle('tiny', big.naturalWidth < 200); };
    big.src = pic.href;
    big.alt = pic.dataset.cap || '';
    line.textContent = (pic.dataset.cap || '') + ' ';
    var a = document.createElement('a');
    a.href = pic.dataset.page; a.textContent = pic.dataset.credit; a.target = '_blank'; a.rel = 'noopener';
    line.appendChild(document.createTextNode('(from ')); line.appendChild(a); line.appendChild(document.createTextNode(')'));
    prev.hidden = next.hidden = group.length < 2;
    if (box.hidden) { box.hidden = false; shut.focus(); }
  }
  function close() { box.hidden = true; big.removeAttribute('src'); if (from) from.focus(); }
  document.addEventListener('click', function (e) {
    var pic = e.target.closest('.pic');
    if (!pic) return;
    e.preventDefault();
    from = pic;
    group = Array.prototype.slice.call(pic.parentNode.querySelectorAll('.pic'));
    show(group.indexOf(pic));
  });
  shut.onclick = close;
  prev.onclick = function () { show(at - 1); };
  next.onclick = function () { show(at + 1); };
  box.onclick = function (e) { if (e.target === box) close(); };
  document.addEventListener('keydown', function (e) {
    if (!box.hidden) {
      if (e.key === 'Escape') close();
      if (e.key === 'ArrowLeft' && group.length > 1) show(at - 1);
      if (e.key === 'ArrowRight' && group.length > 1) show(at + 1);
      return;
    }
    if (e.key === 'Escape') open(false);
    if (e.key === '/' && document.activeElement !== find && !/^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName)) {
      e.preventDefault(); find.focus();
    }
  });

  // The menu marks the section being read, and the way back to the top shows once you are far down.
  var heads = Array.prototype.slice.call(document.querySelectorAll('main h1[id], main h2[id], main h3[id]')), spots = {};
  Array.prototype.forEach.call(document.querySelectorAll('#nav li.here ul a'), function (a) {
    try { spots[decodeURIComponent(a.getAttribute('href').slice(1))] = a; } catch (e) {}
  });
  var waiting = false, last = null;
  function where() {
    waiting = false;
    document.body.classList.toggle('far', window.scrollY > 900);
    var now = null;
    for (var i = 0; i < heads.length; i++) {
      if (heads[i].hidden) continue;
      if (heads[i].getBoundingClientRect().top < 120) now = heads[i].id; else break;
    }
    if (heads.length && window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2) {
      for (var j = heads.length - 1; j >= 0; j--) if (!heads[j].hidden) { now = heads[j].id; break; }
    }
    if (now === last) return;
    last = now;
    for (var id in spots) spots[id].classList.toggle('now', id === now);
    if (spots[now]) keep(spots[now]);
  }
  window.addEventListener('scroll', function () { if (!waiting) { waiting = true; requestAnimationFrame(where); } }, { passive: true });
  where();
  document.getElementById('top').onclick = function (e) { e.preventDefault(); window.scrollTo(0, 0); };

  // A table that runs off the side of a narrow screen says so with a shadow at that edge.
  var boxes = Array.prototype.slice.call(document.querySelectorAll('.tw'));
  function edge(tw) {
    tw.classList.toggle('more', tw.scrollWidth - tw.clientWidth - tw.scrollLeft > 4);
  }
  boxes.forEach(function (tw) { tw.addEventListener('scroll', function () { edge(tw); }, { passive: true }); edge(tw); });
  window.addEventListener('resize', function () { boxes.forEach(edge); });

  // The checklist keeps its ticks in this browser, each under its own words.
  Array.prototype.forEach.call(document.querySelectorAll('li.tick input'), function (input) {
    var key = 'tick:' + location.pathname + ':' + input.parentNode.textContent.trim().slice(0, 60);
    try { input.checked = localStorage.getItem(key) === '1'; } catch (e) {}
    input.onchange = function () { try { localStorage.setItem(key, input.checked ? '1' : '0'); } catch (e) {} };
  });
})();
