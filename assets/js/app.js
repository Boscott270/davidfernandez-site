// Property search. Filters are built from data/filters.json and run against data/listings.json
// (a local cache of the MLS / ATTOM / Regrid feeds), so clicking filters never calls a paid API.
// Filter state is kept in the URL query string, so every search is a shareable, bookmarkable link.

const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const money = n => n == null ? '' : '$' + Math.round(n).toLocaleString('en-US');
const short = n => n >= 1e6 ? '$' + (n / 1e6).toFixed(n >= 1e7 ? 0 : 2).replace(/\.?0+$/, '') + 'M' : '$' + Math.round(n / 1e3) + 'k';
const num = n => Number(n).toLocaleString('en-US');

// Read a dotted path; arrays are flattened, so "schools.name" gives every school name.
function get(obj, path) {
  let vals = [obj];
  for (const k of path.split('.')) vals = vals.flatMap(v => v == null ? [] : Array.isArray(v[k]) ? v[k] : [v[k]]);
  return vals.filter(v => v != null);
}
const one = (o, p) => get(o, p)[0];

let cfg, items, allFilters, map, layer, markers = {};
const state = { params: new URLSearchParams(), page: 1, view: 'split' };

// ---------- URL state (wrapped, because some hosts sandbox history) ----------
function readUrl() { try { state.params = new URLSearchParams(location.search); } catch { state.params = new URLSearchParams(); } state.page = Number(state.params.get('page')) || 1; }
function writeUrl() {
  const qs = state.params.toString();
  try { history.replaceState(null, '', (qs ? '?' + qs : location.pathname) + location.hash); } catch {}
}

// ---------- build filter controls ----------
function uniq(field) {
  return [...new Set(items.flatMap(i => get(i, field)))].sort((a, b) => typeof a === 'number' ? a - b : String(a).localeCompare(b));
}
function bounds(field) { const v = items.flatMap(i => get(i, field)).map(Number).filter(Number.isFinite); return [Math.min(...v), Math.max(...v)]; }
const fmt = (f, v) => f.format === 'money' ? money(v) : num(v);
const compact = (f, v) => f.format === 'money' ? (v >= 1000 ? short(v) : money(v)) : num(v);

function control(f) {
  const id = 'f-' + f.id;
  switch (f.type) {
    case 'text': return `<label for="${id}">${esc(f.label)}</label><input type="search" id="${id}" name="${f.id}" placeholder="${esc(f.placeholder || '')}">`;
    case 'select': return `<label for="${id}">${esc(f.label)}</label><select id="${id}" name="${f.id}"><option value="">Any</option>${uniq(f.field).map(v => `<option>${esc(v)}</option>`).join('')}</select>`;
    case 'min': return `<label for="${id}">${esc(f.label)}</label><select id="${id}" name="${f.id}"><option value="">Any</option>${f.options.map(v => `<option value="${v}">${v}+</option>`).join('')}</select>`;
    case 'bool': return `<label class="check"><input type="checkbox" id="${id}" name="${f.id}" value="1"> ${esc(f.label)}</label>`;
    case 'multi': {
      const opts = uniq(f.field);
      return `<fieldset><legend>${esc(f.label)}</legend><div class="opts">${opts.map((v, i) =>
        `<label class="opt"><input type="checkbox" name="${f.id}" value="${esc(v)}" id="${id}-${i}"><span>${esc(v)}</span></label>`).join('')}</div></fieldset>`;
    }
    case 'range': {
      const [lo, hi] = bounds(f.field);
      const box = (end, ph) => `<input type="number" inputmode="decimal" id="${id}-${end}" name="${f.id}-${end}" aria-label="${esc(f.label)} ${end}imum" placeholder="${esc(ph)}" step="${f.step || 1}">`;
      return `<fieldset><legend>${esc(f.label)}</legend><div class="range">${f.maxOnly ? `<span>up to</span>${box('max', 'Any')}` : `${box('min', compact(f, lo))}<span>to</span>${box('max', compact(f, hi))}`}</div></fieldset>`;
    }
    case 'school': return `<fieldset><legend>${esc(f.label)}</legend>
      <div class="range"><select id="${id}-level" name="${f.id}-level" aria-label="School level"><option value="">Any level</option><option value="elementary">Elementary</option><option value="middle">Middle</option><option value="high">High</option></select></div>
      <div class="range"><select id="${id}-rating" name="${f.id}-rating" aria-label="Minimum school rating"><option value="">Any rating</option>${f.ratings.map(r => `<option value="${r}">Rated ${r}+</option>`).join('')}</select>
      <select id="${id}-dist" name="${f.id}-dist" aria-label="Maximum distance to school"><option value="">Any distance</option>${f.distances.map(d => `<option value="${d}">Within ${d} mi</option>`).join('')}</select></div></fieldset>`;
  }
  return '';
}

