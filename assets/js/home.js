import { load, esc, shell, card } from './common.js';
(async () => {
  const site = await shell();
  document.getElementById('tagline').textContent = site.tagline;
  const { items } = await load('items');
  document.getElementById('featured').innerHTML = items.filter(i => i.featured).slice(0, 3).map(card).join('');
  const cats = [...new Set(items.map(i => i.category))].sort();
  document.getElementById('cats').innerHTML = cats.map(c =>
    `<a class="cat" href="search.html?category=${encodeURIComponent(c)}">${esc(c)} <small>${items.filter(i => i.category === c).length}</small></a>`).join('');
})();
