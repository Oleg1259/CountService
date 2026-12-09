
"""
Формирование персональной ранжированной ленты рекомендаций.
"""

import logging
import random

from datetime import datetime
from pathlib import Path
from typing import Optional

import joblib

from django.conf import settings
from django.utils import timezone

from scipy.sparse import hstack, vstack

from ..services import get_recommendations_for_user

from .data_loader import get_click_data
from .short_term_trainer import train_short_term_model

from .trainer import (
    MODEL_DIRECTORY,
    MODEL_FILENAME
)


logger = logging.getLogger(__name__)


# Размер одного блока ленты.
FEED_BATCH_SIZE = 10

# Распределение проектов внутри блока.
SHORT_TERM_COUNT = 4
LONG_TERM_COUNT = 5
RANDOM_COUNT = 1

# Веса интереса и новизны.
INTEREST_WEIGHT = 0.75
NOVELTY_WEIGHT = 0.25


def load_long_term_model(
    user_id: int
) -> Optional[dict]:
    """
    Загружает сохранённую долгосрочную модель пользователя.
    """

    model_path = (
        Path(settings.BASE_DIR)
        / MODEL_DIRECTORY
        / f'ML_{user_id}'
        / MODEL_FILENAME
    )

    if not model_path.is_file():
        return None

    try:
        model_data = joblib.load(model_path)

    except Exception:
        logger.exception(
            'Не удалось загрузить долгосрочную модель пользователя %s',
            user_id
        )
        return None

    if not isinstance(model_data, dict):
        logger.warning(
            'Некорректный формат модели пользователя %s',
            user_id
        )
        return None

    if model_data.get('user_id') != user_id:
        logger.warning(
            'Файл модели не принадлежит пользователю %s',
            user_id
        )
        return None

    return model_data


def _get_project_text(
    item: dict
) -> str:
    """
    Формирует текст проекта для TF-IDF.
    """

    product = item['product']

    tag_text = ' '.join(
        tag.name
        for tag in item['tags']
    )

    return (
        f"{product.name} "
        f"{product.description or ''} "
        f"{tag_text}"
    )


def _build_user_profile(
    user_clicks: dict,
    tag_names: dict
) -> str:
    """
    Формирует профиль интересов пользователя.
    """

    profile_parts = []

    for tag_id, clicks in user_clicks.items():

        tag_name = tag_names.get(tag_id)

        if tag_name:
            profile_parts.extend(
                [tag_name] * min(int(clicks), 5)
            )

    return ' '.join(profile_parts)


def _novelty_score(
    created
) -> float:
    """
    Рассчитывает новизну проекта.

    Чем новее проект, тем выше оценка.
    Период уменьшения оценки — 30 дней.
    """

    if not created:
        return 0.0

    if (
        isinstance(created, datetime)
        and timezone.is_naive(created)
    ):
        created = timezone.make_aware(
            created,
            timezone.get_current_timezone()
        )

    age_seconds = max(
        (timezone.now() - created).total_seconds(),
        0
    )

    age_days = age_seconds / 86400

    return 2 ** (-age_days / 30)


def _normalize(
    values: list[float]
) -> list[float]:
    """
    Нормализует оценки интереса в диапазон от 0 до 1.
    """

    if not values:
        return []

    minimum = min(values)
    maximum = max(values)

    if maximum == minimum:
        return [0.5] * len(values)

    return [
        (value - minimum) / (maximum - minimum)
        for value in values
    ]


def rank_projects(
    model_data: Optional[dict],
    user_clicks: dict,
    feed_items: list
) -> list:
    """
    Ранжирует проекты по интересу пользователя и новизне.
    """

    if not model_data or not feed_items:
        return []

    vectorizer = model_data['vectorizer']
    model = model_data['model']

    tag_names = model_data.get(
        'tag_names',
        {}
    )

    # 1. Формируем профиль пользователя.
    profile = _build_user_profile(
        user_clicks,
        tag_names
    )

    # 2. Получаем TF-IDF вектор пользователя.
    user_vector = vectorizer.transform(
        [profile]
    )

    # 3. Получаем тексты проектов.
    project_texts = [
        _get_project_text(item)
        for item in feed_items
    ]

    # 4. Получаем TF-IDF векторы проектов.
    project_vectors = vectorizer.transform(
        project_texts
    )

    # 5. Формируем признаки для каждого проекта.
    feature_rows = []

    for project_vector in project_vectors:

        interaction_vector = (
            user_vector.multiply(project_vector)
        )

        combined_vector = hstack([
            user_vector,
            project_vector,
            interaction_vector
        ])

        feature_rows.append(
            combined_vector
        )

    # 6. Объединяем признаки.
    features = vstack(
        feature_rows
    ).tocsr()

    # 7. Получаем прогноз интереса RandomForest.
    interest_scores = model.predict(
        features
    ).tolist()

    normalized_interest = _normalize(
        interest_scores
    )

    # 8. Рассчитываем итоговый рейтинг.
    ranked = []

    for index, item in enumerate(feed_items):

        novelty = _novelty_score(
            item['product'].Created
        )

        final_score = (
            INTEREST_WEIGHT * normalized_interest[index]
            + NOVELTY_WEIGHT * novelty
        )

        ranked.append({
            'id': item['product'].id,
            'score': final_score,
            'interest_score': interest_scores[index],
            'novelty_score': novelty
        })

    # 9. Сортируем по итоговой оценке.
    ranked.sort(
        key=lambda row: row['score'],
        reverse=True
    )

    return ranked


def _ids(
    rows: list
) -> list[int]:
    """
    Извлекает ID из ранжированного списка.
    """

    return [
        row['id']
        for row in rows
    ]


