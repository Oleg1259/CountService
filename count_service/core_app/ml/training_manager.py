
import logging

import redis

from django.conf import settings
from django.utils import timezone

from ..clickhouse_client import clickhouse_client

from .trainer import train_recommendation_model


logger = logging.getLogger(__name__)


redis_client = redis.Redis.from_url(
    settings.ML_REDIS_URL,
    decode_responses=True
)


def get_last_successful_training_date(
    user_id: int
):
    """
    Получает дату последнего успешного обучения
    конкретного пользователя.
    """

    user_path = f'ml_models/ML_{user_id}/'

    result = clickhouse_client.execute(
        """
        SELECT max(`date`)
        FROM ml_analytics.ml_training_history
        WHERE status = 'success'
          AND path = %(path)s
        """,
        {
            'path': user_path
        }
    )

    if not result:
        return None

    return result[0][0]


def save_training_result(
    status: str,
    path: str = ''
):
    """
    Записывает результат долгосрочного обучения.
    Дата автоматически проставляется ClickHouse.
    """

    clickhouse_client.execute(
        """
        INSERT INTO ml_analytics.ml_training_history
        (status, path)
        VALUES
        """,
        [
            (
                status,
                path
            )
        ]
    )


def train_if_needed(
    user_id: int
) -> dict:
    """
    Проверяет дату последнего обучения
    и при необходимости обучает модель пользователя.
    """

    today = timezone.localdate()

    user_path = f'ml_models/ML_{user_id}/'

    # 1. Проверяем дату последнего обучения.
    last_training_date = (
        get_last_successful_training_date(user_id)
    )

    if last_training_date == today:
        logger.info(
            'Модель пользователя %s уже обучалась сегодня',
            user_id
        )

        return {
            'status': 'already_trained',
            'user_id': user_id
        }

    # 2. Создаём блокировку для пользователя.
    lock = redis_client.lock(
        f'ml_training_lock:{user_id}:{today}',
        timeout=3600,
        blocking_timeout=0
    )

    if not lock.acquire(blocking=False):
        logger.info(
            'Обучение пользователя %s уже выполняется',
            user_id
        )

        return {
            'status': 'training_in_progress',
            'user_id': user_id
        }

    try:
        # 3. Повторно проверяем дату после блокировки.
        last_training_date = (
            get_last_successful_training_date(user_id)
        )

        if last_training_date == today:
            return {
                'status': 'already_trained',
                'user_id': user_id
            }

        # 4. Запускаем долгосрочное обучение.
        result = train_recommendation_model(
            user_id=user_id
        )

        status = result['status']

        # Даже если результат no_data,
        # сохраняем папку пользователя.
        path = result.get('path') or user_path

        # 5. Записываем результат в ClickHouse.
        save_training_result(
            status=status,
            path=path
        )

        logger.info(
            'Результат обучения пользователя %s: %s',
            user_id,
            result
        )

        return {
            **result,
            'user_id': user_id
        }

    except Exception:
        logger.exception(
            'Ошибка обучения пользователя %s',
            user_id
        )

        try:
            save_training_result(
                status='failed',
                path=user_path
            )
        except Exception:
            logger.exception(
                'Не удалось записать ошибку обучения пользователя %s',
                user_id
            )

        raise

    finally:
        if lock.owned():
            lock.release()
