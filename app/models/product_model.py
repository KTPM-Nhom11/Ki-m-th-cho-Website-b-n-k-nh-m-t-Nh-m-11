"""Model ánh xạ bảng products trong cơ sở dữ liệu.

Bảng products là bảng trung tâm của hệ thống, lưu trữ toàn bộ thông tin
sản phẩm kính mắt. Mỗi sản phẩm bắt buộc thuộc về một danh mục (category)
và một thương hiệu (brand).
"""

import re
from datetime import datetime
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.orm import validates

from app.extensions import db

# Biểu thức chính quy kiểm tra slug: chỉ gồm chữ thường, số và dấu gạch ngang
SLUG_REGEX = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')

# Biểu thức chính quy kiểm tra mã SKU: chữ hoa, số và dấu gạch ngang
SKU_REGEX = re.compile(r'^[A-Z0-9\-]+$')

# Các giá trị hợp lệ cho cột gender, tương ứng CHECK constraint trong database.sql
VALID_GENDERS = ('male', 'female', 'unisex')


class Product(db.Model):
    """Model đại diện cho sản phẩm kính mắt trong hệ thống.

    Tương ứng với bảng products trong database.sql:
        id INT PRIMARY KEY IDENTITY
        category_id INT FOREIGN KEY -> categories.id NOT NULL
        brand_id INT FOREIGN KEY -> brands.id NOT NULL
        name VARCHAR(150) NOT NULL
        slug VARCHAR(180) UNIQUE NOT NULL
        sku VARCHAR(50) UNIQUE NOT NULL
        description NVARCHAR(MAX) NULL
        frame_shape VARCHAR(50) NULL
        frame_material VARCHAR(50) NULL
        gender VARCHAR(10) DEFAULT 'unisex' CHECK IN ('male','female','unisex')
        price DECIMAL(12,2) NOT NULL
        sale_price DECIMAL(12,2) NULL
        stock_quantity INT DEFAULT 0
        is_active BIT DEFAULT 1
        view_count INT DEFAULT 0
        created_at DATETIME2 DEFAULT GETDATE()
        updated_at DATETIME2 DEFAULT GETDATE()

    Relationship:
        category: N-1, sản phẩm thuộc về một danh mục (qua backref của Category).
        brand: N-1, sản phẩm thuộc về một thương hiệu (qua backref của Brand).
        images: 1-N, một sản phẩm có nhiều ảnh (product_images).
        cart_items: 1-N, sản phẩm có thể xuất hiện trong nhiều giỏ hàng.
        order_items: 1-N, sản phẩm có thể xuất hiện trong nhiều đơn hàng.
        reviews: 1-N, một sản phẩm có nhiều đánh giá.
    """

    __tablename__ = 'products'

    # Khóa chính, tự động tăng
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # Khóa ngoại tới categories.id, bắt buộc, RESTRICT khi xóa danh mục
    category_id = db.Column(
        db.Integer,
        db.ForeignKey('categories.id', ondelete='RESTRICT'),
        nullable=False,
    )

    # Khóa ngoại tới brands.id, bắt buộc, RESTRICT khi xóa thương hiệu
    brand_id = db.Column(
        db.Integer,
        db.ForeignKey('brands.id', ondelete='RESTRICT'),
        nullable=False,
    )

    # Tên sản phẩm hiển thị cho khách hàng
    name = db.Column(db.Unicode(150), nullable=False)

    # Định danh dùng trong URL, bắt buộc và duy nhất
    slug = db.Column(db.String(180), unique=True, nullable=False)

    # Mã quản lý kho (Stock Keeping Unit), bắt buộc và duy nhất
    sku = db.Column(db.String(50), unique=True, nullable=False)

    # Mô tả chi tiết sản phẩm, không giới hạn độ dài (NVARCHAR(MAX))
    description = db.Column(db.UnicodeText, nullable=True)

    # Hình dáng gọng kính (VD: vuông, tròn, oval, phi công)
    frame_shape = db.Column(db.Unicode(50), nullable=True)

    # Chất liệu gọng kính (VD: nhựa, kim loại, titan, acetate)
    frame_material = db.Column(db.Unicode(50), nullable=True)

    # Giới tính phù hợp, mặc định unisex
    gender = db.Column(
        db.String(10),
        nullable=False,
        server_default=text("'unisex'"),
        default='unisex',
    )

    # Giá bán gốc của sản phẩm
    price = db.Column(db.Numeric(12, 2), nullable=False)

    # Giá khuyến mãi, có thể để trống nếu không giảm giá
    sale_price = db.Column(db.Numeric(12, 2), nullable=True)

    # Số lượng tồn kho hiện tại
    stock_quantity = db.Column(
        db.Integer,
        nullable=False,
        server_default=text('0'),
        default=0,
    )

    # Trạng thái hiển thị sản phẩm (còn bán / ngừng bán)
    is_active = db.Column(
        db.Boolean,
        nullable=False,
        server_default=text('1'),
        default=True,
    )

    # Số lượt xem sản phẩm, phục vụ thống kê sản phẩm phổ biến
    view_count = db.Column(
        db.Integer,
        nullable=False,
        server_default=text('0'),
        default=0,
    )

    # Thời điểm tạo sản phẩm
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

    # Quan hệ 1-N tới product_images, xóa Product thì xóa luôn ảnh (CASCADE)
    images = db.relationship(
        'ProductImage',
        backref='product',
        lazy='dynamic',
        cascade='all, delete-orphan',
        passive_deletes=True,
        order_by='ProductImage.sort_order',
    )

    # Quan hệ 1-N tới cart_items, xóa Product thì xóa luôn dòng giỏ hàng (CASCADE)
    cart_items = db.relationship(
        'CartItem',
        backref='product',
        lazy='dynamic',
        foreign_keys='CartItem.product_id',
    )

    # Quan hệ 1-N tới order_items, RESTRICT khi xóa Product (giữ lịch sử)
    order_items = db.relationship(
        'OrderItem',
        backref='product',
        lazy='dynamic',
        foreign_keys='OrderItem.product_id',
    )

    # Quan hệ 1-N tới reviews, xóa Product thì xóa luôn đánh giá (CASCADE)
    reviews = db.relationship(
        'Review',
        backref='product',
        lazy='dynamic',
        cascade='all, delete-orphan',
        passive_deletes=True,
    )

    @validates('name')
    def validate_name(self, key, value):
        """Kiểm tra tên sản phẩm không rỗng và không vượt quá độ dài.

        Args:
            key: Tên cột đang được validate ('name').
            value: Tên sản phẩm được gán.

        Returns:
            Tên sản phẩm đã loại bỏ khoảng trắng thừa.

        Raises:
            ValueError: Khi tên rỗng hoặc vượt quá 150 ký tự.
        """

        if value is None or not value.strip():
            raise ValueError('Tên sản phẩm (name) không được để trống.')

        normalized_value = value.strip()

        if len(normalized_value) > 150:
            raise ValueError('Tên sản phẩm (name) không được vượt quá 150 ký tự.')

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
            ValueError: Khi slug rỗng, sai định dạng hoặc vượt quá 180 ký tự.
        """

        if value is None or not value.strip():
            raise ValueError('Slug không được để trống.')

        normalized_value = value.strip().lower()

        if len(normalized_value) > 180:
            raise ValueError('Slug không được vượt quá 180 ký tự.')

        if not SLUG_REGEX.match(normalized_value):
            raise ValueError(
                'Slug chỉ được chứa chữ thường, số và dấu gạch ngang '
                '(VD: ray-ban-aviator-classic-rb3025).'
            )

        return normalized_value

    @validates('sku')
    def validate_sku(self, key, value):
        """Kiểm tra mã SKU đúng định dạng và không vượt quá độ dài.

        Args:
            key: Tên cột đang được validate ('sku').
            value: Mã SKU được gán.

        Returns:
            Mã SKU đã được chuẩn hóa về chữ hoa.

        Raises:
            ValueError: Khi SKU rỗng, sai định dạng hoặc vượt quá 50 ký tự.
        """

        if value is None or not value.strip():
            raise ValueError('Mã SKU (sku) không được để trống.')

        normalized_value = value.strip().upper()

        if len(normalized_value) > 50:
            raise ValueError('Mã SKU (sku) không được vượt quá 50 ký tự.')

        if not SKU_REGEX.match(normalized_value):
            raise ValueError(
                'Mã SKU (sku) chỉ được chứa chữ hoa, số và dấu gạch ngang '
                '(VD: EYE-0001).'
            )

        return normalized_value

    @validates('gender')
    def validate_gender(self, key, value):
        """Kiểm tra giá trị gender nằm trong danh sách hợp lệ.

        Args:
            key: Tên cột đang được validate ('gender').
            value: Giá trị giới tính được gán.

        Returns:
            Giá trị gender hợp lệ.

        Raises:
            ValueError: Khi giá trị không thuộc VALID_GENDERS.
        """

        if value is None or not value.strip():
            return 'unisex'

        normalized_value = value.strip().lower()

        if normalized_value not in VALID_GENDERS:
            raise ValueError(
                f'Giới tính (gender) phải là một trong các giá trị: {VALID_GENDERS}.'
            )

        return normalized_value

    @validates('price')
    def validate_price(self, key, value):
        """Kiểm tra giá bán phải là số dương lớn hơn 0.

        Args:
            key: Tên cột đang được validate ('price').
            value: Giá bán được gán.

        Returns:
            Giá bán hợp lệ dưới dạng Decimal.

        Raises:
            ValueError: Khi giá bán rỗng hoặc nhỏ hơn hoặc bằng 0.
        """

        if value is None:
            raise ValueError('Giá bán (price) không được để trống.')

        decimal_value = Decimal(str(value))

        if decimal_value <= 0:
            raise ValueError('Giá bán (price) phải lớn hơn 0.')

        return decimal_value

    @validates('sale_price')
    def validate_sale_price(self, key, value):
        """Kiểm tra giá khuyến mãi hợp lệ và nhỏ hơn giá bán gốc.

        Lưu ý: nếu cột price chưa được gán trước khi gán sale_price
        (thứ tự khởi tạo đối tượng), việc so sánh với self.price sẽ
        được bỏ qua tại đây và nên được xác thực lại ở tầng Service
        trước khi commit vào database.

        Args:
            key: Tên cột đang được validate ('sale_price').
            value: Giá khuyến mãi được gán, có thể là None.

        Returns:
            Giá khuyến mãi hợp lệ, hoặc None nếu không áp dụng khuyến mãi.

        Raises:
            ValueError: Khi giá khuyến mãi âm hoặc lớn hơn/bằng giá gốc.
        """

        if value is None:
            return None

        decimal_value = Decimal(str(value))

        if decimal_value <= 0:
            raise ValueError('Giá khuyến mãi (sale_price) phải lớn hơn 0.')

        if self.price is not None and decimal_value >= Decimal(str(self.price)):
            raise ValueError(
                'Giá khuyến mãi (sale_price) phải nhỏ hơn giá bán gốc (price).'
            )

        return decimal_value

    @validates('stock_quantity')
    def validate_stock_quantity(self, key, value):
        """Kiểm tra số lượng tồn kho không âm.

        Args:
            key: Tên cột đang được validate ('stock_quantity').
            value: Số lượng tồn kho được gán.

        Returns:
            Số lượng tồn kho hợp lệ.

        Raises:
            ValueError: Khi số lượng tồn kho là số âm.
        """

        if value is None:
            return 0

        if value < 0:
            raise ValueError('Số lượng tồn kho (stock_quantity) không được là số âm.')

        return value

    @validates('frame_shape', 'frame_material')
    def validate_frame_attributes(self, key, value):
        """Kiểm tra độ dài các thuộc tính mô tả gọng kính không vượt quá cột.

        Args:
            key: Tên cột đang được validate ('frame_shape' hoặc 'frame_material').
            value: Giá trị được gán, có thể là None.

        Returns:
            Giá trị hợp lệ đã loại bỏ khoảng trắng thừa, hoặc None.

        Raises:
            ValueError: Khi độ dài giá trị vượt quá 50 ký tự.
        """

        if value is None or value == '':
            return None

        normalized_value = value.strip()

        if len(normalized_value) > 50:
            raise ValueError(f'Trường {key} không được vượt quá 50 ký tự.')

        return normalized_value

    @property
    def current_price(self):
        """Trả về giá bán thực tế hiện tại của sản phẩm.

        Nếu sản phẩm đang có giá khuyến mãi (sale_price) hợp lệ, ưu tiên
        trả về sale_price. Ngược lại trả về giá gốc (price).

        Returns:
            Decimal: Giá bán thực tế đang áp dụng cho sản phẩm.
        """

        if self.sale_price is not None and self.sale_price > 0:
            return self.sale_price

        return self.price

    @property
    def is_in_stock(self):
        """Kiểm tra sản phẩm còn hàng trong kho hay không.

        Returns:
            bool: True nếu stock_quantity lớn hơn 0, ngược lại False.
        """

        return self.stock_quantity > 0

    @property
    def primary_image(self):
        """Trả về ảnh đại diện chính của sản phẩm.

        Returns:
            ProductImage hoặc None: Ảnh có is_primary=True nếu có, nếu
            không tồn tại ảnh nào được đánh dấu chính thì trả về ảnh đầu
            tiên theo thứ tự sort_order, hoặc None nếu sản phẩm chưa có
            ảnh nào.
        """

        primary = self.images.filter_by(is_primary=True).first()

        if primary is not None:
            return primary

        return self.images.first()

    def __repr__(self):
        """Trả về chuỗi đại diện cho đối tượng Product, phục vụ debug/log."""

        return f'<Product id={self.id} sku={self.sku} name={self.name}>'

    def to_dict(self, include_images=False):
        """Chuyển đổi đối tượng Product thành dictionary để trả về JSON.

        Args:
            include_images: Nếu True, bao gồm danh sách toàn bộ ảnh sản
                phẩm trong kết quả trả về.

        Returns:
            dict: Dữ liệu sản phẩm ở dạng key-value.
        """

        primary_image = self.primary_image

        data = {
            'id': self.id,
            'category_id': self.category_id,
            'brand_id': self.brand_id,
            'name': self.name,
            'slug': self.slug,
            'sku': self.sku,
            'description': self.description,
            'frame_shape': self.frame_shape,
            'frame_material': self.frame_material,
            'gender': self.gender,
            'price': float(self.price) if self.price is not None else None,
            'sale_price': float(self.sale_price) if self.sale_price is not None else None,
            'current_price': float(self.current_price) if self.current_price is not None else None,
            'stock_quantity': self.stock_quantity,
            'is_active': self.is_active,
            'is_in_stock': self.is_in_stock,
            'view_count': self.view_count,
            'primary_image_url': primary_image.image_url if primary_image else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

        if include_images:
            data['images'] = [image.to_dict() for image in self.images]

        return data