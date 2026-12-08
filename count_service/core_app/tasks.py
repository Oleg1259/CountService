import logging

from celery import shared_task

from .click_service import register_product_click

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=10
)
def register_product_click_task(
    self,
    user_id: int,
    product_id: int
):
    """
    Регистрирует клик пользователя.
    После успешной записи запускает проверку его ML-модели.
    """

    try:
        tags_count = register_product_click(
            user_id=user_id,
            product_id=product_id
        )

    except Exception as error:
        logger.exception('Ошибка регистрации клика')
        raise self.retry(exc=error)

    if tags_count > 0:
        try:
            check_and_train_model.delay(
                user_id=user_id
            )
        except Exception:
            # Не повторяем регистрацию клика:
            # иначе уже записанные данные могут задублироваться.
            logger.exception(
                'Не удалось отправить задачу обучения для user_id=%s',
                user_id
            )

    return {
        'status': 'success',
        'tags_count': tags_count
    }


@shared_task(
    bind=True,
    max_retries=2,
    default_retry_delay=30
)
def check_and_train_model(
    self,
    user_id: int
):
    """
    Проверяет актуальность модели конкретного пользователя.
    """

    try:
        from .ml.training_manager import train_if_needed

        return train_if_needed(
            user_id=user_id
        )

    except Exception as error:
        logger.exception(
            'Ошибка обучения ML-модели пользователя %s',
            user_id
        )

        raise self.retry(exc=error)