"""Model ánh xạ bảng cart_items trong cơ sở dữ liệu.

Bảng cart_items lưu trữ từng dòng sản phẩm bên trong một giỏ hàng cụ thể.
Mỗi sản phẩm chỉ xuất hiện tối đa một dòng trong một giỏ hàng, đảm bảo
bằng ràng buộc UNIQUE trên cặp (cart_id, product_id).
"""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import text, UniqueConstraint
from sqlalchemy.orm import validates

from app.extensions import db


class CartItem(db.Model):
    """Model đại diện cho một dòng sản phẩm trong giỏ hàng.

    Tương ứng với bảng cart_items trong database.sql:
        id INT PRIMARY KEY IDENTITY
        cart_id INT FOREIGN KEY -> cart.id NOT NULL
        product_id INT FOREIGN KEY -> products.id NOT NULL
        quantity INT DEFAULT 1 NOT NULL
        unit_price DECIMAL(12,2) NOT NULL
        created_at DATETIME2 DEFAULT GETDATE()
        updated_at DATETIME2 DEFAULT GETDATE()
        UNIQUE (cart_id, product_id)

    Relationship:
        cart: N-1, mỗi dòng thuộc về một giỏ hàng duy nhất (qua backref
            'cart' được khai báo tại Cart.items).
        product: N-1, mỗi dòng tham chiếu tới một sản phẩm duy nhất (qua
            backref 'product' được khai báo tại Product.cart_items).

    Ghi chú chuẩn hóa:
        unit_price lưu lại giá sản phẩm tại thời điểm thêm vào giỏ hàng,
        không lấy trực tiếp từ Product.price mỗi lần hiển thị, nhằm
        tránh sai lệch khi giá sản phẩm thay đổi trong lúc khách hàng
        vẫn đang giữ sản phẩm trong giỏ.
    """

    __tablename__ = 'cart_items'
    __table_args__ = (
        UniqueConstraint('cart_id', 'product_id', name='uq_cart_product'),
    )

    # Khóa chính, tự động tăng
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # Khóa ngoại tới cart.id, bắt buộc, CASCADE khi xóa giỏ hàng
    cart_id = db.Column(
        db.Integer,
        db.ForeignKey('cart.id', ondelete='CASCADE'),
        nullable=False,
    )

    # Khóa ngoại tới products.id, bắt buộc, CASCADE khi xóa sản phẩm
    product_id = db.Column(
        db.Integer,
        db.ForeignKey('products.id', ondelete='CASCADE'),
        nullable=False,
    )

    # Số lượng sản phẩm được thêm vào giỏ, mặc định là 1
    quantity = db.Column(
        db.Integer,
        nullable=False,
        server_default=text('1'),
        default=1,
    )

    # Đơn giá tại thời điểm thêm vào giỏ hàng (snapshot giá)
    unit_price = db.Column(db.Numeric(12, 2), nullable=False)

    # Thời điểm thêm sản phẩm vào giỏ
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=text('GETDATE()'),
        default=datetime.utcnow,
    )

    # Thời điểm cập nhật gần nhất (VD: thay đổi số lượng)
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=text('GETDATE()'),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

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

    @property
    def line_total(self):
        """Tính tổng tiền của dòng sản phẩm (đơn giá nhân số lượng).

        Returns:
            Decimal: Thành tiền của dòng sản phẩm trong giỏ hàng.
        """

        return Decimal(str(self.unit_price)) * self.quantity

    def __repr__(self):
        """Trả về chuỗi đại diện cho đối tượng CartItem, phục vụ debug/log."""

        return (
            f'<CartItem id={self.id} cart_id={self.cart_id} '
            f'product_id={self.product_id} quantity={self.quantity}>'
        )

    def to_dict(self):
        """Chuyển đổi đối tượng CartItem thành dictionary để trả về JSON.

        Bao gồm thông tin cơ bản của sản phẩm liên quan (tên, ảnh đại
        diện) để Frontend không cần thực hiện thêm lời gọi khác khi
        hiển thị trang giỏ hàng.

        Returns:
            dict: Dữ liệu dòng sản phẩm trong giỏ hàng ở dạng key-value.
        """

        product = self.product

        return {
            'id': self.id,
            'cart_id': self.cart_id,
            'product_id': self.product_id,
            'product_name': product.name if product else None,
            'product_slug': product.slug if product else None,
            'product_image': (
                product.primary_image.image_url
                if product and product.primary_image
                else None
            ),
            'quantity': self.quantity,
            'unit_price': float(self.unit_price),
            'line_total': float(self.line_total),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }