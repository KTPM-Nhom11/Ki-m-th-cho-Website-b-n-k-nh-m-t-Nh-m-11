"""Model ánh xạ bảng banners trong cơ sở dữ liệu.

Bảng banners lưu trữ các banner quảng cáo hiển thị trên trang chủ và
các vị trí khác của website. Đây là bảng độc lập, không có khóa ngoại
tham chiếu tới bảng nào khác trong hệ thống.
"""

from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import validates

from app.extensions import db

# Các giá trị hợp lệ cho cột position, tương ứng CHECK constraint
VALID_POSITIONS = ('home_slider', 'home_middle', 'sidebar')


class Banner(db.Model):
    """Model đại diện cho banner quảng cáo trong hệ thống.

    Tương ứng với bảng banners trong database.sql:
        id INT PRIMARY KEY IDENTITY
        title VARCHAR(150) NOT NULL
        image_url VARCHAR(255) NOT NULL
        link_url VARCHAR(255) NULL
        position VARCHAR(20) DEFAULT 'home_slider'
            CHECK IN ('home_slider','home_middle','sidebar')
        sort_order INT DEFAULT 0
        is_active BIT DEFAULT 1
        start_date DATETIME2 NULL
        end_date DATETIME2 NULL
        created_at DATETIME2 DEFAULT GETDATE()

    Relationship:
        Không có. Đây là bảng độc lập, chỉ phục vụ mục đích hiển thị
        tĩnh trên giao diện, không tham gia vào bất kỳ quan hệ khóa
        ngoại nào với các bảng khác trong hệ thống.
    """

    __tablename__ = 'banners'

    # Khóa chính, tự động tăng
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # Tiêu đề banner, dùng cho mục đích quản lý nội bộ (Admin)
    title = db.Column(db.Unicode(150), nullable=False)

    # Đường dẫn ảnh banner
    image_url = db.Column(db.String(255), nullable=False)

    # Đường dẫn liên kết khi người dùng nhấp vào banner
    link_url = db.Column(db.String(255), nullable=True)

    # Vị trí hiển thị banner trên giao diện
    position = db.Column(
        db.String(20),
        nullable=False,
        server_default=text("'home_slider'"),
        default='home_slider',
    )

    # Thứ tự hiển thị banner trong cùng một vị trí
    sort_order = db.Column(
        db.Integer,
        nullable=False,
        server_default=text('0'),
        default=0,
    )

    # Trạng thái kích hoạt banner
    is_active = db.Column(
        db.Boolean,
        nullable=False,
        server_default=text('1'),
        default=True,
    )

    # Thời điểm bắt đầu hiển thị banner (phục vụ chạy chương trình theo thời gian)
    start_date = db.Column(db.DateTime, nullable=True)

    # Thời điểm kết thúc hiển thị banner
    end_date = db.Column(db.DateTime, nullable=True)

    # Thời điểm tạo banner
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=text('GETDATE()'),
        default=datetime.utcnow,
    )

    @validates('title')
    def validate_title(self, key, value):
        """Kiểm tra tiêu đề banner không rỗng và không vượt quá độ dài.

        Args:
            key: Tên cột đang được validate ('title').
            value: Tiêu đề được gán.

        Returns:
            Tiêu đề đã loại bỏ khoảng trắng thừa.

        Raises:
            ValueError: Khi tiêu đề rỗng hoặc vượt quá 150 ký tự.
        """

        if value is None or not value.strip():
            raise ValueError('Tiêu đề banner (title) không được để trống.')

        normalized_value = value.strip()

        if len(normalized_value) > 150:
            raise ValueError('Tiêu đề banner (title) không được vượt quá 150 ký tự.')

        return normalized_value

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

    @validates('link_url')
    def validate_link_url(self, key, value):
        """Kiểm tra độ dài đường dẫn liên kết không vượt quá giới hạn cột.

        Args:
            key: Tên cột đang được validate ('link_url').
            value: Đường dẫn liên kết được gán, có thể là None.

        Returns:
            Đường dẫn liên kết hợp lệ, hoặc None nếu không cung cấp.

        Raises:
            ValueError: Khi độ dài đường dẫn vượt quá 255 ký tự.
        """

        if value is None or value == '':
            return None

        if len(value) > 255:
            raise ValueError('Đường dẫn liên kết (link_url) không được vượt quá 255 ký tự.')

        return value

    @validates('position')
    def validate_position(self, key, value):
        """Kiểm tra vị trí hiển thị banner nằm trong danh sách hợp lệ.

        Args:
            key: Tên cột đang được validate ('position').
            value: Vị trí được gán.

        Returns:
            Vị trí hợp lệ.

        Raises:
            ValueError: Khi giá trị không thuộc VALID_POSITIONS.
        """

        if value is None or not value.strip():
            return 'home_slider'

        normalized_value = value.strip().lower()

        if normalized_value not in VALID_POSITIONS:
            raise ValueError(
                f'Vị trí banner (position) phải là một trong: {VALID_POSITIONS}.'
            )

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

    @validates('end_date')
    def validate_end_date(self, key, value):
        """Kiểm tra thời điểm kết thúc phải sau thời điểm bắt đầu.

        Lưu ý: nếu start_date chưa được gán trước khi gán end_date (thứ
        tự khởi tạo đối tượng), việc so sánh tại đây sẽ được bỏ qua và
        nên được xác thực lại ở tầng Service trước khi commit.

        Args:
            key: Tên cột đang được validate ('end_date').
            value: Thời điểm kết thúc được gán, có thể là None.

        Returns:
            Thời điểm kết thúc hợp lệ, hoặc None nếu không cung cấp.

        Raises:
            ValueError: Khi end_date nhỏ hơn hoặc bằng start_date.
        """

        if value is None:
            return None

        if self.start_date is not None and value <= self.start_date:
            raise ValueError(
                'Thời điểm kết thúc (end_date) phải sau thời điểm bắt đầu (start_date).'
            )

        return value

    @property
    def is_currently_displayable(self):
        """Kiểm tra banner có đang trong thời gian hiển thị hợp lệ hay không.

        Kết hợp trạng thái kích hoạt (is_active) và khoảng thời gian
        hiển thị (start_date, end_date). Nếu không thiết lập start_date
        hoặc end_date, coi như không giới hạn ở phía đó.

        Returns:
            bool: True nếu banner đang được kích hoạt và trong khoảng
                thời gian hiển thị hợp lệ tại thời điểm hiện tại.
        """

        if not self.is_active:
            return False

        now = datetime.utcnow()

        if self.start_date is not None and now < self.start_date:
            return False

        if self.end_date is not None and now > self.end_date:
            return False

        return True

    def __repr__(self):
        """Trả về chuỗi đại diện cho đối tượng Banner, phục vụ debug/log."""

        return f'<Banner id={self.id} title={self.title} position={self.position}>'

    def to_dict(self):
        """Chuyển đổi đối tượng Banner thành dictionary để trả về JSON.

        Returns:
            dict: Dữ liệu banner ở dạng key-value.
        """

        return {
            'id': self.id,
            'title': self.title,
            'image_url': self.image_url,
            'link_url': self.link_url,
            'position': self.position,
            'sort_order': self.sort_order,
            'is_active': self.is_active,
            'is_currently_displayable': self.is_currently_displayable,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }