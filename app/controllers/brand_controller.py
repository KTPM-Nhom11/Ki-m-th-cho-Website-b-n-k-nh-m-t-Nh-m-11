"""Controller xử lý các Request/Response liên quan đến thương hiệu kính mắt.

Bao gồm route công khai (xem danh sách thương hiệu) dành cho khách
hàng, và route quản trị (CRUD thương hiệu) dành cho Admin/Staff.
Controller chỉ nhận Request, gọi BrandService, và trả về Response JSON
chuẩn hóa.

RESTful endpoints:
    GET    /api/brands                    Danh sách thương hiệu công khai

    GET    /api/admin/brands               Danh sách đầy đủ (Admin/Staff)
    POST   /api/admin/brands               Tạo thương hiệu mới
    PUT    /api/admin/brands/<brand_id>    Cập nhật thương hiệu
    DELETE /api/admin/brands/<brand_id>    Xóa thương hiệu
"""

from flask import Blueprint, request

from app.services.brand_service import (
    BrandService,
    BrandNotFoundError,
    DuplicateBrandNameError,
    DuplicateSlugError,
    BrandInUseError,
)
from app.utils.response_helper import success_response, error_response
from app.utils.decorators import staff_or_admin_required

brand_bp = Blueprint('brand', __name__, url_prefix='/api')


@brand_bp.route('/brands', methods=['GET'])
def get_public_brands():
    """Lấy danh sách thương hiệu đang hiển thị, phục vụ trang công khai.

    Returns:
        Response: 200 kèm danh sách thương hiệu.
    """

    brands = BrandService.get_all_brands(is_active=True)

    return success_response(
        message='Lấy danh sách thương hiệu thành công.',
        data=[brand.to_dict() for brand in brands],
    )


@brand_bp.route('/admin/brands', methods=['GET'])
@staff_or_admin_required
def get_brands_for_admin():
    """Lấy danh sách toàn bộ thương hiệu, phục vụ Admin/Staff.

    Returns:
        Response: 200 kèm danh sách thương hiệu.
    """

    brands = BrandService.get_all_brands(is_active=None)

    return success_response(
        message='Lấy danh sách thương hiệu thành công.',
        data=[brand.to_dict() for brand in brands],
    )


@brand_bp.route('/admin/brands', methods=['POST'])
@staff_or_admin_required
def create_brand():
    """Tạo một thương hiệu mới.

    Request JSON body:
        name (str, bắt buộc), description, logo_url, is_active (tùy chọn).

    Returns:
        Response: 201 kèm thương hiệu vừa tạo, 400 nếu thiếu dữ liệu,
            409 nếu trùng tên hoặc không sinh được slug duy nhất.
    """

    payload = request.get_json(silent=True) or {}
    name = payload.get('name', '').strip()

    if not name:
        return error_response(message='Vui lòng cung cấp tên thương hiệu.', status_code=400)

    try:
        new_brand = BrandService.create_brand(
            name=name,
            description=payload.get('description'),
            logo_url=payload.get('logo_url'),
            is_active=payload.get('is_active', True),
        )
    except (DuplicateBrandNameError, DuplicateSlugError) as error:
        return error_response(message=str(error), status_code=409)

    return success_response(
        message='Tạo thương hiệu thành công.',
        data=new_brand.to_dict(),
        status_code=201,
    )


@brand_bp.route('/admin/brands/<int:brand_id>', methods=['PUT'])
@staff_or_admin_required
def update_brand(brand_id):
    """Cập nhật thông tin một thương hiệu đã tồn tại.

    Args:
        brand_id: Id của thương hiệu cần cập nhật.

    Request JSON body: name, description, logo_url, is_active (tùy chọn).

    Returns:
        Response: 200 kèm thương hiệu sau khi cập nhật, 404 nếu không
            tìm thấy, 409 nếu trùng tên hoặc slug.
    """

    payload = request.get_json(silent=True) or {}

    try:
        updated_brand = BrandService.update_brand(
            brand_id=brand_id,
            name=payload.get('name'),
            description=payload.get('description'),
            logo_url=payload.get('logo_url'),
            is_active=payload.get('is_active'),
        )
    except BrandNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except (DuplicateBrandNameError, DuplicateSlugError) as error:
        return error_response(message=str(error), status_code=409)

    return success_response(
        message='Cập nhật thương hiệu thành công.',
        data=updated_brand.to_dict(),
    )


@brand_bp.route('/admin/brands/<int:brand_id>', methods=['DELETE'])
@staff_or_admin_required
def delete_brand(brand_id):
    """Xóa một thương hiệu khỏi hệ thống.

    Args:
        brand_id: Id của thương hiệu cần xóa.

    Returns:
        Response: 200 nếu xóa thành công, 404 nếu không tìm thấy, 409
            nếu còn sản phẩm tham chiếu tới.
    """

    try:
        BrandService.delete_brand(brand_id)
    except BrandNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except BrandInUseError as error:
        return error_response(message=str(error), status_code=409)

    return success_response(message='Xóa thương hiệu thành công.')