"""Controller trả về trang HTML cho toàn bộ khu vực quản trị.

Lưu ý bảo mật: Controller này chỉ render template tĩnh, KHÔNG kiểm
tra quyền truy cập ở phía server (không dùng @admin_required). Việc
render ra một trang HTML rỗng không làm lộ dữ liệu nhạy cảm nào; toàn
bộ dữ liệu thực tế chỉ được nạp sau khi admin_layout.js gọi
GET /api/auth/me để xác thực và tự động chuyển hướng nếu người dùng
không có quyền admin/staff. Đây là hành vi bảo mật chuẩn cho kiến
trúc SPA-like: Controller phục vụ "vỏ" giao diện, API mới là nơi thực
thi kiểm soát truy cập.
"""

from flask import Blueprint, render_template

admin_page_bp = Blueprint('admin_page', __name__, url_prefix='/admin')


@admin_page_bp.route('/dashboard', methods=['GET'])
def dashboard_page():
    """Hiển thị trang Dashboard quản trị."""

    return render_template('admin/dashboard.html')


@admin_page_bp.route('/products', methods=['GET'])
def product_manage_page():
    """Hiển thị trang quản lý sản phẩm."""

    return render_template('admin/product_manage.html')


@admin_page_bp.route('/categories', methods=['GET'])
def category_manage_page():
    """Hiển thị trang quản lý danh mục."""

    return render_template('admin/category_manage.html')


@admin_page_bp.route('/brands', methods=['GET'])
def brand_manage_page():
    """Hiển thị trang quản lý thương hiệu."""

    return render_template('admin/brand_manage.html')


@admin_page_bp.route('/orders', methods=['GET'])
def order_manage_page():
    """Hiển thị trang quản lý đơn hàng."""

    return render_template('admin/order_manage.html')


@admin_page_bp.route('/reviews', methods=['GET'])
def review_manage_page():
    """Hiển thị trang kiểm duyệt đánh giá."""

    return render_template('admin/review_manage.html')


@admin_page_bp.route('/news', methods=['GET'])
def news_manage_page():
    """Hiển thị trang quản lý bài viết."""

    return render_template('admin/news_manage.html')


@admin_page_bp.route('/banners', methods=['GET'])
def banner_manage_page():
    """Hiển thị trang quản lý banner."""

    return render_template('admin/banner_manage.html')


@admin_page_bp.route('/contacts', methods=['GET'])
def contact_manage_page():
    """Hiển thị trang quản lý liên hệ."""

    return render_template('admin/contact_manage.html')


@admin_page_bp.route('/users', methods=['GET'])
def user_manage_page():
    """Hiển thị trang quản lý người dùng."""

    return render_template('admin/user_manage.html')