"""Repository xử lý truy vấn dữ liệu cho bảng users.

Repository chỉ chứa các câu truy vấn CRUD thuần túy tới database,
không chứa bất kỳ business logic nào. Mọi quy tắc nghiệp vụ (VD: kiểm
tra email đã tồn tại, băm mật khẩu, kiểm tra quyền) thuộc trách nhiệm
của tầng Service.
"""

from app.extensions import db
from app.models.user_model import User


class UserRepository:
    """Repository thao tác dữ liệu với Model User."""

    @staticmethod
    def get_by_id(user_id):
        """Lấy một User theo id.

        Args:
            user_id: Id của người dùng cần lấy.

        Returns:
            User hoặc None nếu không tìm thấy.
        """

        return db.session.get(User, user_id)

    @staticmethod
    def get_by_email(email):
        """Lấy một User theo email (không phân biệt hoa thường).

        Args:
            email: Địa chỉ email cần tìm.

        Returns:
            User hoặc None nếu không tìm thấy.
        """

        return User.query.filter(
            db.func.lower(User.email) == email.strip().lower()
        ).first()

    @staticmethod
    def get_by_phone(phone):
        """Lấy một User theo số điện thoại.

        Args:
            phone: Số điện thoại cần tìm.

        Returns:
            User hoặc None nếu không tìm thấy.
        """

        return User.query.filter_by(phone=phone.strip()).first()

    @staticmethod
    def exists_by_email(email):
        """Kiểm tra email đã tồn tại trong hệ thống hay chưa.

        Args:
            email: Địa chỉ email cần kiểm tra.

        Returns:
            bool: True nếu email đã tồn tại, ngược lại False.
        """

        return User.query.filter(
            db.func.lower(User.email) == email.strip().lower()
        ).first() is not None

    @staticmethod
    def exists_by_phone(phone):
        """Kiểm tra số điện thoại đã tồn tại trong hệ thống hay chưa.

        Args:
            phone: Số điện thoại cần kiểm tra.

        Returns:
            bool: True nếu số điện thoại đã tồn tại, ngược lại False.
        """

        if not phone:
            return False

        return User.query.filter_by(phone=phone.strip()).first() is not None

    @staticmethod
    def get_paginated(page=1, per_page=20, role_id=None, is_active=None, search_keyword=None):
        """Lấy danh sách người dùng có phân trang, kèm điều kiện lọc.

        Args:
            page: Số trang hiện tại (bắt đầu từ 1).
            per_page: Số lượng bản ghi trên mỗi trang.
            role_id: Lọc theo vai trò cụ thể, bỏ qua nếu là None.
            is_active: Lọc theo trạng thái kích hoạt, bỏ qua nếu là None.
            search_keyword: Tìm kiếm theo họ tên hoặc email, bỏ qua nếu None.

        Returns:
            Pagination: Đối tượng phân trang của SQLAlchemy, chứa danh
                sách User của trang hiện tại và thông tin tổng số trang.
        """

        query = User.query

        if role_id is not None:
            query = query.filter(User.role_id == role_id)

        if is_active is not None:
            query = query.filter(User.is_active_flag == is_active)

        if search_keyword:
            keyword_pattern = f'%{search_keyword.strip()}%'
            query = query.filter(
                db.or_(
                    User.full_name.ilike(keyword_pattern),
                    User.email.ilike(keyword_pattern),
                )
            )

        query = query.order_by(User.created_at.desc())

        return query.paginate(page=page, per_page=per_page, error_out=False)

    @staticmethod
    def get_all_by_role_name(role_name):
        """Lấy danh sách người dùng theo tên vai trò.

        Args:
            role_name: Tên vai trò cần lọc (VD: 'admin', 'staff').

        Returns:
            list[User]: Danh sách User thuộc vai trò được chỉ định.
        """

        from app.models.role_model import Role

        return (
            User.query
            .join(Role, User.role_id == Role.id)
            .filter(Role.name == role_name.strip().lower())
            .all()
        )

    @staticmethod
    def create(user):
        """Thêm một User mới vào database.

        Args:
            user: Đối tượng User đã được khởi tạo, chưa lưu vào database.

        Returns:
            User: Đối tượng User đã được lưu, kèm id được sinh tự động.
        """

        db.session.add(user)
        db.session.commit()

        return user

    @staticmethod
    def update(user):
        """Lưu lại các thay đổi của một User đã tồn tại.

        Args:
            user: Đối tượng User đã được chỉnh sửa thuộc tính.

        Returns:
            User: Đối tượng User sau khi được cập nhật.
        """

        db.session.commit()

        return user

    @staticmethod
    def delete(user):
        """Xóa một User khỏi database.

        Args:
            user: Đối tượng User cần xóa.
        """

        db.session.delete(user)
        db.session.commit()

    @staticmethod
    def count_all():
        """Đếm tổng số người dùng hiện có trong hệ thống.

        Returns:
            int: Tổng số bản ghi User.
        """

        return User.query.count()

    @staticmethod
    def count_new_users_since(start_date):
        """Đếm số người dùng mới được tạo kể từ một thời điểm cho trước.

        Phương thức này phục vụ thống kê Dashboard của Admin (VD: số
        lượng khách hàng mới trong tháng).

        Args:
            start_date: Thời điểm bắt đầu tính (datetime).

        Returns:
            int: Số lượng User được tạo từ start_date đến hiện tại.
        """

        return User.query.filter(User.created_at >= start_date).count()