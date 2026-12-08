// Поиск по ленте рекомендаций (демо без бэкенда)
const input = document.getElementById('search-input');
const form = document.getElementById('search-form');
const cards = document.querySelectorAll('#feed .pcard');
const empty = document.getElementById('empty');

function filterFeed() {
  const q = input.value.trim().toLowerCase();
  let shown = 0;
  cards.forEach(card => {
    const ok = !q || card.textContent.toLowerCase().includes(q);
    card.style.display = ok ? '' : 'none';
    if (ok) shown++;
  });
  if (empty) empty.style.display = shown ? 'none' : 'block';
}

if (input) input.addEventListener('input', filterFeed);
if (form && input) form.addEventListener('submit', e => { e.preventDefault(); filterFeed(); });

// Выбор варианта покупки на странице товара (одновременно выбран один)
const offers = document.querySelectorAll('.offer');
function selectOffer(el) {
  offers.forEach(o => {
    o.classList.toggle('is-selected', o === el);
    o.setAttribute('aria-checked', o === el);
  });
}
offers.forEach(o => {
  o.addEventListener('click', () => selectOffer(o));
  o.addEventListener('keydown', e => {
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); selectOffer(o); }
  });
});

const buy = document.getElementById('buy-btn');
if (buy) {
  buy.addEventListener('click', () => {
    const sel = document.querySelector('.offer.is-selected');
    alert('Выбрано: ' + (sel ? sel.dataset.name : 'ничего'));
  });
}

// Пиксельный фон лендинга: фиксированный набор квадратиков (без анимации)
const pixelBox = document.getElementById('pixels');
if (pixelBox) {
  let seed = 7;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const frag = document.createDocumentFragment();
  for (let n = 0; n < 70; n++) {
    const i = document.createElement('i');
    const s = [5, 7, 10, 14, 20][Math.floor(rnd() * 5)];
    i.style.cssText = `width:${s}px;height:${s}px;left:${rnd() * 100}%;top:${rnd() * 100}%`;
    if (rnd() > 0.6) i.className = 'o';
    frag.appendChild(i);
  }
  pixelBox.appendChild(frag);
}
