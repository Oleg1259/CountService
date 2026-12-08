from dataclasses import dataclass
from datetime import datetime

@dataclass(frozen=True)
class UsersDTO:
    id: int
    login: str
    password: str
    email: str
    telephone: str
    created: datetime
    role_id: int = 0


@dataclass(frozen=True)
class TovarsDTO:
    id: int
    product_id: int
    price: float
    file_path: str
    name: str

@dataclass(frozen=True)
class TagsLinkDTO:
    id: int
    id_product: int
    id_tag: int

@dataclass(frozen=True)
class TagsDTO:
    id: int
    name: str

@dataclass(frozen=True)
class StatusOrderDTO:
    id: int
    name: str

@dataclass(frozen=True)
class ProductsDTO:
    id: int
    category_id: int
    developer_id: int
    name: str
    description: str
    Created: datetime
    Updated: datetime
    Img_url: str

@dataclass(frozen=True)
class OrderDTO:
    id: int
    id_user: int
    id_tovar: int
    id_status: int

@dataclass(frozen=True)
class CategoryDTO:
    id: int 
    name: str