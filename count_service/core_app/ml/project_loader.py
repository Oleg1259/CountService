from collections import defaultdict

from ..models import Products, Tags, TagsLink


def generate_synthetic_projects(
    count: int,
    available_tags: list
) -> list:
    """
    Создаёт синтетические проекты в памяти.
    """

    if count <= 0 or not available_tags:
        return []

    templates = [
        (
            'Система аналитики данных',
            'Обработка больших данных, аналитика и машинное обучение'
        ),
        (
            'Образовательная платформа',
            'Онлайн обучение и цифровые образовательные технологии'
        ),
        (
            'Система управления проектами',
            'Управление задачами, командами и рабочими процессами'
        ),
        (
            'Мобильное приложение',
            'Разработка мобильных приложений и пользовательских интерфейсов'
        ),
        (
            'Облачное хранилище',
            'Облачные технологии и хранение информации'
        ),
        (
            'Система автоматизации',
            'Автоматизация процессов и интеграция систем'
        ),
        (
            'Платформа искусственного интеллекта',
            'Нейронные сети и машинное обучение'
        ),
        (
            'Инструмент веб-разработки',
            'Создание веб-сайтов и серверных приложений'
        ),
        (
            'Система информационной безопасности',
            'Защита данных и контроль доступа'
        ),
        (
            'Сервис обработки изображений',
            'Компьютерное зрение и цифровая обработка изображений'
        )
    ]

    projects = []

    for index in range(count):
        name, description = templates[
            index % len(templates)
        ]

        tag = available_tags[
            index % len(available_tags)
        ]

        projects.append({
            'id': -(index + 1),
            'name': name,
            'description': description,
            'tags': [
                {
                    'id': tag['id'],
                    'name': tag['name']
                }
            ],
            'is_synthetic': True
        })

    return projects


def get_training_projects() -> list:
    """
    Загружает реальные проекты.
    Если их меньше 10, дополняет синтетическими.
    """

    projects = list(
        Products.objects.values(
            'id',
            'name',
            'description'
        )
    )

    tag_rows = TagsLink.objects.values_list(
        'product_id',
        'tag_id',
        'tag__name'
    )

    project_tags = defaultdict(list)

    for product_id, tag_id, tag_name in tag_rows:
        project_tags[product_id].append({
            'id': tag_id,
            'name': tag_name
        })

    result = []

    for project in projects:
        result.append({
            'id': project['id'],
            'name': project['name'],
            'description': project['description'] or '',
            'tags': project_tags[project['id']],
            'is_synthetic': False
        })

    if len(result) < 10:
        available_tags = list(
            Tags.objects.values('id', 'name')
        )

        result.extend(
            generate_synthetic_projects(
                count=10 - len(result),
                available_tags=available_tags
            )
        )

    return result