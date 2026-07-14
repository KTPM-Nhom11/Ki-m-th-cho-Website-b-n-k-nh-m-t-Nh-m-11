"""Repository xử lý truy vấn dữ liệu cho bảng banners.

Repository chỉ chứa các câu truy vấn CRUD thuần túy tới database,
không chứa bất kỳ business logic nào. Mọi quy tắc nghiệp vụ (VD: kiểm
tra khoảng thời gian hiển thị hợp lệ) thuộc trách nhiệm của tầng Service.
"""

from datetime import datetime

from app.extensions import db
from app.models.banner_model import Banner


class BannerRepository:
    """Repository thao tác dữ liệu với Model Banner."""

    @staticmethod
    def get_by_id(banner_id):
        """Lấy một Banner theo id.

        Args:
            banner_id: Id của banner cần lấy.

        Returns:
            Banner hoặc None nếu không tìm thấy.
        """

        return db.session.get(Banner, banner_id)

    @staticmethod
    def get_all(is_active=None):
        """Lấy toàn bộ danh sách banner, có thể lọc theo trạng thái.

        Args:
            is_active: Lọc theo trạng thái kích hoạt, bỏ qua nếu None.

        Returns:
            list[Banner]: Danh sách Banner, sắp xếp theo sort_order tăng dần.
        """

        query = Banner.query

        if is_active is not None:
            query = query.filter(Banner.is_active == is_active)

        return query.order_by(Banner.sort_order.asc()).all()

    @staticmethod
    def get_by_position(position, only_displayable=True):
        """Lấy danh sách banner theo vị trí hiển thị cụ thể.

        Args:
            position: Vị trí hiển thị cần lọc (VD: 'home_slider').
            only_displayable: Nếu True, chỉ lấy banner đang kích hoạt
                và nằm trong khoảng thời gian hiển thị hợp lệ
                (start_date <= hiện tại <= end_date, hoặc không giới
                hạn nếu các trường này để trống).

        Returns:
            list[Banner]: Danh sách Banner khớp điều kiện, sắp xếp
                theo sort_order tăng dần.
        """

        query = Banner.query.filter(Banner.position == position)

        if only_displayable:
            now = datetime.utcnow()

            query = query.filter(Banner.is_active==True)
            query = query.filter(
                db.or_(Banner.start_date.is_(None), Banner.start_date <= now)
            )
            query = query.filter(
                db.or_(Banner.end_date.is_(None), Banner.end_date >= now)
            )

        return query.order_by(Banner.sort_order.asc()).all()

    @staticmethod
    def get_paginated_for_admin(page=1, per_page=20, position=None):
        """Lấy danh sách toàn bộ banner có phân trang, phục vụ Admin.

        Args:
            page: Số trang hiện tại.
            per_page: Số lượng bản ghi trên mỗi trang.
            position: Lọc theo vị trí hiển thị, bỏ qua nếu None.

        Returns:
            Pagination: Đối tượng phân trang chứa danh sách Banner khớp
                điều kiện lọc.
        """

        query = Banner.query

        if position is not None:
            query = query.filter(Banner.position == position)

        query = query.order_by(Banner.sort_order.asc())

        return query.paginate(page=page, per_page=per_page, error_out=False)

    @staticmethod
    def create(banner):
        """Thêm một Banner mới vào database.

        Args:
            banner: Đối tượng Banner đã được khởi tạo, chưa lưu vào
                database.

        Returns:
            Banner: Đối tượng Banner đã được lưu, kèm id được sinh tự động.
        """

        db.session.add(banner)
        db.session.commit()

        return banner

    @staticmethod
    def update(banner):
        """Lưu lại các thay đổi của một Banner đã tồn tại.

        Args:
            banner: Đối tượng Banner đã được chỉnh sửa thuộc tính.

        Returns:
            Banner: Đối tượng Banner sau khi được cập nhật.
        """

        db.session.commit()

        return banner

    @staticmethod
    def delete(banner):
        """Xóa một Banner khỏi database.

        Args:
            banner: Đối tượng Banner cần xóa.
        """

        db.session.delete(banner)
        db.session.commit()