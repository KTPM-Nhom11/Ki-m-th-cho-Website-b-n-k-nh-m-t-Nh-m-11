"""Service xử lý toàn bộ business logic liên quan đến thương hiệu kính mắt.

Bao gồm: tạo/sửa/xóa thương hiệu, sinh slug tự động, và các quy tắc
ràng buộc trước khi cho phép xóa một thương hiệu.
"""

import re
import unicodedata

from app.models.brand_model import Brand
from app.repositories.brand_repository import BrandRepository

# Số lần thử tối đa khi sinh slug duy nhất bằng cách thêm hậu tố số
SLUG_SUFFIX_MAX_ATTEMPTS = 20


class BrandServiceError(Exception):
    """Lớp ngoại lệ cơ sở cho mọi lỗi nghiệp vụ thuộc BrandService."""


class BrandNotFoundError(BrandServiceError):
    """Được ném ra khi không tìm thấy thương hiệu với id được cung cấp."""


class DuplicateBrandNameError(BrandServiceError):
    """Được ném ra khi tên thương hiệu đã tồn tại trong hệ thống."""


class DuplicateSlugError(BrandServiceError):
    """Được ném ra khi không thể sinh được slug duy nhất sau nhiều lần thử."""


class BrandInUseError(BrandServiceError):
    """Được ném ra khi cố gắng xóa một thương hiệu đang được sản phẩm
    tham chiếu tới."""


