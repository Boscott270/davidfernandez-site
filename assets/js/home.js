import { load, esc, shell, card } from './common.js';
(async () => {
  const site = await shell();
  document.getElementById('tagline').textContent = site.tagline;
  const { items } = await load('items');
  document.getElementById('featured').innerHTML = [...items].sort((a, b) => b.listed.localeCompare(a.listed)).slice(0, 3).map(card).join('');
  document.getElementById('areas').innerHTML = site.areas.map(a =>
    `<a class="cat" href="search.html?area=${encodeURIComponent(a)}">${esc(a)} <small>${items.filter(i => i.area === a).length}</small></a>`).join('');
  const types = [...new Set(items.map(i => i.type))].sort();
  document.getElementById('htype').innerHTML = '<option value="">Any type</option>' + types.map(t => `<option>${esc(t)}</option>`).join('');
  document.getElementById('harea').innerHTML = '<option value="">Any area</option>' + site.areas.map(a => `<option>${esc(a)}</option>`).join('');
})();