function buildFilters() {
  $('#filters').innerHTML = cfg.groups.map(g => `<details class="group"${g.open ? ' open' : ''}><summary>${esc(g.label)}</summary><div class="group-body">${g.filters.map(control).join('')}</div></details>`).join('');
  $('#sort').innerHTML = cfg.sort.map(s => `<option value="${s.id}">${esc(s.label)}</option>`).join('');
  $('#qtype').innerHTML += uniq('type').map(t => `<option>${esc(t)}</option>`).join('');
}

function paramsToForm() {
  const p = state.params;
  for (const el of $('#filters').elements) {
    if (!el.name) continue;
    if (el.type === 'checkbox') el.checked = p.getAll(el.name).includes(el.value);
    else el.value = p.get(el.name) ?? '';
  }
  $('#sort').value = p.get('sort') || cfg.sort[0].id;
}
function formToParams() {
  const p = new URLSearchParams();
  for (const el of $('#filters').elements) {
    if (!el.name || (el.type === 'checkbox' && !el.checked) || el.value === '') continue;
    p.append(el.name, el.value);
  }
  if ($('#sort').value !== cfg.sort[0].id) p.set('sort', $('#sort').value);
  state.params = p; state.page = 1;
}

// ---------- matching ----------
function test(item, f, p) {
  switch (f.type) {
    case 'text': {
      const q = (p.get(f.id) || '').trim().toLowerCase();
      if (!q) return true;
      const hay = f.fields.flatMap(k => get(item, k)).join(' ').toLowerCase();
      return q.split(/\s+/).every(w => hay.includes(w));
    }
    case 'select': { const v = p.get(f.id); return !v || get(item, f.field).map(String).includes(v); }
    case 'min': { const v = p.get(f.id); return !v || Number(one(item, f.field) ?? -Infinity) >= Number(v); }
    case 'bool': { if (!p.get(f.id)) return true; const v = !!one(item, f.field); return f.invert ? one(item, f.field) === false : v; }
    case 'multi': {
      const want = p.getAll(f.id); if (!want.length) return true;
      const have = get(item, f.field).map(String);
      return f.match === 'all' ? want.every(w => have.includes(w)) : want.some(w => have.includes(w));
    }
    case 'range': {
      const lo = p.get(f.id + '-min'), hi = p.get(f.id + '-max');
      if (lo === null && hi === null) return true;
      const v = one(item, f.field);
      if (v == null) return false;
      return (lo === null || v >= Number(lo)) && (hi === null || v <= Number(hi));
    }
    case 'school': {
      const lv = p.get(f.id + '-level'), r = p.get(f.id + '-rating'), d = p.get(f.id + '-dist');
      if (!lv && !r && !d) return true;
      return (item.schools || []).some(s => (!lv || s.level === lv) && (!r || s.rating >= Number(r)) && (!d || s.distance_mi <= Number(d)));
    }
  }
  return true;
}
const results = () => {
  const p = state.params;
  const s = cfg.sort.find(x => x.id === p.get('sort')) || cfg.sort[0];
  return items.filter(i => allFilters.every(f => test(i, f, p))).sort((a, b) => {
    const x = one(a, s.field), y = one(b, s.field);
    if (x == null) return 1; if (y == null) return -1;
    const c = typeof x === 'string' ? x.localeCompare(y) : x - y;
    return s.dir === 'desc' ? -c : c;
  });
};

// ---------- rendering ----------
const specs = i => [i.beds ? `${i.beds} bd` : '', i.baths ? `${i.baths} ba` : '', i.sqft ? `${num(i.sqft)} sq ft` : '', i.type === 'Land' && i.lot_sqft ? `${(i.lot_sqft / 43560).toFixed(2)} acres` : ''].filter(Boolean).join(' · ');
const TYPE_TINT = { 'Single Family': '#ff7a3d', Townhouse: '#c8553d', Condo: '#7a3b3f', 'Multi-Family': '#3d7ea6', Land: '#b98b4e', Manufactured: '#8a6d5a', Commercial: '#10242e' };
const glyph = t => t === 'Land' ? '<path d="M4 40 18 22l8 10 6-6 12 14z"/>' : t === 'Commercial' ? '<path d="M8 40V12h20v28M28 40V22h14v18M12 18h4M20 18h4M12 26h4M20 26h4M12 34h4M20 34h4"/>' : '<path d="M6 22 24 8l18 14M10 20v20h28V20M20 40V28h8v12"/>';

function card(i) {
  const best = Math.max(0, ...(i.schools || []).map(s => s.rating));
  return `<article class="card" data-id="${esc(i.id)}">
    <button type="button" class="thumb" style="--tint:${TYPE_TINT[i.type] || '#ff7a3d'}" data-open="${esc(i.id)}" aria-label="View ${esc(i.address)}">
      <svg viewBox="0 0 48 48" aria-hidden="true">${glyph(i.type)}</svg>
      <span class="status s-${esc(i.status.toLowerCase().replace(/\W+/g, '-'))}">${esc(i.status)}</span>
      ${i.new_construction ? '<span class="new">New build</span>' : ''}
    </button>
    <div class="body">
      <p class="price">${money(i.price)}</p>
      <h3><a href="listings/${esc(i.id)}.html" data-open="${esc(i.id)}">${esc(i.address)}</a></h3>
      <p class="meta">${esc(i.city)}, AZ ${esc(i.zip)}</p>
      <p class="specs">${esc(specs(i))}</p>
      <p class="tags">${[i.style, i.type, i.year_built && 'Built ' + i.year_built, i.hoa_monthly ? 'HOA ' + money(i.hoa_monthly) + '/mo' : (i.type !== 'Land' && i.type !== 'Commercial' ? 'No HOA' : ''), best ? 'Schools to ' + best + '/10' : '', i.commercial ? 'Cap ' + i.commercial.cap_rate + '%' : ''].filter(Boolean).map(t => `<span>${esc(t)}</span>`).join('')}</p>
    </div>
  </article>`;
}

function chipLabel(k, v) {
  const id = k.replace(/-(min|max|level|rating|dist)$/, '');
  const f = allFilters.find(x => x.id === id);
  if (!f) return v;
  if (f.type === 'range') return `${f.label} ${k.endsWith('-min') ? 'from' : 'up to'} ${fmt(f, v)}`;
  if (f.type === 'min') return `${v}+ ${f.label.toLowerCase()}`;
  if (f.type === 'bool') return f.label;
  if (f.type === 'school') return k.endsWith('rating') ? `School rated ${v}+` : k.endsWith('dist') ? `School within ${v} mi` : `${v[0].toUpperCase() + v.slice(1)} school`;
  if (f.type === 'text') return `"${v}"`;
  return v;
}

function render() {
  const list = results();
  const size = cfg.pageSize, pages = Math.max(1, Math.ceil(list.length / size));
  state.page = Math.min(state.page, pages);
  const shown = list.slice((state.page - 1) * size, state.page * size);
  $('#count').textContent = `${list.length} ${list.length === 1 ? 'property' : 'properties'}`;
  $('#cards').innerHTML = shown.length ? shown.map(card).join('') : `<p class="empty">Nothing matches every filter. Try removing one of the filters above.</p>`;
  $('#chips').innerHTML = [...state.params].filter(([k]) => k !== 'sort' && k !== 'page').map(([k, v]) =>
    `<button type="button" class="chip" data-k="${esc(k)}" data-v="${esc(v)}" aria-label="Remove ${esc(chipLabel(k, v))}">${esc(chipLabel(k, v))} <span aria-hidden="true">×</span></button>`).join('');
  $('#pager').innerHTML = pages > 1 ? Array.from({ length: pages }, (_, i) => `<button type="button" data-page="${i + 1}"${i + 1 === state.page ? ' aria-current="page"' : ''}>${i + 1}</button>`).join('') : '';
  if (state.page > 1) state.params.set('page', state.page); else state.params.delete('page');
  writeUrl();
  drawMap(list);
}

// ---------- map ----------
function initMap() {
  if (!window.L) { $('#map').innerHTML = '<p class="empty">Map could not load.</p>'; return; }
  map = L.map('map', { scrollWheelZoom: false, zoomControl: true }).setView([33.5, -111.95], 9);
  L.tileLayer('https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png', {
    maxZoom: 19, subdomains: 'abcd',
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>'
  }).addTo(map);
  layer = L.layerGroup().addTo(map);
  // City labels so the map still reads if tiles are blocked.
  for (const [n, la, ln] of [['Phoenix', 33.448, -112.074], ['Scottsdale', 33.494, -111.926], ['Mesa', 33.415, -111.831], ['Chandler', 33.306, -111.841], ['Glendale', 33.538, -112.186], ['Cave Creek', 33.833, -111.951], ['Goodyear', 33.435, -112.358], ['Sedona', 34.870, -111.761], ['Tucson', 32.222, -110.975]])
    L.marker([la, ln], { icon: L.divIcon({ className: 'city', html: `<span>${n}</span>`, iconSize: null }), interactive: false, keyboard: false }).addTo(map);
}
function drawMap(list) {
  if (!map) return;
  layer.clearLayers(); markers = {};
  const pts = list.filter(i => i.lat && i.lng);
  for (const i of pts) {
    const m = L.marker([i.lat, i.lng], { icon: L.divIcon({ className: 'pin', html: `<span>${short(i.price)}</span>`, iconSize: null }), title: i.address, alt: `${i.address}, ${money(i.price)}` });
    m.on('click', () => openDetail(i.id));
    m.addTo(layer); markers[i.id] = m;
  }
  if (pts.length) map.fitBounds(L.latLngBounds(pts.map(i => [i.lat, i.lng])), { padding: [30, 30], maxZoom: 13 });
}
function highlight(id, on) { const m = markers[id]; m?.getElement()?.classList.toggle('hot', on); if (on) m?.setZIndexOffset(1000); else m?.setZIndexOffset(0); }

// ---------- detail panel ----------
function row(label, val) { return val === '' || val == null ? '' : `<div><dt>${esc(label)}</dt><dd>${esc(val)}</dd></div>`; }
function openDetail(id) {
  const i = items.find(x => x.id === id); if (!i) return;
  const o = i.ownership || {}, c = i.commercial;
  $('#d-body').innerHTML = `
    <div class="d-head"><div><p class="price big">${money(i.price)}</p><h2 id="d-title">${esc(i.address)}</h2><p class="meta">${esc(i.city)}, AZ ${esc(i.zip)} · ${esc(i.county)} County · ${esc(i.status)}${i.mls_number ? ' · MLS ' + esc(i.mls_number) : ''}</p></div>
      <button type="button" class="close" data-close aria-label="Close">×</button></div>
    <p class="specs big">${esc(specs(i))}</p>
    <p>${esc(i.remarks)}</p>
    <p class="tags">${i.features.map(t => `<span>${esc(t)}</span>`).join('')}</p>
    <h3>Home</h3><dl class="facts">${row('Type', i.type)}${row('Style', i.style)}${row('Year built', i.year_built)}${row('New construction', i.new_construction ? 'Yes' : 'No')}${row('Stories', i.stories)}${row('Garage', i.garage_spaces ? i.garage_spaces + ' spaces' : '')}${row('Days on market', i.days_on_market)}</dl>
    <h3>Costs</h3><dl class="facts">${row('HOA', i.hoa_monthly ? money(i.hoa_monthly) + ' / month' : 'None')}${row('Property tax', money(i.tax_annual) + ' / year')}</dl>
    <h3>Lot and zoning</h3><dl class="facts">${row('Lot size', i.lot_sqft ? num(i.lot_sqft) + ' sq ft' : '')}${row('Lot dimensions', i.lot_dimensions)}${row('Zoning', i.zoning)}${row('County land use', i.land_use_code)}</dl>
    <h3>Schools</h3><table class="schools"><thead><tr><th>School</th><th>Grades</th><th>Rating</th><th>Distance</th></tr></thead><tbody>${(i.schools || []).map(s => `<tr><td>${esc(s.name)}</td><td>${esc(s.grades)}</td><td><b class="r r${s.rating >= 8 ? 'h' : s.rating >= 6 ? 'm' : 'l'}">${s.rating}/10</b></td><td>${s.distance_mi} mi</td></tr>`).join('')}</tbody></table>
    <p class="small">District: ${esc(i.school_district)}</p>
    ${c ? `<h3>Investment</h3><dl class="facts">${row('Cap rate', c.cap_rate + '%')}${row('NOI', money(c.noi) + ' / year')}${row('Clear height', c.clear_height_ft ? c.clear_height_ft + ' ft' : '')}${row('Rail access', c.rail_access ? 'Yes' : 'No')}${row('Utilities', (c.utilities || []).join(', '))}</dl>` : ''}
    <h3>Ownership and tax</h3><dl class="facts">${row('Owner type', o.owner_type)}${row('Owner occupied', o.owner_occupied ? 'Yes' : 'No')}${row('Estimated equity', o.equity_pct != null ? o.equity_pct + '%' : '')}${row('Mortgage balance', o.mortgage_balance ? money(o.mortgage_balance) : 'None recorded')}${row('Tax lien', o.tax_lien ? 'Yes' : 'No')}${row('Years owned', o.years_owned)}</dl>
    <div class="d-actions"><a class="btn" href="#contact" data-ask="${esc(i.id)}">Ask about this property</a>
      <a class="btn ghost-btn" href="listings/${esc(i.id)}.html">Full listing page</a>
      <a class="link" href="https://www.google.com/maps/search/?api=1&query=${i.lat},${i.lng}" target="_blank" rel="noopener">Open in Google Maps</a></div>`;
  const d = $('#detail');
  if (!d.open) d.showModal();
}

// ---------- events ----------
function bind() {
  let t;
  const apply = () => { formToParams(); render(); };
  $('#filters').addEventListener('input', e => { clearTimeout(t); t = setTimeout(apply, /search|number/.test(e.target.type) ? 300 : 0); });
  $('#filters').addEventListener('submit', e => e.preventDefault());
  $('#sort').addEventListener('change', apply);
  $('#clear').addEventListener('click', () => { state.params = new URLSearchParams(); state.page = 1; paramsToForm(); render(); });
  $('#chips').addEventListener('click', e => {
    const b = e.target.closest('.chip'); if (!b) return;
    const { k, v } = b.dataset, rest = state.params.getAll(k).filter(x => x !== v);
    state.params.delete(k); rest.forEach(x => state.params.append(k, x)); state.page = 1;
    paramsToForm(); render();
  });
  $('#pager').addEventListener('click', e => { const b = e.target.closest('[data-page]'); if (!b) return; state.page = Number(b.dataset.page); render(); $('#search').scrollIntoView({ behavior: 'smooth' }); });
  document.addEventListener('click', e => {
    const o = e.target.closest('[data-open]');
    if (o) { e.preventDefault(); openDetail(o.dataset.open); return; }
    if (e.target.closest('[data-close]') || e.target === $('#detail')) $('#detail').close();
    const ask = e.target.closest('[data-ask]');
    if (ask) { const i = items.find(x => x.id === ask.dataset.ask); $('#detail').close(); $('#c-msg').value = `I'd like to know more about ${i.address}, ${i.city} AZ ${i.zip} (${money(i.price)}).`; }
    const topic = e.target.closest('[data-topic]');
    if (topic) $('#c-msg').value = { valuation: "I'd like a free valuation of my home at: ", rental: "I'd like to talk about managing my rental at: " }[topic.dataset.topic] || '';
  });
  $('#cards').addEventListener('mouseover', e => { const c = e.target.closest('.card'); if (c) highlight(c.dataset.id, true); });
  $('#cards').addEventListener('mouseout', e => { const c = e.target.closest('.card'); if (c) highlight(c.dataset.id, false); });
  document.querySelectorAll('.views button').forEach(b => b.addEventListener('click', () => {
    document.querySelectorAll('.views button').forEach(x => x.setAttribute('aria-pressed', x === b));
    $('.panes').dataset.view = b.dataset.view; map?.invalidateSize();
  }));
  $('#toggle-filters').addEventListener('click', e => {
    const open = e.currentTarget.getAttribute('aria-expanded') !== 'true';
    e.currentTarget.setAttribute('aria-expanded', open); $('#filter-panel').classList.toggle('open', open);
  });
  $('#quick').addEventListener('submit', e => {
    e.preventDefault();
    const p = new URLSearchParams();
    if ($('#qq').value.trim()) p.set('q', $('#qq').value.trim());
    if ($('#qtype').value) p.set('type', $('#qtype').value);
    if ($('#qmax').value) p.set('price-max', $('#qmax').value);
    state.params = p; state.page = 1; paramsToForm(); render();
    $('#search').scrollIntoView({ behavior: 'smooth' });
  });
  $('#contact-form').addEventListener('submit', e => {
    e.preventDefault();
    const d = new FormData(e.target);
    const body = `${d.get('message')}\n\n${d.get('name')} ${d.get('phone')} ${d.get('email')}`.trim();
    const done = $('#c-done');
    done.hidden = false;
    done.innerHTML = `Thanks, ${esc(d.get('name'))}. Online sending is being set up, so for now <a href="sms:+16029103002?&body=${encodeURIComponent(body)}">text this message</a> or call 602-910-3002.`;
  });
}

function extras() {
  const areas = [...new Set(items.map(i => i.city))].sort();
  $('#areas').innerHTML = areas.map(a => `<li><a href="?city=${encodeURIComponent(a)}#search" data-city="${esc(a)}">${esc(a)}</a></li>`).join('');
  $('#areas').addEventListener('click', e => { const a = e.target.closest('[data-city]'); if (!a) return; e.preventDefault(); state.params = new URLSearchParams({ city: a.dataset.city }); paramsToForm(); render(); $('#search').scrollIntoView({ behavior: 'smooth' }); });
  const c = items.filter(i => i.commercial);
  const avgCap = c.length ? (c.reduce((s, i) => s + i.commercial.cap_rate, 0) / c.length).toFixed(1) : '–';
  $('#stats').innerHTML = [[items.length, 'properties in the search'], [new Set(items.map(i => i.zip)).size, 'Arizona zip codes'], [avgCap + '%', 'average cap rate, income listings']]
    .map(([n, l]) => `<div><b>${esc(n)}</b><span>${esc(l)}</span></div>`).join('');
}

(async () => {
  try {
    const [f, l] = await Promise.all(['data/filters.json', 'data/listings.json'].map(u => fetch(u).then(r => { if (!r.ok) throw new Error(u); return r.json(); })));
    cfg = f; items = l.items;
  } catch (e) { $('#cards').innerHTML = `<p class="empty">Listings could not load (${esc(e.message)}).</p>`; return; }
  for (const i of items) i._bestSchool = Math.max(0, ...(i.schools || []).filter(s => s.distance_mi <= 3).map(s => s.rating));
  allFilters = cfg.groups.flatMap(g => g.filters);
  buildFilters(); readUrl(); paramsToForm(); initMap(); bind(); extras(); render();
})();
