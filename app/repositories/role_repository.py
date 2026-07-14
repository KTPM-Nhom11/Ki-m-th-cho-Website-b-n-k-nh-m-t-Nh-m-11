"""Repository xử lý truy vấn dữ liệu cho bảng roles.

Repository chỉ chứa các câu truy vấn CRUD thuần túy tới database,
không chứa bất kỳ business logic nào. Mọi quy tắc nghiệp vụ (VD: kiểm
tra tên vai trò đã tồn tại trước khi cho phép tạo) thuộc trách nhiệm
của tầng Service.
"""

from app.extensions import db
from app.models.role_model import Role


class RoleRepository:
    """Repository thao tác dữ liệu với Model Role."""

    @staticmethod
    def get_by_id(role_id):
        """Lấy một Role theo id.

        Args:
            role_id: Id của vai trò cần lấy.

        Returns:
            Role hoặc None nếu không tìm thấy.
        """

        return db.session.get(Role, role_id)

    @staticmethod
    def get_by_name(name):
        """Lấy một Role theo tên (không phân biệt hoa thường).

        Args:
            name: Tên vai trò cần tìm (VD: 'admin', 'customer').

        Returns:
            Role hoặc None nếu không tìm thấy.
        """

        return Role.query.filter(
            db.func.lower(Role.name) == name.strip().lower()
        ).first()

    @staticmethod
    def get_all():
        """Lấy toàn bộ danh sách vai trò trong hệ thống.

        Returns:
            list[Role]: Danh sách toàn bộ Role, sắp xếp theo id tăng dần.
        """

        return Role.query.order_by(Role.id.asc()).all()

    @staticmethod
    def create(role):
        """Thêm một Role mới vào database.

        Args:
            role: Đối tượng Role đã được khởi tạo, chưa lưu vào database.

        Returns:
            Role: Đối tượng Role đã được lưu, kèm id được sinh tự động.
        """

        db.session.add(role)
        db.session.commit()

        return role

    @staticmethod
    def update(role):
        """Lưu lại các thay đổi của một Role đã tồn tại.

        Args:
            role: Đối tượng Role đã được chỉnh sửa thuộc tính.

        Returns:
            Role: Đối tượng Role sau khi được cập nhật.
        """

        db.session.commit()

        return role

    @staticmethod
    def delete(role):
        """Xóa một Role khỏi database.

        Args:
            role: Đối tượng Role cần xóa.
        """

        db.session.delete(role)
        db.session.commit()

    @staticmethod
    def count_users_by_role(role_id):
        """Đếm số lượng người dùng hiện đang thuộc một vai trò cụ thể.

        Phương thức này chỉ thực hiện đếm (thao tác truy vấn thuần túy).
        Việc quyết định có cho phép xóa Role hay không dựa trên kết quả
        đếm này thuộc trách nhiệm của tầng Service.

        Args:
            role_id: Id của vai trò cần đếm số người dùng.

        Returns:
            int: Số lượng người dùng thuộc vai trò được chỉ định.
        """

        from app.models.user_model import User

        return User.query.filter_by(role_id=role_id).count()