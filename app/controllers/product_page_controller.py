"""Controller trả về trang HTML cho danh sách và chi tiết sản phẩm."""

from flask import Blueprint, render_template

product_page_bp = Blueprint('product', __name__)


@product_page_bp.route('/products', methods=['GET'])
def list_products():
    """Hiển thị trang danh sách/tìm kiếm sản phẩm."""

    return render_template('product/list.html')


@product_page_bp.route('/products/<string:slug>', methods=['GET'])
def detail(slug):
    """Hiển thị trang chi tiết một sản phẩm theo slug.

    Args:
        slug: Định danh URL của sản phẩm, được product_detail.js đọc
            lại từ đường dẫn để gọi API tương ứng.
    """

    return render_template('product/detail.html')