
document.addEventListener('DOMContentLoaded', () => {

    // =========================================================
    // 1. ПЕРЕХОД НА СТРАНИЦУ ПРОЕКТА
    // =========================================================

    const feed = document.getElementById('feed');

    if (feed) {

        // Делегирование событий позволяет обрабатывать
        // как первоначальные, так и динамически добавленные карточки.
        feed.addEventListener('click', (event) => {

            // Если пользователь нажал на ссылку,
            // оставляем стандартный переход браузера.
            if (event.target.closest('a')) {
                return;
            }

            const card = event.target.closest('.pcard');

            if (card && card.dataset.url) {
                window.location.href = card.dataset.url;
            }

        });

    }


    // =========================================================
    // 2. БЕСКОНЕЧНАЯ ПРОКРУТКА
    // =========================================================

    const sentinel = document.getElementById(
        'feed-sentinel'
    );

    const loader = document.getElementById(
        'feed-loader'
    );

    const empty = document.getElementById(
        'empty'
    );


    if (
        feed
        && sentinel
        && loader
        && feed.dataset.hasMore === 'true'
    ) {

        let nextOffset = Number.parseInt(
            feed.dataset.nextOffset || '0',
            10
        );

        let hasMore = true;
        let isLoading = false;

        let observer = null;


        // -----------------------------------------------------
        // Загрузка следующего блока
        // -----------------------------------------------------

        const loadNextBatch = async () => {

            if (isLoading || !hasMore) {
                return;
            }

            isLoading = true;
            loader.hidden = false;

            // Если запрос завершится ошибкой,
            // автоматическую повторную загрузку не запускаем.
            let requestSucceeded = false;


            const params = new URLSearchParams({
                token: feed.dataset.feedToken,
                offset: String(nextOffset)
            });


            try {

                const response = await fetch(
                    `${feed.dataset.moreUrl}?${params.toString()}`,
                    {
                        method: 'GET',

                        headers: {
                            'X-Requested-With': 'XMLHttpRequest'
                        }
                    }
                );


                if (!response.ok) {

                    throw new Error(
                        `Ошибка загрузки ленты: ${response.status}`
                    );

                }


                const data = await response.json();


                // Добавляем полученные карточки.
                if (data.html) {

                    feed.insertAdjacentHTML(
                        'beforeend',
                        data.html
                    );

                }


                // Обновляем смещение.
                nextOffset = data.next_offset;


                // Проверяем наличие следующих проектов.
                hasMore = data.has_more;

                feed.dataset.hasMore = (
                    hasMore ? 'true' : 'false'
                );


                // Скрываем сообщение об отсутствии проектов,
                // если карточки появились.
                if (
                    empty
                    && feed.querySelectorAll('.pcard').length > 0
                ) {

                    empty.style.display = 'none';

                }


                requestSucceeded = true;


                // Больше проектов нет.
                if (!hasMore && observer) {

                    observer.disconnect();

                }

            } catch (error) {

                console.error(
                    'Ошибка подгрузки рекомендательной ленты:',
                    error
                );

            } finally {

                isLoading = false;
                loader.hidden = true;


                // Если запрос успешен, а точка наблюдения
                // всё ещё близко к экрану, подгружаем дальше.
                if (
                    requestSucceeded
                    && hasMore
                    && sentinel.getBoundingClientRect().top
                        < window.innerHeight + 300
                ) {

                    window.requestAnimationFrame(
                        loadNextBatch
                    );

                }

            }

        };


        // -----------------------------------------------------
        // Наблюдатель прокрутки
        // -----------------------------------------------------

        observer = new IntersectionObserver(
            (entries) => {

                if (
                    entries.some(entry => entry.isIntersecting)
                ) {

                    loadNextBatch();

                }

            },
            {
                root: null,
                rootMargin: '300px',
                threshold: 0
            }
        );


        observer.observe(sentinel);

    }


    // =========================================================
    // 3. ВЫБОР ВАРИАНТА ПОКУПКИ НА СТРАНИЦЕ ПРОЕКТА
    // =========================================================

    const offers = document.querySelectorAll(
        '.offer'
    );


    function selectOffer(el) {

        offers.forEach(o => {

            const isSelected = (
                o === el
            );

            o.classList.toggle(
                'is-selected',
                isSelected
            );

            o.setAttribute(
                'aria-checked',
                isSelected
            );

        });

    }


    offers.forEach(o => {

        o.addEventListener('click', () => {
            selectOffer(o);
        });


        o.addEventListener('keydown', (event) => {

            if (
                event.key === 'Enter'
                || event.key === ' '
            ) {

                event.preventDefault();

                selectOffer(o);

            }

        });

    });


    const buyBtn = document.getElementById(
        'buy-btn'
    );


    if (buyBtn) {

        buyBtn.addEventListener('click', () => {

            const selected = document.querySelector(
                '.offer.is-selected'
            );

            alert(
                'Выбрано: '
                + (
                    selected
                    ? selected.dataset.name
                    : 'ничего'
                )
            );

        });

    }


    // =========================================================
    // 4. ПИКСЕЛЬНЫЙ ФОН
    // =========================================================

    const pixelBox = document.getElementById(
        'pixels'
    );


    if (pixelBox) {

        let seed = 7;

        const rnd = () => (
            seed = (seed * 16807) % 2147483647
        ) / 2147483647;


        const sizes = [
            5,
            7,
            10,
            14,
            20
        ];


        const frag = document.createDocumentFragment();


        for (let n = 0; n < 70; n++) {

            const i = document.createElement('i');

            const s = sizes[
                Math.floor(rnd() * sizes.length)
            ];


            i.style.cssText = (
                `width:${s}px;`
                + `height:${s}px;`
                + `left:${rnd() * 100}%;`
                + `top:${rnd() * 100}%`
            );


            if (rnd() > 0.6) {
                i.className = 'o';
            }


            frag.appendChild(i);

        }


        pixelBox.appendChild(frag);

    }

});
