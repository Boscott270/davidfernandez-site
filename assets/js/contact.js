// Contact page: prefill from ?topic= or ?about=<listing id>, and a send fallback until a form backend is chosen.
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const p = new URLSearchParams(location.search);
const msg = $('#c-msg');
const topics = { valuation: "I'd like a free valuation of my home at: ", rental: "I'd like to talk about managing my rental at: " };
if (msg && topics[p.get('topic')]) msg.value = topics[p.get('topic')];
if (msg && p.get('about')) fetch('data/listings.json').then(r => r.json()).then(({ items }) => {
  const i = items.find(x => x.id === p.get('about'));
  if (i) msg.value = `I'd like to know more about ${i.address}, ${i.city} AZ ${i.zip} ($${i.price.toLocaleString('en-US')}).`;
}).catch(() => {});
$('#contact-form').addEventListener('submit', e => {
  e.preventDefault();
  const d = new FormData(e.target);
  const body = `${d.get('message')}\n\n${d.get('name')} ${d.get('phone')} ${d.get('email')}`.trim();
  const done = $('#c-done');
  const to = e.target.dataset.to || 'dave@davefernandez.net,JamieJoMahalek@gmail.com';
  const call = e.target.dataset.call || 'Dave at 602.469.7300';
  done.hidden = false;
  done.innerHTML = `Thanks, ${esc(d.get('name'))}. Online sending is being set up, so for now <a href="mailto:${to}?subject=${encodeURIComponent('Website enquiry')}&body=${encodeURIComponent(body)}">email this message</a>, or call ${esc(call)}.`;
});
