"""Model ánh xạ bảng users trong cơ sở dữ liệu.

Bảng users lưu trữ thông tin tài khoản của toàn bộ người dùng hệ thống,
bao gồm Admin, Nhân viên (staff) và Khách hàng (customer), được phân biệt
thông qua khóa ngoại role_id tham chiếu tới bảng roles.
"""

import re
from datetime import datetime

from flask_login import UserMixin
from sqlalchemy import text
from sqlalchemy.orm import validates
from werkzeug.security import generate_password_hash, check_password_hash

from app.extensions import db

# Biểu thức chính quy kiểm tra định dạng email cơ bản
EMAIL_REGEX = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')

# Biểu thức chính quy kiểm tra số điện thoại Việt Nam (10 chữ số, bắt đầu bằng 0)
PHONE_REGEX = re.compile(r'^0\d{9}$')

# Các giá trị hợp lệ cho cột gender, tương ứng CHECK constraint trong database.sql
VALID_GENDERS = ('male', 'female', 'other')


class User(UserMixin, db.Model):
    """Model đại diện cho người dùng trong hệ thống.

    Tương ứng với bảng users trong database.sql:
        id INT PRIMARY KEY IDENTITY
        role_id INT FOREIGN KEY -> roles.id NOT NULL
        full_name VARCHAR(100) NOT NULL
        email VARCHAR(150) UNIQUE NOT NULL
        phone VARCHAR(20) UNIQUE NULL
        password_hash VARCHAR(255) NOT NULL
        avatar_url VARCHAR(255) NULL
        gender VARCHAR(10) NULL CHECK IN ('male','female','other')
        date_of_birth DATE NULL
        is_active BIT DEFAULT 1
        is_verified BIT DEFAULT 0
        created_at DATETIME2 DEFAULT GETDATE()
        updated_at DATETIME2 DEFAULT GETDATE()

    Kế thừa UserMixin của Flask-Login để cung cấp sẵn các thuộc tính/phương
    thức bắt buộc: is_authenticated, is_active (được override bên dưới),
    is_anonymous, get_id().

    Relationship:
        shipping_addresses: 1-N, một User có nhiều địa chỉ giao hàng.
        cart: 1-1, một User có duy nhất một giỏ hàng.
        orders: 1-N, một User có nhiều đơn hàng.
        reviews: 1-N, một User có nhiều đánh giá sản phẩm.
        news_articles: 1-N, một User (role admin/staff) có thể viết nhiều bài viết.
        contacts: 1-N, một User có thể gửi nhiều liên hệ (0..N, nullable).
    """

    __tablename__ = 'users'

    # Khóa chính, tự động tăng
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # Khóa ngoại tới bảng roles, bắt buộc, không cho xóa role khi còn user (RESTRICT)
    role_id = db.Column(
        db.Integer,
        db.ForeignKey('roles.id', ondelete='RESTRICT'),
        nullable=False,
    )

    # Họ tên đầy đủ của người dùng
    full_name = db.Column(db.Unicode(100), nullable=False)

    # Email đăng nhập, bắt buộc và duy nhất trong toàn hệ thống
    email = db.Column(db.String(150), unique=True, nullable=False)

    # Số điện thoại, duy nhất nhưng có thể để trống
    phone = db.Column(db.String(20), unique=True, nullable=True)

    # Chuỗi băm mật khẩu, không bao giờ lưu mật khẩu dạng plain text
    password_hash = db.Column(db.String(255), nullable=False)

    # Đường dẫn ảnh đại diện, có thể để trống
    avatar_url = db.Column(db.String(255), nullable=True)

    # Giới tính, giới hạn giá trị theo VALID_GENDERS
    gender = db.Column(db.String(10), nullable=True)

    # Ngày sinh, phục vụ thống kê và cá nhân hóa
    date_of_birth = db.Column(db.Date, nullable=True)

    # Trạng thái kích hoạt tài khoản, mặc định True (đang hoạt động)
    is_active_flag = db.Column(
        'is_active',
        db.Boolean,
        nullable=False,
        server_default=text('1'),
        default=True,
    )

    # Trạng thái xác thực email, mặc định False (chưa xác thực)
    is_verified = db.Column(
        db.Boolean,
        nullable=False,
        server_default=text('0'),
        default=False,
    )

    # Thời điểm tạo tài khoản
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=text('GETDATE()'),
        default=datetime.utcnow,
    )

    # Thời điểm cập nhật gần nhất
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=text('GETDATE()'),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    # Quan hệ 1-N tới shipping_addresses, xóa User thì xóa luôn địa chỉ (CASCADE)
    shipping_addresses = db.relationship(
        'ShippingAddress',
        backref='user',
        lazy='dynamic',
        cascade='all, delete-orphan',
        passive_deletes=True,
    )

    # Quan hệ 1-1 tới cart, xóa User thì xóa luôn giỏ hàng (CASCADE)
    cart = db.relationship(
        'Cart',
        backref='user',
        uselist=False,
        cascade='all, delete-orphan',
        passive_deletes=True,
    )

    # Quan hệ 1-N tới orders, không xóa User nếu còn đơn hàng (RESTRICT ở DB)
    orders = db.relationship(
        'Order',
        backref='user',
        lazy='dynamic',
        foreign_keys='Order.user_id',
    )

    # Quan hệ 1-N tới reviews, xóa User thì xóa luôn đánh giá (CASCADE)
    reviews = db.relationship(
        'Review',
        backref='user',
        lazy='dynamic',
        cascade='all, delete-orphan',
        passive_deletes=True,
    )

    # Quan hệ 1-N tới news, dùng cho tài khoản admin/staff là tác giả bài viết
    news_articles = db.relationship(
        'News',
        backref='author',
        lazy='dynamic',
        foreign_keys='News.author_id',
    )

    # Quan hệ 1-N tới contacts, SET NULL khi User bị xóa (0..N, nullable)
    contacts = db.relationship(
        'Contact',
        backref='user',
        lazy='dynamic',
        foreign_keys='Contact.user_id',
    )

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

    @validates('full_name')
    def validate_full_name(self, key, value):
        """Kiểm tra họ tên không rỗng và không vượt quá độ dài cho phép.

        Args:
            key: Tên cột đang được validate ('full_name').
            value: Họ tên được gán.

        Returns:
            Họ tên đã loại bỏ khoảng trắng thừa ở hai đầu.

        Raises:
            ValueError: Khi họ tên rỗng hoặc vượt quá 100 ký tự.
        """

        if value is None or not value.strip():
            raise ValueError('Họ tên (full_name) không được để trống.')

        normalized_value = value.strip()

        if len(normalized_value) > 100:
            raise ValueError('Họ tên (full_name) không được vượt quá 100 ký tự.')

        return normalized_value

    @validates('gender')
    def validate_gender(self, key, value):
        """Kiểm tra giá trị gender nằm trong danh sách hợp lệ.

        Args:
            key: Tên cột đang được validate ('gender').
            value: Giá trị giới tính được gán, có thể là None.

        Returns:
            Giá trị gender hợp lệ, hoặc None nếu không cung cấp.

        Raises:
            ValueError: Khi giá trị không thuộc VALID_GENDERS.
        """

        if value is None or value == '':
            return None

        normalized_value = value.strip().lower()

        if normalized_value not in VALID_GENDERS:
            raise ValueError(
                f'Giới tính (gender) phải là một trong các giá trị: {VALID_GENDERS}.'
            )

        return normalized_value

    def set_password(self, raw_password):
        """Băm mật khẩu thô và gán vào cột password_hash.

        Phương thức này chỉ thực hiện băm mật khẩu (thao tác thuộc về
        mô hình dữ liệu), việc kiểm tra độ mạnh mật khẩu thuộc trách
        nhiệm của tầng Validator/Service, không đặt tại đây.

        Args:
            raw_password: Mật khẩu dạng văn bản thuần do người dùng nhập.
        """

        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        """Kiểm tra mật khẩu thô có khớp với password_hash đã lưu hay không.

        Args:
            raw_password: Mật khẩu dạng văn bản thuần cần kiểm tra.

        Returns:
            bool: True nếu mật khẩu khớp, False nếu không khớp.
        """

        return check_password_hash(self.password_hash, raw_password)

    @property
    def is_active(self):
        """Override thuộc tính is_active bắt buộc bởi Flask-Login UserMixin.

        Flask-Login sử dụng thuộc tính này để xác định người dùng có được
        phép đăng nhập hay không. Ánh xạ tới cột is_active_flag thực tế
        trong database (cột vật lý tên là is_active).

        Returns:
            bool: Trạng thái kích hoạt của tài khoản.
        """

        return bool(self.is_active_flag)

    def get_id(self):
        """Trả về định danh duy nhất của User dưới dạng chuỗi.

        Bắt buộc phải override theo yêu cầu của Flask-Login để phục vụ
        việc lưu trữ user_id vào session.

        Returns:
            str: Chuỗi đại diện cho id của User.
        """

        return str(self.id)

    def has_role(self, role_name):
        """Kiểm tra User hiện tại có thuộc vai trò được chỉ định hay không.

        Args:
            role_name: Tên vai trò cần kiểm tra (VD: 'admin', 'staff').

        Returns:
            bool: True nếu User có vai trò trùng khớp, ngược lại False.
        """

        return self.role is not None and self.role.name == role_name

    def __repr__(self):
        """Trả về chuỗi đại diện cho đối tượng User, phục vụ debug/log."""

        return f'<User id={self.id} email={self.email}>'

    def to_dict(self, include_sensitive=False):
        """Chuyển đổi đối tượng User thành dictionary để trả về JSON.

        Args:
            include_sensitive: Nếu True, không loại bỏ các trường nhạy cảm
                khỏi kết quả. Mặc định False để tránh vô tình lộ dữ liệu
                nhạy cảm khi Controller trả JSON cho client.

        Returns:
            dict: Dữ liệu người dùng ở dạng key-value, không bao gồm
                password_hash trong mọi trường hợp.
        """

        data = {
            'id': self.id,
            'role_id': self.role_id,
            'role_name': self.role.name if self.role else None,
            'full_name': self.full_name,
            'email': self.email,
            'phone': self.phone,
            'avatar_url': self.avatar_url,
            'gender': self.gender,
            'date_of_birth': (
                self.date_of_birth.isoformat() if self.date_of_birth else None
            ),
            'is_active': self.is_active,
            'is_verified': self.is_verified,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

        return data