"""Repository xử lý truy vấn dữ liệu cho bảng contacts.

Repository chỉ chứa các câu truy vấn CRUD thuần túy tới database,
không chứa bất kỳ business logic nào. Mọi quy tắc nghiệp vụ (VD: gửi
email thông báo khi có liên hệ mới) thuộc trách nhiệm của tầng Service.
"""

from app.extensions import db
from app.models.contact_model import Contact


class ContactRepository:
    """Repository thao tác dữ liệu với Model Contact."""

    @staticmethod
    def get_by_id(contact_id):
        """Lấy một Contact theo id.

        Args:
            contact_id: Id của liên hệ cần lấy.

        Returns:
            Contact hoặc None nếu không tìm thấy.
        """

        return db.session.get(Contact, contact_id)

    @staticmethod
    def get_paginated(page=1, per_page=20, status=None):
        """Lấy danh sách liên hệ có phân trang, phục vụ Admin.

        Args:
            page: Số trang hiện tại.
            per_page: Số lượng bản ghi trên mỗi trang.
            status: Lọc theo trạng thái xử lý, bỏ qua nếu None.

        Returns:
            Pagination: Đối tượng phân trang chứa danh sách Contact
                khớp điều kiện lọc, sắp xếp theo thời gian gửi mới nhất
                trước.
        """

        query = Contact.query

        if status is not None:
            query = query.filter(Contact.status == status)

        query = query.order_by(Contact.created_at.desc())

        return query.paginate(page=page, per_page=per_page, error_out=False)

    @staticmethod
    def get_by_user_id(user_id):
        """Lấy toàn bộ liên hệ đã gửi bởi một người dùng cụ thể.

        Args:
            user_id: Id của người dùng cần lấy lịch sử liên hệ.

        Returns:
            list[Contact]: Danh sách Contact của người dùng, sắp xếp
                theo thời gian gửi mới nhất trước.
        """

        return (
            Contact.query
            .filter_by(user_id=user_id)
            .order_by(Contact.created_at.desc())
            .all()
        )

    @staticmethod
    def count_by_status(status):
        """Đếm số lượng liên hệ theo một trạng thái xử lý cụ thể.

        Phục vụ hiển thị số lượng liên hệ "mới" (new) cần xử lý trên
        Dashboard Admin.

        Args:
            status: Trạng thái liên hệ cần đếm.

        Returns:
            int: Số lượng Contact khớp trạng thái được chỉ định.
        """

        return Contact.query.filter_by(status=status).count()

    @staticmethod
    def create(contact):
        """Thêm một Contact mới vào database.

        Args:
            contact: Đối tượng Contact đã được khởi tạo, chưa lưu vào
                database.

        Returns:
            Contact: Đối tượng Contact đã được lưu, kèm id được sinh
                tự động.
        """

        db.session.add(contact)
        db.session.commit()

        return contact

    @staticmethod
    def update(contact):
        """Lưu lại các thay đổi của một Contact đã tồn tại.

        Args:
            contact: Đối tượng Contact đã được chỉnh sửa thuộc tính
                (VD: thay đổi status sau khi xử lý).

        Returns:
            Contact: Đối tượng Contact sau khi được cập nhật.
        """

        db.session.commit()

        return contact

    @staticmethod
    def delete(contact):
        """Xóa một Contact khỏi database.

        Args:
            contact: Đối tượng Contact cần xóa.
        """

        db.session.delete(contact)
        db.session.commit()