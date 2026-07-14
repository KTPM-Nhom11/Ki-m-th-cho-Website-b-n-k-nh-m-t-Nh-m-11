"""Service xử lý toàn bộ business logic liên quan đến banner quảng cáo.

Bao gồm: tạo/sửa/xóa banner, kiểm tra khoảng thời gian hiển thị hợp
lệ, và truy vấn banner theo vị trí phục vụ hiển thị trên giao diện.
"""

from datetime import datetime

from app.models.banner_model import Banner
from app.repositories.banner_repository import BannerRepository

# Các vị trí hiển thị hợp lệ trong hệ thống
VALID_POSITIONS = ('home_slider', 'home_middle', 'sidebar')


class BannerServiceError(Exception):
    """Lớp ngoại lệ cơ sở cho mọi lỗi nghiệp vụ thuộc BannerService."""


class BannerNotFoundError(BannerServiceError):
    """Được ném ra khi không tìm thấy banner với id được cung cấp."""


class InvalidDateRangeError(BannerServiceError):
    """Được ném ra khi khoảng thời gian hiển thị không hợp lệ (thời
    điểm kết thúc không sau thời điểm bắt đầu)."""


class InvalidPositionError(BannerServiceError):
    """Được ném ra khi vị trí hiển thị được chỉ định không hợp lệ."""


