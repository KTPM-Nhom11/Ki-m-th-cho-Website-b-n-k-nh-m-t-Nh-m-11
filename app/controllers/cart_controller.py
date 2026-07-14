"""Controller xử lý các Request/Response liên quan đến giỏ hàng.

Toàn bộ route trong Controller này yêu cầu người dùng đã đăng nhập
(login_required), vì giỏ hàng được thiết kế gắn liền với tài khoản
(bảng cart có quan hệ 1-1 với users). Controller chỉ nhận Request, gọi
CartService, và trả về Response JSON chuẩn hóa.

RESTful endpoints:
    GET    /api/cart                       Xem giỏ hàng hiện tại
    POST   /api/cart/items                 Thêm sản phẩm vào giỏ hàng
    PUT    /api/cart/items/<cart_item_id>   Cập nhật số lượng một dòng sản phẩm
    DELETE /api/cart/items/<cart_item_id>   Xóa một dòng sản phẩm khỏi giỏ
    DELETE /api/cart                       Làm trống toàn bộ giỏ hàng
"""

from flask import Blueprint, request
from flask_login import login_required, current_user

from app.services.cart_service import (
    CartService,
    ProductNotFoundError,
    ProductInactiveError,
    InsufficientStockError,
    InvalidQuantityError,
    CartItemNotFoundError,
    CartItemOwnershipError,
)
from app.utils.response_helper import success_response, error_response

cart_bp = Blueprint('cart_api', __name__, url_prefix='/api/cart')


@cart_bp.route('', methods=['GET'])
@login_required
def get_cart():
    """Xem giỏ hàng hiện tại của người dùng đang đăng nhập.

    Returns:
        Response: 200 kèm danh sách sản phẩm trong giỏ, tổng số lượng
            và tổng tiền tạm tính.
    """

    summary = CartService.get_cart_summary(current_user.id)

    data = {
        'items': [item.to_dict() for item in summary['items']],
        'total_quantity': summary['total_quantity'],
        'total_amount': float(summary['total_amount']),
    }

    return success_response(message='Lấy giỏ hàng thành công.', data=data)


@cart_bp.route('/items', methods=['POST'])
@login_required
def add_item():
    """Thêm một sản phẩm vào giỏ hàng.

    Request JSON body:
        product_id (int): Id của sản phẩm cần thêm.
        quantity (int, tùy chọn): Số lượng cần thêm, mặc định 1.

    Returns:
        Response: 201 kèm dòng sản phẩm sau khi thêm/cập nhật, 400 nếu
            số lượng không hợp lệ, 404 nếu sản phẩm không tồn tại, 409
            nếu sản phẩm ngừng bán hoặc không đủ tồn kho.
    """

    payload = request.get_json(silent=True) or {}

    product_id = payload.get('product_id')
    quantity = payload.get('quantity', 1)

    if not product_id:
        return error_response(message='Vui lòng cung cấp product_id.', status_code=400)

    try:
        cart_item = CartService.add_item(
            user_id=current_user.id, product_id=product_id, quantity=quantity
        )
    except InvalidQuantityError as error:
        return error_response(message=str(error), status_code=400)
    except ProductNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except (ProductInactiveError, InsufficientStockError) as error:
        return error_response(message=str(error), status_code=409)

    return success_response(
        message='Thêm sản phẩm vào giỏ hàng thành công.',
        data=cart_item.to_dict(),
        status_code=201,
    )


@cart_bp.route('/items/<int:cart_item_id>', methods=['PUT'])
@login_required
def update_item_quantity(cart_item_id):
    """Cập nhật số lượng của một dòng sản phẩm trong giỏ hàng.

    Args:
        cart_item_id: Id của dòng giỏ hàng cần cập nhật.

    Request JSON body:
        quantity (int): Số lượng mới.

    Returns:
        Response: 200 kèm dòng sản phẩm sau khi cập nhật, 400 nếu số
            lượng không hợp lệ, 403 nếu không thuộc sở hữu, 404 nếu
            không tìm thấy, 409 nếu không đủ tồn kho.
    """

    payload = request.get_json(silent=True) or {}
    quantity = payload.get('quantity')

    if quantity is None:
        return error_response(message='Vui lòng cung cấp quantity.', status_code=400)

    try:
        cart_item = CartService.update_item_quantity(
            user_id=current_user.id, cart_item_id=cart_item_id, quantity=quantity
        )
    except InvalidQuantityError as error:
        return error_response(message=str(error), status_code=400)
    except CartItemNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except CartItemOwnershipError as error:
        return error_response(message=str(error), status_code=403)
    except InsufficientStockError as error:
        return error_response(message=str(error), status_code=409)

    return success_response(
        message='Cập nhật số lượng sản phẩm thành công.',
        data=cart_item.to_dict(),
    )


@cart_bp.route('/items/<int:cart_item_id>', methods=['DELETE'])
@login_required
def remove_item(cart_item_id):
    """Xóa một dòng sản phẩm khỏi giỏ hàng.

    Args:
        cart_item_id: Id của dòng giỏ hàng cần xóa.

    Returns:
        Response: 200 nếu xóa thành công, 403 nếu không thuộc sở hữu,
            404 nếu không tìm thấy.
    """

    try:
        CartService.remove_item(user_id=current_user.id, cart_item_id=cart_item_id)
    except CartItemNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except CartItemOwnershipError as error:
        return error_response(message=str(error), status_code=403)

    return success_response(message='Xóa sản phẩm khỏi giỏ hàng thành công.')


@cart_bp.route('', methods=['DELETE'])
@login_required
def clear_cart():
    """Làm trống toàn bộ giỏ hàng của người dùng đang đăng nhập.

    Returns:
        Response: 200 kèm thông báo giỏ hàng đã được làm trống.
    """

    CartService.clear_cart(current_user.id)

    return success_response(message='Đã làm trống giỏ hàng.')