
"""
Краткосрочное обучение модели на кликах за последние 24 часа.
"""

from sklearn.ensemble import RandomForestRegressor

from ..models import Tags

from .data_loader import get_click_data_last_hours
from .project_loader import get_training_projects
from .trainer import build_training_data


def train_short_term_model(user_id: int):
    """
    Обучает краткосрочную модель пользователя.

    Использует тот же алгоритм, что и долгосрочная модель:
    - TfidfVectorizer;
    - подготовка признаков build_training_data;
    - RandomForestRegressor.

    Отличия:
    - данные только за последние 24 часа;
    - модель не сохраняется на диск;
    - история обучения не записывается;
    - при отсутствии пригодных данных возвращается None.
    """

    # 1. Получаем клики за последние 24 часа.
    all_click_data = get_click_data_last_hours(
        hours=24
    )

    # 2. Оставляем историю только текущего пользователя.
    user_clicks = all_click_data.get(user_id)

    if not user_clicks:
        return None

    click_data = {
        user_id: user_clicks
    }

    # 3. Получаем проекты.
    projects = get_training_projects()

    if not projects:
        return None

    # 4. Получаем названия тегов.
    tag_names = dict(
        Tags.objects.values_list(
            'id',
            'name'
        )
    )

    # 5. Формируем обучающую выборку.
    # Используется та же функция, что и в trainer.py.
    X, y, vectorizer = build_training_data(
        click_data=click_data,
        projects=projects,
        tag_names=tag_names
    )

    # 6. Проверяем, можно ли обучить модель.
    if X is None or len(y) < 2:
        return None

    if len(set(y)) < 2:
        return None

    # 7. Создаём RandomForestRegressor
    # с теми же параметрами, что и долгосрочная модель.
    model = RandomForestRegressor(
        n_estimators=100,
        random_state=42,
        n_jobs=-1,
        max_depth=10,
        min_samples_leaf=1
    )

    # 8. Обучаем модель.
    model.fit(X, y)

    # 9. Возвращаем модель в оперативную память.
    # joblib.dump() здесь намеренно отсутствует.
    return {
        'model': model,
        'vectorizer': vectorizer,
        'user_id': user_id,
        'projects': projects,
        'tag_names': tag_names,
        'user_clicks': user_clicks,
        'training_period_hours': 24
    }
