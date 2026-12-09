from collections import defaultdict

from ..clickhouse_client import clickhouse_client


def get_click_data(days: int = 30) -> dict:
    """
    Получает количество кликов по каждому тегу
    каждого пользователя за заданный период.
    """

    if days <= 0:
        raise ValueError(
            'Количество дней должно быть больше нуля'
        )

    query = f"""
        SELECT
            id_user,
            id_tag,
            count() AS clicks
        FROM ml_analytics.click_history
        WHERE datatime >= now() - INTERVAL {int(days)} DAY
        GROUP BY id_user, id_tag
        ORDER BY id_user, id_tag
    """

    result = clickhouse_client.execute(query)

    user_data = defaultdict(dict)

    for user_id, tag_id, clicks in result:
        user_data[user_id][tag_id] = clicks

    return dict(user_data)


def get_click_data_last_hours(hours: int = 24) -> dict:
    """
    Получает количество кликов по каждому тегу
    каждого пользователя за последние N часов.
    """

    if (
        not isinstance(hours, int)
        or isinstance(hours, bool)
        or hours <= 0
    ):
        raise ValueError(
            'Количество часов должно быть положительным целым числом'
        )

    query = f"""
        SELECT
            id_user,
            id_tag,
            count() AS clicks
        FROM ml_analytics.click_history
        WHERE datatime >= now() - INTERVAL {hours} HOUR
        GROUP BY id_user, id_tag
        ORDER BY id_user, id_tag
    """

    result = clickhouse_client.execute(query)

    user_data = defaultdict(dict)

    for user_id, tag_id, clicks in result:
        user_data[user_id][tag_id] = clicks

    return dict(user_data)
