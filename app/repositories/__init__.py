"""Package repositories.

Chứa các lớp truy vấn dữ liệu thuần túy (CRUD), đóng vai trò trung
gian giữa tầng services và tầng models. Repository không chứa business
logic.

File này import tập trung toàn bộ 15 Repository để các tầng Service
có thể import gọn gàng thông qua `from app.repositories import
UserRepository, ProductRepository` thay vì phải import từ từng file
riêng lẻ.
"""

from app.repositories.role_repository import RoleRepository
from app.repositories.user_repository import UserRepository
from app.repositories.category_repository import CategoryRepository
from app.repositories.brand_repository import BrandRepository
from app.repositories.product_repository import ProductRepository
from app.repositories.product_image_repository import ProductImageRepository
from app.repositories.shipping_address_repository import ShippingAddressRepository
from app.repositories.cart_repository import CartRepository
from app.repositories.cart_item_repository import CartItemRepository
from app.repositories.order_repository import OrderRepository
from app.repositories.order_item_repository import OrderItemRepository
from app.repositories.review_repository import ReviewRepository
from app.repositories.news_repository import NewsRepository
from app.repositories.contact_repository import ContactRepository
from app.repositories.banner_repository import BannerRepository

__all__ = [
    'RoleRepository',
    'UserRepository',
    'CategoryRepository',
    'BrandRepository',
    'ProductRepository',
    'ProductImageRepository',
    'ShippingAddressRepository',
    'CartRepository',
    'CartItemRepository',
    'OrderRepository',
    'OrderItemRepository',
    'ReviewRepository',
    'NewsRepository',
    'ContactRepository',
    'BannerRepository',
]