document.addEventListener('DOMContentLoaded', () => {
  // =========================================================
  // 1. ПЕРЕХОД НА СТРАНИЦУ ПРОЕКТА ПРИ КЛИКЕ НА КАРТОЧКУ
  // =========================================================
  const projectCards = document.querySelectorAll('#feed .pcard');
  projectCards.forEach(card => {
    card.addEventListener('click', (e) => {
      // Если клик был напрямую по ссылке <a>, оставляем стандартный переход браузера
      if (e.target.closest('a')) return;

      const targetUrl = card.dataset.url;
      if (targetUrl) {
        window.location.href = targetUrl;
      }
    });
  });

  // =========================================================
  // 2. ПОИСК ПО ЛЕНТЕ РЕКОМЕНДАЦИЙ (на лету без перезагрузки)
  // =========================================================
  const input = document.getElementById('search-input');
  const form = document.getElementById('search-form');
  const feed = document.getElementById('feed');
  const empty = document.getElementById('empty');

  function filterFeed() {
    if (!feed) return;

    const q = input.value.trim().toLowerCase();
    let shown = 0;

    projectCards.forEach(card => {
      const ok = !q || card.textContent.toLowerCase().includes(q);
      card.style.display = ok ? '' : 'none';
      if (ok) shown++;
    });

    if (empty) {
      empty.style.display = shown ? 'none' : 'block';
    }
  }

  if (input && feed) {
    input.addEventListener('input', filterFeed);
  }

  if (form && input && feed) {
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      filterFeed();
    });
  }

  // =========================================================
  // 3. ВЫБОР ВАРИАНТА ПОКУПКИ НА СТРАНИЦЕ ТОВАРА (product.html)
  // =========================================================
  const offers = document.querySelectorAll('.offer');

  function selectOffer(el) {
    offers.forEach(o => {
      const isSelected = (o === el);
      o.classList.toggle('is-selected', isSelected);
      o.setAttribute('aria-checked', isSelected);
    });
  }

  offers.forEach(o => {
    o.addEventListener('click', () => selectOffer(o));
    o.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        selectOffer(o);
      }
    });
  });

  const buyBtn = document.getElementById('buy-btn');
  if (buyBtn) {
    buyBtn.addEventListener('click', () => {
      const selected = document.querySelector('.offer.is-selected');
      alert('Выбрано: ' + (selected ? selected.dataset.name : 'ничего'));
    });
  }

  // =========================================================
  // 4. ПИКСЕЛЬНЫЙ ФОН ЛЕНДИНГА
  // =========================================================
  const pixelBox = document.getElementById('pixels');
  if (pixelBox) {
    let seed = 7;
    const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const sizes = [5, 7, 10, 14, 20];
    const frag = document.createDocumentFragment();

    for (let n = 0; n < 70; n++) {
      const i = document.createElement('i');
      const s = sizes[Math.floor(rnd() * sizes.length)];
      i.style.cssText = `width:${s}px;height:${s}px;left:${rnd() * 100}%;top:${rnd() * 100}%`;
      if (rnd() > 0.6) i.className = 'o';
      frag.appendChild(i);
    }
    pixelBox.appendChild(frag);
  }
});