class BannerService:
    """Service chứa toàn bộ business logic liên quan đến banner quảng cáo."""

    @staticmethod
    def _validate_date_range(start_date, end_date):
        """Kiểm tra khoảng thời gian hiển thị hợp lệ.

        Args:
            start_date: Thời điểm bắt đầu hiển thị, có thể là None.
            end_date: Thời điểm kết thúc hiển thị, có thể là None.

        Raises:
            InvalidDateRangeError: Khi cả hai đều được cung cấp và
                end_date không sau start_date.
        """

        if start_date is not None and end_date is not None and end_date <= start_date:
            raise InvalidDateRangeError(
                'Thời điểm kết thúc hiển thị phải sau thời điểm bắt đầu hiển thị.'
            )

    @staticmethod
    def get_banner_by_id(banner_id):
        """Lấy thông tin một banner theo id.

        Args:
            banner_id: Id của banner cần lấy.

        Returns:
            Banner: Đối tượng Banner tương ứng.

        Raises:
            BannerNotFoundError: Khi không tìm thấy banner.
        """

        banner = BannerRepository.get_by_id(banner_id)

        if banner is None:
            raise BannerNotFoundError('Không tìm thấy banner với id được cung cấp.')

        return banner

    @staticmethod
    def get_banners_by_position(position):
        """Lấy danh sách banner đang hiển thị hợp lệ tại một vị trí cụ thể.

        Chỉ trả về các banner đang được kích hoạt (is_active=True) và
        nằm trong khoảng thời gian hiển thị hợp lệ tại thời điểm hiện
        tại, phục vụ hiển thị trực tiếp trên giao diện công khai.

        Args:
            position: Vị trí hiển thị cần lấy ('home_slider',
                'home_middle', 'sidebar').

        Returns:
            list[Banner]: Danh sách Banner khớp điều kiện, sắp xếp
                theo sort_order tăng dần.

        Raises:
            InvalidPositionError: Khi vị trí được chỉ định không hợp lệ.
        """

        if position not in VALID_POSITIONS:
            raise InvalidPositionError(
                f'Vị trí banner phải là một trong: {VALID_POSITIONS}.'
            )

        return BannerRepository.get_by_position(position, only_displayable=True)

    @staticmethod
    def get_banners_for_admin(page=1, per_page=20, position=None):
        """Lấy danh sách toàn bộ banner có phân trang, phục vụ Admin.

        Khác với get_banners_by_position, phương thức này trả về toàn
        bộ banner bất kể trạng thái kích hoạt hay thời gian hiển thị,
        để Admin có thể quản lý toàn diện.

        Args:
            page: Số trang hiện tại.
            per_page: Số lượng bản ghi trên mỗi trang.
            position: Lọc theo vị trí hiển thị, bỏ qua nếu None.

        Returns:
            Pagination: Đối tượng phân trang chứa danh sách Banner.
        """

        return BannerRepository.get_paginated_for_admin(
            page=page, per_page=per_page, position=position
        )

    @staticmethod
    def create_banner(title, image_url, position='home_slider', link_url=None, sort_order=0, start_date=None, end_date=None, is_active=True):
        """Tạo một banner mới trong hệ thống.

        Quy trình nghiệp vụ:
            1. Kiểm tra vị trí hiển thị hợp lệ.
            2. Kiểm tra khoảng thời gian hiển thị hợp lệ (nếu có).
            3. Tạo và lưu banner mới.

        Args:
            title: Tiêu đề banner (dùng cho mục đích quản lý nội bộ).
            image_url: Đường dẫn ảnh banner.
            position: Vị trí hiển thị, mặc định 'home_slider'.
            link_url: Đường dẫn liên kết khi nhấp vào banner, có thể là None.
            sort_order: Thứ tự hiển thị, mặc định 0.
            start_date: Thời điểm bắt đầu hiển thị, có thể là None
                (không giới hạn).
            end_date: Thời điểm kết thúc hiển thị, có thể là None
                (không giới hạn).
            is_active: Trạng thái kích hoạt ban đầu, mặc định True.

        Returns:
            Banner: Đối tượng Banner vừa được tạo.

        Raises:
            InvalidPositionError: Khi vị trí hiển thị không hợp lệ.
            InvalidDateRangeError: Khi khoảng thời gian hiển thị không hợp lệ.
        """

        if position not in VALID_POSITIONS:
            raise InvalidPositionError(
                f'Vị trí banner phải là một trong: {VALID_POSITIONS}.'
            )

        BannerService._validate_date_range(start_date, end_date)

        new_banner = Banner(
            title=title,
            image_url=image_url,
            link_url=link_url,
            position=position,
            sort_order=sort_order,
            start_date=start_date,
            end_date=end_date,
            is_active=is_active,
        )

        return BannerRepository.create(new_banner)

    @staticmethod
    def update_banner(banner_id, title=None, image_url=None, link_url=None, position=None, sort_order=None, start_date=None, end_date=None, is_active=None):
        """Cập nhật thông tin một banner đã tồn tại.

        Chỉ những trường được truyền vào (khác None) mới được cập nhật.

        Args:
            banner_id: Id của banner cần cập nhật.
            title: Tiêu đề mới, bỏ qua nếu None.
            image_url: Đường dẫn ảnh mới, bỏ qua nếu None.
            link_url: Đường dẫn liên kết mới, bỏ qua nếu None.
            position: Vị trí hiển thị mới, bỏ qua nếu None.
            sort_order: Thứ tự hiển thị mới, bỏ qua nếu None.
            start_date: Thời điểm bắt đầu mới, bỏ qua nếu None.
            end_date: Thời điểm kết thúc mới, bỏ qua nếu None.
            is_active: Trạng thái kích hoạt mới, bỏ qua nếu None.

        Returns:
            Banner: Đối tượng Banner sau khi được cập nhật.

        Raises:
            BannerNotFoundError: Khi không tìm thấy banner.
            InvalidPositionError: Khi vị trí hiển thị mới không hợp lệ.
            InvalidDateRangeError: Khi khoảng thời gian hiển thị mới
                không hợp lệ.
        """

        banner = BannerService.get_banner_by_id(banner_id)

        if position is not None:
            if position not in VALID_POSITIONS:
                raise InvalidPositionError(
                    f'Vị trí banner phải là một trong: {VALID_POSITIONS}.'
                )
            banner.position = position

        effective_start_date = start_date if start_date is not None else banner.start_date
        effective_end_date = end_date if end_date is not None else banner.end_date

        if start_date is not None or end_date is not None:
            BannerService._validate_date_range(effective_start_date, effective_end_date)

        if start_date is not None:
            banner.start_date = start_date

        if end_date is not None:
            banner.end_date = end_date

        if title is not None:
            banner.title = title

        if image_url is not None:
            banner.image_url = image_url

        if link_url is not None:
            banner.link_url = link_url

        if sort_order is not None:
            banner.sort_order = sort_order

        if is_active is not None:
            banner.is_active = is_active

        return BannerRepository.update(banner)

    @staticmethod
    def toggle_active_status(banner_id):
        """Đảo trạng thái kích hoạt (hiện/ẩn) của một banner.

        Args:
            banner_id: Id của banner cần đảo trạng thái.

        Returns:
            Banner: Đối tượng Banner sau khi trạng thái được đảo.

        Raises:
            BannerNotFoundError: Khi không tìm thấy banner.
        """

        banner = BannerService.get_banner_by_id(banner_id)
        banner.is_active = not banner.is_active

        return BannerRepository.update(banner)

    @staticmethod
    def delete_banner(banner_id):
        """Xóa một banner khỏi hệ thống.

        Args:
            banner_id: Id của banner cần xóa.

        Raises:
            BannerNotFoundError: Khi không tìm thấy banner.
        """

        banner = BannerService.get_banner_by_id(banner_id)

        BannerRepository.delete(banner)