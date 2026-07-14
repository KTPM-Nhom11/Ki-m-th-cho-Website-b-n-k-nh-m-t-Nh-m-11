"""Package models.

Chứa các lớp ánh xạ đối tượng - quan hệ (ORM) tương ứng với các bảng
trong cơ sở dữ liệu SQL Server. Model chỉ định nghĩa cấu trúc dữ liệu
và quan hệ, không chứa business logic.

File này import tập trung toàn bộ 15 Model để:
    1. Flask-Migrate (Alembic) có thể nhận diện đầy đủ Model khi chạy
       lệnh `flask db migrate`, tránh tình trạng thiếu bảng trong
       migration do Model chưa được nạp vào bộ nhớ.
    2. Các tầng khác (Repository, Service, Controller) có thể import
       Model gọn gàng thông qua `from app.models import User, Product`
       thay vì phải import từ từng file riêng lẻ.

Thứ tự import được sắp xếp theo thứ tự phụ thuộc khóa ngoại (bảng cha
trước, bảng con sau) để đảm bảo rõ ràng, mặc dù SQLAlchemy không yêu
cầu bắt buộc thứ tự import.
"""

from app.models.role_model import Role
from app.models.user_model import User
from app.models.category_model import Category
from app.models.brand_model import Brand
from app.models.product_model import Product
from app.models.product_image_model import ProductImage
from app.models.shipping_address_model import ShippingAddress
from app.models.cart_model import Cart
from app.models.cart_item_model import CartItem
from app.models.order_model import Order
from app.models.order_item_model import OrderItem
from app.models.review_model import Review
from app.models.news_model import News
from app.models.contact_model import Contact
from app.models.banner_model import Banner

__all__ = [
    'Role',
    'User',
    'Category',
    'Brand',
    'Product',
    'ProductImage',
    'ShippingAddress',
    'Cart',
    'CartItem',
    'Order',
    'OrderItem',
    'Review',
    'News',
    'Contact',
    'Banner',
]