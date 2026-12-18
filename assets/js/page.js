import { load, esc, shell, crumbs } from './common.js';
(async () => {
  const site = await shell();
  const title = document.querySelector('h1').textContent;
  crumbs([{ label: 'Home', href: 'index.html' }, { label: title }]);
  const about = new URLSearchParams(location.search).get('about');
  const msg = document.getElementById('message');
  if (about && msg) {
    const { items } = await load('items');
    const it = items.find(i => i.id === about);
    if (it) msg.value = `Hi, I'd like to know more about "${it.title}".`;
  }
  const mail = document.getElementById('mailto');
  if (mail) mail.href = 'mailto:' + site.contact.email;
})();

// Contact form has no server yet: it opens the visitor's email app with the message filled in.
const form = document.getElementById('contact-form');
if (form) form.addEventListener('submit', async e => {
  e.preventDefault();
  const site = await load('site');
  const d = new FormData(form);
  const body = `${d.get('message')}\n\n${d.get('name')}\n${d.get('email')}`;
  location.href = `mailto:${site.contact.email}?subject=${encodeURIComponent('Website enquiry from ' + d.get('name'))}&body=${encodeURIComponent(body)}`;
});
