// Shared helpers: data loading, header/footer, breadcrumbs and back links.
const DATA = 'data/';
const cache = {};
export async function load(name) {
  if (!cache[name]) cache[name] = fetch(DATA + name + '.json').then(r => {
    if (!r.ok) throw new Error('Could not load ' + name + '.json');
    return r.json();
  });
  return cache[name];
}

export const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const money = n => '$' + Number(n).toLocaleString();

export async function shell() {
  const site = await load('site');
  const here = location.pathname.split('/').pop() || 'index.html';
  document.querySelector('[data-header]').innerHTML = `
    <a class="brand" href="index.html">${esc(site.name)}</a>
    <button class="menu-toggle" aria-expanded="false" aria-controls="nav">Menu</button>
    <nav id="nav"><ul>${site.nav.map(n =>
      `<li><a href="${esc(n.href)}"${n.href === here ? ' aria-current="page"' : ''}>${esc(n.label)}</a></li>`).join('')}</ul></nav>`;
  const btn = document.querySelector('.menu-toggle');
  btn.addEventListener('click', () => {
    const open = btn.getAttribute('aria-expanded') !== 'true';
    btn.setAttribute('aria-expanded', open);
    document.getElementById('nav').classList.toggle('open', open);
  });
  document.querySelector('[data-footer]').innerHTML = `
    <p>&copy; ${new Date().getFullYear()} ${esc(site.name)}${site.brokerage ? ' · ' + esc(site.brokerage) : ''} · <a href="tel:${esc(site.contact.phone)}">${esc(site.contact.phone)}</a></p>
    <p class="links">${site.nav.map(n => `<a href="${esc(n.href)}">${esc(n.label)}</a>`).join(' · ')}</p>`;
  return site;
}

// Breadcrumb trail; the last entry is the current page.
export function crumbs(trail) {
  const el = document.querySelector('[data-crumbs]');
  if (!el) return;
  el.innerHTML = `<ol>${trail.map((c, i) => i === trail.length - 1
    ? `<li aria-current="page">${esc(c.label)}</li>`
    : `<li><a href="${esc(c.href)}">${esc(c.label)}</a></li>`).join('')}</ol>`;
}

// Remember the last search URL so detail pages can link straight back to the same filtered results.
export const rememberSearch = () => sessionStorage.setItem('lastSearch', location.pathname.split('/').pop() + location.search);
export const lastSearch = () => sessionStorage.getItem('lastSearch') || 'search.html';

export const specs = i => [i.beds ? i.beds + ' bd' : '', i.baths ? i.baths + ' ba' : '', i.sqft ? i.sqft.toLocaleString() + ' sqft' : ''].filter(Boolean).join(' · ');
const q = (k, v) => `search.html?${k}=${encodeURIComponent(v)}`;
export function card(item) {
  return `<article class="card">
    <div class="thumb">${item.image ? `<img src="${esc(item.image)}" alt="" loading="lazy">` : `<span>${esc(item.type)}</span>`}</div>
    <div class="body">
      <p class="price">${money(item.price)}</p>
      <h3><a href="item.html?id=${encodeURIComponent(item.id)}">${esc(item.address)}</a></h3>
      <p class="meta">${esc(item.city)}, ${esc(item.state)} · <a href="${q('area', item.area)}">${esc(item.area)}</a></p>
      <p class="specs">${esc(specs(item))}</p>
      <p class="tags"><a class="tag" href="${q('type', item.type)}">${esc(item.type)}</a>${(item.features || []).map(t => `<a class="tag" href="${q('features', t)}">${esc(t)}</a>`).join('')}</p>
    </div>
  </article>`;
}
