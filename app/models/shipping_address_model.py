"""Model ánh xạ bảng shipping_addresses trong cơ sở dữ liệu.

Bảng shipping_addresses lưu trữ danh sách địa chỉ giao hàng của từng
người dùng. Một người dùng có thể có nhiều địa chỉ, trong đó tối đa
một địa chỉ được đánh dấu là mặc định (is_default).
"""

import re
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import validates

from app.extensions import db

# Biểu thức chính quy kiểm tra số điện thoại Việt Nam (10 chữ số, bắt đầu bằng 0)
PHONE_REGEX = re.compile(r'^0\d{9}$')


class ShippingAddress(db.Model):
    """Model đại diện cho địa chỉ giao hàng của người dùng.

    Tương ứng với bảng shipping_addresses trong database.sql:
        id INT PRIMARY KEY IDENTITY
        user_id INT FOREIGN KEY -> users.id NOT NULL
        recipient_name VARCHAR(100) NOT NULL
        recipient_phone VARCHAR(20) NOT NULL
        province VARCHAR(100) NOT NULL
        district VARCHAR(100) NOT NULL
        ward VARCHAR(100) NOT NULL
        detail_address VARCHAR(255) NOT NULL
        is_default BIT DEFAULT 0
        created_at DATETIME2 DEFAULT GETDATE()

    Relationship:
        user: N-1, mỗi địa chỉ thuộc về một người dùng duy nhất (qua
            backref 'user' được khai báo tại User.shipping_addresses).
        orders: 1-N, một địa chỉ có thể được dùng cho nhiều đơn hàng
            (đơn hàng lưu snapshot riêng nên địa chỉ gốc vẫn có thể
            được tham chiếu để tra cứu).
    """

    __tablename__ = 'shipping_addresses'

    # Khóa chính, tự động tăng
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # Khóa ngoại tới users.id, bắt buộc, CASCADE khi xóa người dùng
    user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
    )

    # Tên người nhận hàng
    recipient_name = db.Column(db.Unicode(100), nullable=False)

    # Số điện thoại người nhận hàng
    recipient_phone = db.Column(db.String(20), nullable=False)

    # Tỉnh/Thành phố
    province = db.Column(db.Unicode(100), nullable=False)

    # Quận/Huyện
    district = db.Column(db.Unicode(100), nullable=False)

    # Phường/Xã
    ward = db.Column(db.Unicode(100), nullable=False)

    # Địa chỉ chi tiết (số nhà, tên đường, ngõ...)
    detail_address = db.Column(db.Unicode(255), nullable=False)

    # Đánh dấu địa chỉ mặc định của người dùng
    is_default = db.Column(
        db.Boolean,
        nullable=False,
        server_default=text('0'),
        default=False,
    )

    # Thời điểm tạo địa chỉ
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=text('GETDATE()'),
        default=datetime.utcnow,
    )

    # Quan hệ 1-N tới orders, RESTRICT khi xóa địa chỉ nếu còn đơn hàng
    # tham chiếu (đảm bảo giữ nguyên lịch sử giao dịch)
    orders = db.relationship(
        'Order',
        backref='shipping_address',
        lazy='dynamic',
        foreign_keys='Order.shipping_address_id',
    )

    @validates('recipient_name')
    def validate_recipient_name(self, key, value):
        """Kiểm tra tên người nhận không rỗng và không vượt quá độ dài.

        Args:
            key: Tên cột đang được validate ('recipient_name').
            value: Tên người nhận được gán.

        Returns:
            Tên người nhận đã loại bỏ khoảng trắng thừa.

        Raises:
            ValueError: Khi tên rỗng hoặc vượt quá 100 ký tự.
        """

        if value is None or not value.strip():
            raise ValueError('Tên người nhận (recipient_name) không được để trống.')

        normalized_value = value.strip()

        if len(normalized_value) > 100:
            raise ValueError('Tên người nhận (recipient_name) không được vượt quá 100 ký tự.')

        return normalized_value

    @validates('recipient_phone')
    def validate_recipient_phone(self, key, value):
        """Kiểm tra số điện thoại người nhận đúng định dạng Việt Nam.

        Args:
            key: Tên cột đang được validate ('recipient_phone').
            value: Số điện thoại được gán.

        Returns:
            Số điện thoại hợp lệ.

        Raises:
            ValueError: Khi số điện thoại rỗng hoặc sai định dạng.
        """

        if value is None or not value.strip():
            raise ValueError('Số điện thoại người nhận (recipient_phone) không được để trống.')

        normalized_value = value.strip()

        if not PHONE_REGEX.match(normalized_value):
            raise ValueError(
                'Số điện thoại người nhận phải gồm đúng 10 chữ số và bắt đầu bằng số 0.'
            )

        return normalized_value

    @validates('province', 'district', 'ward')
    def validate_administrative_units(self, key, value):
        """Kiểm tra các đơn vị hành chính (tỉnh, huyện, xã) không rỗng.

        Args:
            key: Tên cột đang được validate ('province', 'district' hoặc 'ward').
            value: Giá trị được gán.

        Returns:
            Giá trị đã loại bỏ khoảng trắng thừa.

        Raises:
            ValueError: Khi giá trị rỗng hoặc vượt quá 100 ký tự.
        """

        field_labels = {
            'province': 'Tỉnh/Thành phố',
            'district': 'Quận/Huyện',
            'ward': 'Phường/Xã',
        }
        label = field_labels.get(key, key)

        if value is None or not value.strip():
            raise ValueError(f'{label} không được để trống.')

        normalized_value = value.strip()

        if len(normalized_value) > 100:
            raise ValueError(f'{label} không được vượt quá 100 ký tự.')

        return normalized_value

    @validates('detail_address')
    def validate_detail_address(self, key, value):
        """Kiểm tra địa chỉ chi tiết không rỗng và không vượt quá độ dài.

        Args:
            key: Tên cột đang được validate ('detail_address').
            value: Địa chỉ chi tiết được gán.

        Returns:
            Địa chỉ chi tiết đã loại bỏ khoảng trắng thừa.

        Raises:
            ValueError: Khi địa chỉ rỗng hoặc vượt quá 255 ký tự.
        """

        if value is None or not value.strip():
            raise ValueError('Địa chỉ chi tiết (detail_address) không được để trống.')

        normalized_value = value.strip()

        if len(normalized_value) > 255:
            raise ValueError('Địa chỉ chi tiết (detail_address) không được vượt quá 255 ký tự.')

        return normalized_value

    @property
    def full_address(self):
        """Ghép toàn bộ các thành phần địa chỉ thành một chuỗi hoàn chỉnh.

        Returns:
            str: Địa chỉ đầy đủ theo định dạng
                "chi tiết, phường/xã, quận/huyện, tỉnh/thành phố".
        """

        return f'{self.detail_address}, {self.ward}, {self.district}, {self.province}'

    def __repr__(self):
        """Trả về chuỗi đại diện cho đối tượng ShippingAddress, phục vụ debug/log."""

        return f'<ShippingAddress id={self.id} user_id={self.user_id} is_default={self.is_default}>'

    def to_dict(self):
        """Chuyển đổi đối tượng ShippingAddress thành dictionary để trả về JSON.

        Returns:
            dict: Dữ liệu địa chỉ giao hàng ở dạng key-value.
        """

        return {
            'id': self.id,
            'user_id': self.user_id,
            'recipient_name': self.recipient_name,
            'recipient_phone': self.recipient_phone,
            'province': self.province,
            'district': self.district,
            'ward': self.ward,
            'detail_address': self.detail_address,
            'full_address': self.full_address,
            'is_default': self.is_default,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }