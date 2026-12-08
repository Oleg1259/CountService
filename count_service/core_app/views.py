from django.shortcuts import render
from django.http import Http404

from .services import (
    get_user_by_id,
    get_recommendations_for_user,
    get_product_detail
)

from .tasks import register_product_click_task


CURRENT_USER_ID = 1


def home_page(request):
    user = get_user_by_id(CURRENT_USER_ID)

    query = request.GET.get('q', '')

    recommendations = get_recommendations_for_user(
        user_id=CURRENT_USER_ID,
        search_query=query
    )

    context = {
        'user': user,
        'recommendations': recommendations,
        'query': query
    }

    return render(
        request,
        'index.html',
        context
    )


def example_page_product(request, product_id: int):
    user = get_user_by_id(CURRENT_USER_ID)

    item = get_product_detail(product_id)

    if not item:
        raise Http404('Проект не найден')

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
