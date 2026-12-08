import os
import tempfile

from pathlib import Path

import joblib

from django.conf import settings
from django.utils import timezone

from scipy.sparse import hstack, vstack

from sklearn.ensemble import RandomForestRegressor
from sklearn.feature_extraction.text import TfidfVectorizer

from ..models import Tags

from .data_loader import get_click_data
from .project_loader import get_training_projects


MODEL_DIRECTORY = 'ml_models'
MODEL_FILENAME = 'recommendation_model.joblib'


def build_training_data(
    click_data: dict,
    projects: list,
    tag_names: dict
):
    """
    Формирует обучающую матрицу для пар пользователь-проект.
    """

    user_profiles = {}

    for user_id, user_clicks in click_data.items():
        profile_parts = []

        for tag_id, clicks in user_clicks.items():
            tag_name = tag_names.get(tag_id)

            if tag_name:
                profile_parts.extend(
                    [tag_name] * min(clicks, 5)
                )

        user_profiles[user_id] = ' '.join(
            profile_parts
        )

    project_texts = []

    for project in projects:
        tag_text = ' '.join(
            tag['name']
            for tag in project['tags']
        )

        project_texts.append(
            f"{project['name']} "
            f"{project['description']} "
            f"{tag_text}"
        )

    all_texts = (
        list(user_profiles.values())
        + project_texts
    )

    vectorizer = TfidfVectorizer(
        lowercase=True,
        token_pattern=r'(?u)\b\w+\b',
        ngram_range=(1, 2)
    )

    try:
        vectorizer.fit(all_texts)

    except ValueError:
        return None, None, None

    user_vectors = {
        user_id: vectorizer.transform([profile])
        for user_id, profile in user_profiles.items()
    }

    project_vectors = [
        vectorizer.transform([project_text])
        for project_text in project_texts
    ]

    features = []
    targets = []

    for user_id, user_clicks in click_data.items():
        user_vector = user_vectors[user_id]

        for project, project_vector in zip(
            projects,
            project_vectors
        ):
            project_tag_ids = [
                tag['id']
                for tag in project['tags']
            ]

            target = sum(
                user_clicks.get(tag_id, 0)
                for tag_id in project_tag_ids
            )

            interaction_vector = (
                user_vector.multiply(project_vector)
            )

            combined_vector = hstack([
                user_vector,
                project_vector,
                interaction_vector
            ])

            features.append(combined_vector)
            targets.append(float(target))

    if not features:
        return None, None, None

    X = vstack(features).tocsr()
    y = targets

    return X, y, vectorizer


def train_recommendation_model(
    user_id: int
) -> dict:
    """
    Обучает индивидуальную модель пользователя.
    """

    # 1. Загружаем историю кликов.
    all_click_data = get_click_data(days=30)

    # 2. Оставляем только данные текущего пользователя.
    user_clicks = all_click_data.get(user_id)

    if not user_clicks:
        return {
            'status': 'no_data'
        }

    click_data = {
        user_id: user_clicks
    }

    # 3. Загружаем проекты.
    projects = get_training_projects()

    if not projects:
        return {
            'status': 'no_data'
        }

    # 4. Загружаем названия тегов.
    tag_names = dict(
        Tags.objects.values_list(
            'id',
            'name'
        )
    )

    # 5. Формируем обучающую выборку.
    X, y, vectorizer = build_training_data(
        click_data,
        projects,
        tag_names
    )

    if X is None or len(y) < 2:
        return {
            'status': 'no_data'
        }

    if len(set(y)) < 2:
        return {
            'status': 'no_data'
        }

    # 6. Обучаем модель.
    model = RandomForestRegressor(
        n_estimators=100,
        random_state=42,
        n_jobs=-1,
        max_depth=10,
        min_samples_leaf=1
    )

    model.fit(X, y)

    # 7. Формируем индивидуальную папку пользователя.
    model_directory = (
        Path(settings.BASE_DIR)
        / MODEL_DIRECTORY
        / f'ML_{user_id}'
    )

    # Автоматически создаём папку, если её нет.
    model_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    model_path = (
        model_directory
        / MODEL_FILENAME
    )

    model_data = {
        'model': model,
        'vectorizer': vectorizer,
        'user_id': user_id,
        'training_date': str(timezone.localdate()),
        'projects': projects,
        'tag_names': tag_names
    }

    temporary_path = None

    try:
        # 8. Сохраняем новую модель во временный файл.
        with tempfile.NamedTemporaryFile(
            dir=model_directory,
            suffix='.joblib',
            delete=False
        ) as temporary_file:
            temporary_path = Path(
                temporary_file.name
            )

        joblib.dump(
            model_data,
            temporary_path
        )

        # 9. Заменяем старую модель только после
        # успешного сохранения новой.
        os.replace(
            temporary_path,
            model_path
        )

    finally:
        if (
            temporary_path is not None
            and temporary_path.exists()
        ):
            temporary_path.unlink()

    return {
        'status': 'success',
        'path': f'{MODEL_DIRECTORY}/ML_{user_id}/'
    }