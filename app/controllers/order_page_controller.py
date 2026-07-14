"""Controller trả về trang HTML cho đặt hàng, lịch sử và chi tiết đơn hàng."""

from flask import Blueprint, render_template

order_page_bp = Blueprint('order', __name__)


@order_page_bp.route('/checkout', methods=['GET'])
def checkout_page():
    """Hiển thị trang đặt hàng."""

    return render_template('order/checkout.html')


@order_page_bp.route('/orders', methods=['GET'])
def order_history_page():
    """Hiển thị trang lịch sử đơn hàng."""

    return render_template('order/history.html')


@order_page_bp.route('/orders/<int:order_id>', methods=['GET'])
def detail(order_id):
    """Hiển thị trang chi tiết một đơn hàng.

    Args:
        order_id: Id của đơn hàng, được order.js đọc lại từ đường dẫn
            để gọi API tương ứng.
    """

    return render_template('order/detail.html')