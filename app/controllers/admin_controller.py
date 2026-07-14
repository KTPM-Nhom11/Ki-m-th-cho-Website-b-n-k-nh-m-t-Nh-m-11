"""Controller xử lý Request/Response cho Dashboard tổng quan quản trị.

Sau khi tách các chức năng quản lý danh mục, thương hiệu, người dùng,
banner ra thành các Controller riêng biệt (category_controller.py,
brand_controller.py, user_controller.py, banner_controller.py),
Controller này chỉ còn đảm nhiệm việc tổng hợp số liệu Dashboard cho
Admin/Staff, bằng cách gọi kết hợp nhiều Service khác nhau.

Controller chỉ nhận Request, gọi Service tương ứng, và trả về Response
JSON chuẩn hóa. Không chứa bất kỳ business logic nào (việc tổng hợp
dữ liệu từ nhiều Service vẫn chỉ là lắp ráp kết quả trả về, không phải
tính toán nghiệp vụ).

RESTful endpoints:
    GET    /api/admin/dashboard/summary   Tổng quan số liệu hệ thống
"""

from datetime import datetime, timedelta

from flask import Blueprint, request

from app.services.order_service import OrderService
from app.services.contact_service import ContactService
from app.utils.response_helper import success_response, error_response
from app.utils.decorators import staff_or_admin_required

admin_bp = Blueprint('admin', __name__, url_prefix='/api')


@admin_bp.route('/admin/dashboard/summary', methods=['GET'])
@staff_or_admin_required
def get_dashboard_summary():
    """Lấy tổng quan số liệu hệ thống phục vụ trang Dashboard Admin.

    Tổng hợp: doanh thu và số lượng đơn hàng theo trạng thái trong
    khoảng thời gian được chỉ định (mặc định 30 ngày gần nhất), và số
    lượng liên hệ chưa xử lý.

    Query string parameters:
        days (int, tùy chọn): Số ngày gần nhất cần thống kê, mặc định 30.

    Returns:
        Response: 200 kèm dữ liệu tổng quan Dashboard.
    """

    days = request.args.get('days', 30, type=int)

    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)

    order_statistics = OrderService.get_dashboard_statistics(start_date, end_date)
    pending_contact_count = ContactService.get_pending_contact_count()

    data = {
        'period': {
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'days': days,
        },
        'total_revenue': float(order_statistics['total_revenue']),
        'orders': {
            'pending': order_statistics['pending_count'],
            'confirmed': order_statistics['confirmed_count'],
            'shipping': order_statistics['shipping_count'],
            'completed': order_statistics['completed_count'],
            'cancelled': order_statistics['cancelled_count'],
        },
        'pending_contact_count': pending_contact_count,
    }

    return success_response(message='Lấy tổng quan Dashboard thành công.', data=data)