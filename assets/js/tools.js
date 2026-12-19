// Buyer Help calculators. Runs in the browser only; nothing is sent anywhere.
const $ = id => document.getElementById(id);
const num = id => Math.max(0, parseFloat($(id).value) || 0);
const usd = n => '$' + Math.round(n).toLocaleString('en-US');
const NAMES = {
  'va-home-loans': 'Veterans and VA loans', 'down-payment-assistance': 'Down payment help', 'credit': 'Credit and your rights',
  'land-and-rural': 'Land and rural homes', 'retirement': 'Homes and retirement', 'move-up-buyers': 'Moving up or downsizing',
  'home-equity-and-wealth': 'Building wealth with a home', 'down-payment-funds': 'Saving and seasoning funds'
};

function payment() {
  const price = num('p-price'), down = Math.min(num('p-down'), 100) / 100, r = num('p-rate') / 1200, n = num('p-term') * 12;
  const loan = price * (1 - down);
  const pi = r ? loan * r / (1 - Math.pow(1 + r, -n)) : loan / n;
  const other = num('p-tax') / 12 + num('p-ins') / 12 + num('p-hoa');
  $('p-out').innerHTML = `<strong>${usd(pi + other)} per month</strong><span>Principal and interest ${usd(pi)} · taxes, insurance and HOA ${usd(other)} · loan ${usd(loan)}</span>`;
}
function cash() {
  const price = num('c-price'), down = price * Math.min(num('c-down'), 100) / 100, cc = price * num('c-cc') / 100;
  const need = Math.max(0, down + cc - num('c-dpa') - num('c-sel'));
  $('c-out').innerHTML = `<strong>${usd(need)} estimated cash to close</strong><span>Down payment ${usd(down)} + closing costs ${usd(cc)} − assistance and credits ${usd(num('c-dpa') + num('c-sel'))}</span>`;
}
function deposit() {
  const t = num('d-inc') * 0.5;
  $('d-out').innerHTML = `<strong>Deposits over ${usd(t)} need a paper trail</strong><span>Keep the source documents for any single deposit above this amount.</span>`;
}
function finder() {
  const picked = [...document.querySelectorAll('#t-find input:checked')].map(i => i.value);
  $('f-out').innerHTML = picked.length
    ? '<strong>Start with:</strong><ul>' + picked.map(s => `<li><a href="guides/${s}.html">${NAMES[s]}</a></li>`).join('') + '</ul>'
    : '<span>Check what applies to see your guides.</span>';
}
const wire = (form, fn) => { $(form).addEventListener('input', fn); $(form).addEventListener('submit', e => e.preventDefault()); fn(); };
wire('t-pay', payment); wire('t-cash', cash); wire('t-dep', deposit); wire('t-find', finder);
