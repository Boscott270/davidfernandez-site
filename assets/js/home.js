// Home and Rentals pages: newest listings, featured areas, investor stats.
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const money = n => '$' + Math.round(n).toLocaleString('en-US');
const specs = i => [i.beds ? `${i.beds} bd` : '', i.baths ? `${i.baths} ba` : '', i.sqft ? `${i.sqft.toLocaleString('en-US')} sq ft` : ''].filter(Boolean).join(' · ');

(async () => {
  let items;
  try { items = (await (await fetch('data/listings.json')).json()).items; } catch { return; }
  const f = $('#featured');
  if (f) f.innerHTML = items.filter(i => i.status === 'Active' && i.days_on_market != null).sort((a, b) => a.days_on_market - b.days_on_market).slice(0, 4).map(i => `
    <article class="card"><a class="thumb" href="listings/${esc(i.id)}.html" style="--tint:#d92228" aria-label="${esc(i.address)}">
      <svg viewBox="0 0 48 48" aria-hidden="true"><path d="M6 22 24 8l18 14M10 20v20h28V20M20 40V28h8v12"/></svg>${i.new_construction ? '<span class="new">New build</span>' : ''}</a>
      <div class="body"><p class="price">${money(i.price)}</p><h3><a href="listings/${esc(i.id)}.html">${esc(i.address)}</a></h3>
      <p class="meta">${esc(i.city)}, AZ ${esc(i.zip)}</p><p class="specs">${esc(specs(i))}</p></div></article>`).join('');
  const a = $('#areas');
  if (a) a.innerHTML = [...new Set(items.map(i => i.city))].sort().map(c => `<li><a href="search.html?city=${encodeURIComponent(c)}">${esc(c)}</a></li>`).join('');
  const st = $('#stats');
  if (st) {
    const c = items.filter(i => i.commercial);
    const cap = c.length ? (c.reduce((s, i) => s + i.commercial.cap_rate, 0) / c.length).toFixed(1) + '%' : '–';
    st.innerHTML = [[c.length, 'income properties in the search'], [cap, 'average cap rate'], [new Set(c.map(i => i.zip)).size, 'zip codes']]
      .map(([n, l]) => `<div><b>${esc(n)}</b><span>${esc(l)}</span></div>`).join('');
  }
})();
