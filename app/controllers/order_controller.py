"""Controller xử lý các Request/Response liên quan đến đơn hàng.

Bao gồm các route dành cho khách hàng (đặt hàng từ giỏ hàng, xem lịch
sử đơn hàng, hủy đơn), và các route quản trị (xem toàn bộ đơn hàng,
cập nhật trạng thái, thống kê Dashboard) dành cho Admin/Staff.
Controller chỉ nhận Request, gọi OrderService, và trả về Response JSON
chuẩn hóa.

RESTful endpoints:
    POST   /api/orders                          Đặt hàng từ giỏ hàng hiện tại
    GET    /api/orders                          Xem lịch sử đơn hàng của bản thân
    GET    /api/orders/<order_id>                Xem chi tiết một đơn hàng
    POST   /api/orders/<order_id>/cancel         Hủy đơn hàng

    GET    /api/admin/orders                    Xem toàn bộ đơn hàng (Admin/Staff)
    GET    /api/admin/orders/<order_id>          Xem chi tiết đơn hàng (Admin/Staff)
    PUT    /api/admin/orders/<order_id>/status    Cập nhật trạng thái đơn hàng
    GET    /api/admin/orders/statistics          Thống kê Dashboard
"""

from datetime import datetime

from flask import Blueprint, request
from flask_login import login_required, current_user

from app.services.order_service import (
    OrderService,
    EmptyCartError,
    AddressNotFoundError,
    AddressOwnershipError,
    InsufficientStockError,
    OrderNotFoundError,
    OrderOwnershipError,
    OrderNotCancellableError,
    InvalidStatusTransitionError,
    OrderCreationFailedError,
)
from app.utils.response_helper import success_response, error_response, paginated_response
from app.utils.decorators import staff_or_admin_required

order_bp = Blueprint('order_api', __name__, url_prefix='/api')


@order_bp.route('/orders', methods=['POST'])
@login_required
def create_order():
    """Đặt hàng dựa trên giỏ hàng hiện tại của người dùng đang đăng nhập.

    Request JSON body:
        shipping_address_id (int): Id của địa chỉ giao hàng đã lưu.
        payment_method (str, tùy chọn): 'cod' hoặc 'bank_transfer',
            mặc định 'cod'.
        note (str, tùy chọn): Ghi chú thêm cho đơn hàng.

    Returns:
        Response: 201 kèm đơn hàng vừa tạo, 400 nếu giỏ hàng trống,
            403 nếu địa chỉ không thuộc sở hữu, 404 nếu địa chỉ không
            tồn tại, 409 nếu không đủ tồn kho, 500 nếu lỗi hệ thống.
    """

    payload = request.get_json(silent=True) or {}

    shipping_address_id = payload.get('shipping_address_id')
    payment_method = payload.get('payment_method', 'cod')
    note = payload.get('note')

    if not shipping_address_id:
        return error_response(
            message='Vui lòng cung cấp shipping_address_id.', status_code=400
        )

    try:
        new_order = OrderService.create_order_from_cart(
            user_id=current_user.id,
            shipping_address_id=shipping_address_id,
            payment_method=payment_method,
            note=note,
        )
    except EmptyCartError as error:
        return error_response(message=str(error), status_code=400)
    except AddressNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except AddressOwnershipError as error:
        return error_response(message=str(error), status_code=403)
    except InsufficientStockError as error:
        return error_response(message=str(error), status_code=409)
    except OrderCreationFailedError as error:
        return error_response(message=str(error), status_code=500)

    return success_response(
        message='Đặt hàng thành công.',
        data=new_order.to_dict(include_items=True),
        status_code=201,
    )


@order_bp.route('/orders', methods=['GET'])
@login_required
def get_order_history():
    """Xem lịch sử đơn hàng của người dùng đang đăng nhập, có phân trang.

    Query string parameters:
        page, per_page, status (tùy chọn).

    Returns:
        Response: 200 kèm danh sách đơn hàng và metadata phân trang.
    """

    pagination = OrderService.get_order_history(
        user_id=current_user.id,
        page=request.args.get('page', 1, type=int),
        per_page=request.args.get('per_page', 10, type=int),
        status=request.args.get('status'),
    )

    return paginated_response(
        items=pagination.items,
        pagination=pagination,
        message='Lấy lịch sử đơn hàng thành công.',
        serializer=lambda order: order.to_dict(),
    )


@order_bp.route('/orders/<int:order_id>', methods=['GET'])
@login_required
def get_order_detail(order_id):
    """Xem chi tiết một đơn hàng của người dùng đang đăng nhập.

    Args:
        order_id: Id của đơn hàng cần xem.

    Returns:
        Response: 200 kèm chi tiết đơn hàng, 403 nếu không thuộc sở
            hữu, 404 nếu không tìm thấy.
    """

    try:
        order = OrderService.get_order_for_user(current_user.id, order_id)
    except OrderNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except OrderOwnershipError as error:
        return error_response(message=str(error), status_code=403)

    return success_response(
        message='Lấy chi tiết đơn hàng thành công.',
        data=order.to_dict(include_items=True),
    )


@order_bp.route('/orders/<int:order_id>/cancel', methods=['POST'])
@login_required
def cancel_order(order_id):
    """Hủy một đơn hàng của người dùng đang đăng nhập.

    Args:
        order_id: Id của đơn hàng cần hủy.

    Returns:
        Response: 200 kèm đơn hàng sau khi hủy, 403 nếu không thuộc sở
            hữu, 404 nếu không tìm thấy, 409 nếu đơn hàng không còn ở
            trạng thái cho phép hủy.
    """

    try:
        cancelled_order = OrderService.cancel_order(current_user.id, order_id)
    except OrderNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except OrderOwnershipError as error:
        return error_response(message=str(error), status_code=403)
    except OrderNotCancellableError as error:
        return error_response(message=str(error), status_code=409)

    return success_response(
        message='Hủy đơn hàng thành công.',
        data=cancelled_order.to_dict(),
    )


@order_bp.route('/admin/orders', methods=['GET'])
@staff_or_admin_required
def get_orders_for_admin():
    """Lấy danh sách toàn bộ đơn hàng có phân trang, phục vụ Admin/Staff.

    Query string parameters:
        page, per_page, status, start_date, end_date (định dạng
        ISO 8601, VD: 2026-01-01T00:00:00).

    Returns:
        Response: 200 kèm danh sách đơn hàng và metadata phân trang.
    """

    start_date_raw = request.args.get('start_date')
    end_date_raw = request.args.get('end_date')

    start_date = datetime.fromisoformat(start_date_raw) if start_date_raw else None
    end_date = datetime.fromisoformat(end_date_raw) if end_date_raw else None

    pagination = OrderService.get_orders_for_admin(
        page=request.args.get('page', 1, type=int),
        per_page=request.args.get('per_page', 20, type=int),
        status=request.args.get('status'),
        start_date=start_date,
        end_date=end_date,
    )

    return paginated_response(
        items=pagination.items,
        pagination=pagination,
        message='Lấy danh sách đơn hàng thành công.',
        serializer=lambda order: order.to_dict(),
    )


@order_bp.route('/admin/orders/<int:order_id>', methods=['GET'])
@staff_or_admin_required
def get_order_detail_for_admin(order_id):
    """Xem chi tiết một đơn hàng bất kỳ, phục vụ Admin/Staff.

    Args:
        order_id: Id của đơn hàng cần xem.

    Returns:
        Response: 200 kèm chi tiết đơn hàng, 404 nếu không tìm thấy.
    """

    try:
        order = OrderService.get_order_by_id(order_id)
    except OrderNotFoundError as error:
        return error_response(message=str(error), status_code=404)

    return success_response(
        message='Lấy chi tiết đơn hàng thành công.',
        data=order.to_dict(include_items=True),
    )


@order_bp.route('/admin/orders/<int:order_id>/status', methods=['PUT'])
@staff_or_admin_required
def update_order_status(order_id):
    """Cập nhật trạng thái của một đơn hàng, thực hiện bởi Admin/Staff.

    Args:
        order_id: Id của đơn hàng cần cập nhật.

    Request JSON body:
        status (str): Trạng thái mới ('pending', 'confirmed',
            'shipping', 'completed', 'cancelled').

    Returns:
        Response: 200 kèm đơn hàng sau khi cập nhật, 400 nếu chuyển
            trạng thái không hợp lệ, 404 nếu không tìm thấy.
    """

    payload = request.get_json(silent=True) or {}
    new_status = payload.get('status')

    if not new_status:
        return error_response(message='Vui lòng cung cấp status.', status_code=400)

    try:
        updated_order = OrderService.update_order_status(order_id, new_status)
    except OrderNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except InvalidStatusTransitionError as error:
        return error_response(message=str(error), status_code=400)

    return success_response(
        message='Cập nhật trạng thái đơn hàng thành công.',
        data=updated_order.to_dict(),
    )


@order_bp.route('/admin/orders/statistics', methods=['GET'])
@staff_or_admin_required
def get_dashboard_statistics():
    """Lấy số liệu thống kê đơn hàng phục vụ Dashboard Admin.

    Query string parameters:
        start_date, end_date (bắt buộc, định dạng ISO 8601, VD:
        2026-01-01T00:00:00).

    Returns:
        Response: 200 kèm số liệu thống kê, 400 nếu thiếu tham số thời gian.
    """

    start_date_raw = request.args.get('start_date')
    end_date_raw = request.args.get('end_date')

    if not start_date_raw or not end_date_raw:
        return error_response(
            message='Vui lòng cung cấp start_date và end_date.', status_code=400
        )

    start_date = datetime.fromisoformat(start_date_raw)
    end_date = datetime.fromisoformat(end_date_raw)

    statistics = OrderService.get_dashboard_statistics(start_date, end_date)

    data = {
        'total_revenue': float(statistics['total_revenue']),
        'pending_count': statistics['pending_count'],
        'confirmed_count': statistics['confirmed_count'],
        'shipping_count': statistics['shipping_count'],
        'completed_count': statistics['completed_count'],
        'cancelled_count': statistics['cancelled_count'],
    }

    return success_response(message='Lấy số liệu thống kê thành công.', data=data)