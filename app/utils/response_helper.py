"""Tiện ích chuẩn hóa cấu trúc JSON response trả về từ Controller.

Mọi Controller trong hệ thống sử dụng các hàm tại đây để đảm bảo định
dạng response nhất quán giữa các API, giúp Frontend (JavaScript ES6 +
Fetch API) xử lý kết quả theo một quy ước thống nhất:

    Thành công:
        {
            "success": true,
            "message": "...",
            "data": {...} hoặc [...],
            "meta": {...}   # tùy chọn, dùng cho phân trang
        }

    Thất bại:
        {
            "success": false,
            "message": "...",
            "errors": {...} hoặc null
        }
"""

from flask import jsonify


def success_response(message='Thành công.', data=None, meta=None, status_code=200):
    """Tạo một JSON response chuẩn hóa cho trường hợp xử lý thành công.

    Args:
        message: Thông báo mô tả kết quả, hiển thị được cho người dùng.
        data: Dữ liệu trả về, có thể là dict, list, hoặc None.
        meta: Thông tin bổ sung (VD: phân trang: page, per_page, total,
            total_pages), có thể là None nếu không cần thiết.
        status_code: Mã trạng thái HTTP, mặc định 200.

    Returns:
        tuple: Cặp (Response, status_code) sẵn sàng để Controller trả
            về trực tiếp từ route handler.
    """

    payload = {
        'success': True,
        'message': message,
        'data': data,
    }

    if meta is not None:
        payload['meta'] = meta

    return jsonify(payload), status_code


def error_response(message='Đã xảy ra lỗi.', errors=None, status_code=400):
    """Tạo một JSON response chuẩn hóa cho trường hợp xử lý thất bại.

    Args:
        message: Thông báo lỗi tổng quát, hiển thị được cho người dùng.
        errors: Chi tiết lỗi bổ sung, có thể là dict (VD: lỗi validate
            theo từng trường) hoặc None nếu chỉ cần một thông báo
            chung chung.
        status_code: Mã trạng thái HTTP, mặc định 400 (Bad Request).

    Returns:
        tuple: Cặp (Response, status_code) sẵn sàng để Controller trả
            về trực tiếp từ route handler.
    """

    payload = {
        'success': False,
        'message': message,
        'errors': errors,
    }

    return jsonify(payload), status_code


def paginated_response(items, pagination, message='Thành công.', serializer=None):
    """Tạo một JSON response chuẩn hóa cho dữ liệu có phân trang.

    Args:
        items: Danh sách các đối tượng Model của trang hiện tại
            (thường lấy từ pagination.items).
        pagination: Đối tượng Pagination của Flask-SQLAlchemy, chứa
            thông tin page, per_page, total, pages.
        message: Thông báo mô tả kết quả.
        serializer: Hàm chuyển đổi mỗi đối tượng Model thành dict (VD:
            product.to_dict). Nếu None, giả định các phần tử trong
            items đã là dict sẵn.

    Returns:
        tuple: Cặp (Response, status_code) với data là danh sách đã
            serialize và meta chứa thông tin phân trang.
    """

    serialized_items = (
        [serializer(item) for item in items] if serializer is not None else items
    )

    meta = {
        'page': pagination.page,
        'per_page': pagination.per_page,
        'total_items': pagination.total,
        'total_pages': pagination.pages,
        'has_next': pagination.has_next,
        'has_prev': pagination.has_prev,
    }

    return success_response(message=message, data=serialized_items, meta=meta)