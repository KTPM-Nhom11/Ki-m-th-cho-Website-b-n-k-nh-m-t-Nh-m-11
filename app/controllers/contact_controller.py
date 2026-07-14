"""Controller xử lý các Request/Response liên quan đến liên hệ khách hàng.

Bao gồm route công khai (gửi liên hệ, hỗ trợ cả khách vãng lai và
người dùng đã đăng nhập), route xem lịch sử liên hệ của bản thân (yêu
cầu đăng nhập), và các route quản trị (xem/xử lý/xóa liên hệ) dành cho
Admin/Staff. Controller chỉ nhận Request, gọi ContactService, và trả
về Response JSON chuẩn hóa.

RESTful endpoints:
    POST   /api/contacts                   Gửi liên hệ mới
    GET    /api/contacts/me                Xem lịch sử liên hệ của bản thân

    GET    /api/admin/contacts             Xem toàn bộ liên hệ (Admin/Staff)
    GET    /api/admin/contacts/<contact_id> Xem chi tiết một liên hệ
    PUT    /api/admin/contacts/<contact_id>/status  Cập nhật trạng thái xử lý
    DELETE /api/admin/contacts/<contact_id>          Xóa liên hệ
"""

from flask import Blueprint, request
from flask_login import login_required, current_user

from app.services.contact_service import (
    ContactService,
    ContactNotFoundError,
    InvalidContactStatusTransitionError,
)
from app.utils.response_helper import success_response, error_response, paginated_response
from app.utils.decorators import staff_or_admin_required

contact_bp = Blueprint('contact_api', __name__, url_prefix='/api')


@contact_bp.route('/contacts', methods=['POST'])
def submit_contact():
    """Gửi một yêu cầu liên hệ mới từ trang "Liên hệ".

    Hỗ trợ cả khách vãng lai (chưa đăng nhập) và người dùng đã đăng
    nhập. Nếu người dùng đang đăng nhập, tự động gắn user_id để phục
    vụ tra cứu lịch sử liên hệ sau này.

    Request JSON body:
        full_name (str), email (str), message (str) bắt buộc.
        phone (str, tùy chọn), subject (str, tùy chọn).

    Returns:
        Response: 201 kèm liên hệ vừa gửi, 400 nếu thiếu dữ liệu bắt buộc.
    """

    payload = request.get_json(silent=True) or {}

    full_name = payload.get('full_name', '').strip()
    email = payload.get('email', '').strip()
    message = payload.get('message', '').strip()

    if not full_name or not email or not message:
        return error_response(
            message='Vui lòng cung cấp đầy đủ họ tên, email và nội dung liên hệ.',
            status_code=400,
        )

    user_id = current_user.id if current_user.is_authenticated else None

    try:
        new_contact = ContactService.submit_contact(
            full_name=full_name,
            email=email,
            message=message,
            phone=payload.get('phone'),
            subject=payload.get('subject'),
            user_id=user_id,
        )
    except ValueError as error:
        return error_response(message=str(error), status_code=400)

    return success_response(
        message='Gửi liên hệ thành công. Chúng tôi sẽ phản hồi trong thời gian sớm nhất.',
        data=new_contact.to_dict(),
        status_code=201,
    )


@contact_bp.route('/contacts/me', methods=['GET'])
@login_required
def get_my_contact_history():
    """Xem lịch sử liên hệ của người dùng đang đăng nhập.

    Returns:
        Response: 200 kèm danh sách liên hệ đã gửi bởi người dùng.
    """

    contacts = ContactService.get_user_contact_history(current_user.id)

    return success_response(
        message='Lấy lịch sử liên hệ thành công.',
        data=[contact.to_dict() for contact in contacts],
    )


@contact_bp.route('/admin/contacts', methods=['GET'])
@staff_or_admin_required
def get_contacts_for_admin():
    """Lấy danh sách toàn bộ liên hệ có phân trang, phục vụ Admin/Staff.

    Query string parameters:
        page, per_page, status (tùy chọn: 'new', 'processing', 'resolved').

    Returns:
        Response: 200 kèm danh sách liên hệ và metadata phân trang.
    """

    pagination = ContactService.get_contacts_for_admin(
        page=request.args.get('page', 1, type=int),
        per_page=request.args.get('per_page', 20, type=int),
        status=request.args.get('status'),
    )

    return paginated_response(
        items=pagination.items,
        pagination=pagination,
        message='Lấy danh sách liên hệ thành công.',
        serializer=lambda contact: contact.to_dict(),
    )


@contact_bp.route('/admin/contacts/<int:contact_id>', methods=['GET'])
@staff_or_admin_required
def get_contact_detail(contact_id):
    """Xem chi tiết một liên hệ, phục vụ Admin/Staff.

    Args:
        contact_id: Id của liên hệ cần xem.

    Returns:
        Response: 200 kèm chi tiết liên hệ, 404 nếu không tìm thấy.
    """

    try:
        contact = ContactService.get_contact_by_id(contact_id)
    except ContactNotFoundError as error:
        return error_response(message=str(error), status_code=404)

    return success_response(message='Lấy chi tiết liên hệ thành công.', data=contact.to_dict())


@contact_bp.route('/admin/contacts/<int:contact_id>/status', methods=['PUT'])
@staff_or_admin_required
def update_contact_status(contact_id):
    """Cập nhật trạng thái xử lý của một liên hệ, thực hiện bởi Admin/Staff.

    Args:
        contact_id: Id của liên hệ cần cập nhật.

    Request JSON body:
        status (str): Trạng thái mới ('new', 'processing', 'resolved').

    Returns:
        Response: 200 kèm liên hệ sau khi cập nhật, 400 nếu chuyển
            trạng thái không hợp lệ, 404 nếu không tìm thấy.
    """

    payload = request.get_json(silent=True) or {}
    new_status = payload.get('status')

    if not new_status:
        return error_response(message='Vui lòng cung cấp status.', status_code=400)

    try:
        updated_contact = ContactService.update_contact_status(contact_id, new_status)
    except ContactNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except InvalidContactStatusTransitionError as error:
        return error_response(message=str(error), status_code=400)

    return success_response(
        message='Cập nhật trạng thái liên hệ thành công.',
        data=updated_contact.to_dict(),
    )


@contact_bp.route('/admin/contacts/<int:contact_id>', methods=['DELETE'])
@staff_or_admin_required
def delete_contact(contact_id):
    """Xóa một liên hệ khỏi hệ thống, thực hiện bởi Admin/Staff.

    Args:
        contact_id: Id của liên hệ cần xóa.

    Returns:
        Response: 200 nếu xóa thành công, 404 nếu không tìm thấy.
    """

    try:
        ContactService.delete_contact(contact_id)
    except ContactNotFoundError as error:
        return error_response(message=str(error), status_code=404)

    return success_response(message='Xóa liên hệ thành công.')