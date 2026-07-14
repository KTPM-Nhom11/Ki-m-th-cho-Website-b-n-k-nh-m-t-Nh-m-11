"""Service xử lý toàn bộ business logic liên quan đến danh mục sản phẩm.

Bao gồm: tạo/sửa/xóa danh mục, sinh slug tự động, kiểm tra vòng lặp
cha-con, và các quy tắc ràng buộc trước khi cho phép xóa một danh mục.
"""

import re
import unicodedata

from app.models.category_model import Category
from app.repositories.category_repository import CategoryRepository

# Số ký tự ngẫu nhiên được thêm vào slug khi phát hiện trùng lặp
SLUG_SUFFIX_MAX_ATTEMPTS = 20


class CategoryServiceError(Exception):
    """Lớp ngoại lệ cơ sở cho mọi lỗi nghiệp vụ thuộc CategoryService."""


class CategoryNotFoundError(CategoryServiceError):
    """Được ném ra khi không tìm thấy danh mục với id được cung cấp."""


class DuplicateSlugError(CategoryServiceError):
    """Được ném ra khi không thể sinh được slug duy nhất sau nhiều lần thử."""


class InvalidParentCategoryError(CategoryServiceError):
    """Được ném ra khi danh mục cha được chỉ định không hợp lệ (không
    tồn tại, hoặc gây ra vòng lặp cha-con)."""


class CategoryInUseError(CategoryServiceError):
    """Được ném ra khi cố gắng xóa một danh mục đang được sản phẩm
    hoặc danh mục con tham chiếu tới."""


class CategoryService:
    """Service chứa toàn bộ business logic liên quan đến danh mục sản phẩm."""

    @staticmethod
    def _slugify(text_value):
        """Chuyển đổi một chuỗi văn bản (có dấu tiếng Việt) thành slug.

        Quy trình: loại bỏ dấu tiếng Việt, chuyển về chữ thường, thay
        khoảng trắng và ký tự đặc biệt bằng dấu gạch ngang, loại bỏ các
        dấu gạch ngang liên tiếp.

        Args:
            text_value: Chuỗi văn bản gốc cần chuyển đổi (VD: tên danh mục).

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
        """Sinh một slug duy nhất dựa trên tên danh mục.

        Nếu slug cơ bản đã tồn tại, tự động thêm hậu tố số thứ tự
        (VD: gong-kinh-nam-2) cho đến khi tìm được slug chưa tồn tại.

        Args:
            name: Tên danh mục dùng làm cơ sở sinh slug.
            exclude_id: Id danh mục cần loại trừ khi kiểm tra trùng
                (dùng khi cập nhật một danh mục).

        Returns:
            str: Slug duy nhất trong hệ thống.

        Raises:
            DuplicateSlugError: Khi không thể sinh được slug duy nhất
                sau SLUG_SUFFIX_MAX_ATTEMPTS lần thử.
        """

        base_slug = CategoryService._slugify(name)

        if not CategoryRepository.exists_by_slug(base_slug, exclude_id=exclude_id):
            return base_slug

        for attempt in range(2, SLUG_SUFFIX_MAX_ATTEMPTS + 2):
            candidate_slug = f'{base_slug}-{attempt}'

            if not CategoryRepository.exists_by_slug(candidate_slug, exclude_id=exclude_id):
                return candidate_slug

        raise DuplicateSlugError(
            'Không thể sinh slug duy nhất cho danh mục này. Vui lòng đặt tên khác.'
        )

    @staticmethod
    def _is_descendant(potential_ancestor_id, category_id):
        """Kiểm tra một danh mục có phải là hậu duệ (con, cháu...) của
        một danh mục khác hay không.

        Dùng để ngăn chặn vòng lặp cha-con khi cập nhật parent_id (VD:
        gán một danh mục con làm cha của chính danh mục cha của nó).

        Args:
            potential_ancestor_id: Id của danh mục nghi ngờ là tổ tiên.
            category_id: Id của danh mục cần kiểm tra có phải hậu duệ
                của potential_ancestor_id hay không.

        Returns:
            bool: True nếu category_id là hậu duệ của potential_ancestor_id.
        """

        children = CategoryRepository.get_children(potential_ancestor_id)

        for child in children:
            if child.id == category_id:
                return True

            if CategoryService._is_descendant(child.id, category_id):
                return True

        return False

    @staticmethod
    def get_category_by_id(category_id):
        """Lấy thông tin một danh mục theo id.

        Args:
            category_id: Id của danh mục cần lấy.

        Returns:
            Category: Đối tượng Category tương ứng.

        Raises:
            CategoryNotFoundError: Khi không tìm thấy danh mục.
        """

        category = CategoryRepository.get_by_id(category_id)

        if category is None:
            raise CategoryNotFoundError('Không tìm thấy danh mục với id được cung cấp.')

        return category

    @staticmethod
    def get_category_by_slug(slug):
        """Lấy thông tin một danh mục theo slug.

        Args:
            slug: Định danh URL của danh mục cần lấy.

        Returns:
            Category: Đối tượng Category tương ứng.

        Raises:
            CategoryNotFoundError: Khi không tìm thấy danh mục.
        """

        category = CategoryRepository.get_by_slug(slug)

        if category is None:
            raise CategoryNotFoundError('Không tìm thấy danh mục với slug được cung cấp.')

        return category

    @staticmethod
    def get_category_tree(is_active=True):
        """Lấy toàn bộ cây danh mục (danh mục gốc kèm danh mục con).

        Phục vụ hiển thị menu điều hướng phân cấp trên giao diện.

        Args:
            is_active: Lọc theo trạng thái kích hoạt, mặc định chỉ lấy
                danh mục đang hiển thị. Truyền None để lấy cả hai.

        Returns:
            list[Category]: Danh sách danh mục gốc, mỗi phần tử có thể
                truy cập danh mục con thông qua thuộc tính `children`.
        """

        return CategoryRepository.get_root_categories(is_active=is_active)

    @staticmethod
    def get_all_categories(is_active=None):
        """Lấy toàn bộ danh sách danh mục dạng phẳng (không phân cấp).

        Phục vụ hiển thị dropdown chọn danh mục trong form quản trị.

        Args:
            is_active: Lọc theo trạng thái kích hoạt, bỏ qua nếu None.

        Returns:
            list[Category]: Danh sách toàn bộ Category khớp điều kiện.
        """

        return CategoryRepository.get_all(is_active=is_active)

    @staticmethod
    def create_category(name, description=None, parent_id=None, is_active=True):
        """Tạo một danh mục mới trong hệ thống.

        Quy trình nghiệp vụ:
            1. Nếu có parent_id, kiểm tra danh mục cha tồn tại.
            2. Sinh slug tự động và đảm bảo duy nhất dựa trên tên.
            3. Tạo và lưu danh mục mới.

        Args:
            name: Tên danh mục.
            description: Mô tả danh mục, có thể là None.
            parent_id: Id danh mục cha, None nếu là danh mục gốc.
            is_active: Trạng thái hiển thị ban đầu.

        Returns:
            Category: Đối tượng Category vừa được tạo.

        Raises:
            InvalidParentCategoryError: Khi parent_id được chỉ định
                nhưng không tồn tại trong hệ thống.
            DuplicateSlugError: Khi không thể sinh slug duy nhất.
        """

        if parent_id is not None:
            parent_category = CategoryRepository.get_by_id(parent_id)

            if parent_category is None:
                raise InvalidParentCategoryError('Danh mục cha được chỉ định không tồn tại.')

        unique_slug = CategoryService._generate_unique_slug(name)

        new_category = Category(
            name=name,
            slug=unique_slug,
            description=description,
            parent_id=parent_id,
            is_active=is_active,
        )

        return CategoryRepository.create(new_category)

    @staticmethod
    def update_category(category_id, name=None, description=None, parent_id=None, is_active=None):
        """Cập nhật thông tin một danh mục đã tồn tại.

        Chỉ những trường được truyền vào (khác None) mới được cập nhật.
        Nếu tên thay đổi, slug sẽ được sinh lại tự động dựa trên tên mới.

        Args:
            category_id: Id của danh mục cần cập nhật.
            name: Tên mới, bỏ qua nếu None.
            description: Mô tả mới, bỏ qua nếu None.
            parent_id: Id danh mục cha mới, bỏ qua nếu None. Truyền
                giá trị đặc biệt -1 để gỡ bỏ danh mục cha (đưa về danh
                mục gốc), vì None đã được dùng để biểu thị "không thay đổi".
            is_active: Trạng thái hiển thị mới, bỏ qua nếu None.

        Returns:
            Category: Đối tượng Category sau khi được cập nhật.

        Raises:
            CategoryNotFoundError: Khi không tìm thấy danh mục.
            InvalidParentCategoryError: Khi parent_id mới không tồn
                tại, trùng với chính danh mục hiện tại, hoặc gây ra
                vòng lặp cha-con (gán một danh mục con làm cha của
                chính danh mục cha nó).
            DuplicateSlugError: Khi không thể sinh slug duy nhất cho
                tên mới.
        """

        category = CategoryService.get_category_by_id(category_id)

        if name is not None and name != category.name:
            category.name = name
            category.slug = CategoryService._generate_unique_slug(name, exclude_id=category_id)

        if description is not None:
            category.description = description

        if parent_id is not None:
            new_parent_id = None if parent_id == -1 else parent_id

            if new_parent_id is not None:
                if new_parent_id == category_id:
                    raise InvalidParentCategoryError(
                        'Danh mục không thể tự tham chiếu làm danh mục cha của chính nó.'
                    )

                parent_category = CategoryRepository.get_by_id(new_parent_id)

                if parent_category is None:
                    raise InvalidParentCategoryError('Danh mục cha được chỉ định không tồn tại.')

                if CategoryService._is_descendant(category_id, new_parent_id):
                    raise InvalidParentCategoryError(
                        'Không thể gán danh mục con làm danh mục cha, vì sẽ tạo ra vòng lặp.'
                    )

            category.parent_id = new_parent_id

        if is_active is not None:
            category.is_active = is_active

        return CategoryRepository.update(category)

    @staticmethod
    def delete_category(category_id):
        """Xóa một danh mục khỏi hệ thống.

        Quy trình nghiệp vụ:
            1. Kiểm tra danh mục không còn sản phẩm nào tham chiếu tới
               (ràng buộc RESTRICT ở tầng database).
            2. Kiểm tra danh mục không còn danh mục con nào (để tránh
               danh mục con bị mất liên kết cha một cách khó kiểm soát,
               yêu cầu người quản trị xử lý danh mục con trước).

        Args:
            category_id: Id của danh mục cần xóa.

        Raises:
            CategoryNotFoundError: Khi không tìm thấy danh mục.
            CategoryInUseError: Khi danh mục còn sản phẩm hoặc danh
                mục con tham chiếu tới.
        """

        category = CategoryService.get_category_by_id(category_id)

        product_count = CategoryRepository.count_products(category_id)

        if product_count > 0:
            raise CategoryInUseError(
                f'Không thể xóa danh mục này vì đang có {product_count} sản phẩm thuộc danh mục.'
            )

        children = CategoryRepository.get_children(category_id)

        if len(children) > 0:
            raise CategoryInUseError(
                'Không thể xóa danh mục này vì vẫn còn danh mục con bên trong. '
                'Vui lòng xóa hoặc di chuyển danh mục con trước.'
            )

        CategoryRepository.delete(category)

    @staticmethod
    def toggle_active_status(category_id):
        """Đảo trạng thái hiển thị (kích hoạt/ẩn) của một danh mục.

        Args:
            category_id: Id của danh mục cần đảo trạng thái.

        Returns:
            Category: Đối tượng Category sau khi trạng thái được đảo.

        Raises:
            CategoryNotFoundError: Khi không tìm thấy danh mục.
        """

        category = CategoryService.get_category_by_id(category_id)
        category.is_active = not category.is_active

        return CategoryRepository.update(category)