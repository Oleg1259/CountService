from typing import List, Dict, Any, Optional
from .models import Users, Products, Tovars, Category, Tags, TagsLink
from .dto import UsersDTO, ProductsDTO, TovarsDTO, CategoryDTO, TagsDTO

#def map_to_dto(model_instance, dto_class):
#    """
#    Универсальный маппер. Берет поля из модели Django и передает их в DTO.
#    Автоматически подменяет '_id' для внешних ключей (Foreign Keys).
#    """
#    if not model_instance:
#        return None
#        
#    data = {}
#    for field_name in dto_class.__dataclass_fields__.keys():
        # Если в DTO поле называется category_id, а в модели это связь category,
        # Django хранит ID в атрибуте category_id автоматически.
#        if hasattr(model_instance, field_name):
#            data[field_name] = getattr(model_instance, field_name)
            
#    return dto_class(**data)

# === ФУНКЦИИ ПОЛУЧЕНИЯ ДАННЫХ (MySQL -> DTO) ===

#def get_product_by_id(product_id: int) -> Optional[ProductsDTO]:
#    """Получить один товар по ID."""
#    try:
#        product = Products.objects.get(pk=product_id)
#        return map_to_dto(product, ProductsDTO)
#    except Products.DoesNotExist:
#        return None

#def get_all_tovars() -> List[TovarsDTO]:
#    """Получить список всех товарных позиций с ценами."""
#    tovars_queryset = Tovars.objects.all()
#    return [map_to_dto(tovar, TovarsDTO) for tovar in tovars_queryset]

#def get_user_by_login(login: str) -> Optional[UsersDTO]:
#   """Найти пользователя по логину (например, для авторизации)."""
#    try:
#        user = Users.objects.get(login=login)
#        return map_to_dto(user, UsersDTO)
#    except Users.DoesNotExist:
#        return None



# --- Базовые конвертеры из моделей MySQL в ваши DTO ---

def _to_user_dto(u: Users) -> UsersDTO:
    return UsersDTO(
        id=u.id,
        role_id=u.role_id,
        login=u.login,
        password=u.password,
        email=u.email,
        telephone=u.telephone,
        created=u.created
    )

def _to_product_dto(p: Products) -> ProductsDTO:
    return ProductsDTO(
        id=p.id,
        category_id=p.category_id,
        developer_id=p.developer_id,
        name=p.name,
        description=p.description,
        Created=p.Created,
        Updated=p.Updated,
        Img_url=p.img_url
    )

def _to_tovar_dto(t: Tovars) -> TovarsDTO:
    return TovarsDTO(
        id=t.id,
        product_id=t.product_id,
        price=float(t.price) if t.price is not None else 0.0,
        file_path=t.file_path,
        name=t.name
    )


# =========================================================
# 1. ПОЛУЧЕНИЕ ПОЛЬЗОВАТЕЛЯ (по ID = 1)
# =========================================================
def get_user_by_id(user_id: int = 1) -> Optional[UsersDTO]:
    try:
        user = Users.objects.get(pk=user_id)
        return _to_user_dto(user)
    except Users.DoesNotExist:
        return None


# =========================================================
# 2. ДАННЫЕ ДЛЯ ГЛАВНОЙ СТРАНИЦЫ (main.html)
# =========================================================
def get_recommendations_for_user(user_id: int = 1, search_query: str = "") -> List[Dict[str, Any]]:
    """
    Временно возвращает все проекты из БД (заглушка до внедрения ML).
    Поддерживает поиск по названию из шапки сайта.
    """
    categories_map = {c.id: CategoryDTO(id=c.id, name=c.name) for c in Category.objects.all()}
    tags_map = {t.id: TagsDTO(id=t.id, name=t.name) for t in Tags.objects.all()}

    products_qs = Products.objects.all()
    if search_query:
        products_qs = products_qs.filter(name__icontains=search_query)

    feed = []
    for p in products_qs:
        tovars_dtos = [_to_tovar_dto(t) for t in Tovars.objects.filter(product_id=p.id)]
        paid_prices = [t.price for t in tovars_dtos if t.price > 0]
        
        links = TagsLink.objects.filter(product_id=p.id)
        product_tags = [tags_map[link.tag_id] for link in links if link.tag_id in tags_map]
        
        feed.append({
            'product': _to_product_dto(p),                  # ProductsDTO
            'category': categories_map.get(p.category_id),  # CategoryDTO
            'tags': product_tags,                           # List[TagsDTO]
            'min_price': min(paid_prices) if paid_prices else 0.0
        })
    return feed


# =========================================================
# 3. ДАННЫЕ ДЛЯ СТРАНИЦЫ ПРОЕКТА (product.html)
# =========================================================
def get_product_detail(product_id: int) -> Optional[Dict[str, Any]]:
    """Собирает данные для страницы одного проекта (Видеоредактор: Про и др.)."""
    try:
        p = Products.objects.get(pk=product_id)
    except Products.DoesNotExist:
        return None

    category = Category.objects.filter(pk=p.category_id).first()
    category_dto = CategoryDTO(id=category.id, name=category.name) if category else None

    tovars_dtos = [_to_tovar_dto(t) for t in Tovars.objects.filter(product_id=p.id)]
    
    links = TagsLink.objects.filter(product_id=p.id).select_related('tag')
    tags_dtos = [TagsDTO(id=link.tag.id, name=link.tag.name) for link in links]

    return {
        'product': _to_product_dto(p),   # ProductsDTO
        'category': category_dto,        # CategoryDTO
        'tags': tags_dtos,               # List[TagsDTO]
        'tovars': tovars_dtos            # List[TovarsDTO] (Варианты: "Стандарт на год", "Демо")
    }

