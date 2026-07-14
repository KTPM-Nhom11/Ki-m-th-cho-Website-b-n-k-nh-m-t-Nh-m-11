"""Model ánh xạ bảng categories trong cơ sở dữ liệu.

Bảng categories lưu trữ danh mục sản phẩm (gọng kính, kính râm, kính áp
tròng...). Bảng có khả năng tự tham chiếu (self-reference) thông qua
parent_id để hỗ trợ cấu trúc danh mục cha - con.
"""

import re
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import validates

from app.extensions import db

# Biểu thức chính quy kiểm tra slug: chỉ gồm chữ thường, số và dấu gạch ngang
SLUG_REGEX = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')


class Category(db.Model):
    """Model đại diện cho danh mục sản phẩm trong hệ thống.

    Tương ứng với bảng categories trong database.sql:
        id INT PRIMARY KEY IDENTITY
        parent_id INT FOREIGN KEY -> categories.id NULL (self-reference)
        name VARCHAR(100) NOT NULL
        slug VARCHAR(120) UNIQUE NOT NULL
        description VARCHAR(255) NULL
        is_active BIT DEFAULT 1
        created_at DATETIME2 DEFAULT GETDATE()

    Relationship:
        parent: N-1, một danh mục con thuộc về một danh mục cha (hoặc None
            nếu là danh mục gốc).
        children: 1-N, một danh mục cha có thể có nhiều danh mục con.
        products: 1-N, một danh mục có thể chứa nhiều sản phẩm.
    """

    __tablename__ = 'categories'

    # Khóa chính, tự động tăng
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # Khóa ngoại tự tham chiếu tới categories.id, cho phép NULL (danh mục gốc)
    # ON DELETE SET NULL: xóa danh mục cha thì danh mục con không bị xóa,
    # chỉ mất liên kết cha (parent_id chuyển về NULL)
    parent_id = db.Column(
        db.Integer,
        db.ForeignKey('categories.id', ondelete='SET NULL'),
        nullable=True,
    )

    # Tên hiển thị của danh mục
    name = db.Column(db.Unicode(100), nullable=False)

    # Định danh dùng trong URL, bắt buộc và duy nhất
    slug = db.Column(db.String(120), unique=True, nullable=False)

    # Mô tả ngắn về danh mục
    description = db.Column(db.Unicode(255), nullable=True)

    # Trạng thái hiển thị của danh mục trên website
    is_active = db.Column(
        db.Boolean,
        nullable=False,
        server_default=text('1'),
        default=True,
    )

    # Thời điểm tạo danh mục
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=text('GETDATE()'),
        default=datetime.utcnow,
    )

    # Quan hệ tự tham chiếu: children là danh sách danh mục con của
    # danh mục hiện tại. remote_side chỉ định cột 'id' là phía "một" (cha)
    # trong quan hệ một-nhiều tự thân.
    children = db.relationship(
        'Category',
        backref=db.backref('parent', remote_side=[id]),
        lazy='dynamic',
    )

    # Quan hệ 1-N tới products, không cho xóa Category nếu còn sản phẩm
    # thuộc danh mục đó (RESTRICT được áp dụng ở tầng database.sql)
    products = db.relationship(
        'Product',
        backref='category',
        lazy='dynamic',
        foreign_keys='Product.category_id',
    )

    @validates('name')
    def validate_name(self, key, value):
        """Kiểm tra tên danh mục không rỗng và không vượt quá độ dài.

        Args:
            key: Tên cột đang được validate ('name').
            value: Tên danh mục được gán.

        Returns:
            Tên danh mục đã loại bỏ khoảng trắng thừa.

        Raises:
            ValueError: Khi tên rỗng hoặc vượt quá 100 ký tự.
        """

        if value is None or not value.strip():
            raise ValueError('Tên danh mục (name) không được để trống.')

        normalized_value = value.strip()

        if len(normalized_value) > 100:
            raise ValueError('Tên danh mục (name) không được vượt quá 100 ký tự.')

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
                '(VD: gong-kinh-can-nam).'
            )

        return normalized_value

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

    @validates('parent_id')
    def validate_parent_id(self, key, value):
        """Ngăn chặn danh mục tự tham chiếu chính mình làm danh mục cha.

        Lưu ý: việc kiểm tra này chỉ phát hiện được trường hợp id đã tồn
        tại (đối tượng đã được lưu vào database trước đó). Với đối tượng
        mới chưa có id, việc kiểm tra vòng lặp cha-con sâu hơn nên được
        thực hiện ở tầng Service, nơi có thể truy vấn toàn bộ cây danh mục.

        Args:
            key: Tên cột đang được validate ('parent_id').
            value: Id của danh mục cha được gán, có thể là None.

        Returns:
            Giá trị parent_id hợp lệ.

        Raises:
            ValueError: Khi parent_id trùng với id của chính danh mục hiện tại.
        """

        if value is not None and self.id is not None and value == self.id:
            raise ValueError('Danh mục không thể tự tham chiếu làm danh mục cha của chính nó.')

        return value

    def __repr__(self):
        """Trả về chuỗi đại diện cho đối tượng Category, phục vụ debug/log."""

        return f'<Category id={self.id} name={self.name}>'

    def to_dict(self, include_children=False):
        """Chuyển đổi đối tượng Category thành dictionary để trả về JSON.

        Args:
            include_children: Nếu True, bao gồm danh sách danh mục con
                trong kết quả trả về (dùng khi hiển thị menu dạng cây).

        Returns:
            dict: Dữ liệu danh mục ở dạng key-value.
        """

        data = {
            'id': self.id,
            'parent_id': self.parent_id,
            'name': self.name,
            'slug': self.slug,
            'description': self.description,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

        if include_children:
            data['children'] = [child.to_dict() for child in self.children]

        return data