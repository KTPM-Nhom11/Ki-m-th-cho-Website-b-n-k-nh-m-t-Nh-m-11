"""Repository xử lý truy vấn dữ liệu cho bảng product_images.

Repository chỉ chứa các câu truy vấn CRUD thuần túy tới database,
không chứa bất kỳ business logic nào. Mọi quy tắc nghiệp vụ (VD: giới
hạn số lượng ảnh tối đa cho một sản phẩm, xử lý file upload) thuộc
trách nhiệm của tầng Service.
"""

from app.extensions import db
from app.models.product_image_model import ProductImage


class ProductImageRepository:
    """Repository thao tác dữ liệu với Model ProductImage."""

    @staticmethod
    def get_by_id(image_id):
        """Lấy một ProductImage theo id.

        Args:
            image_id: Id của ảnh cần lấy.

        Returns:
            ProductImage hoặc None nếu không tìm thấy.
        """

        return db.session.get(ProductImage, image_id)

    @staticmethod
    def get_by_product_id(product_id):
        """Lấy toàn bộ ảnh của một sản phẩm, sắp xếp theo thứ tự hiển thị.

        Args:
            product_id: Id của sản phẩm cần lấy ảnh.

        Returns:
            list[ProductImage]: Danh sách ảnh, sắp xếp theo sort_order
                tăng dần.
        """

        return (
            ProductImage.query
            .filter_by(product_id=product_id)
            .order_by(ProductImage.sort_order.asc())
            .all()
        )

    @staticmethod
    def get_primary_image(product_id):
        """Lấy ảnh đại diện chính của một sản phẩm.

        Args:
            product_id: Id của sản phẩm cần lấy ảnh đại diện.

        Returns:
            ProductImage hoặc None nếu sản phẩm chưa có ảnh nào được
                đánh dấu là ảnh chính.
        """

        return (
            ProductImage.query
            .filter_by(product_id=product_id, is_primary=True)
            .first()
        )

    @staticmethod
    def count_by_product_id(product_id):
        """Đếm số lượng ảnh hiện có của một sản phẩm.

        Args:
            product_id: Id của sản phẩm cần đếm ảnh.

        Returns:
            int: Số lượng ProductImage thuộc sản phẩm được chỉ định.
        """

        return ProductImage.query.filter_by(product_id=product_id).count()

    @staticmethod
    def unset_primary_for_product(product_id):
        """Bỏ đánh dấu ảnh chính của toàn bộ ảnh thuộc một sản phẩm.

        Thao tác này thường được gọi trước khi đánh dấu một ảnh khác
        làm ảnh chính mới, đảm bảo tại một thời điểm mỗi sản phẩm chỉ
        có duy nhất một ảnh chính. Đây là thao tác cập nhật dữ liệu
        thuần túy, không phải business logic.

        Args:
            product_id: Id của sản phẩm cần bỏ đánh dấu ảnh chính.
        """

        ProductImage.query.filter_by(
            product_id=product_id, is_primary=True
        ).update({'is_primary': False})

        db.session.commit()

    @staticmethod
    def create(product_image):
        """Thêm một ProductImage mới vào database.

        Args:
            product_image: Đối tượng ProductImage đã khởi tạo, chưa lưu.

        Returns:
            ProductImage: Đối tượng đã được lưu, kèm id tự sinh.
        """

        db.session.add(product_image)
        db.session.commit()

        return product_image

    @staticmethod
    def update(product_image):
        """Lưu lại các thay đổi của một ProductImage đã tồn tại.

        Args:
            product_image: Đối tượng ProductImage đã được chỉnh sửa.

        Returns:
            ProductImage: Đối tượng sau khi được cập nhật.
        """

        db.session.commit()

        return product_image

    @staticmethod
    def delete(product_image):
        """Xóa một ProductImage khỏi database.

        Args:
            product_image: Đối tượng ProductImage cần xóa.
        """

        db.session.delete(product_image)
        db.session.commit()

    @staticmethod
    def delete_all_by_product_id(product_id):
        """Xóa toàn bộ ảnh thuộc một sản phẩm.

        Args:
            product_id: Id của sản phẩm cần xóa toàn bộ ảnh.
        """

        ProductImage.query.filter_by(product_id=product_id).delete()
        db.session.commit()