class BrandService:
    """Service chứa toàn bộ business logic liên quan đến thương hiệu."""

    @staticmethod
    def _slugify(text_value):
        """Chuyển đổi một chuỗi văn bản thành slug hợp lệ.

        Args:
            text_value: Chuỗi văn bản gốc cần chuyển đổi (VD: tên
                thương hiệu).

        Returns:
            str: Slug hợp lệ tương ứng.
        """

        normalized = unicodedata.normalize('NFKD', text_value)
        without_accents = ''.join(
            char for char in normalized if not unicodedata.combining(char)
        )
        without_accents = without_accents.replace('đ', 'd').replace('Đ', 'D')

        lowered = without_accents.lower().strip()
        slug = re.sub(r'[^a-z0-9]+', '-', lowered)
        slug = re.sub(r'-+', '-', slug).strip('-')

        return slug

    @staticmethod
    def _generate_unique_slug(name, exclude_id=None):
        """Sinh một slug duy nhất dựa trên tên thương hiệu.

        Args:
            name: Tên thương hiệu dùng làm cơ sở sinh slug.
            exclude_id: Id thương hiệu cần loại trừ khi kiểm tra trùng.

        Returns:
            str: Slug duy nhất trong hệ thống.

        Raises:
            DuplicateSlugError: Khi không thể sinh được slug duy nhất
                sau SLUG_SUFFIX_MAX_ATTEMPTS lần thử.
        """

        base_slug = BrandService._slugify(name)

        if not BrandRepository.exists_by_slug(base_slug, exclude_id=exclude_id):
            return base_slug

        for attempt in range(2, SLUG_SUFFIX_MAX_ATTEMPTS + 2):
            candidate_slug = f'{base_slug}-{attempt}'

            if not BrandRepository.exists_by_slug(candidate_slug, exclude_id=exclude_id):
                return candidate_slug

        raise DuplicateSlugError(
            'Không thể sinh slug duy nhất cho thương hiệu này. Vui lòng đặt tên khác.'
        )

    @staticmethod
    def get_brand_by_id(brand_id):
        """Lấy thông tin một thương hiệu theo id.

        Args:
            brand_id: Id của thương hiệu cần lấy.

        Returns:
            Brand: Đối tượng Brand tương ứng.

        Raises:
            BrandNotFoundError: Khi không tìm thấy thương hiệu.
        """

        brand = BrandRepository.get_by_id(brand_id)

        if brand is None:
            raise BrandNotFoundError('Không tìm thấy thương hiệu với id được cung cấp.')

        return brand

    @staticmethod
    def get_brand_by_slug(slug):
        """Lấy thông tin một thương hiệu theo slug.

        Args:
            slug: Định danh URL của thương hiệu cần lấy.

        Returns:
            Brand: Đối tượng Brand tương ứng.

        Raises:
            BrandNotFoundError: Khi không tìm thấy thương hiệu.
        """

        brand = BrandRepository.get_by_slug(slug)

        if brand is None:
            raise BrandNotFoundError('Không tìm thấy thương hiệu với slug được cung cấp.')

        return brand

    @staticmethod
    def get_all_brands(is_active=None):
        """Lấy toàn bộ danh sách thương hiệu.

        Args:
            is_active: Lọc theo trạng thái kích hoạt, bỏ qua nếu None.

        Returns:
            list[Brand]: Danh sách Brand khớp điều kiện, sắp xếp theo
                tên tăng dần.
        """

        return BrandRepository.get_all(is_active=is_active)

    @staticmethod
    def create_brand(name, description=None, logo_url=None, is_active=True):
        """Tạo một thương hiệu mới trong hệ thống.

        Quy trình nghiệp vụ:
            1. Kiểm tra tên thương hiệu chưa tồn tại (không phân biệt
               hoa thường).
            2. Sinh slug tự động và đảm bảo duy nhất dựa trên tên.
            3. Tạo và lưu thương hiệu mới.

        Args:
            name: Tên thương hiệu.
            description: Mô tả thương hiệu, có thể là None.
            logo_url: Đường dẫn logo, có thể là None.
            is_active: Trạng thái hiển thị ban đầu.

        Returns:
            Brand: Đối tượng Brand vừa được tạo.

        Raises:
            DuplicateBrandNameError: Khi tên thương hiệu đã tồn tại.
            DuplicateSlugError: Khi không thể sinh slug duy nhất.
        """

        if BrandRepository.exists_by_name(name):
            raise DuplicateBrandNameError('Tên thương hiệu này đã tồn tại trong hệ thống.')

        unique_slug = BrandService._generate_unique_slug(name)

        new_brand = Brand(
            name=name,
            slug=unique_slug,
            description=description,
            logo_url=logo_url,
            is_active=is_active,
        )

        return BrandRepository.create(new_brand)

    @staticmethod
    def update_brand(brand_id, name=None, description=None, logo_url=None, is_active=None):
        """Cập nhật thông tin một thương hiệu đã tồn tại.

        Chỉ những trường được truyền vào (khác None) mới được cập nhật.
        Nếu tên thay đổi, slug sẽ được sinh lại tự động dựa trên tên mới.

        Args:
            brand_id: Id của thương hiệu cần cập nhật.
            name: Tên mới, bỏ qua nếu None.
            description: Mô tả mới, bỏ qua nếu None.
            logo_url: Đường dẫn logo mới, bỏ qua nếu None.
            is_active: Trạng thái hiển thị mới, bỏ qua nếu None.

        Returns:
            Brand: Đối tượng Brand sau khi được cập nhật.

        Raises:
            BrandNotFoundError: Khi không tìm thấy thương hiệu.
            DuplicateBrandNameError: Khi tên mới đã được sử dụng bởi
                thương hiệu khác.
            DuplicateSlugError: Khi không thể sinh slug duy nhất cho
                tên mới.
        """

        brand = BrandService.get_brand_by_id(brand_id)

        if name is not None and name != brand.name:
            if BrandRepository.exists_by_name(name, exclude_id=brand_id):
                raise DuplicateBrandNameError('Tên thương hiệu này đã được sử dụng.')

            brand.name = name
            brand.slug = BrandService._generate_unique_slug(name, exclude_id=brand_id)

        if description is not None:
            brand.description = description

        if logo_url is not None:
            brand.logo_url = logo_url

        if is_active is not None:
            brand.is_active = is_active

        return BrandRepository.update(brand)

    @staticmethod
    def delete_brand(brand_id):
        """Xóa một thương hiệu khỏi hệ thống.

        Chỉ cho phép xóa khi không còn sản phẩm nào tham chiếu tới
        thương hiệu này (ràng buộc RESTRICT ở tầng database).

        Args:
            brand_id: Id của thương hiệu cần xóa.

        Raises:
            BrandNotFoundError: Khi không tìm thấy thương hiệu.
            BrandInUseError: Khi thương hiệu còn sản phẩm tham chiếu tới.
        """

        brand = BrandService.get_brand_by_id(brand_id)

        product_count = BrandRepository.count_products(brand_id)

        if product_count > 0:
            raise BrandInUseError(
                f'Không thể xóa thương hiệu này vì đang có {product_count} sản phẩm thuộc thương hiệu.'
            )

        BrandRepository.delete(brand)

    @staticmethod
    def toggle_active_status(brand_id):
        """Đảo trạng thái hiển thị (kích hoạt/ẩn) của một thương hiệu.

        Args:
            brand_id: Id của thương hiệu cần đảo trạng thái.

        Returns:
            Brand: Đối tượng Brand sau khi trạng thái được đảo.

        Raises:
            BrandNotFoundError: Khi không tìm thấy thương hiệu.
        """

        brand = BrandService.get_brand_by_id(brand_id)
        brand.is_active = not brand.is_active

        return BrandRepository.update(brand)