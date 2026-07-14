"""Repository xử lý truy vấn dữ liệu cho bảng brands.

Repository chỉ chứa các câu truy vấn CRUD thuần túy tới database,
không chứa bất kỳ business logic nào. Mọi quy tắc nghiệp vụ (VD: kiểm
tra tên/slug đã tồn tại trước khi tạo mới) thuộc trách nhiệm của tầng
Service.
"""

from app.extensions import db
from app.models.brand_model import Brand


class BrandRepository:
    """Repository thao tác dữ liệu với Model Brand."""

    @staticmethod
    def get_by_id(brand_id):
        """Lấy một Brand theo id.

        Args:
            brand_id: Id của thương hiệu cần lấy.

        Returns:
            Brand hoặc None nếu không tìm thấy.
        """

        return db.session.get(Brand, brand_id)

    @staticmethod
    def get_by_slug(slug):
        """Lấy một Brand theo slug.

        Args:
            slug: Định danh URL của thương hiệu cần tìm.

        Returns:
            Brand hoặc None nếu không tìm thấy.
        """

        return Brand.query.filter_by(slug=slug.strip().lower()).first()

    @staticmethod
    def get_by_name(name):
        """Lấy một Brand theo tên (không phân biệt hoa thường).

        Args:
            name: Tên thương hiệu cần tìm.

        Returns:
            Brand hoặc None nếu không tìm thấy.
        """

        return Brand.query.filter(
            db.func.lower(Brand.name) == name.strip().lower()
        ).first()

    @staticmethod
    def exists_by_slug(slug, exclude_id=None):
        """Kiểm tra slug đã tồn tại trong hệ thống hay chưa.

        Args:
            slug: Định danh URL cần kiểm tra.
            exclude_id: Id thương hiệu cần loại trừ khỏi kiểm tra (dùng
                khi cập nhật một thương hiệu và muốn bỏ qua chính bản
                ghi đó).

        Returns:
            bool: True nếu slug đã tồn tại, ngược lại False.
        """

        query = Brand.query.filter(
            db.func.lower(Brand.slug) == slug.strip().lower()
        )

        if exclude_id is not None:
            query = query.filter(Brand.id != exclude_id)

        return query.first() is not None

    @staticmethod
    def exists_by_name(name, exclude_id=None):
        """Kiểm tra tên thương hiệu đã tồn tại trong hệ thống hay chưa.

        Args:
            name: Tên thương hiệu cần kiểm tra.
            exclude_id: Id thương hiệu cần loại trừ khỏi kiểm tra.

        Returns:
            bool: True nếu tên đã tồn tại, ngược lại False.
        """

        query = Brand.query.filter(
            db.func.lower(Brand.name) == name.strip().lower()
        )

        if exclude_id is not None:
            query = query.filter(Brand.id != exclude_id)

        return query.first() is not None

    @staticmethod
    def get_all(is_active=None):
        """Lấy toàn bộ danh sách thương hiệu, có thể lọc theo trạng thái.

        Args:
            is_active: Lọc theo trạng thái kích hoạt, bỏ qua nếu None.

        Returns:
            list[Brand]: Danh sách Brand, sắp xếp theo tên tăng dần.
        """

        query = Brand.query

        if is_active is not None:
            query = query.filter(Brand.is_active == is_active)

        return query.order_by(Brand.name.asc()).all()

    @staticmethod
    def count_products(brand_id):
        """Đếm số lượng sản phẩm hiện đang thuộc một thương hiệu cụ thể.

        Args:
            brand_id: Id của thương hiệu cần đếm sản phẩm.

        Returns:
            int: Số lượng Product thuộc thương hiệu được chỉ định.
        """

        from app.models.product_model import Product

        return Product.query.filter_by(brand_id=brand_id).count()

    @staticmethod
    def create(brand):
        """Thêm một Brand mới vào database.

        Args:
            brand: Đối tượng Brand đã được khởi tạo, chưa lưu vào database.

        Returns:
            Brand: Đối tượng Brand đã được lưu, kèm id được sinh tự động.
        """

        db.session.add(brand)
        db.session.commit()

        return brand

    @staticmethod
    def update(brand):
        """Lưu lại các thay đổi của một Brand đã tồn tại.

        Args:
            brand: Đối tượng Brand đã được chỉnh sửa thuộc tính.

        Returns:
            Brand: Đối tượng Brand sau khi được cập nhật.
        """

        db.session.commit()

        return brand

    @staticmethod
    def delete(brand):
        """Xóa một Brand khỏi database.

        Args:
            brand: Đối tượng Brand cần xóa.
        """

        db.session.delete(brand)
        db.session.commit()