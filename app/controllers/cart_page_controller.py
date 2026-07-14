"""Controller trả về trang HTML cho giỏ hàng."""

from flask import Blueprint, render_template

cart_page_bp = Blueprint('cart', __name__)


@cart_page_bp.route('/cart', methods=['GET'])
def cart_page():
    """Hiển thị trang giỏ hàng."""

    return render_template('cart/cart.html')