def build_recommendation_ids(
    user_id: int,
    search_query: str = ''
) -> list[int]:
    """
    Формирует полный список ID проектов.

    Каждый блок из 10 проектов:
    - 4 краткосрочных;
    - 5 долгосрочных;
    - 1 случайный.

    При отсутствии моделей используются резервные источники.
    """

    # 1. Получаем все проекты-кандидаты.
    all_items = get_recommendations_for_user(
        user_id=user_id,
        search_query=search_query
    )

    if not all_items:
        return []

    # 2. Запускаем краткосрочное обучение.
    # Оно происходит заново при каждом открытии ленты.
    try:
        short_model = train_short_term_model(
            user_id
        )

    except Exception:
        logger.exception(
            'Не удалось обучить краткосрочную модель пользователя %s',
            user_id
        )

        short_model = None

    # 3. Загружаем долгосрочную модель с диска.
    long_model = load_long_term_model(
        user_id
    )

    # 4. Получаем клики для краткосрочной модели.
    short_clicks = (
        short_model.get('user_clicks', {})
        if short_model
        else {}
    )

    # 5. Получаем клики для долгосрочной модели.
    long_clicks = {}

    if long_model:

        long_clicks = long_model.get(
            'user_clicks',
            {}
        )

        # Совместимость со старыми файлами модели,
        # в которых user_clicks ещё не сохранялись.
        if not long_clicks:

            try:
                long_clicks = get_click_data(
                    days=30
                ).get(user_id, {})

            except Exception:
                logger.exception(
                    'Не удалось загрузить историю кликов '
                    'для долгосрочного ранжирования'
                )

                long_clicks = {}

    # 6. Ранжируем проекты краткосрочной моделью.
    try:
        short_ranked = rank_projects(
            short_model,
            short_clicks,
            all_items
        )

    except Exception:
        logger.exception(
            'Ошибка краткосрочного ранжирования пользователя %s',
            user_id
        )

        short_ranked = []

    # 7. Ранжируем проекты долгосрочной моделью.
    try:
        long_ranked = rank_projects(
            long_model,
            long_clicks,
            all_items
        )

    except Exception:
        logger.exception(
            'Ошибка долгосрочного ранжирования пользователя %s',
            user_id
        )

        long_ranked = []

    # 8. Формируем список проектов по новизне.
    def created_timestamp(item):

        created = item['product'].Created

        if created is None:
            return 0.0

        if timezone.is_naive(created):
            created = timezone.make_aware(
                created,
                timezone.get_current_timezone()
            )

        return created.timestamp()

    newest_ranked = sorted(
        all_items,
        key=created_timestamp,
        reverse=True
    )

    newest_ids = [
        item['product'].id
        for item in newest_ranked
    ]

    # 9. Определяем источники рекомендаций.
    #
    # Первые четыре:
    # краткосрочная модель,
    # иначе долгосрочная,
    # иначе самые новые проекты.
    if short_ranked:
        primary_ids = _ids(short_ranked)

    elif long_ranked:
        primary_ids = _ids(long_ranked)

    else:
        primary_ids = newest_ids

    # Следующие пять:
    # долгосрочная модель,
    # иначе самые новые проекты.
    if long_ranked:
        secondary_ids = _ids(long_ranked)

    else:
        secondary_ids = newest_ids

    # 10. Формируем последовательность блоков.
    result = []
    used = set()

    def append_unique(
        source_ids: list,
        batch: list,
        limit: int
    ):
        """
        Добавляет уникальные ID в текущий блок.
        """

        added = 0

        for product_id in source_ids:

            if product_id in used:
                continue

            used.add(product_id)
            batch.append(product_id)

            added += 1

            if added >= limit:
                break

        return added

    # Повторяем формирование блоков,
    # пока не закончатся проекты.
    while len(used) < len(newest_ids):

        batch = []

        # 4 проекта из краткосрочной модели.
        # Если она отсутствует, используется резервный источник.
        append_unique(
            primary_ids,
            batch,
            SHORT_TERM_COUNT
        )

        # Если краткосрочная модель дала меньше 4 проектов,
        # добираем недостающие из долгосрочной/новых.
        if len(batch) < SHORT_TERM_COUNT:

            append_unique(
                secondary_ids,
                batch,
                SHORT_TERM_COUNT - len(batch)
            )

        # 5 проектов из долгосрочной модели.
        append_unique(
            secondary_ids,
            batch,
            LONG_TERM_COUNT
        )

        # 1 случайный проект из ещё не показанных.
        remaining_ids = [
            product_id
            for product_id in newest_ids
            if product_id not in used
        ]

        if remaining_ids:

            random_id = random.choice(
                remaining_ids
            )

            used.add(random_id)
            batch.append(random_id)

        # Если блок не заполнен, добираем новыми проектами.
        if len(batch) < FEED_BATCH_SIZE:

            append_unique(
                newest_ids,
                batch,
                FEED_BATCH_SIZE - len(batch)
            )

        # Если новых проектов больше нет, завершаем.
        if not batch:
            break

        result.extend(batch)

    return result


def get_feed_batch(
    user_id: int,
    product_ids: list[int],
    offset: int = 0,
    limit: int = FEED_BATCH_SIZE,
    search_query: str = ''
) -> list:
    """
    Загружает только очередную порцию карточек.

    Порядок ID сохраняется.
    """

    batch_ids = product_ids[
        offset:offset + limit
    ]

    if not batch_ids:
        return []

    return get_recommendations_for_user(
        user_id=user_id,
        search_query=search_query,
        product_ids=batch_ids
    )
