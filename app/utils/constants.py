"""Các decorator dùng chung cho tầng Controller.

Chứa các decorator kiểm tra quyền truy cập (authorization) trước khi
cho phép thực thi route handler. Đây không phải là business logic
(không tính toán hay ra quyết định nghiệp vụ), mà chỉ là điều kiện
truy cập kỹ thuật (ai được phép gọi API nào), nên được đặt tại tầng
utils dùng chung cho mọi Controller thay vì lặp lại trong từng route.
"""

from functools import wraps

from flask_login import current_user

from app.utils.response_helper import error_response


def admin_required(view_function):
    """Yêu cầu người dùng đã đăng nhập và có vai trò 'admin' để truy cập route.

    Args:
        view_function: Hàm xử lý route cần bảo vệ.

    Returns:
        function: Hàm đã được bọc, trả về lỗi 401/403 nếu không đủ
            điều kiện, hoặc thực thi view_function bình thường nếu hợp lệ.
    """

    @wraps(view_function)
    def wrapped_view(*args, **kwargs):
        if not current_user.is_authenticated:
            return error_response(message='Vui lòng đăng nhập để tiếp tục.', status_code=401)

        if not current_user.has_role('admin'):
            return error_response(
                message='Bạn không có quyền truy cập chức năng này.', status_code=403
            )

        return view_function(*args, **kwargs)

    return wrapped_view


def staff_or_admin_required(view_function):
    """Yêu cầu người dùng đã đăng nhập và có vai trò 'admin' hoặc 'staff'.

    Dùng cho các chức năng quản trị có thể ủy quyền cho nhân viên thực
    hiện (VD: quản lý sản phẩm, xử lý đơn hàng, đăng bài viết), khác
    với admin_required chỉ dành riêng cho vai trò 'admin' (VD: quản lý
    tài khoản người dùng, xem thống kê doanh thu).

    Args:
        view_function: Hàm xử lý route cần bảo vệ.

    Returns:
        function: Hàm đã được bọc, trả về lỗi 401/403 nếu không đủ
            điều kiện, hoặc thực thi view_function bình thường nếu hợp lệ.
    """

    @wraps(view_function)
    def wrapped_view(*args, **kwargs):
        if not current_user.is_authenticated:
            return error_response(message='Vui lòng đăng nhập để tiếp tục.', status_code=401)

        if not (current_user.has_role('admin') or current_user.has_role('staff')):
            return error_response(
                message='Bạn không có quyền truy cập chức năng này.', status_code=403
            )

        return view_function(*args, **kwargs)

    return wrapped_view