"""Controller xử lý các Request/Response liên quan đến hồ sơ người dùng
và địa chỉ giao hàng.

Bao gồm route dành cho người dùng đã đăng nhập (xem/cập nhật hồ sơ cá
nhân, quản lý địa chỉ giao hàng), và route quản trị (quản lý danh sách
khách hàng, khóa/mở khóa tài khoản, đổi vai trò) dành riêng cho Admin.
Controller chỉ nhận Request, gọi UserService, và trả về Response JSON
chuẩn hóa.

RESTful endpoints:
    GET    /api/users/me                        Xem hồ sơ cá nhân
    PUT    /api/users/me                        Cập nhật hồ sơ cá nhân

    GET    /api/users/me/addresses               Danh sách địa chỉ giao hàng
    POST   /api/users/me/addresses               Thêm địa chỉ mới
    PUT    /api/users/me/addresses/<address_id>   Cập nhật địa chỉ
    PUT    /api/users/me/addresses/<address_id>/default  Đặt làm địa chỉ mặc định
    DELETE /api/users/me/addresses/<address_id>   Xóa địa chỉ

    GET    /api/admin/users                      Danh sách khách hàng (Admin)
    PUT    /api/admin/users/<user_id>/lock        Khóa tài khoản (Admin)
    PUT    /api/admin/users/<user_id>/unlock      Mở khóa tài khoản (Admin)
    PUT    /api/admin/users/<user_id>/role        Đổi vai trò tài khoản (Admin)
"""

from flask import Blueprint, request
from flask_login import login_required, current_user

from app.services.user_service import (
    UserService,
    UserNotFoundError,
    AddressNotFoundError,
    AddressOwnershipError,
    MaxAddressLimitExceededError,
    AddressInUseError,
    PhoneAlreadyExistsError,
    RoleNotFoundError,
)
from app.utils.response_helper import success_response, error_response, paginated_response
from app.utils.decorators import admin_required

user_bp = Blueprint('user_api', __name__, url_prefix='/api')


# ============================================================
# HỒ SƠ CÁ NHÂN
# ============================================================

@user_bp.route('/users/me', methods=['GET'])
@login_required
def get_my_profile():
    """Xem hồ sơ cá nhân của người dùng đang đăng nhập.

    Returns:
        Response: 200 kèm thông tin hồ sơ.
    """

    return success_response(
        message='Lấy hồ sơ cá nhân thành công.',
        data=current_user.to_dict(),
    )


@user_bp.route('/users/me', methods=['PUT'])
@login_required
def update_my_profile():
    """Cập nhật hồ sơ cá nhân của người dùng đang đăng nhập.

    Request JSON body (partial update, tất cả tùy chọn):
        full_name, phone, gender, date_of_birth (định dạng YYYY-MM-DD),
        avatar_url.

    Returns:
        Response: 200 kèm hồ sơ sau khi cập nhật, 409 nếu số điện
            thoại mới đã được sử dụng bởi tài khoản khác.
    """

    payload = request.get_json(silent=True) or {}

    date_of_birth_raw = payload.get('date_of_birth')
    date_of_birth = None

    if date_of_birth_raw:
        from datetime import datetime
        date_of_birth = datetime.strptime(date_of_birth_raw, '%Y-%m-%d').date()

    try:
        updated_user = UserService.update_profile(
            user_id=current_user.id,
            full_name=payload.get('full_name'),
            phone=payload.get('phone'),
            gender=payload.get('gender'),
            date_of_birth=date_of_birth,
            avatar_url=payload.get('avatar_url'),
        )
    except UserNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except PhoneAlreadyExistsError as error:
        return error_response(message=str(error), status_code=409)

    return success_response(
        message='Cập nhật hồ sơ cá nhân thành công.',
        data=updated_user.to_dict(),
    )


# ============================================================
# ĐỊA CHỈ GIAO HÀNG
# ============================================================

@user_bp.route('/users/me/addresses', methods=['GET'])
@login_required
def get_my_addresses():
    """Lấy danh sách địa chỉ giao hàng của người dùng đang đăng nhập.

    Returns:
        Response: 200 kèm danh sách địa chỉ.
    """

    addresses = UserService.get_addresses(current_user.id)

    return success_response(
        message='Lấy danh sách địa chỉ thành công.',
        data=[address.to_dict() for address in addresses],
    )


@user_bp.route('/users/me/addresses', methods=['POST'])
@login_required
def add_address():
    """Thêm một địa chỉ giao hàng mới.

    Request JSON body:
        recipient_name, recipient_phone, province, district, ward,
        detail_address (bắt buộc). is_default (bool, tùy chọn).

    Returns:
        Response: 201 kèm địa chỉ vừa tạo, 400 nếu thiếu dữ liệu, 409
            nếu đã đạt giới hạn số lượng địa chỉ tối đa.
    """

    payload = request.get_json(silent=True) or {}

    required_fields = (
        'recipient_name', 'recipient_phone', 'province', 'district', 'ward', 'detail_address'
    )
    missing_fields = [field for field in required_fields if not payload.get(field)]

    if missing_fields:
        return error_response(
            message=f'Thiếu các trường bắt buộc: {", ".join(missing_fields)}.',
            status_code=400,
        )

    try:
        new_address = UserService.add_address(
            user_id=current_user.id,
            recipient_name=payload.get('recipient_name'),
            recipient_phone=payload.get('recipient_phone'),
            province=payload.get('province'),
            district=payload.get('district'),
            ward=payload.get('ward'),
            detail_address=payload.get('detail_address'),
            is_default=payload.get('is_default', False),
        )
    except MaxAddressLimitExceededError as error:
        return error_response(message=str(error), status_code=409)

    return success_response(
        message='Thêm địa chỉ giao hàng thành công.',
        data=new_address.to_dict(),
        status_code=201,
    )


@user_bp.route('/users/me/addresses/<int:address_id>', methods=['PUT'])
@login_required
def update_address(address_id):
    """Cập nhật một địa chỉ giao hàng đã tồn tại.

    Args:
        address_id: Id của địa chỉ cần cập nhật.

    Request JSON body (partial update, tất cả tùy chọn):
        recipient_name, recipient_phone, province, district, ward,
        detail_address.

    Returns:
        Response: 200 kèm địa chỉ sau khi cập nhật, 403 nếu không
            thuộc sở hữu, 404 nếu không tìm thấy.
    """

    payload = request.get_json(silent=True) or {}

    try:
        updated_address = UserService.update_address(
            user_id=current_user.id,
            address_id=address_id,
            recipient_name=payload.get('recipient_name'),
            recipient_phone=payload.get('recipient_phone'),
            province=payload.get('province'),
            district=payload.get('district'),
            ward=payload.get('ward'),
            detail_address=payload.get('detail_address'),
        )
    except AddressNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except AddressOwnershipError as error:
        return error_response(message=str(error), status_code=403)

    return success_response(
        message='Cập nhật địa chỉ thành công.',
        data=updated_address.to_dict(),
    )


@user_bp.route('/users/me/addresses/<int:address_id>/default', methods=['PUT'])
@login_required
def set_default_address(address_id):
    """Đặt một địa chỉ làm địa chỉ mặc định.

    Args:
        address_id: Id của địa chỉ cần đặt làm mặc định.

    Returns:
        Response: 200 kèm địa chỉ sau khi được đặt mặc định, 403 nếu
            không thuộc sở hữu, 404 nếu không tìm thấy.
    """

    try:
        default_address = UserService.set_default_address(current_user.id, address_id)
    except AddressNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except AddressOwnershipError as error:
        return error_response(message=str(error), status_code=403)

    return success_response(
        message='Đặt địa chỉ mặc định thành công.',
        data=default_address.to_dict(),
    )


