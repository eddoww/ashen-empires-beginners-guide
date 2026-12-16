// The menu, the search, the picture viewer, the section you are reading in the menu, and the checklist that
// remembers its ticks. quests.js (written by tools/build.py) brings PAGES, the pages' names; KINDS, what a hit of
// each kind is called; and QUESTS, all that the search can find.
(function () {
  var nav = document.getElementById('nav'), menu = document.getElementById('menu');

  // Keep a line of the menu in sight, moving the menu only.
  function keep(el) {
    if (!el) return;
    var r = el.getBoundingClientRect(), n = nav.getBoundingClientRect();
    if (r.top < n.top + 8 || r.bottom > n.bottom - 8) nav.scrollTop += r.top - n.top - nav.clientHeight / 3;
  }
  // The current page with its sections, as far as they fit.
  function settle() {
    var here = nav.querySelector('li.here');
    if (!here) return;
    keep(here.querySelector('a'));
    var r = here.getBoundingClientRect(), n = nav.getBoundingClientRect();
    if (r.bottom > n.bottom - 8) nav.scrollTop += Math.min(r.top - n.top - 8, r.bottom - n.bottom + 8);
  }

  // The menu on a narrow screen: the button opens it where you are; a choice, a tap beside it or Escape closes it.
  function open(yes) {
    document.body.classList.toggle('open', yes);
    menu.setAttribute('aria-expanded', yes ? 'true' : 'false');
    if (yes) { settle(); keep(nav.querySelector('a.now')); }
  }
  menu.onclick = function () { open(!document.body.classList.contains('open')); };
  nav.onclick = function (e) { if (e.target.tagName === 'A') open(false); };
  document.addEventListener('click', function (e) {
    if (document.body.classList.contains('open') && !e.target.closest('#nav, #menu')) open(false);
  });
  settle();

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

  // Search. Every word typed has to be in the name; apostrophes and punctuation do not count. First the names
  // that are what was typed or begin with it, then those in which a word begins with it; a match in the middle
  // of a word is shown only when there is nothing better. Among equals: a page, a word the guide files under a
  // section, a section, a row of its home table, and last a row of a table that only repeats it.
  var find = document.getElementById('find'), found = document.getElementById('found'), on = -1, most = 16;
  function plain(text) {
    return text.toLowerCase().replace(/['’`]/g, '').replace(/[^a-z0-9]+/g, ' ').trim().replace(/^(the|a|an|your) /, '');
  }
  function gone(day) { return new Date(day + 'T23:59:59') < new Date(); }
  function tier(q) { return q.x ? 4 : q.h ? (q.h <= 2 ? 0 : q.w ? 1 : 2) : 3; }
  function rank(name, typed, words) {
    if (!words.every(function (w) { return name.indexOf(w) >= 0; })) return 9;
    if (name === typed || name === typed + 's' || name + 's' === typed) return 0;
    if (name.indexOf(typed) === 0) return 1;
    var spaced = ' ' + name;
    return words.every(function (w) { return spaced.indexOf(' ' + w) >= 0; }) ? 2 : 3;
  }
  function clear() { found.innerHTML = ''; on = -1; find.setAttribute('aria-expanded', 'false'); find.removeAttribute('aria-activedescendant'); }
  function chosen() { find.value = ''; clear(); find.blur(); setTimeout(arrive, 0); }
  function search() {
    var typed = plain(find.value), words = typed.split(' ').filter(Boolean);
    clear();
    if (!words.length) return;
    var hits = [];
    QUESTS.forEach(function (q, at) {
      if (q.u && gone(q.u)) return;
      if (!q.s) { q.s = plain(q.n); q.t = q.m ? plain(q.m) : ''; }
      var r = Math.min(rank(q.s, typed, words), q.t ? rank(q.t, typed, words) : 9);
      if (r > 3) return;
      if (r === 1 && q.h && q.h <= 2) r = 0;
      hits.push({ q: q, rank: r, order: r * 10 + tier(q), at: at });
    });
    if (hits.some(function (h) { return h.rank < 3; })) hits = hits.filter(function (h) { return h.rank < 3; });
    hits.sort(function (a, b) {  // pages in the menu's order, the rest the shortest name first
      return a.order - b.order || (tier(a.q) ? a.q.s.length - b.q.s.length : 0) || a.at - b.at;
    });
    hits.slice(0, most).forEach(function (hit, i) {
      var q = hit.q, li = document.createElement('li'), a = document.createElement('a'), kind = document.createElement('i'),
        small = document.createElement('small');
      li.setAttribute('role', 'option'); li.id = 'hit' + i; li.setAttribute('aria-selected', 'false');
      a.href = q.p + '.html' + (q.a ? '#' + q.a : '');
      kind.textContent = q.h ? (q.h <= 2 ? 'Page' : 'Section') : KINDS[q.k || 'quest'] || 'Quest';
      a.appendChild(kind);
      a.appendChild(document.createTextNode(q.n));
      small.textContent = (q.h && q.h <= 2 && PAGES[q.p] === q.n ? '' : PAGES[q.p]) + (q.l ? ', level ' + q.l : '');
      a.appendChild(small);
      a.onclick = chosen;
      li.appendChild(a); found.appendChild(li);
    });
    if (!hits.length || hits.length > most) {
      var note = document.createElement('li');
      note.className = 'note';
      note.textContent = hits.length ? (hits.length - most) + ' more: type another word' : 'Nothing by that name';
      found.appendChild(note);
    }
    find.setAttribute('aria-expanded', 'true');
  }
  find.oninput = search;
  find.onfocus = function () { if (find.value && !found.firstChild) search(); };
  function keys(e) {
    var links = found.querySelectorAll('a');
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      if (!links.length) return;
      if (links[on]) { links[on].classList.remove('on'); links[on].parentNode.setAttribute('aria-selected', 'false'); }
      on = (on + (e.key === 'ArrowDown' ? 1 : -1) + links.length) % links.length;
      var li = links[on].parentNode;
      links[on].classList.add('on'); li.setAttribute('aria-selected', 'true');
      find.setAttribute('aria-activedescendant', li.id);
      if (li.offsetTop < found.scrollTop) found.scrollTop = li.offsetTop;
      else if (li.offsetTop + li.offsetHeight > found.scrollTop + found.clientHeight) found.scrollTop = li.offsetTop + li.offsetHeight - found.clientHeight;
    } else if (e.key === 'Enter' && e.target === find && links.length) {
      location.href = (links[on] || links[0]).href; chosen();
    } else if (e.key === 'Escape') { find.value = ''; clear(); find.focus(); }
  }
  find.onkeydown = keys;
  found.onkeydown = keys;
  document.addEventListener('click', function (e) { if (!e.target.closest('.find')) clear(); });

  // A section with a last day (a calendar of what is coming) is not shown after it, and nothing leads to it.
  Array.prototype.forEach.call(document.querySelectorAll('.until'), function (mark) {
    if (!gone(mark.dataset.until)) return;
    var head = mark.previousElementSibling;
    while (head && !/^H[234]$/.test(head.tagName)) head = head.previousElementSibling;
    if (!head) return;
    var level = head.tagName, el = head, line = head.id && nav.querySelector('a[href="#' + head.id + '"]');
    while (el) {
      var next = el.nextElementSibling;
      el.hidden = true;
      if (!next || (/^H[1234]$/.test(next.tagName) && next.tagName <= level)) break;
      el = next;
    }
    if (line) line.parentNode.hidden = true;
    Array.prototype.forEach.call(document.querySelectorAll('main a[href="#' + head.id + '"]'), function (a) {
      a.replaceWith(document.createTextNode(a.textContent));
    });
  });

  // The picture viewer: the pictures of one group, with the arrow keys. While it is open the page behind it is
  // out of reach.
  var box = document.getElementById('box'), big = box.querySelector('img'), line = box.querySelector('p'), group = [], at = 0,
    shut = document.getElementById('shut'), prev = document.getElementById('prev'), next = document.getElementById('next'), from = null,
    behind = document.querySelectorAll('header, .frame, #top, .skip');
  function hold(yes) {
    Array.prototype.forEach.call(behind, function (el) { el.inert = yes; });
    document.body.style.overflow = yes ? 'hidden' : '';
  }
  function show(i) {
    at = (i + group.length) % group.length;
    var pic = group[at];
    big.onload = function () { big.classList.toggle('tiny', big.naturalWidth < 200); };
    big.src = pic.href;
    big.alt = pic.dataset.cap || '';
    line.textContent = (pic.dataset.cap || '') + ' ';
    if (pic.dataset.credit) {  // a screenshot of the guide's own has none
      var a = document.createElement('a');
      a.href = pic.dataset.page; a.textContent = pic.dataset.credit; a.target = '_blank'; a.rel = 'noopener';
      line.appendChild(document.createTextNode('(from ')); line.appendChild(a); line.appendChild(document.createTextNode(')'));
    }
    prev.hidden = next.hidden = group.length < 2;
    if (box.hidden) { box.hidden = false; hold(true); shut.focus(); }
  }
  function close() { box.hidden = true; hold(false); big.removeAttribute('src'); if (from) from.focus(); }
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
    if (heads.length && window.scrollY > 0 && window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2) {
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
