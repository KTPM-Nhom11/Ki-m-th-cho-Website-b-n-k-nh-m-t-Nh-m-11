"""Service xử lý toàn bộ business logic liên quan đến liên hệ khách hàng.

Bao gồm: gửi liên hệ từ trang "Liên hệ" (hỗ trợ cả khách vãng lai và
người dùng đã đăng nhập), gửi email xác nhận đã nhận liên hệ, và các
thao tác quản lý xử lý liên hệ dành cho Admin.
"""

from app.models.contact_model import Contact
from app.repositories.contact_repository import ContactRepository
from app.services.mail_service import MailService

# Sơ đồ chuyển trạng thái hợp lệ cho việc xử lý liên hệ
ALLOWED_CONTACT_STATUS_TRANSITIONS = {
    'new': {'processing', 'resolved'},
    'processing': {'resolved', 'new'},
    'resolved': {'processing'},
}


class ContactServiceError(Exception):
    """Lớp ngoại lệ cơ sở cho mọi lỗi nghiệp vụ thuộc ContactService."""


class ContactNotFoundError(ContactServiceError):
    """Được ném ra khi không tìm thấy liên hệ với id được cung cấp."""


class InvalidContactStatusTransitionError(ContactServiceError):
    """Được ném ra khi yêu cầu chuyển trạng thái xử lý liên hệ không hợp lệ."""


class ContactService:
    """Service chứa toàn bộ business logic liên quan đến liên hệ khách hàng."""

    @staticmethod
    def submit_contact(full_name, email, message, phone=None, subject=None, user_id=None):
        """Gửi một yêu cầu liên hệ mới từ trang "Liên hệ".

        Hỗ trợ cả khách vãng lai (user_id=None) và người dùng đã đăng
        nhập (tự động gắn user_id để phục vụ tra cứu lịch sử liên hệ
        sau này). Sau khi lưu thành công, gửi email xác nhận đã nhận
        được liên hệ (không chặn luồng nếu gửi email thất bại).

        Args:
            full_name: Họ tên người gửi liên hệ.
            email: Email người gửi liên hệ, dùng để phản hồi.
            message: Nội dung chi tiết yêu cầu liên hệ.
            phone: Số điện thoại người gửi, có thể là None.
            subject: Tiêu đề/chủ đề liên hệ, có thể là None.
            user_id: Id của người dùng đã đăng nhập gửi liên hệ, None
                nếu là khách vãng lai.

        Returns:
            Contact: Đối tượng Contact vừa được tạo.
        """

        new_contact = Contact(
            user_id=user_id,
            full_name=full_name,
            email=email,
            phone=phone,
            subject=subject,
            message=message,
            status='new',
        )

        created_contact = ContactRepository.create(new_contact)

        try:
            MailService.send_contact_acknowledgement_email(created_contact)
        except Exception:
            pass

        return created_contact

    @staticmethod
    def get_contact_by_id(contact_id):
        """Lấy thông tin một liên hệ theo id.

        Args:
            contact_id: Id của liên hệ cần lấy.

        Returns:
            Contact: Đối tượng Contact tương ứng.

        Raises:
            ContactNotFoundError: Khi không tìm thấy liên hệ.
        """

        contact = ContactRepository.get_by_id(contact_id)

        if contact is None:
            raise ContactNotFoundError('Không tìm thấy liên hệ với id được cung cấp.')

        return contact

    @staticmethod
    def get_user_contact_history(user_id):
        """Lấy lịch sử liên hệ của một người dùng đã đăng nhập.

        Args:
            user_id: Id của người dùng cần lấy lịch sử liên hệ.

        Returns:
            list[Contact]: Danh sách Contact đã được gửi bởi người dùng.
        """

        return ContactRepository.get_by_user_id(user_id)

    @staticmethod
    def get_contacts_for_admin(page=1, per_page=20, status=None):
        """Lấy danh sách toàn bộ liên hệ có phân trang, phục vụ Admin.

        Args:
            page: Số trang hiện tại.
            per_page: Số lượng bản ghi trên mỗi trang.
            status: Lọc theo trạng thái xử lý, bỏ qua nếu None.

        Returns:
            Pagination: Đối tượng phân trang chứa danh sách Contact.
        """

        return ContactRepository.get_paginated(page=page, per_page=per_page, status=status)

    @staticmethod
    def update_contact_status(contact_id, new_status):
        """Cập nhật trạng thái xử lý của một liên hệ, thực hiện bởi Admin.

        Args:
            contact_id: Id của liên hệ cần cập nhật.
            new_status: Trạng thái mới ('new', 'processing', 'resolved').

        Returns:
            Contact: Đối tượng Contact sau khi trạng thái được cập nhật.

        Raises:
            ContactNotFoundError: Khi không tìm thấy liên hệ.
            InvalidContactStatusTransitionError: Khi việc chuyển trạng
                thái không hợp lệ theo sơ đồ
                ALLOWED_CONTACT_STATUS_TRANSITIONS.
        """

        contact = ContactService.get_contact_by_id(contact_id)
        previous_status = contact.status

        allowed_next_statuses = ALLOWED_CONTACT_STATUS_TRANSITIONS.get(previous_status, set())

        if new_status != previous_status and new_status not in allowed_next_statuses:
            raise InvalidContactStatusTransitionError(
                f'Không thể chuyển trạng thái liên hệ từ "{previous_status}" '
                f'sang "{new_status}".'
            )

        contact.status = new_status

        return ContactRepository.update(contact)

    @staticmethod
    def get_pending_contact_count():
        """Đếm số lượng liên hệ đang ở trạng thái 'new' (mới, chưa xử lý).

        Phục vụ hiển thị số lượng thông báo cần xử lý trên Dashboard Admin.

        Returns:
            int: Số lượng liên hệ chưa được xử lý.
        """

        return ContactRepository.count_by_status('new')

    @staticmethod
    def delete_contact(contact_id):
        """Xóa một liên hệ khỏi hệ thống, thực hiện bởi Admin.

        Args:
            contact_id: Id của liên hệ cần xóa.

        Raises:
            ContactNotFoundError: Khi không tìm thấy liên hệ.
        """

        contact = ContactService.get_contact_by_id(contact_id)

        ContactRepository.delete(contact)