"""Repository xử lý truy vấn dữ liệu cho bảng reviews.

Repository chỉ chứa các câu truy vấn CRUD và thống kê thuần túy tới
database, không chứa bất kỳ business logic nào. Mọi quy tắc nghiệp vụ
(VD: kiểm tra đã mua hàng trước khi cho đánh giá, kiểm duyệt nội dung)
thuộc trách nhiệm của tầng Service.
"""

from app.extensions import db
from app.models.review_model import Review


class ReviewRepository:
    """Repository thao tác dữ liệu với Model Review."""

    @staticmethod
    def get_by_id(review_id):
        """Lấy một Review theo id.

        Args:
            review_id: Id của đánh giá cần lấy.

        Returns:
            Review hoặc None nếu không tìm thấy.
        """

        return db.session.get(Review, review_id)

    @staticmethod
    def get_by_order_item_id(order_item_id):
        """Lấy Review tương ứng với một dòng đơn hàng cụ thể.

        Args:
            order_item_id: Id của dòng đơn hàng cần kiểm tra.

        Returns:
            Review hoặc None nếu dòng đơn hàng chưa được đánh giá.
        """

        return Review.query.filter_by(order_item_id=order_item_id).first()

    @staticmethod
    def get_by_product_id(product_id, page=1, per_page=10, only_visible=True):
        """Lấy danh sách đánh giá của một sản phẩm, có phân trang.

        Args:
            product_id: Id của sản phẩm cần lấy đánh giá.
            page: Số trang hiện tại.
            per_page: Số lượng bản ghi trên mỗi trang.
            only_visible: Nếu True, chỉ lấy các đánh giá đang hiển thị
                (is_visible=True). Dùng False khi Admin cần xem toàn bộ
                kể cả đánh giá đã bị ẩn.

        Returns:
            Pagination: Đối tượng phân trang chứa danh sách Review,
                sắp xếp theo thời gian tạo mới nhất trước.
        """

        query = Review.query.filter_by(product_id=product_id)

        if only_visible:
            query = query.filter(Review.is_visible == True)

        query = query.order_by(Review.created_at.desc())

        return query.paginate(page=page, per_page=per_page, error_out=False)

    @staticmethod
    def get_by_user_id(user_id):
        """Lấy toàn bộ đánh giá do một người dùng viết.

        Args:
            user_id: Id của người dùng cần lấy danh sách đánh giá.

        Returns:
            list[Review]: Danh sách Review của người dùng, sắp xếp
                theo thời gian tạo mới nhất trước.
        """

        return (
            Review.query
            .filter_by(user_id=user_id)
            .order_by(Review.created_at.desc())
            .all()
        )

    @staticmethod
    def get_paginated_for_admin(page=1, per_page=20, is_visible=None):
        """Lấy danh sách toàn bộ đánh giá có phân trang, phục vụ Admin.

        Args:
            page: Số trang hiện tại.
            per_page: Số lượng bản ghi trên mỗi trang.
            is_visible: Lọc theo trạng thái hiển thị, bỏ qua nếu None.

        Returns:
            Pagination: Đối tượng phân trang chứa danh sách Review khớp
                điều kiện lọc.
        """

        query = Review.query

        if is_visible is not None:
            query = query.filter(Review.is_visible == is_visible)

        query = query.order_by(Review.created_at.desc())

        return query.paginate(page=page, per_page=per_page, error_out=False)

    @staticmethod
    def calculate_average_rating(product_id):
        """Tính điểm đánh giá trung bình của một sản phẩm.

        Chỉ tính trên các đánh giá đang hiển thị (is_visible=True).

        Args:
            product_id: Id của sản phẩm cần tính điểm trung bình.

        Returns:
            float: Điểm trung bình làm tròn 1 chữ số thập phân, trả về
                0.0 nếu sản phẩm chưa có đánh giá nào.
        """

        average = (
            db.session.query(db.func.avg(Review.rating))
            .filter(Review.product_id == product_id)
            .filter(Review.is_visible == True)
            .scalar()
        )

        return round(float(average), 1) if average is not None else 0.0

    @staticmethod
    def count_by_product_id(product_id, only_visible=True):
        """Đếm số lượng đánh giá của một sản phẩm.

        Args:
            product_id: Id của sản phẩm cần đếm đánh giá.
            only_visible: Nếu True, chỉ đếm đánh giá đang hiển thị.

        Returns:
            int: Số lượng Review khớp điều kiện.
        """

        query = Review.query.filter_by(product_id=product_id)

        if only_visible:
            query = query.filter(Review.is_visible == True)

        return query.count()

    @staticmethod
    def count_by_rating(product_id, rating):
        """Đếm số lượng đánh giá theo từng mức sao cụ thể của một sản phẩm.

        Phục vụ hiển thị biểu đồ phân bố đánh giá (VD: 5 sao: 20 đánh
        giá, 4 sao: 10 đánh giá...).

        Args:
            product_id: Id của sản phẩm cần thống kê.
            rating: Mức sao cần đếm (giá trị từ 1 đến 5).

        Returns:
            int: Số lượng đánh giá có đúng mức sao được chỉ định.
        """

        return (
            Review.query
            .filter_by(product_id=product_id, rating=rating)
            .filter(Review.is_visible == True)
            .count()
        )

    @staticmethod
    def create(review):
        """Thêm một Review mới vào database.

        Args:
            review: Đối tượng Review đã được khởi tạo, chưa lưu vào database.

        Returns:
            Review: Đối tượng Review đã được lưu, kèm id được sinh tự động.
        """

        db.session.add(review)
        db.session.commit()

        return review

    @staticmethod
    def update(review):
        """Lưu lại các thay đổi của một Review đã tồn tại.

        Args:
            review: Đối tượng Review đã được chỉnh sửa thuộc tính.

        Returns:
            Review: Đối tượng Review sau khi được cập nhật.
        """

        db.session.commit()

        return review

    @staticmethod
    def delete(review):
        """Xóa một Review khỏi database.

        Args:
            review: Đối tượng Review cần xóa.
        """

        db.session.delete(review)
        db.session.commit()