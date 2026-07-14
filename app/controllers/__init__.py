"""Package controllers.

Chứa các Blueprint và hàm xử lý Request/Response. Controller không
được phép chứa business logic; mọi xử lý nghiệp vụ phải gọi xuống
tầng services.

File này import tập trung toàn bộ Blueprint API (trả JSON) và Page
Blueprint (trả HTML) để app.py có thể đăng ký chúng vào ứng dụng Flask
thông qua vòng lặp.
"""

from app.controllers.auth_controller import auth_bp
from app.controllers.product_controller import product_bp
from app.controllers.cart_controller import cart_bp
from app.controllers.order_controller import order_bp
from app.controllers.review_controller import review_bp
from app.controllers.news_controller import news_bp
from app.controllers.contact_controller import contact_bp
from app.controllers.category_controller import category_bp
from app.controllers.brand_controller import brand_bp
from app.controllers.user_controller import user_bp
from app.controllers.banner_controller import banner_bp
from app.controllers.admin_controller import admin_bp

from app.controllers.home_controller import home_bp
from app.controllers.product_page_controller import product_page_bp
from app.controllers.cart_page_controller import cart_page_bp
from app.controllers.order_page_controller import order_page_bp
from app.controllers.auth_page_controller import auth_page_bp
from app.controllers.user_page_controller import user_page_bp
from app.controllers.news_page_controller import news_page_bp
from app.controllers.contact_page_controller import contact_page_bp
from app.controllers.admin_page_controller import admin_page_bp

all_blueprints = (
    auth_bp,
    product_bp,
    cart_bp,
    order_bp,
    review_bp,
    news_bp,
    contact_bp,
    category_bp,
    brand_bp,
    user_bp,
    banner_bp,
    admin_bp,
    home_bp,
    product_page_bp,
    cart_page_bp,
    order_page_bp,
    auth_page_bp,
    user_page_bp,
    news_page_bp,
    contact_page_bp,
    admin_page_bp,
)

__all__ = [
    'auth_bp', 'product_bp', 'cart_bp', 'order_bp', 'review_bp', 'news_bp',
    'contact_bp', 'category_bp', 'brand_bp', 'user_bp', 'banner_bp', 'admin_bp',
    'home_bp', 'product_page_bp', 'cart_page_bp', 'order_page_bp',
    'auth_page_bp', 'user_page_bp', 'news_page_bp', 'contact_page_bp',
    'admin_page_bp',
]