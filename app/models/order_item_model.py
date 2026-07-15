"""Model ánh xạ bảng order_items trong cơ sở dữ liệu.

Bảng order_items lưu trữ từng dòng sản phẩm bên trong một đơn hàng cụ
thể. Đây là bảng lịch sử giao dịch quan trọng, do đó áp dụng kỹ thuật
lưu trữ snapshot (product_name_snapshot, unit_price) để đảm bảo dữ
liệu đơn hàng không bị thay đổi khi thông tin sản phẩm gốc bị sửa/xóa
sau này.
"""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.orm import validates

from app.extensions import db


class OrderItem(db.Model):
    """Model đại diện cho một dòng sản phẩm trong đơn hàng.

    Tương ứng với bảng order_items trong database.sql:
        id INT PRIMARY KEY IDENTITY
        order_id INT FOREIGN KEY -> orders.id NOT NULL
        product_id INT FOREIGN KEY -> products.id NOT NULL
        product_name_snapshot VARCHAR(150) NOT NULL
        unit_price DECIMAL(12,2) NOT NULL
        quantity INT NOT NULL
        line_total DECIMAL(12,2) NOT NULL
        created_at DATETIME2 DEFAULT GETDATE()

    Relationship:
        order: N-1, mỗi dòng thuộc về một đơn hàng duy nhất (qua backref
            'order' được khai báo tại Order.items).
        product: N-1, mỗi dòng tham chiếu tới một sản phẩm duy nhất (qua
            backref 'product' được khai báo tại Product.order_items).
        review: 1-1 (0..1), một dòng đơn hàng tối đa có một đánh giá
            (qua backref 'order_item' được khai báo tại Review.order_item_id).

    Ghi chú chuẩn hóa:
        product_name_snapshot và unit_price lưu lại thông tin sản phẩm
        tại thời điểm đặt hàng (audit snapshot), tránh sai lệch dữ liệu
        lịch sử khi sản phẩm bị đổi tên, đổi giá hoặc xóa sau này.
    """

    __tablename__ = 'order_items'

    # Khóa chính, tự động tăng
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # Khóa ngoại tới orders.id, bắt buộc, CASCADE khi xóa đơn hàng
    order_id = db.Column(
        db.Integer,
        db.ForeignKey('orders.id', ondelete='CASCADE'),
        nullable=False,
    )

    # Khóa ngoại tới products.id, bắt buộc, RESTRICT để giữ lịch sử giao dịch
    product_id = db.Column(
        db.Integer,
        db.ForeignKey('products.id', ondelete='RESTRICT'),
        nullable=False,
    )

    # Tên sản phẩm tại thời điểm đặt hàng (snapshot)
    product_name_snapshot = db.Column(db.Unicode(150), nullable=False)

    # Đơn giá tại thời điểm đặt hàng (snapshot giá)
    unit_price = db.Column(db.Numeric(12, 2), nullable=False)

    # Số lượng sản phẩm được đặt trong dòng này
    quantity = db.Column(db.Integer, nullable=False)

    # Thành tiền của dòng sản phẩm (unit_price nhân quantity, lưu cứng
    # để đảm bảo tính nhất quán của lịch sử giao dịch dù logic tính
    # toán sau này có thay đổi)
    line_total = db.Column(db.Numeric(12, 2), nullable=False)

    # Thời điểm tạo dòng sản phẩm trong đơn hàng
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=text('GETDATE()'),
        default=datetime.utcnow,
    )

    # Quan hệ 1-1 (0..1) tới review, SET NULL khi order_item bị xóa (được
    # khai báo phía Review.order_item_id). uselist=False vì mỗi dòng đơn
    # hàng chỉ có tối đa một đánh giá tương ứng (verified purchase)
    review = db.relationship(
        'Review',
        backref='order_item',
        uselist=False,
        foreign_keys='Review.order_item_id',
    )

    @validates('product_name_snapshot')
    def validate_product_name_snapshot(self, key, value):
        """Kiểm tra tên sản phẩm snapshot không rỗng và không vượt độ dài.

        Args:
            key: Tên cột đang được validate ('product_name_snapshot').
            value: Tên sản phẩm được gán.

        Returns:
            Tên sản phẩm đã loại bỏ khoảng trắng thừa.

        Raises:
            ValueError: Khi tên rỗng hoặc vượt quá 150 ký tự.
        """

        if value is None or not value.strip():
            raise ValueError(
                'Tên sản phẩm (product_name_snapshot) không được để trống.'
            )

        normalized_value = value.strip()

        if len(normalized_value) > 150:
            raise ValueError(
                'Tên sản phẩm (product_name_snapshot) không được vượt quá 150 ký tự.'
            )

        return normalized_value

    @validates('unit_price')
    def validate_unit_price(self, key, value):
        """Kiểm tra đơn giá phải là số dương lớn hơn 0.

        Args:
            key: Tên cột đang được validate ('unit_price').
            value: Đơn giá được gán.

        Returns:
            Đơn giá hợp lệ dưới dạng Decimal.

        Raises:
            ValueError: Khi đơn giá rỗng hoặc nhỏ hơn hoặc bằng 0.
        """

        if value is None:
            raise ValueError('Đơn giá (unit_price) không được để trống.')

        decimal_value = Decimal(str(value))

        if decimal_value <= 0:
            raise ValueError('Đơn giá (unit_price) phải lớn hơn 0.')

        return decimal_value

    @validates('quantity')
    def validate_quantity(self, key, value):
        """Kiểm tra số lượng sản phẩm phải lớn hơn 0.

        Args:
            key: Tên cột đang được validate ('quantity').
            value: Số lượng được gán.

        Returns:
            Số lượng hợp lệ.

        Raises:
            ValueError: Khi số lượng rỗng, bằng 0 hoặc là số âm.
        """

        if value is None:
            raise ValueError('Số lượng (quantity) không được để trống.')

        if value <= 0:
            raise ValueError('Số lượng (quantity) phải lớn hơn 0.')

        return value

    @validates('line_total')
    def validate_line_total(self, key, value):
        """Kiểm tra thành tiền phải là số dương lớn hơn 0.

        Việc kiểm tra line_total có khớp với unit_price * quantity hay
        không thuộc trách nhiệm của tầng Service (nơi thực hiện tính
        toán trước khi gán giá trị), Model chỉ đảm bảo ràng buộc cơ bản
        về mặt dữ liệu.

        Args:
            key: Tên cột đang được validate ('line_total').
            value: Thành tiền được gán.

        Returns:
            Thành tiền hợp lệ dưới dạng Decimal.

        Raises:
            ValueError: Khi thành tiền rỗng hoặc nhỏ hơn hoặc bằng 0.
        """

        if value is None:
            raise ValueError('Thành tiền (line_total) không được để trống.')

        decimal_value = Decimal(str(value))

        if decimal_value <= 0:
            raise ValueError('Thành tiền (line_total) phải lớn hơn 0.')

        return decimal_value

    @property
    def is_reviewed(self):
        """Kiểm tra dòng đơn hàng này đã được đánh giá hay chưa.

        Returns:
            bool: True nếu đã tồn tại một Review liên kết với dòng này.
        """

        return self.review is not None

    def __repr__(self):
        """Trả về chuỗi đại diện cho đối tượng OrderItem, phục vụ debug/log."""

        return (
            f'<OrderItem id={self.id} order_id={self.order_id} '
            f'product_id={self.product_id} quantity={self.quantity}>'
        )

    def to_dict(self):
        """Chuyển đổi đối tượng OrderItem thành dictionary để trả về JSON.

        Returns:
            dict: Dữ liệu dòng sản phẩm trong đơn hàng ở dạng key-value.
        """

        return {
            'id': self.id,
            'order_id': self.order_id,
            'product_id': self.product_id,
            'product_slug': self.product.slug if self.product else None,
            'product_name_snapshot': self.product_name_snapshot,
            'unit_price': float(self.unit_price),
            'quantity': self.quantity,
            'line_total': float(self.line_total),
            'is_reviewed': self.is_reviewed,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }