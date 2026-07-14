"""Model ánh xạ bảng brands trong cơ sở dữ liệu.

Bảng brands lưu trữ thông tin các thương hiệu kính mắt (Ray-Ban, Gucci,
Oakley...). Mỗi sản phẩm bắt buộc phải thuộc về một thương hiệu.
"""

import re
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import validates

from app.extensions import db

# Biểu thức chính quy kiểm tra slug: chỉ gồm chữ thường, số và dấu gạch ngang
SLUG_REGEX = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')


class Brand(db.Model):
    """Model đại diện cho thương hiệu kính mắt trong hệ thống.

    Tương ứng với bảng brands trong database.sql:
        id INT PRIMARY KEY IDENTITY
        name VARCHAR(100) UNIQUE NOT NULL
        slug VARCHAR(120) UNIQUE NOT NULL
        logo_url VARCHAR(255) NULL
        description VARCHAR(255) NULL
        is_active BIT DEFAULT 1
        created_at DATETIME2 DEFAULT GETDATE()

    Relationship:
        products: 1-N, một thương hiệu có thể có nhiều sản phẩm.
    """

    __tablename__ = 'brands'

    # Khóa chính, tự động tăng
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # Tên thương hiệu, bắt buộc và duy nhất
    name = db.Column(db.Unicode(100), unique=True, nullable=False)

    # Định danh dùng trong URL, bắt buộc và duy nhất
    slug = db.Column(db.String(120), unique=True, nullable=False)

    # Đường dẫn logo thương hiệu
    logo_url = db.Column(db.String(255), nullable=True)

    # Mô tả ngắn về thương hiệu
    description = db.Column(db.Unicode(255), nullable=True)

    # Trạng thái hiển thị của thương hiệu trên website
    is_active = db.Column(
        db.Boolean,
        nullable=False,
        server_default=text('1'),
        default=True,
    )

    # Thời điểm tạo thương hiệu
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=text('GETDATE()'),
        default=datetime.utcnow,
    )

    # Quan hệ 1-N tới products, không cho xóa Brand nếu còn sản phẩm
    # thuộc thương hiệu đó (RESTRICT được áp dụng ở tầng database.sql)
    products = db.relationship(
        'Product',
        backref='brand',
        lazy='dynamic',
        foreign_keys='Product.brand_id',
    )

    @validates('name')
    def validate_name(self, key, value):
        """Kiểm tra tên thương hiệu không rỗng và không vượt quá độ dài.

        Args:
            key: Tên cột đang được validate ('name').
            value: Tên thương hiệu được gán.

        Returns:
            Tên thương hiệu đã loại bỏ khoảng trắng thừa.

        Raises:
            ValueError: Khi tên rỗng hoặc vượt quá 100 ký tự.
        """

        if value is None or not value.strip():
            raise ValueError('Tên thương hiệu (name) không được để trống.')

        normalized_value = value.strip()

        if len(normalized_value) > 100:
            raise ValueError('Tên thương hiệu (name) không được vượt quá 100 ký tự.')

        return normalized_value

    @validates('slug')
    def validate_slug(self, key, value):
        """Kiểm tra slug đúng định dạng URL-friendly và không vượt độ dài.

        Args:
            key: Tên cột đang được validate ('slug').
            value: Slug được gán.

        Returns:
            Slug đã được chuẩn hóa về chữ thường.

        Raises:
            ValueError: Khi slug rỗng, sai định dạng hoặc vượt quá 120 ký tự.
        """

        if value is None or not value.strip():
            raise ValueError('Slug không được để trống.')

        normalized_value = value.strip().lower()

        if len(normalized_value) > 120:
            raise ValueError('Slug không được vượt quá 120 ký tự.')

        if not SLUG_REGEX.match(normalized_value):
            raise ValueError(
                'Slug chỉ được chứa chữ thường, số và dấu gạch ngang '
                '(VD: ray-ban).'
            )

        return normalized_value

    @validates('logo_url')
    def validate_logo_url(self, key, value):
        """Kiểm tra độ dài đường dẫn logo không vượt quá giới hạn cột.

        Args:
            key: Tên cột đang được validate ('logo_url').
            value: Đường dẫn logo được gán, có thể là None.

        Returns:
            Đường dẫn logo hợp lệ, hoặc None nếu không cung cấp.

        Raises:
            ValueError: Khi độ dài đường dẫn vượt quá 255 ký tự.
        """

        if value is not None and len(value) > 255:
            raise ValueError('Đường dẫn logo (logo_url) không được vượt quá 255 ký tự.')

        return value

    @validates('description')
    def validate_description(self, key, value):
        """Kiểm tra độ dài mô tả không vượt quá giới hạn của cột.

        Args:
            key: Tên cột đang được validate ('description').
            value: Mô tả được gán, có thể là None.

        Returns:
            Mô tả hợp lệ, hoặc None nếu không cung cấp.

        Raises:
            ValueError: Khi độ dài mô tả vượt quá 255 ký tự.
        """

        if value is not None and len(value) > 255:
            raise ValueError('Mô tả (description) không được vượt quá 255 ký tự.')

        return value

    def __repr__(self):
        """Trả về chuỗi đại diện cho đối tượng Brand, phục vụ debug/log."""

        return f'<Brand id={self.id} name={self.name}>'

    def to_dict(self):
        """Chuyển đổi đối tượng Brand thành dictionary để trả về JSON.

        Returns:
            dict: Dữ liệu thương hiệu ở dạng key-value.
        """

        return {
            'id': self.id,
            'name': self.name,
            'slug': self.slug,
            'logo_url': self.logo_url,
            'description': self.description,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }