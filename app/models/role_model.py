"""Model ánh xạ bảng roles trong cơ sở dữ liệu.

Bảng roles lưu trữ các vai trò của người dùng trong hệ thống
(admin, staff, customer). Đây là bảng cha, được tham chiếu bởi
bảng users thông qua khóa ngoại role_id.
"""

from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import validates

from app.extensions import db


class Role(db.Model):
    """Model đại diện cho vai trò người dùng trong hệ thống.

    Tương ứng với bảng roles trong database.sql:
        id INT PRIMARY KEY IDENTITY
        name VARCHAR(50) UNIQUE NOT NULL
        description VARCHAR(255) NULL
        created_at DATETIME2 DEFAULT GETDATE()

    Relationship:
        users: Quan hệ một-nhiều (1-N), một vai trò có thể được
            gán cho nhiều người dùng khác nhau.
    """

    __tablename__ = 'roles'

    # Khóa chính, tự động tăng, tương ứng IDENTITY(1,1) trong SQL Server
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # Tên vai trò, bắt buộc và duy nhất (VD: admin, staff, customer)
    name = db.Column(db.String(50), unique=True, nullable=False)

    # Mô tả chi tiết vai trò, có thể để trống
    description = db.Column(db.Unicode(255), nullable=True)

    # Thời điểm tạo bản ghi, mặc định lấy giá trị GETDATE() từ SQL Server
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=text('GETDATE()'),
        default=datetime.utcnow,
    )

    # Quan hệ 1-N tới bảng users: một Role có nhiều User
    # lazy='dynamic' cho phép truy vấn tiếp (filter, order_by) trên collection
    # thay vì tải toàn bộ danh sách user ngay lập tức
    users = db.relationship(
        'User',
        backref='role',
        lazy='dynamic',
        cascade='save-update, merge',
    )

    # Danh sách tên vai trò hợp lệ trong hệ thống, dùng để validate
    VALID_ROLE_NAMES = ('admin', 'staff', 'customer')

    @validates('name')
    def validate_name(self, key, value):
        """Kiểm tra tên vai trò không rỗng, không vượt quá độ dài cho phép.

        Args:
            key: Tên cột đang được validate ('name').
            value: Giá trị được gán cho cột name.

        Returns:
            Giá trị name đã được chuẩn hóa (loại bỏ khoảng trắng thừa).

        Raises:
            ValueError: Khi giá trị rỗng hoặc vượt quá 50 ký tự.
        """

        if value is None or not value.strip():
            raise ValueError('Tên vai trò (name) không được để trống.')

        normalized_value = value.strip().lower()

        if len(normalized_value) > 50:
            raise ValueError('Tên vai trò (name) không được vượt quá 50 ký tự.')

        return normalized_value

    @validates('description')
    def validate_description(self, key, value):
        """Kiểm tra độ dài mô tả không vượt quá giới hạn của cột.

        Args:
            key: Tên cột đang được validate ('description').
            value: Giá trị mô tả được gán.

        Returns:
            Giá trị description sau khi kiểm tra, hoặc None nếu không có.

        Raises:
            ValueError: Khi độ dài mô tả vượt quá 255 ký tự.
        """

        if value is not None and len(value) > 255:
            raise ValueError('Mô tả vai trò (description) không được vượt quá 255 ký tự.')

        return value

    def __repr__(self):
        """Trả về chuỗi đại diện cho đối tượng Role, phục vụ debug/log."""

        return f'<Role id={self.id} name={self.name}>'

    def to_dict(self):
        """Chuyển đổi đối tượng Role thành dictionary để trả về JSON.

        Returns:
            dict: Dữ liệu vai trò ở dạng key-value, phục vụ Controller
                khi trả JSON response cho client.
        """

        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }