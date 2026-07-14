"""Model ánh xạ bảng contacts trong cơ sở dữ liệu.

Bảng contacts lưu trữ thông tin liên hệ được gửi từ trang "Liên hệ".
Cho phép cả khách vãng lai (chưa đăng nhập) gửi liên hệ, nên user_id
có thể để trống (nullable).
"""

import re
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import validates

from app.extensions import db

# Biểu thức chính quy kiểm tra định dạng email cơ bản
EMAIL_REGEX = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')

# Biểu thức chính quy kiểm tra số điện thoại Việt Nam (10 chữ số, bắt đầu bằng 0)
PHONE_REGEX = re.compile(r'^0\d{9}$')

# Các giá trị hợp lệ cho cột status, tương ứng CHECK constraint
VALID_STATUSES = ('new', 'processing', 'resolved')


class Contact(db.Model):
    """Model đại diện cho một yêu cầu liên hệ từ khách hàng.

    Tương ứng với bảng contacts trong database.sql:
        id INT PRIMARY KEY IDENTITY
        user_id INT FOREIGN KEY -> users.id NULL
        full_name VARCHAR(100) NOT NULL
        email VARCHAR(150) NOT NULL
        phone VARCHAR(20) NULL
        subject VARCHAR(200) NULL
        message NVARCHAR(MAX) NOT NULL
        status VARCHAR(20) DEFAULT 'new' CHECK IN ('new','processing','resolved')
        created_at DATETIME2 DEFAULT GETDATE()

    Relationship:
        user: N-1 (0..N), liên hệ có thể được gửi bởi một người dùng đã
            đăng nhập hoặc để trống nếu là khách vãng lai (qua backref
            'user' được khai báo tại User.contacts).
    """

    __tablename__ = 'contacts'

    # Khóa chính, tự động tăng
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # Khóa ngoại tới users.id, có thể để trống (khách vãng lai), SET NULL
    # khi người dùng bị xóa
    user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
    )

    # Họ tên người gửi liên hệ
    full_name = db.Column(db.Unicode(100), nullable=False)

    # Email người gửi liên hệ, dùng để phản hồi
    email = db.Column(db.String(150), nullable=False)

    # Số điện thoại người gửi liên hệ, có thể để trống
    phone = db.Column(db.String(20), nullable=True)

    # Tiêu đề/chủ đề của liên hệ
    subject = db.Column(db.Unicode(200), nullable=True)

    # Nội dung chi tiết của yêu cầu liên hệ
    message = db.Column(db.UnicodeText, nullable=False)

    # Trạng thái xử lý liên hệ, mặc định là mới gửi
    status = db.Column(
        db.String(20),
        nullable=False,
        server_default=text("'new'"),
        default='new',
    )

    # Thời điểm gửi liên hệ
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=text('GETDATE()'),
        default=datetime.utcnow,
    )

    @validates('full_name')
    def validate_full_name(self, key, value):
        """Kiểm tra họ tên người gửi không rỗng và không vượt quá độ dài.

        Args:
            key: Tên cột đang được validate ('full_name').
            value: Họ tên được gán.

        Returns:
            Họ tên đã loại bỏ khoảng trắng thừa.

        Raises:
            ValueError: Khi họ tên rỗng hoặc vượt quá 100 ký tự.
        """

        if value is None or not value.strip():
            raise ValueError('Họ tên (full_name) không được để trống.')

        normalized_value = value.strip()

        if len(normalized_value) > 100:
            raise ValueError('Họ tên (full_name) không được vượt quá 100 ký tự.')

        return normalized_value

    @validates('email')
    def validate_email(self, key, value):
        """Kiểm tra định dạng email hợp lệ trước khi lưu vào database.

        Args:
            key: Tên cột đang được validate ('email').
            value: Địa chỉ email được gán.

        Returns:
            Email đã được chuẩn hóa (viết thường, loại bỏ khoảng trắng thừa).

        Raises:
            ValueError: Khi email rỗng hoặc sai định dạng.
        """

        if value is None or not value.strip():
            raise ValueError('Email không được để trống.')

        normalized_value = value.strip().lower()

        if not EMAIL_REGEX.match(normalized_value):
            raise ValueError('Định dạng email không hợp lệ.')

        if len(normalized_value) > 150:
            raise ValueError('Email không được vượt quá 150 ký tự.')

        return normalized_value

    @validates('phone')
    def validate_phone(self, key, value):
        """Kiểm tra định dạng số điện thoại Việt Nam hợp lệ.

        Args:
            key: Tên cột đang được validate ('phone').
            value: Số điện thoại được gán, có thể là None.

        Returns:
            Số điện thoại hợp lệ, hoặc None nếu không cung cấp.

        Raises:
            ValueError: Khi số điện thoại không rỗng nhưng sai định dạng.
        """

        if value is None or value == '':
            return None

        normalized_value = value.strip()

        if not PHONE_REGEX.match(normalized_value):
            raise ValueError(
                'Số điện thoại phải gồm đúng 10 chữ số và bắt đầu bằng số 0.'
            )

        return normalized_value

    @validates('subject')
    def validate_subject(self, key, value):
        """Kiểm tra tiêu đề liên hệ không vượt quá độ dài cho phép.

        Args:
            key: Tên cột đang được validate ('subject').
            value: Tiêu đề được gán, có thể là None.

        Returns:
            Tiêu đề hợp lệ, hoặc None nếu không cung cấp.

        Raises:
            ValueError: Khi độ dài tiêu đề vượt quá 200 ký tự.
        """

        if value is None or value == '':
            return None

        normalized_value = value.strip()

        if len(normalized_value) > 200:
            raise ValueError('Tiêu đề (subject) không được vượt quá 200 ký tự.')

        return normalized_value

    @validates('message')
    def validate_message(self, key, value):
        """Kiểm tra nội dung liên hệ không được để trống.

        Args:
            key: Tên cột đang được validate ('message').
            value: Nội dung liên hệ được gán.

        Returns:
            Nội dung liên hệ đã loại bỏ khoảng trắng thừa.

        Raises:
            ValueError: Khi nội dung rỗng.
        """

        if value is None or not value.strip():
            raise ValueError('Nội dung liên hệ (message) không được để trống.')

        return value.strip()

    @validates('status')
    def validate_status(self, key, value):
        """Kiểm tra trạng thái xử lý liên hệ nằm trong danh sách hợp lệ.

        Args:
            key: Tên cột đang được validate ('status').
            value: Trạng thái được gán.

        Returns:
            Trạng thái hợp lệ.

        Raises:
            ValueError: Khi giá trị không thuộc VALID_STATUSES.
        """

        if value is None or not value.strip():
            return 'new'

        normalized_value = value.strip().lower()

        if normalized_value not in VALID_STATUSES:
            raise ValueError(
                f'Trạng thái liên hệ (status) phải là một trong: {VALID_STATUSES}.'
            )

        return normalized_value

    def __repr__(self):
        """Trả về chuỗi đại diện cho đối tượng Contact, phục vụ debug/log."""

        return f'<Contact id={self.id} email={self.email} status={self.status}>'

    def to_dict(self):
        """Chuyển đổi đối tượng Contact thành dictionary để trả về JSON.

        Returns:
            dict: Dữ liệu liên hệ ở dạng key-value.
        """

        return {
            'id': self.id,
            'user_id': self.user_id,
            'full_name': self.full_name,
            'email': self.email,
            'phone': self.phone,
            'subject': self.subject,
            'message': self.message,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }