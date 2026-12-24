// Small helpers for the site. Pages also work without this file, except search.
(function () {
  const el = (tag, text, attrs = {}) => {
    const e = document.createElement(tag);
    if (text) e.textContent = text;
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    return e;
  };
  const plain = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');

  // Switch all fonts to OpenDyslexic, and remember that on this device.
  const root = document.documentElement, toggle = document.querySelector('.leesknop');
  const showState = () => toggle.setAttribute('aria-checked', root.dataset.letter === 'dyslexie');
  toggle.hidden = false;
  showState();
  toggle.addEventListener('click', () => {
    const on = root.dataset.letter !== 'dyslexie';
    if (on) root.dataset.letter = 'dyslexie'; else delete root.dataset.letter;
    showState();
    try { localStorage.setItem('letter', on ? 'dyslexie' : ''); } catch {}
  });

  // Load the video player only after a click: faster, and no YouTube cookies before that.
  document.addEventListener('click', e => {
    const a = e.target.closest('a.speel');
    if (!a || !a.dataset.embed || e.ctrlKey || e.metaKey) return;
    e.preventDefault();
    const frame = el('iframe', '', {
      src: a.dataset.embed, title: 'Video: ' + a.dataset.titel, allowfullscreen: '',
      allow: 'autoplay; encrypted-media; fullscreen; picture-in-picture',
      referrerpolicy: 'strict-origin-when-cross-origin'
    });
    a.parentNode.replaceChildren(frame);
    frame.focus();
  });

  // Contact form
  document.addEventListener('submit', async e => {
    const form = e.target.closest('form.contact');
    if (!form) return;
    e.preventDefault();
    const status = form.querySelector('.status'), button = form.querySelector('button');
    if (!form.dataset.sleutel) {
      status.textContent = 'Het formulier is nog niet gekoppeld aan een mailbox. Je bericht is niet verstuurd.';
      return;
    }
    button.disabled = true;
    status.textContent = 'Bezig met versturen';
    try {
      const r = await fetch(form.action, { method: 'POST', body: new FormData(form), headers: { Accept: 'application/json' } });
      const answer = await r.json();
      if (!r.ok || !answer.success) throw new Error();
      form.reset();
      status.textContent = 'Je bericht is verstuurd. Bedankt!';
    } catch {
      status.textContent = 'Versturen is niet gelukt. Je tekst staat er nog, probeer het straks opnieuw.';
    }
    button.disabled = false;
  });

  async function search(params) {
    const box = document.getElementById('resultaten');
    if (!box) return;
    const q = (params.get('q') || '').trim(), where = params.get('in');
    document.getElementById('zoek-alles').value = q;
    if (!q) return;
    let index;
    try {
      index = window.ZOEKINDEX || await (await fetch('/zoekindex.json')).json();
    } catch {
      box.replaceChildren(el('p', 'De zoekfunctie kon niet laden. Ververs de pagina om het opnieuw te proberen.'));
      return;
    }
    const words = plain(q).split(/\s+/);
    const part = where === 'archief' ? 'archive' : where === 'videobank' ? 'video' : '';
    const hits = index.filter(g => (!part || g[part]) && words.every(w => plain(g.text).includes(w)))
      .sort((a, b) => plain(b.title).includes(words[0]) - plain(a.title).includes(words[0]));
    const place = where === 'archief' ? ' in het Archief' : where === 'videobank' ? ' in de Videobank' : '';
    const count = hits.length === 1 ? '1 spel' : hits.length + ' spellen';
    box.replaceChildren(el('p', hits.length ? `${count} gevonden voor "${q}"${place}.`
      : `Niets gevonden voor "${q}"${place}. Probeer een korter woord.`));
    const list = el('ul', '', { class: 'resultaten' });
    for (const g of hits) {
      const li = el('li');
      li.append(el('strong', g.title), el('span', g.category));
      const at = plain(g.text).indexOf(words[0]);
      const from = Math.max(0, at - 50);
      li.append(el('p', (from ? '…' : '') + g.text.slice(from, at + 90).trim() + '…'));
      const links = el('p', '', { class: 'links' });
      if (g.video) links.append(el('a', 'Naar de video', { href: g.video }), ' ');
      if (g.archive) links.append(el('a', 'Naar de scan', { href: g.archive }));
      li.append(links);
      list.append(li);
    }
    box.append(list);
  }

  window.zoekNu = search;
  search(new URLSearchParams(location.search));
  document.querySelectorAll('[data-start]').forEach(e => {
    const start = e.dataset.start, now = new Date().getFullYear();
    e.textContent = now > start ? `${start}-${now}` : start;
  });
})();
