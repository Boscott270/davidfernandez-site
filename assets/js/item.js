import { load, esc, money, shell, crumbs, card, lastSearch } from './common.js';
(async () => {
  await shell();
  const id = new URLSearchParams(location.search).get('id');
  const { items } = await load('items');
  const item = items.find(i => i.id === id);
  const main = document.getElementById('item');
  if (!item) {
    crumbs([{ label: 'Home', href: 'index.html' }, { label: 'Browse', href: 'search.html' }, { label: 'Not found' }]);
    main.innerHTML = `<h1>Not found</h1><p><a href="search.html">Back to all results</a></p>`;
    return;
  }
  document.title = item.title;
  crumbs([{ label: 'Home', href: 'index.html' }, { label: 'Browse', href: 'search.html' },
    { label: item.category, href: 'search.html?category=' + encodeURIComponent(item.category) }, { label: item.title }]);
  const related = items.filter(i => i.id !== item.id && i.category === item.category).slice(0, 3);
  main.innerHTML = `
    <p><a class="back" href="${esc(lastSearch())}">← Back to results</a></p>
    <h1>${esc(item.title)}</h1>
    <p class="meta"><a href="search.html?category=${encodeURIComponent(item.category)}">${esc(item.category)}</a> ·
      <a href="search.html?location=${encodeURIComponent(item.location)}">${esc(item.location)}</a></p>
    <p class="lead">${esc(item.summary)}</p>
    <p class="price big">${money(item.price)}</p>
    <p class="tags">${item.tags.map(t => `<a class="tag" href="search.html?tags=${encodeURIComponent(t)}">${esc(t)}</a>`).join('')}</p>
    <p><a class="button" href="contact.html?about=${encodeURIComponent(item.id)}">Ask about this</a></p>
    ${related.length ? `<h2>More in ${esc(item.category)}</h2><div class="grid">${related.map(card).join('')}</div>` : ''}`;
})();
