"""Model ánh xạ bảng reviews trong cơ sở dữ liệu.

Bảng reviews lưu trữ đánh giá của khách hàng đối với sản phẩm. Mỗi
đánh giá có thể được liên kết với một order_item cụ thể để xác minh
đây là đánh giá từ khách hàng đã thực sự mua sản phẩm (verified
purchase). Mỗi order_item chỉ được đánh giá tối đa một lần.
"""

from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import validates

from app.extensions import db

# Giới hạn điểm đánh giá hợp lệ (thang điểm sao từ 1 đến 5)
MIN_RATING = 1
MAX_RATING = 5


class Review(db.Model):
    """Model đại diện cho đánh giá sản phẩm của khách hàng.

    Tương ứng với bảng reviews trong database.sql:
        id INT PRIMARY KEY IDENTITY
        product_id INT FOREIGN KEY -> products.id NOT NULL
        user_id INT FOREIGN KEY -> users.id NOT NULL
        order_item_id INT FOREIGN KEY -> order_items.id NULL, UNIQUE
        rating TINYINT NOT NULL CHECK (rating >= 1 AND rating <= 5)
        comment NVARCHAR(MAX) NULL
        is_visible BIT DEFAULT 1
        created_at DATETIME2 DEFAULT GETDATE()
        updated_at DATETIME2 DEFAULT GETDATE()

    Relationship:
        product: N-1, đánh giá thuộc về một sản phẩm (qua backref
            'product' được khai báo tại Product.reviews).
        user: N-1, đánh giá được viết bởi một người dùng (qua backref
            'user' được khai báo tại User.reviews).
        order_item: 1-1 (0..1), đánh giá có thể liên kết với một dòng
            đơn hàng cụ thể để xác minh đã mua hàng (qua backref
            'order_item' được khai báo tại OrderItem.review).
    """

    __tablename__ = 'reviews'

    # Khóa chính, tự động tăng
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # Khóa ngoại tới products.id, bắt buộc, CASCADE khi xóa sản phẩm
    product_id = db.Column(
        db.Integer,
        db.ForeignKey('products.id', ondelete='CASCADE'),
        nullable=False,
    )

    # Khóa ngoại tới users.id, bắt buộc, CASCADE khi xóa người dùng
    user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
    )

    # Khóa ngoại tới order_items.id, có thể để trống, duy nhất (đảm bảo
    # mỗi lần mua chỉ được đánh giá một lần), SET NULL khi order_item bị xóa
    order_item_id = db.Column(
        db.Integer,
        db.ForeignKey('order_items.id', ondelete='SET NULL'),
        unique=True,
        nullable=True,
    )

    # Điểm đánh giá theo thang sao từ 1 đến 5
    rating = db.Column(db.SmallInteger, nullable=False)

    # Nội dung bình luận của khách hàng
    comment = db.Column(db.UnicodeText, nullable=True)

    # Trạng thái hiển thị đánh giá (dùng để Admin ẩn đánh giá vi phạm)
    is_visible = db.Column(
        db.Boolean,
        nullable=False,
        server_default=text('1'),
        default=True,
    )

    # Thời điểm tạo đánh giá
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=text('GETDATE()'),
        default=datetime.utcnow,
    )

    # Thời điểm cập nhật gần nhất (khi khách hàng sửa đánh giá)
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=text('GETDATE()'),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    @validates('rating')
    def validate_rating(self, key, value):
        """Kiểm tra điểm đánh giá nằm trong khoảng cho phép (1 đến 5).

        Args:
            key: Tên cột đang được validate ('rating').
            value: Điểm đánh giá được gán.

        Returns:
            Điểm đánh giá hợp lệ dưới dạng số nguyên.

        Raises:
            ValueError: Khi điểm đánh giá rỗng hoặc nằm ngoài khoảng
                từ MIN_RATING đến MAX_RATING.
        """

        if value is None:
            raise ValueError('Điểm đánh giá (rating) không được để trống.')

        try:
            int_value = int(value)
        except (TypeError, ValueError) as error:
            raise ValueError('Điểm đánh giá (rating) phải là một số nguyên.') from error

        if int_value < MIN_RATING or int_value > MAX_RATING:
            raise ValueError(
                f'Điểm đánh giá (rating) phải nằm trong khoảng từ '
                f'{MIN_RATING} đến {MAX_RATING}.'
            )

        return int_value

    @validates('comment')
    def validate_comment(self, key, value):
        """Kiểm tra nội dung bình luận không chứa khoảng trắng thừa.

        Bảng reviews sử dụng kiểu NVARCHAR(MAX) cho comment nên không
        có giới hạn độ dài cụ thể cần kiểm tra ở đây; việc kiểm tra nội
        dung không phù hợp (spam, ngôn từ xấu) thuộc trách nhiệm của
        tầng Service khi tích hợp bộ lọc nội dung.

        Args:
            key: Tên cột đang được validate ('comment').
            value: Nội dung bình luận được gán, có thể là None.

        Returns:
            Nội dung bình luận đã loại bỏ khoảng trắng thừa, hoặc None.
        """

        if value is None:
            return None

        normalized_value = value.strip()

        return normalized_value if normalized_value else None

    def __repr__(self):
        """Trả về chuỗi đại diện cho đối tượng Review, phục vụ debug/log."""

        return (
            f'<Review id={self.id} product_id={self.product_id} '
            f'user_id={self.user_id} rating={self.rating}>'
        )

    def to_dict(self):
        """Chuyển đổi đối tượng Review thành dictionary để trả về JSON.

        Bao gồm tên người đánh giá để Frontend hiển thị trực tiếp mà
        không cần thực hiện thêm lời gọi tra cứu User riêng.

        Returns:
            dict: Dữ liệu đánh giá ở dạng key-value.
        """

        return {
            'id': self.id,
            'product_id': self.product_id,
            'user_id': self.user_id,
            'reviewer_name': self.user.full_name if self.user else None,
            'order_item_id': self.order_item_id,
            'is_verified_purchase': self.order_item_id is not None,
            'rating': self.rating,
            'comment': self.comment,
            'is_visible': self.is_visible,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }