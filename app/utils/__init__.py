"""Package utils.

Chứa các hàm và decorator tiện ích dùng chung trong toàn hệ thống:
    - response_helper.py: Chuẩn hóa JSON response (success/error/paginated).
    - decorators.py: Decorator kiểm tra quyền truy cập (admin_required,
      staff_or_admin_required).

File này import tập trung để các tầng khác có thể sử dụng gọn gàng
thông qua `from app.utils import success_response, admin_required`.
"""

from app.utils.response_helper import success_response, error_response, paginated_response
from app.utils.decorators import admin_required, staff_or_admin_required

__all__ = [
    'success_response',
    'error_response',
    'paginated_response',
    'admin_required',
    'staff_or_admin_required',
]