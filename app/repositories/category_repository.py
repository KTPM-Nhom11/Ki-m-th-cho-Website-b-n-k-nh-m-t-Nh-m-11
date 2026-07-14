"""Repository xử lý truy vấn dữ liệu cho bảng categories.

Repository chỉ chứa các câu truy vấn CRUD thuần túy tới database,
không chứa bất kỳ business logic nào. Mọi quy tắc nghiệp vụ (VD: kiểm
tra slug đã tồn tại, kiểm tra vòng lặp cha-con) thuộc trách nhiệm của
tầng Service.
"""

from app.extensions import db
from app.models.category_model import Category


class CategoryRepository:
    """Repository thao tác dữ liệu với Model Category."""

    @staticmethod
    def get_by_id(category_id):
        """Lấy một Category theo id.

        Args:
            category_id: Id của danh mục cần lấy.

        Returns:
            Category hoặc None nếu không tìm thấy.
        """

        return db.session.get(Category, category_id)

    @staticmethod
    def get_by_slug(slug):
        """Lấy một Category theo slug.

        Args:
            slug: Định danh URL của danh mục cần tìm.

        Returns:
            Category hoặc None nếu không tìm thấy.
        """

        return Category.query.filter_by(slug=slug.strip().lower()).first()

    @staticmethod
    def exists_by_slug(slug, exclude_id=None):
        """Kiểm tra slug đã tồn tại trong hệ thống hay chưa.

        Args:
            slug: Định danh URL cần kiểm tra.
            exclude_id: Id danh mục cần loại trừ khỏi kiểm tra (dùng khi
                cập nhật một danh mục và muốn bỏ qua chính bản ghi đó).

        Returns:
            bool: True nếu slug đã tồn tại, ngược lại False.
        """

        query = Category.query.filter(
            db.func.lower(Category.slug) == slug.strip().lower()
        )

        if exclude_id is not None:
            query = query.filter(Category.id != exclude_id)

        return query.first() is not None

    @staticmethod
    def get_all(is_active=None):
        """Lấy toàn bộ danh sách danh mục, có thể lọc theo trạng thái.

        Args:
            is_active: Lọc theo trạng thái kích hoạt, bỏ qua nếu None.

        Returns:
            list[Category]: Danh sách Category, sắp xếp theo tên tăng dần.
        """

        query = Category.query

        if is_active is not None:
            query = query.filter(Category.is_active == is_active)

        return query.order_by(Category.name.asc()).all()

    @staticmethod
    def get_root_categories(is_active=None):
        """Lấy danh sách danh mục gốc (không có danh mục cha).

        Args:
            is_active: Lọc theo trạng thái kích hoạt, bỏ qua nếu None.

        Returns:
            list[Category]: Danh sách các Category có parent_id là None.
        """

        query = Category.query.filter(Category.parent_id.is_(None))

        if is_active is not None:
            query = query.filter(Category.is_active == is_active)

        return query.order_by(Category.name.asc()).all()

    @staticmethod
    def get_children(parent_id):
        """Lấy danh sách danh mục con trực tiếp của một danh mục cha.

        Args:
            parent_id: Id của danh mục cha.

        Returns:
            list[Category]: Danh sách các Category con trực tiếp.
        """

        return (
            Category.query
            .filter(Category.parent_id == parent_id)
            .order_by(Category.name.asc())
            .all()
        )

    @staticmethod
    def count_products(category_id):
        """Đếm số lượng sản phẩm hiện đang thuộc một danh mục cụ thể.

        Args:
            category_id: Id của danh mục cần đếm sản phẩm.

        Returns:
            int: Số lượng Product thuộc danh mục được chỉ định.
        """

        from app.models.product_model import Product

        return Product.query.filter_by(category_id=category_id).count()

    @staticmethod
    def create(category):
        """Thêm một Category mới vào database.

        Args:
            category: Đối tượng Category đã được khởi tạo, chưa lưu.

        Returns:
            Category: Đối tượng Category đã được lưu, kèm id tự sinh.
        """

        db.session.add(category)
        db.session.commit()

        return category

    @staticmethod
    def update(category):
        """Lưu lại các thay đổi của một Category đã tồn tại.

        Args:
            category: Đối tượng Category đã được chỉnh sửa thuộc tính.

        Returns:
            Category: Đối tượng Category sau khi được cập nhật.
        """

        db.session.commit()

        return category

    @staticmethod
    def delete(category):
        """Xóa một Category khỏi database.

        Args:
            category: Đối tượng Category cần xóa.
        """

        db.session.delete(category)
        db.session.commit()