@user_bp.route('/users/me/addresses/<int:address_id>', methods=['DELETE'])
@login_required
def delete_address(address_id):
    """Xóa một địa chỉ giao hàng.

    Args:
        address_id: Id của địa chỉ cần xóa.

    Returns:
        Response: 200 nếu xóa thành công, 403 nếu không thuộc sở hữu,
            404 nếu không tìm thấy, 409 nếu địa chỉ đang được sử dụng
            trong ít nhất một đơn hàng.
    """

    try:
        UserService.delete_address(current_user.id, address_id)
    except AddressNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except AddressOwnershipError as error:
        return error_response(message=str(error), status_code=403)
    except AddressInUseError as error:
        return error_response(message=str(error), status_code=409)

    return success_response(message='Xóa địa chỉ thành công.')


# ============================================================
# QUẢN TRỊ NGƯỜI DÙNG - CHỈ ADMIN
# ============================================================

@user_bp.route('/admin/users', methods=['GET'])
@admin_required
def get_customers():
    """Lấy danh sách khách hàng có phân trang, chỉ dành cho Admin.

    Query string parameters:
        page, per_page, is_active (tùy chọn), keyword (tùy chọn).

    Returns:
        Response: 200 kèm danh sách khách hàng và metadata phân trang,
            500 nếu vai trò 'customer' chưa được khởi tạo trong hệ thống.
    """

    is_active_raw = request.args.get('is_active')
    is_active = None

    if is_active_raw is not None:
        is_active = is_active_raw.lower() == 'true'

    try:
        pagination = UserService.get_customers_paginated(
            page=request.args.get('page', 1, type=int),
            per_page=request.args.get('per_page', 20, type=int),
            is_active=is_active,
            search_keyword=request.args.get('keyword'),
        )
    except RoleNotFoundError as error:
        return error_response(message=str(error), status_code=500)

    return paginated_response(
        items=pagination.items,
        pagination=pagination,
        message='Lấy danh sách khách hàng thành công.',
        serializer=lambda user: user.to_dict(),
    )


@user_bp.route('/admin/users/<int:user_id>/lock', methods=['PUT'])
@admin_required
def lock_user_account(user_id):
    """Khóa tài khoản của một người dùng.

    Args:
        user_id: Id của người dùng cần khóa.

    Returns:
        Response: 200 kèm tài khoản sau khi khóa, 404 nếu không tìm thấy.
    """

    try:
        locked_user = UserService.lock_account(user_id)
    except UserNotFoundError as error:
        return error_response(message=str(error), status_code=404)

    return success_response(message='Khóa tài khoản thành công.', data=locked_user.to_dict())


@user_bp.route('/admin/users/<int:user_id>/unlock', methods=['PUT'])
@admin_required
def unlock_user_account(user_id):
    """Mở khóa tài khoản của một người dùng.

    Args:
        user_id: Id của người dùng cần mở khóa.

    Returns:
        Response: 200 kèm tài khoản sau khi mở khóa, 404 nếu không tìm thấy.
    """

    try:
        unlocked_user = UserService.unlock_account(user_id)
    except UserNotFoundError as error:
        return error_response(message=str(error), status_code=404)

    return success_response(message='Mở khóa tài khoản thành công.', data=unlocked_user.to_dict())


@user_bp.route('/admin/users/<int:user_id>/role', methods=['PUT'])
@admin_required
def change_user_role(user_id):
    """Thay đổi vai trò của một người dùng.

    Args:
        user_id: Id của người dùng cần thay đổi vai trò.

    Request JSON body:
        role_name (str): Tên vai trò mới ('admin', 'staff', 'customer').

    Returns:
        Response: 200 kèm tài khoản sau khi cập nhật vai trò, 400 nếu
            thiếu dữ liệu, 404 nếu không tìm thấy người dùng hoặc vai trò.
    """

    payload = request.get_json(silent=True) or {}
    role_name = payload.get('role_name')

    if not role_name:
        return error_response(message='Vui lòng cung cấp role_name.', status_code=400)

    try:
        updated_user = UserService.change_user_role(user_id, role_name)
    except UserNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except RoleNotFoundError as error:
        return error_response(message=str(error), status_code=404)

    return success_response(
        message='Cập nhật vai trò tài khoản thành công.',
        data=updated_user.to_dict(),
    )