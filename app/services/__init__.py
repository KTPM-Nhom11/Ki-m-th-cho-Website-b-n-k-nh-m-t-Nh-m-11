"""Package services.

Chứa toàn bộ business logic của hệ thống. Mọi quy tắc nghiệp vụ, kiểm
tra ràng buộc, tính toán đều được đặt tại đây và được gọi từ tầng
controllers. Service gọi xuống tầng repositories để đọc/ghi dữ liệu,
không được phép truy vấn trực tiếp qua db.session hay Model (ngoại lệ
duy nhất là UploadService, vì bản chất công việc là quản lý filesystem
chứ không phải truy vấn database).

File này import tập trung toàn bộ 13 Service để tầng Controller có
thể import gọn gàng thông qua `from app.services import AuthService,
ProductService` thay vì phải import từ từng file riêng lẻ.
"""

from app.services.auth_service import AuthService
from app.services.user_service import UserService
from app.services.category_service import CategoryService
from app.services.brand_service import BrandService
from app.services.upload_service import UploadService
from app.services.product_service import ProductService
from app.services.cart_service import CartService
from app.services.mail_service import MailService
from app.services.order_service import OrderService
from app.services.review_service import ReviewService
from app.services.news_service import NewsService
from app.services.contact_service import ContactService
from app.services.banner_service import BannerService

__all__ = [
    'AuthService',
    'UserService',
    'CategoryService',
    'BrandService',
    'UploadService',
    'ProductService',
    'CartService',
    'MailService',
    'OrderService',
    'ReviewService',
    'NewsService',
    'ContactService',
    'BannerService',
]