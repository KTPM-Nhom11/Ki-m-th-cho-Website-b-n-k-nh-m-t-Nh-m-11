"""Model ánh xạ bảng news trong cơ sở dữ liệu.

Bảng news lưu trữ các bài viết tin tức, blog kiến thức về kính mắt và
thông tin khuyến mãi, được đăng tải bởi tài khoản có vai trò admin/staff.
"""

import re
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import validates

from app.extensions import db

# Biểu thức chính quy kiểm tra slug: chỉ gồm chữ thường, số và dấu gạch ngang
SLUG_REGEX = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')


class News(db.Model):
    """Model đại diện cho bài viết tin tức trong hệ thống.

    Tương ứng với bảng news trong database.sql:
        id INT PRIMARY KEY IDENTITY
        author_id INT FOREIGN KEY -> users.id NOT NULL
        title VARCHAR(200) NOT NULL
        slug VARCHAR(220) UNIQUE NOT NULL
        thumbnail_url VARCHAR(255) NULL
        summary VARCHAR(500) NULL
        content NVARCHAR(MAX) NOT NULL
        is_published BIT DEFAULT 0
        published_at DATETIME2 NULL
        created_at DATETIME2 DEFAULT GETDATE()
        updated_at DATETIME2 DEFAULT GETDATE()

    Relationship:
        author: N-1, bài viết được viết bởi một người dùng (qua backref
            'author' được khai báo tại User.news_articles). Về nghiệp vụ,
            author_id chỉ nên tham chiếu tới User có vai trò admin/staff;
            ràng buộc này được kiểm tra ở tầng Service, không đặt tại Model
            vì Model không nên truy vấn chéo sang bảng roles khi validate.
    """

    __tablename__ = 'news'

    # Khóa chính, tự động tăng
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # Khóa ngoại tới users.id, bắt buộc, RESTRICT khi xóa tác giả
    author_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='RESTRICT'),
        nullable=False,
    )

    # Tiêu đề bài viết
    title = db.Column(db.Unicode(200), nullable=False)

    # Định danh dùng trong URL, bắt buộc và duy nhất
    slug = db.Column(db.String(220), unique=True, nullable=False)

    # Đường dẫn ảnh đại diện bài viết
    thumbnail_url = db.Column(db.String(255), nullable=True)

    # Tóm tắt ngắn hiển thị ở trang danh sách bài viết
    summary = db.Column(db.Unicode(500), nullable=True)

    # Nội dung đầy đủ của bài viết, không giới hạn độ dài
    content = db.Column(db.UnicodeText, nullable=False)

    # Trạng thái xuất bản, mặc định False (chưa xuất bản, đang lưu nháp)
    is_published = db.Column(
        db.Boolean,
        nullable=False,
        server_default=text('0'),
        default=False,
    )

    # Thời điểm xuất bản chính thức, chỉ có giá trị khi is_published=True
    published_at = db.Column(db.DateTime, nullable=True)

    # Thời điểm tạo bài viết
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

    @validates('title')
    def validate_title(self, key, value):
        """Kiểm tra tiêu đề bài viết không rỗng và không vượt quá độ dài.

        Args:
            key: Tên cột đang được validate ('title').
            value: Tiêu đề được gán.

        Returns:
            Tiêu đề đã loại bỏ khoảng trắng thừa.

        Raises:
            ValueError: Khi tiêu đề rỗng hoặc vượt quá 200 ký tự.
        """

        if value is None or not value.strip():
            raise ValueError('Tiêu đề bài viết (title) không được để trống.')

        normalized_value = value.strip()

        if len(normalized_value) > 200:
            raise ValueError('Tiêu đề bài viết (title) không được vượt quá 200 ký tự.')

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
            ValueError: Khi slug rỗng, sai định dạng hoặc vượt quá 220 ký tự.
        """

        if value is None or not value.strip():
            raise ValueError('Slug không được để trống.')

        normalized_value = value.strip().lower()

        if len(normalized_value) > 220:
            raise ValueError('Slug không được vượt quá 220 ký tự.')

        if not SLUG_REGEX.match(normalized_value):
            raise ValueError(
                'Slug chỉ được chứa chữ thường, số và dấu gạch ngang '
                '(VD: chon-gong-kinh-phu-hop-khuon-mat).'
            )

        return normalized_value

    @validates('summary')
    def validate_summary(self, key, value):
        """Kiểm tra tóm tắt bài viết không vượt quá độ dài cho phép.

        Args:
            key: Tên cột đang được validate ('summary').
            value: Tóm tắt được gán, có thể là None.

        Returns:
            Tóm tắt hợp lệ, hoặc None nếu không cung cấp.

        Raises:
            ValueError: Khi độ dài tóm tắt vượt quá 500 ký tự.
        """

        if value is None or value == '':
            return None

        normalized_value = value.strip()

        if len(normalized_value) > 500:
            raise ValueError('Tóm tắt (summary) không được vượt quá 500 ký tự.')

        return normalized_value

    @validates('content')
    def validate_content(self, key, value):
        """Kiểm tra nội dung bài viết không được để trống.

        Args:
            key: Tên cột đang được validate ('content').
            value: Nội dung bài viết được gán.

        Returns:
            Nội dung bài viết đã loại bỏ khoảng trắng thừa.

        Raises:
            ValueError: Khi nội dung rỗng.
        """

        if value is None or not value.strip():
            raise ValueError('Nội dung bài viết (content) không được để trống.')

        return value.strip()

    @validates('thumbnail_url')
    def validate_thumbnail_url(self, key, value):
        """Kiểm tra độ dài đường dẫn ảnh đại diện không vượt quá giới hạn.

        Args:
            key: Tên cột đang được validate ('thumbnail_url').
            value: Đường dẫn ảnh được gán, có thể là None.

        Returns:
            Đường dẫn ảnh hợp lệ, hoặc None nếu không cung cấp.

        Raises:
            ValueError: Khi độ dài đường dẫn vượt quá 255 ký tự.
        """

        if value is None or value == '':
            return None

        if len(value) > 255:
            raise ValueError(
                'Đường dẫn ảnh đại diện (thumbnail_url) không được vượt quá 255 ký tự.'
            )

        return value

    def publish(self):
        """Xuất bản bài viết, đánh dấu is_published và ghi nhận thời điểm.

        Đây là hành vi đơn giản gắn liền trực tiếp với dữ liệu của đối
        tượng (chuyển đổi hai trường is_published và published_at cùng
        lúc để đảm bảo tính nhất quán), nên được đặt tại Model. Các quy
        tắc nghiệp vụ phức tạp hơn (VD: kiểm tra quyền xuất bản, gửi
        thông báo khi xuất bản) thuộc trách nhiệm của tầng Service.
        """

        self.is_published = True
        self.published_at = datetime.utcnow()

    def unpublish(self):
        """Gỡ xuất bản bài viết, đưa bài viết trở về trạng thái lưu nháp."""

        self.is_published = False
        self.published_at = None

    def __repr__(self):
        """Trả về chuỗi đại diện cho đối tượng News, phục vụ debug/log."""

        return f'<News id={self.id} title={self.title} is_published={self.is_published}>'

    def to_dict(self):
        """Chuyển đổi đối tượng News thành dictionary để trả về JSON.

        Returns:
            dict: Dữ liệu bài viết ở dạng key-value.
        """

        return {
            'id': self.id,
            'author_id': self.author_id,
            'author_name': self.author.full_name if self.author else None,
            'title': self.title,
            'slug': self.slug,
            'thumbnail_url': self.thumbnail_url,
            'summary': self.summary,
            'content': self.content,
            'is_published': self.is_published,
            'published_at': self.published_at.isoformat() if self.published_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }