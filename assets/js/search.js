// Builds filter controls from data/filters.json and filters data/items.json.
// Every filter state lives in the URL, so any result set is a shareable link
// and the browser Back button returns to the previous filters.
import { load, esc, money, shell, crumbs, card, rememberSearch } from './common.js';

const form = document.getElementById('filters');
const out = document.getElementById('results');
const count = document.getElementById('count');
const pager = document.getElementById('pager');
const chips = document.getElementById('active');
let cfg, items;

const uniq = (field) => [...new Set(items.flatMap(i => [].concat(i[field] ?? [])))].sort();

function buildControls() {
  form.innerHTML = cfg.filters.map(f => {
    const id = 'f-' + f.id;
    if (f.type === 'text') return `<label for="${id}">${esc(f.label)}</label>
      <input type="search" id="${id}" name="${f.id}" placeholder="${esc(f.placeholder || '')}">`;
    if (f.type === 'select') return `<label for="${id}">${esc(f.label)}</label>
      <select id="${id}" name="${f.id}"><option value="">All</option>${uniq(f.field).map(v => `<option>${esc(v)}</option>`).join('')}</select>`;
    if (f.type === 'checkbox') return `<fieldset><legend>${esc(f.label)}</legend>${uniq(f.field).map(v =>
      `<label class="check"><input type="checkbox" name="${f.id}" value="${esc(v)}"> ${esc(v)}</label>`).join('')}</fieldset>`;
    if (f.type === 'min') return `<label for="${id}">${esc(f.label)}</label>
      <select id="${id}" name="${f.id}"><option value="">Any</option>${f.options.map(v => `<option value="${v}">${v}+</option>`).join('')}</select>`;
    if (f.type === 'range') {
      const vals = items.map(i => Number(i[f.field])), lo = Math.min(...vals), hi = Math.max(...vals);
      f.min = lo; f.max = hi;
      return `<fieldset><legend>${esc(f.label)}</legend><div class="range">
        <input type="number" name="${f.id}-min" aria-label="${esc(f.label)} minimum" placeholder="${lo}" min="${lo}" max="${hi}" step="${f.step || 1}">
        <span>to</span>
        <input type="number" name="${f.id}-max" aria-label="${esc(f.label)} maximum" placeholder="${hi}" min="${lo}" max="${hi}" step="${f.step || 1}"></div></fieldset>`;
    }
    return '';
  }).join('') + `<label for="f-sort">Sort by</label><select id="f-sort" name="sort">${cfg.sort.map(s => `<option value="${s.id}">${esc(s.label)}</option>`).join('')}</select>
    <button type="reset" class="secondary">Clear all</button>`;
}

function readUrl() {
  const p = new URLSearchParams(location.search);
  for (const el of form.elements) {
    if (!el.name) continue;
    if (el.type === 'checkbox') el.checked = p.getAll(el.name).includes(el.value);
    else el.value = p.get(el.name) ?? (el.name === 'sort' ? cfg.sort[0].id : '');
  }
  return p;
}

function writeUrl(page = 1) {
  const p = new URLSearchParams();
  for (const el of form.elements) {
    if (!el.name || (el.type === 'checkbox' && !el.checked) || el.value === '') continue;
    if (el.name === 'sort' && el.value === cfg.sort[0].id) continue;
    p.append(el.name, el.value);
  }
  if (page > 1) p.set('page', page);
  const qs = p.toString();
  history.pushState(null, '', qs ? '?' + qs : location.pathname);
  render();
}

function matches(item, p) {
  return cfg.filters.every(f => {
    if (f.type === 'text') {
      const q = (p.get(f.id) || '').trim().toLowerCase();
      if (!q) return true;
      const hay = f.fields.map(k => [].concat(item[k] ?? []).join(' ')).join(' ').toLowerCase();
      return q.split(/\s+/).every(w => hay.includes(w));
    }
    if (f.type === 'select') { const v = p.get(f.id); return !v || [].concat(item[f.field]).includes(v); }
    if (f.type === 'checkbox') {
      const want = p.getAll(f.id); if (!want.length) return true;
      const have = [].concat(item[f.field] ?? []);
      return f.match === 'any' ? want.some(w => have.includes(w)) : want.every(w => have.includes(w));
    }
    if (f.type === 'min') { const v = p.get(f.id); return !v || Number(item[f.field]) >= Number(v); }
    if (f.type === 'range') {
      const v = Number(item[f.field]), lo = p.get(f.id + '-min'), hi = p.get(f.id + '-max');
      return (lo === null || v >= Number(lo)) && (hi === null || v <= Number(hi));
    }
    return true;
  });
}

function render() {
  const p = readUrl();
  rememberSearch();
  const s = cfg.sort.find(x => x.id === p.get('sort')) || cfg.sort[0];
  const list = items.filter(i => matches(i, p)).sort((a, b) => {
    const x = a[s.field], y = b[s.field];
    const c = typeof x === 'string' ? x.localeCompare(y) : (x > y) - (x < y);
    return s.dir === 'desc' ? -c : c;
  });
  const pages = Math.max(1, Math.ceil(list.length / cfg.pageSize));
  const page = Math.min(pages, Math.max(1, Number(p.get('page')) || 1));
  const shown = list.slice((page - 1) * cfg.pageSize, page * cfg.pageSize);

  count.textContent = `${list.length} result${list.length === 1 ? '' : 's'}`;
  out.innerHTML = shown.length ? shown.map(card).join('') : `<p class="empty">No homes match. Try removing a filter.</p>`;

  // Active filter chips, each one a link that removes just that filter.
  const active = [];
  for (const [k, v] of p) {
    if (k === 'sort' || k === 'page') continue;
    const q = new URLSearchParams(p); q.delete('page');
    const rest = q.getAll(k).filter(x => x !== v); q.delete(k); rest.forEach(x => q.append(k, x));
    const f = cfg.filters.find(f => k === f.id || k.startsWith(f.id + '-'));
    const label = f?.type === 'range' ? `${f.label} ${k.endsWith('min') ? '≥' : '≤'} ${money(v)}` : f?.type === 'min' ? `${v}+ ${f.label.toLowerCase()}` : v;
    active.push(`<a class="chip" href="?${q}" aria-label="Remove filter ${esc(label)}">${esc(label)} ✕</a>`);
  }
  chips.innerHTML = active.join('');

  pager.innerHTML = pages > 1 ? Array.from({ length: pages }, (_, i) => i + 1).map(n => {
    const q = new URLSearchParams(p); n > 1 ? q.set('page', n) : q.delete('page');
    return n === page ? `<span aria-current="page">${n}</span>` : `<a href="?${q}">${n}</a>`;
  }).join('') : '';
  document.title = (p.get('q') ? `"${p.get('q')}" · ` : '') + 'Search Homes';
}

(async () => {
  await shell();
  crumbs([{ label: 'Home', href: 'index.html' }, { label: 'Search Homes' }]);
  try {
    [cfg, { items }] = await Promise.all([load('filters'), load('items')]);
  } catch (e) { out.innerHTML = `<p class="empty">${esc(e.message)}</p>`; return; }
  buildControls();
  let t;
  form.addEventListener('input', e => { clearTimeout(t); t = setTimeout(() => writeUrl(), e.target.type === 'search' || e.target.type === 'number' ? 300 : 0); });
  form.addEventListener('reset', () => setTimeout(() => { history.pushState(null, '', location.pathname); render(); }));
  form.addEventListener('submit', e => e.preventDefault());
  document.addEventListener('click', e => {
    const a = e.target.closest('#active a, #pager a');
    if (a) { e.preventDefault(); history.pushState(null, '', a.getAttribute('href')); render(); window.scrollTo({ top: 0 }); }
  });
  window.addEventListener('popstate', render);
  render();
})();
