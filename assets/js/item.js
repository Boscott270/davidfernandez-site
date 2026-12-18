import { load, esc, money, shell, crumbs, card, specs, lastSearch } from './common.js';
(async () => {
  const site = await shell();
  const id = new URLSearchParams(location.search).get('id');
  const { items } = await load('items');
  const item = items.find(i => i.id === id);
  const main = document.getElementById('item');
  const home = { label: 'Home', href: 'index.html' }, search = { label: 'Search Homes', href: 'search.html' };
  if (!item) {
    crumbs([home, search, { label: 'Not found' }]);
    main.innerHTML = `<h1>Listing not found</h1><p><a href="search.html">Back to all homes</a></p>`;
    return;
  }
  document.title = `${item.address}, ${item.city}`;
  const area = 'search.html?area=' + encodeURIComponent(item.area);
  crumbs([home, search, { label: item.area, href: area }, { label: item.address }]);
  const related = items.filter(i => i.id !== item.id && i.area === item.area).slice(0, 3);
  main.innerHTML = `
    <p><a class="back" href="${esc(lastSearch())}">← Back to results</a></p>
    <p class="price big">${money(item.price)}</p>
    <h1>${esc(item.address)}</h1>
    <p class="meta">${esc(item.city)}, ${esc(item.state)} · <a href="${area}">${esc(item.area)}</a> ·
      <a href="search.html?type=${encodeURIComponent(item.type)}">${esc(item.type)}</a></p>
    <p class="specs big">${esc(specs(item))}</p>
    <p class="lead">${esc(item.summary)}</p>
    <p class="tags">${item.features.map(t => `<a class="tag" href="search.html?features=${encodeURIComponent(t)}">${esc(t)}</a>`).join('')}</p>
    <p class="actions"><a class="button" href="contact.html?about=${encodeURIComponent(item.id)}">Schedule a showing</a>
       <a class="button secondary" href="tel:${esc(site.contact.phone)}">Call ${esc(site.contact.phone)}</a></p>
    ${related.length ? `<h2>More homes in ${esc(item.area)}</h2><div class="grid">${related.map(card).join('')}</div>
      <p><a href="${area}">See all in ${esc(item.area)} →</a></p>` : ''}`;
})();
