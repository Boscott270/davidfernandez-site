import { load, shell, crumbs } from './common.js';
(async () => {
  const site = await shell();
  const title = document.querySelector('h1').textContent;
  crumbs([{ label: 'Home', href: 'index.html' }, { label: title }]);
  document.querySelectorAll('[data-phone]').forEach(a => { a.href = 'tel:' + site.contact.phone; a.textContent = site.contact.phone; });
  const topics = { valuation: "Hi, I'd like a free valuation of my home at: ", alerts: "Please sign me up for listing alerts. I'm looking for: ", rental: "I'd like to talk about managing my rental property at: " };
  const topic = new URLSearchParams(location.search).get('topic');
  const m = document.getElementById('message');
  if (m && topics[topic]) m.value = topics[topic];
  const about = new URLSearchParams(location.search).get('about');
  const msg = document.getElementById('message');
  if (about && msg) {
    const { items } = await load('items');
    const it = items.find(i => i.id === about);
    if (it) msg.value = `Hi, I'd like to schedule a showing of ${it.address}, ${it.city}.`;
  }
})();

// Contact form has no server yet. It opens the visitor's email app when an email is set in data/site.json,
// otherwise it opens a text message to the team's phone.
const form = document.getElementById('contact-form');
if (form) form.addEventListener('submit', async e => {
  e.preventDefault();
  const site = await load('site');
  const d = new FormData(form);
  const body = `${d.get('message')}\n\n${d.get('name')}\n${d.get('email')}\n${d.get('phone') || ''}`;
  location.href = site.contact.email
    ? `mailto:${site.contact.email}?subject=${encodeURIComponent('Website enquiry from ' + d.get('name'))}&body=${encodeURIComponent(body)}`
    : `sms:${site.contact.phone}?&body=${encodeURIComponent(body)}`;
});
