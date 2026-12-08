import logging

from .models import TagsLink
from .clickhouse_client import clickhouse_client

logger = logging.getLogger(__name__)


def register_product_click(
    user_id: int,
    product_id: int
) -> int:
    """
    Получает теги проекта из MySQL
    и записывает историю клика в ClickHouse.

    Для каждого тега создаётся отдельная запись.
    """

    tags = list(
        TagsLink.objects.filter(
            product_id=product_id
        ).values_list(
            'tag_id',
            flat=True
        )
    )

    if not tags:
        logger.info(
            'У проекта %s отсутствуют теги',
            product_id
        )

        return 0

    rows = [
        (user_id, tag_id)
        for tag_id in tags
    ]

    clickhouse_client.execute(
        """
        INSERT INTO ml_analytics.click_history
        (id_user, id_tag)
        VALUES
        """,
        rows
    )

    logger.info(
        'Клик зарегистрирован: user_id=%s, product_id=%s, tags=%s',
        user_id,
        product_id,
        len(tags)
    )

    return len(tags)