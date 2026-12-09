import uuid

from django.http import Http404, JsonResponse
from django.shortcuts import render
from django.template.loader import render_to_string

from .services import (
    get_user_by_id,
    get_product_detail
)

from .tasks import register_product_click_task

from .ml.recommendation_service import (
    FEED_BATCH_SIZE,
    build_recommendation_ids,
    get_feed_batch
)


CURRENT_USER_ID = 1

FEED_SESSION_KEY = 'recommendation_feeds'


def home_page(request):
    """
    Главная страница с рекомендательной лентой.
    """

    user = get_user_by_id(
        CURRENT_USER_ID
    )

    query = request.GET.get(
        'q',
        ''
    ).strip()

    # 1. Формируем полный список ID рекомендаций.
    # Здесь же выполняется краткосрочное обучение.
    recommendation_ids = build_recommendation_ids(
        user_id=CURRENT_USER_ID,
        search_query=query
    )

    # 2. Создаём уникальный токен ленты.
    feed_token = uuid.uuid4().hex

    # 3. Получаем ранее сохранённые ленты.
    feeds = request.session.get(
        FEED_SESSION_KEY,
        {}
    )

    # 4. Сохраняем ID текущей ленты в сессии.
    feeds[feed_token] = {
        'user_id': CURRENT_USER_ID,
        'product_ids': recommendation_ids,
        'query': query
    }

    # 5. Ограничиваем количество сохранённых лент.
    while len(feeds) > 5:
        feeds.pop(
            next(iter(feeds))
        )

    request.session[FEED_SESSION_KEY] = feeds
    request.session.modified = True

    # 6. Загружаем первую порцию из 10 проектов.
    recommendations = get_feed_batch(
        user_id=CURRENT_USER_ID,
        product_ids=recommendation_ids,
        offset=0,
        limit=FEED_BATCH_SIZE,
        search_query=query
    )

    # 7. Передаём данные шаблону.
    context = {
        'user': user,
        'recommendations': recommendations,
        'query': query,
        'feed_token': feed_token,
        'next_offset': min(
            FEED_BATCH_SIZE,
            len(recommendation_ids)
        ),
        'has_more': (
            len(recommendation_ids) > FEED_BATCH_SIZE
        )
    }

    return render(
        request,
        'index.html',
        context
    )


def feed_more(request):
    """
    AJAX endpoint.
    Возвращает следующую порцию проектов.
    """

    feed_token = request.GET.get(
        'token',
        ''
    )

    # 1. Получаем состояние ленты из сессии.
    feeds = request.session.get(
        FEED_SESSION_KEY,
        {}
    )

    feed_state = feeds.get(
        feed_token
    )

    if not feed_state:
        return JsonResponse(
            {
                'error': 'Лента устарела. Обновите страницу.'
            },
            status=404
        )

    # 2. Получаем смещение.
    try:
        offset = int(
            request.GET.get(
                'offset',
                '0'
            )
        )

    except (TypeError, ValueError):
        return JsonResponse(
            {
                'error': 'Некорректное смещение.'
            },
            status=400
        )

    if offset < 0:
        return JsonResponse(
            {
                'error': 'Некорректное смещение.'
            },
            status=400
        )

    # 3. Получаем сохранённые параметры.
    product_ids = feed_state['product_ids']
    user_id = feed_state['user_id']
    query = feed_state['query']

    # 4. Получаем следующую порцию.
    recommendations = get_feed_batch(
        user_id=user_id,
        product_ids=product_ids,
        offset=offset,
        limit=FEED_BATCH_SIZE,
        search_query=query
    )

    # 5. Превращаем карточки в HTML.
    html = ''.join(
        render_to_string(
            'partials/product_card.html',
            {
                'item': item
            },
            request=request
        )
        for item in recommendations
    )

    # 6. Рассчитываем следующее смещение.
    next_offset = min(
        offset + FEED_BATCH_SIZE,
        len(product_ids)
    )

    return JsonResponse({
        'html': html,
        'next_offset': next_offset,
        'has_more': (
            next_offset < len(product_ids)
        ),
        'count': len(recommendations)
    })


def example_page_product(
    request,
    product_id: int
):
    """
    Страница отдельного проекта.
    """

    user = get_user_by_id(
        CURRENT_USER_ID
    )

    item = get_product_detail(
        product_id
    )

    if not item:
        raise Http404(
            'Проект не найден'
        )

    # Регистрация клика остаётся прежней.
    if user:
        register_product_click_task.delay(
            user_id=user.id,
            product_id=product_id
        )

    context = {
        'user': user,
        'item': item
    }

    return render(
        request,
        'product.html',
        context
    )

