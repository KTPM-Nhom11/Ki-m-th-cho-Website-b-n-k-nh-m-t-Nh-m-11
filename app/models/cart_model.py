"""Model ánh xạ bảng cart trong cơ sở dữ liệu.

Bảng cart đại diện cho giỏ hàng của người dùng, có quan hệ 1-1 với bảng
users. Mỗi người dùng chỉ có duy nhất một giỏ hàng đang hoạt động, chứa
nhiều dòng sản phẩm thông qua bảng cart_items.
"""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import text

from app.extensions import db


class Cart(db.Model):
    """Model đại diện cho giỏ hàng của người dùng trong hệ thống.

    Tương ứng với bảng cart trong database.sql:
        id INT PRIMARY KEY IDENTITY
        user_id INT FOREIGN KEY -> users.id UNIQUE NOT NULL
        created_at DATETIME2 DEFAULT GETDATE()
        updated_at DATETIME2 DEFAULT GETDATE()

    Relationship:
        user: 1-1, giỏ hàng thuộc về một người dùng duy nhất (qua backref
            'user' được khai báo tại User.cart).
        items: 1-N, một giỏ hàng chứa nhiều dòng sản phẩm (cart_items).
    """

    __tablename__ = 'cart'

    # Khóa chính, tự động tăng
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # Khóa ngoại tới users.id, bắt buộc, duy nhất (đảm bảo quan hệ 1-1),
    # CASCADE khi xóa người dùng
    user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        unique=True,
        nullable=False,
    )

    # Thời điểm tạo giỏ hàng
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=text('GETDATE()'),
        default=datetime.utcnow,
    )

    # Thời điểm cập nhật gần nhất (thêm/sửa/xóa sản phẩm trong giỏ)
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=text('GETDATE()'),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    # Quan hệ 1-N tới cart_items, xóa Cart thì xóa luôn toàn bộ dòng sản
    # phẩm bên trong (CASCADE), đồng thời xóa mồ côi (delete-orphan) khi
    # một CartItem bị loại khỏi collection items mà không gán vào Cart khác
    items = db.relationship(
        'CartItem',
        backref='cart',
        lazy='dynamic',
        cascade='all, delete-orphan',
        passive_deletes=True,
    )

    @property
    def total_quantity(self):
        """Tính tổng số lượng sản phẩm (tổng các quantity) trong giỏ hàng.

        Returns:
            int: Tổng số lượng sản phẩm, trả về 0 nếu giỏ hàng rỗng.
        """

        return sum(item.quantity for item in self.items)

    @property
    def total_amount(self):
        """Tính tổng tiền tạm tính của toàn bộ giỏ hàng.

        Tổng tiền được tính dựa trên unit_price đã lưu tại thời điểm
        thêm vào giỏ (không lấy lại giá hiện tại của sản phẩm), nhằm
        đảm bảo tính nhất quán khi hiển thị cho người dùng trong phiên
        làm việc hiện tại.

        Returns:
            Decimal: Tổng tiền tạm tính, trả về 0 nếu giỏ hàng rỗng.
        """

        total = Decimal('0')

        for item in self.items:
            total += Decimal(str(item.unit_price)) * item.quantity

        return total

    @property
    def is_empty(self):
        """Kiểm tra giỏ hàng có đang trống hay không.

        Returns:
            bool: True nếu giỏ hàng không chứa sản phẩm nào.
        """

        return self.items.count() == 0

    def __repr__(self):
        """Trả về chuỗi đại diện cho đối tượng Cart, phục vụ debug/log."""

        return f'<Cart id={self.id} user_id={self.user_id}>'

    def to_dict(self, include_items=False):
        """Chuyển đổi đối tượng Cart thành dictionary để trả về JSON.

        Args:
            include_items: Nếu True, bao gồm danh sách chi tiết các dòng
                sản phẩm (cart_items) trong kết quả trả về.

        Returns:
            dict: Dữ liệu giỏ hàng ở dạng key-value.
        """

        data = {
            'id': self.id,
            'user_id': self.user_id,
            'total_quantity': self.total_quantity,
            'total_amount': float(self.total_amount),
            'is_empty': self.is_empty,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }

        if include_items:
            data['items'] = [item.to_dict() for item in self.items]

        return data