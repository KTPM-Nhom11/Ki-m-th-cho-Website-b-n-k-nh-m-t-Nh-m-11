"""Model ánh xạ bảng orders trong cơ sở dữ liệu.

Bảng orders lưu trữ thông tin đơn hàng của khách hàng. Đây là bảng quan
trọng liên quan đến lịch sử giao dịch, do đó áp dụng kỹ thuật lưu trữ
snapshot (recipient_name, recipient_phone, full_address_snapshot) để
đảm bảo dữ liệu lịch sử không bị thay đổi khi thông tin gốc (địa chỉ,
sản phẩm) bị chỉnh sửa sau này.
"""

import re
from datetime import datetime
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.orm import validates

from app.extensions import db

# Biểu thức chính quy kiểm tra số điện thoại Việt Nam (10 chữ số, bắt đầu bằng 0)
PHONE_REGEX = re.compile(r'^0\d{9}$')

# Các giá trị hợp lệ cho cột payment_method, tương ứng CHECK constraint
VALID_PAYMENT_METHODS = ('cod', 'bank_transfer')

# Các giá trị hợp lệ cho cột status, tương ứng CHECK constraint
VALID_STATUSES = ('pending', 'confirmed', 'shipping', 'completed', 'cancelled')

# Sơ đồ chuyển trạng thái hợp lệ: key là trạng thái hiện tại, value là
# tập hợp các trạng thái được phép chuyển tới. Việc kiểm tra logic
# chuyển trạng thái chi tiết (ai được phép chuyển) thuộc về tầng Service,
# Model chỉ đảm bảo chuyển trạng thái nằm trong sơ đồ hợp lệ tổng quát.
ALLOWED_STATUS_TRANSITIONS = {
    'pending': {'confirmed', 'cancelled'},
    'confirmed': {'shipping', 'cancelled'},
    'shipping': {'completed', 'cancelled'},
    'completed': set(),
    'cancelled': set(),
}


class Order(db.Model):
    """Model đại diện cho đơn hàng của khách hàng trong hệ thống.

    Tương ứng với bảng orders trong database.sql:
        id INT PRIMARY KEY IDENTITY
        order_code VARCHAR(30) UNIQUE NOT NULL
        user_id INT FOREIGN KEY -> users.id NOT NULL
        shipping_address_id INT FOREIGN KEY -> shipping_addresses.id NOT NULL
        recipient_name VARCHAR(100) NOT NULL
        recipient_phone VARCHAR(20) NOT NULL
        full_address_snapshot VARCHAR(500) NOT NULL
        payment_method VARCHAR(20) DEFAULT 'cod' CHECK IN ('cod','bank_transfer')
        status VARCHAR(20) DEFAULT 'pending'
            CHECK IN ('pending','confirmed','shipping','completed','cancelled')
        subtotal_amount DECIMAL(12,2) NOT NULL
        discount_amount DECIMAL(12,2) DEFAULT 0
        shipping_fee DECIMAL(12,2) DEFAULT 0
        total_amount DECIMAL(12,2) NOT NULL
        note VARCHAR(255) NULL
        created_at DATETIME2 DEFAULT GETDATE()
        updated_at DATETIME2 DEFAULT GETDATE()

    Relationship:
        user: N-1, đơn hàng thuộc về một người dùng (qua backref 'user'
            được khai báo tại User.orders).
        shipping_address: N-1, đơn hàng tham chiếu tới một địa chỉ giao
            hàng gốc (qua backref 'shipping_address' được khai báo tại
            ShippingAddress.orders).
        items: 1-N, một đơn hàng chứa nhiều dòng sản phẩm (order_items).
    """

    __tablename__ = 'orders'

    # Khóa chính, tự động tăng
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # Mã đơn hàng hiển thị cho khách hàng, bắt buộc và duy nhất
    order_code = db.Column(db.String(30), unique=True, nullable=False)

    # Khóa ngoại tới users.id, bắt buộc, RESTRICT để giữ lịch sử giao dịch
    user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='RESTRICT'),
        nullable=False,
    )

    # Khóa ngoại tới shipping_addresses.id, bắt buộc, RESTRICT để giữ lịch sử
    shipping_address_id = db.Column(
        db.Integer,
        db.ForeignKey('shipping_addresses.id', ondelete='RESTRICT'),
        nullable=False,
    )

    # Tên người nhận hàng (snapshot tại thời điểm đặt hàng)
    recipient_name = db.Column(db.Unicode(100), nullable=False)

    # Số điện thoại người nhận hàng (snapshot tại thời điểm đặt hàng)
    recipient_phone = db.Column(db.String(20), nullable=False)

    # Địa chỉ đầy đủ dạng chuỗi (snapshot tại thời điểm đặt hàng), không
    # phụ thuộc vào việc địa chỉ gốc trong shipping_addresses có bị sửa/xóa
    full_address_snapshot = db.Column(db.Unicode(500), nullable=False)

    # Phương thức thanh toán, mặc định COD (thanh toán khi nhận hàng)
    payment_method = db.Column(
        db.String(20),
        nullable=False,
        server_default=text("'cod'"),
        default='cod',
    )

    # Trạng thái đơn hàng, mặc định là chờ xác nhận
    status = db.Column(
        db.String(20),
        nullable=False,
        server_default=text("'pending'"),
        default='pending',
    )

    # Tổng tiền hàng trước khi trừ giảm giá và cộng phí vận chuyển
    subtotal_amount = db.Column(db.Numeric(12, 2), nullable=False)

    # Số tiền được giảm giá (từ mã khuyến mãi hoặc chính sách khác)
    discount_amount = db.Column(
        db.Numeric(12, 2),
        nullable=False,
        server_default=text('0'),
        default=Decimal('0'),
    )

    # Phí vận chuyển
    shipping_fee = db.Column(
        db.Numeric(12, 2),
        nullable=False,
        server_default=text('0'),
        default=Decimal('0'),
    )

    # Tổng tiền cuối cùng khách hàng phải thanh toán
    total_amount = db.Column(db.Numeric(12, 2), nullable=False)

    # Ghi chú thêm của khách hàng khi đặt hàng
    note = db.Column(db.Unicode(255), nullable=True)

    # Thời điểm tạo đơn hàng
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=text('GETDATE()'),
        default=datetime.utcnow,
    )

    # Thời điểm cập nhật gần nhất (VD: đổi trạng thái đơn hàng)
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=text('GETDATE()'),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    # Quan hệ 1-N tới order_items, xóa Order thì xóa luôn các dòng sản
    # phẩm liên quan (CASCADE)
    items = db.relationship(
        'OrderItem',
        backref='order',
        lazy='dynamic',
        cascade='all, delete-orphan',
        passive_deletes=True,
    )

    @validates('order_code')
    def validate_order_code(self, key, value):
        """Kiểm tra mã đơn hàng không rỗng và không vượt quá độ dài.

        Args:
            key: Tên cột đang được validate ('order_code').
            value: Mã đơn hàng được gán.

        Returns:
            Mã đơn hàng đã được chuẩn hóa về chữ hoa.

        Raises:
            ValueError: Khi mã đơn hàng rỗng hoặc vượt quá 30 ký tự.
        """

        if value is None or not value.strip():
            raise ValueError('Mã đơn hàng (order_code) không được để trống.')

        normalized_value = value.strip().upper()

        if len(normalized_value) > 30:
            raise ValueError('Mã đơn hàng (order_code) không được vượt quá 30 ký tự.')

        return normalized_value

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

    @validates('full_address_snapshot')
    def validate_full_address_snapshot(self, key, value):
        """Kiểm tra địa chỉ snapshot không rỗng và không vượt quá độ dài.

        Args:
            key: Tên cột đang được validate ('full_address_snapshot').
            value: Địa chỉ đầy đủ được gán.

        Returns:
            Địa chỉ đã loại bỏ khoảng trắng thừa.

        Raises:
            ValueError: Khi địa chỉ rỗng hoặc vượt quá 500 ký tự.
        """

        if value is None or not value.strip():
            raise ValueError('Địa chỉ giao hàng (full_address_snapshot) không được để trống.')

        normalized_value = value.strip()

        if len(normalized_value) > 500:
            raise ValueError(
                'Địa chỉ giao hàng (full_address_snapshot) không được vượt quá 500 ký tự.'
            )

        return normalized_value

    @validates('payment_method')
    def validate_payment_method(self, key, value):
        """Kiểm tra phương thức thanh toán nằm trong danh sách hợp lệ.

        Args:
            key: Tên cột đang được validate ('payment_method').
            value: Phương thức thanh toán được gán.

        Returns:
            Phương thức thanh toán hợp lệ.

        Raises:
            ValueError: Khi giá trị không thuộc VALID_PAYMENT_METHODS.
        """

        if value is None or not value.strip():
            return 'cod'

        normalized_value = value.strip().lower()

        if normalized_value not in VALID_PAYMENT_METHODS:
            raise ValueError(
                f'Phương thức thanh toán (payment_method) phải là một trong: '
                f'{VALID_PAYMENT_METHODS}.'
            )

        return normalized_value

    @validates('status')
    def validate_status(self, key, value):
        """Kiểm tra trạng thái đơn hàng nằm trong danh sách hợp lệ và
        việc chuyển trạng thái tuân theo sơ đồ ALLOWED_STATUS_TRANSITIONS.

        Lưu ý: quy tắc nghiệp vụ chi tiết hơn (VD: chỉ Admin mới được
        chuyển sang 'shipping', hay điều kiện hoàn tiền khi 'cancelled')
        thuộc trách nhiệm của tầng Service. Model chỉ đảm bảo tính hợp
        lệ tổng quát của luồng trạng thái.

        Args:
            key: Tên cột đang được validate ('status').
            value: Trạng thái mới được gán.

        Returns:
            Trạng thái hợp lệ.

        Raises:
            ValueError: Khi giá trị không thuộc VALID_STATUSES, hoặc khi
                việc chuyển từ trạng thái hiện tại sang trạng thái mới
                không được phép theo sơ đồ chuyển trạng thái.
        """

        if value is None or not value.strip():
            raise ValueError('Trạng thái đơn hàng (status) không được để trống.')

        normalized_value = value.strip().lower()

        if normalized_value not in VALID_STATUSES:
            raise ValueError(
                f'Trạng thái đơn hàng (status) phải là một trong: {VALID_STATUSES}.'
            )

        current_status = self.status

        is_initial_assignment = current_status is None
        is_unchanged = current_status == normalized_value

        if not is_initial_assignment and not is_unchanged:
            allowed_next_statuses = ALLOWED_STATUS_TRANSITIONS.get(current_status, set())

            if normalized_value not in allowed_next_statuses:
                raise ValueError(
                    f'Không thể chuyển trạng thái đơn hàng từ "{current_status}" '
                    f'sang "{normalized_value}".'
                )

        return normalized_value

    @validates('subtotal_amount', 'discount_amount', 'shipping_fee', 'total_amount')
    def validate_monetary_fields(self, key, value):
        """Kiểm tra các trường tiền tệ không được là số âm.

        Args:
            key: Tên cột tiền tệ đang được validate.
            value: Giá trị tiền tệ được gán.

        Returns:
            Giá trị hợp lệ dưới dạng Decimal.

        Raises:
            ValueError: Khi giá trị là số âm, hoặc khi subtotal_amount
                hay total_amount bị bỏ trống (các trường bắt buộc).
        """

        if value is None:
            if key in ('subtotal_amount', 'total_amount'):
                raise ValueError(f'Trường {key} không được để trống.')
            return Decimal('0')

        decimal_value = Decimal(str(value))

        if decimal_value < 0:
            raise ValueError(f'Trường {key} không được là số âm.')

        return decimal_value

    @property
    def is_cancellable(self):
        """Kiểm tra đơn hàng có thể bị hủy ở trạng thái hiện tại hay không.

        Theo nghiệp vụ, khách hàng chỉ được phép hủy đơn khi đơn hàng
        đang ở trạng thái 'pending' (chờ xác nhận).

        Returns:
            bool: True nếu đơn hàng có thể hủy, ngược lại False.
        """

        return self.status == 'pending'

    def __repr__(self):
        """Trả về chuỗi đại diện cho đối tượng Order, phục vụ debug/log."""

        return f'<Order id={self.id} order_code={self.order_code} status={self.status}>'

    def to_dict(self, include_items=False):
        """Chuyển đổi đối tượng Order thành dictionary để trả về JSON.

        Args:
            include_items: Nếu True, bao gồm danh sách chi tiết các dòng
                sản phẩm (order_items) trong kết quả trả về.

        Returns:
            dict: Dữ liệu đơn hàng ở dạng key-value.
        """

        data = {
            'id': self.id,
            'order_code': self.order_code,
            'user_id': self.user_id,
            'shipping_address_id': self.shipping_address_id,
            'recipient_name': self.recipient_name,
            'recipient_phone': self.recipient_phone,
            'full_address_snapshot': self.full_address_snapshot,
            'payment_method': self.payment_method,
            'status': self.status,
            'subtotal_amount': float(self.subtotal_amount),
            'discount_amount': float(self.discount_amount),
            'shipping_fee': float(self.shipping_fee),
            'total_amount': float(self.total_amount),
            'note': self.note,
            'is_cancellable': self.is_cancellable,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }

        if include_items:
            data['items'] = [item.to_dict() for item in self.items]

        return data