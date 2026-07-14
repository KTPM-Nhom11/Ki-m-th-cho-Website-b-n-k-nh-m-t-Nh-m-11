"""Model ánh xạ bảng product_images trong cơ sở dữ liệu.

Bảng product_images lưu trữ nhiều ảnh cho mỗi sản phẩm, tách riêng khỏi
bảng products để tuân thủ chuẩn hóa 1NF (loại bỏ nhóm lặp).
"""

from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import validates

from app.extensions import db


class ProductImage(db.Model):
    """Model đại diện cho một ảnh của sản phẩm trong hệ thống.

    Tương ứng với bảng product_images trong database.sql:
        id INT PRIMARY KEY IDENTITY
        product_id INT FOREIGN KEY -> products.id NOT NULL
        image_url VARCHAR(255) NOT NULL
        is_primary BIT DEFAULT 0
        sort_order INT DEFAULT 0
        created_at DATETIME2 DEFAULT GETDATE()

    Relationship:
        product: N-1, mỗi ảnh thuộc về một sản phẩm duy nhất (qua backref
            'product' được khai báo tại Product.images).
    """

    __tablename__ = 'product_images'

    # Khóa chính, tự động tăng
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # Khóa ngoại tới products.id, bắt buộc, CASCADE khi xóa sản phẩm
    product_id = db.Column(
        db.Integer,
        db.ForeignKey('products.id', ondelete='CASCADE'),
        nullable=False,
    )

    # Đường dẫn lưu trữ ảnh trên server
    image_url = db.Column(db.String(255), nullable=False)

    # Đánh dấu ảnh đại diện chính của sản phẩm
    is_primary = db.Column(
        db.Boolean,
        nullable=False,
        server_default=text('0'),
        default=False,
    )

    # Thứ tự hiển thị ảnh trong gallery sản phẩm
    sort_order = db.Column(
        db.Integer,
        nullable=False,
        server_default=text('0'),
        default=0,
    )

    # Thời điểm tải ảnh lên hệ thống
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=text('GETDATE()'),
        default=datetime.utcnow,
    )

    @validates('image_url')
    def validate_image_url(self, key, value):
        """Kiểm tra đường dẫn ảnh không rỗng và không vượt quá độ dài.

        Args:
            key: Tên cột đang được validate ('image_url').
            value: Đường dẫn ảnh được gán.

        Returns:
            Đường dẫn ảnh đã loại bỏ khoảng trắng thừa.

        Raises:
            ValueError: Khi đường dẫn rỗng hoặc vượt quá 255 ký tự.
        """

        if value is None or not value.strip():
            raise ValueError('Đường dẫn ảnh (image_url) không được để trống.')

        normalized_value = value.strip()

        if len(normalized_value) > 255:
            raise ValueError('Đường dẫn ảnh (image_url) không được vượt quá 255 ký tự.')

        return normalized_value

    @validates('sort_order')
    def validate_sort_order(self, key, value):
        """Kiểm tra thứ tự sắp xếp không phải là số âm.

        Args:
            key: Tên cột đang được validate ('sort_order').
            value: Giá trị thứ tự được gán.

        Returns:
            Giá trị sort_order hợp lệ.

        Raises:
            ValueError: Khi giá trị là số âm.
        """

        if value is None:
            return 0

        if value < 0:
            raise ValueError('Thứ tự sắp xếp (sort_order) không được là số âm.')

        return value

    def __repr__(self):
        """Trả về chuỗi đại diện cho đối tượng ProductImage, phục vụ debug/log."""

        return f'<ProductImage id={self.id} product_id={self.product_id} is_primary={self.is_primary}>'

    def to_dict(self):
        """Chuyển đổi đối tượng ProductImage thành dictionary để trả về JSON.

        Returns:
            dict: Dữ liệu ảnh sản phẩm ở dạng key-value.
        """

        return {
            'id': self.id,
            'product_id': self.product_id,
            'image_url': self.image_url,
            'is_primary': self.is_primary,
            'sort_order': self.sort_order,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }