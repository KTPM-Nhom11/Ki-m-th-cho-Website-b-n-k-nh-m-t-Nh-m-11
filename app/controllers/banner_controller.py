"""Controller xử lý các Request/Response liên quan đến banner quảng cáo.

Bao gồm route công khai (xem banner đang hiển thị theo vị trí) dành
cho khách hàng, và route quản trị (CRUD banner) dành cho Admin/Staff.
Controller chỉ nhận Request, gọi BannerService, và trả về Response
JSON chuẩn hóa.

RESTful endpoints:
    GET    /api/banners                    Banner hiển thị công khai theo vị trí

    GET    /api/admin/banners               Danh sách đầy đủ (Admin/Staff)
    POST   /api/admin/banners               Tạo banner mới
    PUT    /api/admin/banners/<banner_id>   Cập nhật banner
    DELETE /api/admin/banners/<banner_id>   Xóa banner
"""

from datetime import datetime

from flask import Blueprint, request

from app.services.banner_service import (
    BannerService,
    BannerNotFoundError,
    InvalidDateRangeError,
    InvalidPositionError,
)
from app.utils.response_helper import success_response, error_response, paginated_response
from app.utils.decorators import staff_or_admin_required

banner_bp = Blueprint('banner', __name__, url_prefix='/api')


@banner_bp.route('/banners', methods=['GET'])
def get_public_banners():
    """Lấy danh sách banner đang hiển thị hợp lệ tại một vị trí cụ thể.

    Query string parameters:
        position (str, bắt buộc): 'home_slider', 'home_middle', 'sidebar'.

    Returns:
        Response: 200 kèm danh sách banner, 400 nếu thiếu hoặc sai vị trí.
    """

    position = request.args.get('position')

    if not position:
        return error_response(message='Vui lòng cung cấp position.', status_code=400)

    try:
        banners = BannerService.get_banners_by_position(position)
    except InvalidPositionError as error:
        return error_response(message=str(error), status_code=400)

    return success_response(
        message='Lấy danh sách banner thành công.',
        data=[banner.to_dict() for banner in banners],
    )


@banner_bp.route('/admin/banners', methods=['GET'])
@staff_or_admin_required
def get_banners_for_admin():
    """Lấy danh sách toàn bộ banner có phân trang, phục vụ Admin/Staff.

    Query string parameters:
        page, per_page, position (tùy chọn).

    Returns:
        Response: 200 kèm danh sách banner và metadata phân trang.
    """

    pagination = BannerService.get_banners_for_admin(
        page=request.args.get('page', 1, type=int),
        per_page=request.args.get('per_page', 20, type=int),
        position=request.args.get('position'),
    )

    return paginated_response(
        items=pagination.items,
        pagination=pagination,
        message='Lấy danh sách banner thành công.',
        serializer=lambda banner: banner.to_dict(),
    )


@banner_bp.route('/admin/banners', methods=['POST'])
@staff_or_admin_required
def create_banner():
    """Tạo một banner mới.

    Request JSON body:
        title (str), image_url (str) bắt buộc.
        position, link_url, sort_order, start_date, end_date, is_active
        (tùy chọn; start_date/end_date định dạng ISO 8601, VD:
        2026-07-01T00:00:00).

    Returns:
        Response: 201 kèm banner vừa tạo, 400 nếu thiếu dữ liệu hoặc
            vị trí/khoảng thời gian không hợp lệ.
    """

    payload = request.get_json(silent=True) or {}

    title = payload.get('title', '').strip()
    image_url = payload.get('image_url', '').strip()

    if not title or not image_url:
        return error_response(
            message='Vui lòng cung cấp đầy đủ title và image_url.', status_code=400
        )

    start_date_raw = payload.get('start_date')
    end_date_raw = payload.get('end_date')

    start_date = datetime.fromisoformat(start_date_raw) if start_date_raw else None
    end_date = datetime.fromisoformat(end_date_raw) if end_date_raw else None

    try:
        new_banner = BannerService.create_banner(
            title=title,
            image_url=image_url,
            position=payload.get('position', 'home_slider'),
            link_url=payload.get('link_url'),
            sort_order=payload.get('sort_order', 0),
            start_date=start_date,
            end_date=end_date,
            is_active=payload.get('is_active', True),
        )
    except InvalidPositionError as error:
        return error_response(message=str(error), status_code=400)
    except InvalidDateRangeError as error:
        return error_response(message=str(error), status_code=400)

    return success_response(
        message='Tạo banner thành công.',
        data=new_banner.to_dict(),
        status_code=201,
    )


@banner_bp.route('/admin/banners/<int:banner_id>', methods=['PUT'])
@staff_or_admin_required
def update_banner(banner_id):
    """Cập nhật thông tin một banner đã tồn tại.

    Args:
        banner_id: Id của banner cần cập nhật.

    Request JSON body (partial update, tất cả tùy chọn):
        title, image_url, link_url, position, sort_order, start_date,
        end_date, is_active.

    Returns:
        Response: 200 kèm banner sau khi cập nhật, 404 nếu không tìm
            thấy, 400 nếu vị trí/khoảng thời gian không hợp lệ.
    """

    payload = request.get_json(silent=True) or {}

    start_date_raw = payload.get('start_date')
    end_date_raw = payload.get('end_date')

    start_date = datetime.fromisoformat(start_date_raw) if start_date_raw else None
    end_date = datetime.fromisoformat(end_date_raw) if end_date_raw else None

    try:
        updated_banner = BannerService.update_banner(
            banner_id=banner_id,
            title=payload.get('title'),
            image_url=payload.get('image_url'),
            link_url=payload.get('link_url'),
            position=payload.get('position'),
            sort_order=payload.get('sort_order'),
            start_date=start_date,
            end_date=end_date,
            is_active=payload.get('is_active'),
        )
    except BannerNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except InvalidPositionError as error:
        return error_response(message=str(error), status_code=400)
    except InvalidDateRangeError as error:
        return error_response(message=str(error), status_code=400)

    return success_response(
        message='Cập nhật banner thành công.',
        data=updated_banner.to_dict(),
    )


@banner_bp.route('/admin/banners/<int:banner_id>', methods=['DELETE'])
@staff_or_admin_required
def delete_banner(banner_id):
    """Xóa một banner khỏi hệ thống.

    Args:
        banner_id: Id của banner cần xóa.

    Returns:
        Response: 200 nếu xóa thành công, 404 nếu không tìm thấy.
    """

    try:
        BannerService.delete_banner(banner_id)
    except BannerNotFoundError as error:
        return error_response(message=str(error), status_code=404)

    return success_response(message='Xóa banner thành công.')