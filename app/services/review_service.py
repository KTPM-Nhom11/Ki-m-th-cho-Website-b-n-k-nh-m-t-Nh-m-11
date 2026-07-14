"""Service xử lý toàn bộ business logic liên quan đến đánh giá sản phẩm.

Bao gồm: kiểm tra điều kiện "đã mua hàng" (verified purchase) trước khi
cho phép viết đánh giá, tạo/sửa/xóa đánh giá, tính điểm trung bình và
phân bố đánh giá theo sao, và các thao tác kiểm duyệt dành cho Admin
(ẩn/hiện đánh giá vi phạm).
"""

from app.models.review_model import Review
from app.repositories.review_repository import ReviewRepository
from app.repositories.order_item_repository import OrderItemRepository
from app.repositories.product_repository import ProductRepository


class ReviewServiceError(Exception):
    """Lớp ngoại lệ cơ sở cho mọi lỗi nghiệp vụ thuộc ReviewService."""


class ProductNotFoundError(ReviewServiceError):
    """Được ném ra khi sản phẩm cần đánh giá không tồn tại."""


class NoVerifiedPurchaseError(ReviewServiceError):
    """Được ném ra khi người dùng chưa từng mua sản phẩm này (hoặc đã
    đánh giá hết các lần mua trước đó), không đủ điều kiện viết đánh
    giá mới."""


class ReviewNotFoundError(ReviewServiceError):
    """Được ném ra khi không tìm thấy đánh giá với id được cung cấp."""


class ReviewOwnershipError(ReviewServiceError):
    """Được ném ra khi người dùng cố gắng sửa/xóa đánh giá không thuộc
    sở hữu của chính mình."""


class ReviewService:
    """Service chứa toàn bộ business logic liên quan đến đánh giá sản phẩm."""

    @staticmethod
    def get_product_reviews(product_id, page=1, per_page=10, only_visible=True):
        """Lấy danh sách đánh giá của một sản phẩm, có phân trang.

        Args:
            product_id: Id của sản phẩm cần lấy đánh giá.
            page: Số trang hiện tại.
            per_page: Số lượng bản ghi trên mỗi trang.
            only_visible: Nếu True, chỉ lấy đánh giá đang hiển thị.

        Returns:
            Pagination: Đối tượng phân trang chứa danh sách Review.
        """

        return ReviewRepository.get_by_product_id(
            product_id=product_id, page=page, per_page=per_page, only_visible=only_visible
        )

    @staticmethod
    def get_product_rating_summary(product_id):
        """Lấy tổng quan đánh giá của một sản phẩm: điểm trung bình,
        tổng số đánh giá, và phân bố theo từng mức sao.

        Args:
            product_id: Id của sản phẩm cần lấy tổng quan.

        Returns:
            dict: Bao gồm 'average_rating' (float), 'total_reviews'
                (int), và 'rating_distribution' (dict với key là mức
                sao từ 1 đến 5, value là số lượng đánh giá tương ứng).
        """

        rating_distribution = {
            star: ReviewRepository.count_by_rating(product_id, star)
            for star in range(1, 6)
        }

        return {
            'average_rating': ReviewRepository.calculate_average_rating(product_id),
            'total_reviews': ReviewRepository.count_by_product_id(product_id),
            'rating_distribution': rating_distribution,
        }

    @staticmethod
    def get_user_reviews(user_id):
        """Lấy toàn bộ đánh giá do một người dùng viết.

        Args:
            user_id: Id của người dùng cần lấy danh sách đánh giá.

        Returns:
            list[Review]: Danh sách Review của người dùng.
        """

        return ReviewRepository.get_by_user_id(user_id)

    @staticmethod
    def create_review(user_id, product_id, rating, comment=None):
        """Tạo một đánh giá mới cho sản phẩm.

        Quy trình nghiệp vụ:
            1. Kiểm tra sản phẩm tồn tại.
            2. Kiểm tra người dùng đã từng mua sản phẩm này và còn ít
               nhất một lần mua chưa được đánh giá (verified purchase).
            3. Liên kết đánh giá với dòng đơn hàng chưa được đánh giá
               tương ứng, để đánh dấu là "đã mua hàng".

        Args:
            user_id: Id của người dùng viết đánh giá.
            product_id: Id của sản phẩm được đánh giá.
            rating: Điểm đánh giá từ 1 đến 5.
            comment: Nội dung bình luận, có thể là None.

        Returns:
            Review: Đối tượng Review vừa được tạo.

        Raises:
            ProductNotFoundError: Khi sản phẩm không tồn tại.
            NoVerifiedPurchaseError: Khi người dùng chưa mua sản phẩm
                này, hoặc đã đánh giá hết toàn bộ số lần mua trước đó.
        """

        product = ProductRepository.get_by_id(product_id)

        if product is None:
            raise ProductNotFoundError('Sản phẩm không tồn tại hoặc đã bị gỡ khỏi hệ thống.')

        unreviewed_order_item = OrderItemRepository.get_unreviewed_by_user_and_product(
            user_id, product_id
        )

        if unreviewed_order_item is None:
            raise NoVerifiedPurchaseError(
                'Bạn chỉ có thể đánh giá sản phẩm đã mua và chưa được đánh giá trước đó.'
            )

        new_review = Review(
            product_id=product_id,
            user_id=user_id,
            order_item_id=unreviewed_order_item.id,
            rating=rating,
            comment=comment,
            is_visible=True,
        )

        return ReviewRepository.create(new_review)

    @staticmethod
    def _get_owned_review(user_id, review_id):
        """Lấy một đánh giá và xác minh đánh giá đó thuộc sở hữu của
        người dùng.

        Args:
            user_id: Id của người dùng yêu cầu thao tác.
            review_id: Id của đánh giá cần lấy.

        Returns:
            Review: Đối tượng Review khớp điều kiện.

        Raises:
            ReviewNotFoundError: Khi không tìm thấy đánh giá.
            ReviewOwnershipError: Khi đánh giá không thuộc sở hữu của
                người dùng được chỉ định.
        """

        review = ReviewRepository.get_by_id(review_id)

        if review is None:
            raise ReviewNotFoundError('Không tìm thấy đánh giá với id được cung cấp.')

        if review.user_id != user_id:
            raise ReviewOwnershipError('Đánh giá này không thuộc sở hữu của bạn.')

        return review

    @staticmethod
    def update_review(user_id, review_id, rating=None, comment=None):
        """Cập nhật nội dung một đánh giá đã tồn tại của người dùng.

        Args:
            user_id: Id của người dùng yêu cầu cập nhật.
            review_id: Id của đánh giá cần cập nhật.
            rating: Điểm đánh giá mới, bỏ qua nếu None.
            comment: Nội dung bình luận mới, bỏ qua nếu None.

        Returns:
            Review: Đối tượng Review sau khi được cập nhật.

        Raises:
            ReviewNotFoundError: Khi không tìm thấy đánh giá.
            ReviewOwnershipError: Khi đánh giá không thuộc sở hữu của
                người dùng.
        """

        review = ReviewService._get_owned_review(user_id, review_id)

        if rating is not None:
            review.rating = rating

        if comment is not None:
            review.comment = comment

        return ReviewRepository.update(review)

    @staticmethod
    def delete_review(user_id, review_id):
        """Xóa một đánh giá của người dùng.

        Args:
            user_id: Id của người dùng yêu cầu xóa.
            review_id: Id của đánh giá cần xóa.

        Raises:
            ReviewNotFoundError: Khi không tìm thấy đánh giá.
            ReviewOwnershipError: Khi đánh giá không thuộc sở hữu của
                người dùng.
        """

        review = ReviewService._get_owned_review(user_id, review_id)

        ReviewRepository.delete(review)

    @staticmethod
    def get_reviews_for_admin(page=1, per_page=20, is_visible=None):
        """Lấy danh sách toàn bộ đánh giá có phân trang, phục vụ Admin.

        Args:
            page: Số trang hiện tại.
            per_page: Số lượng bản ghi trên mỗi trang.
            is_visible: Lọc theo trạng thái hiển thị, bỏ qua nếu None.

        Returns:
            Pagination: Đối tượng phân trang chứa danh sách Review.
        """

        return ReviewRepository.get_paginated_for_admin(
            page=page, per_page=per_page, is_visible=is_visible
        )

    @staticmethod
    def hide_review(review_id):
        """Ẩn một đánh giá vi phạm, thực hiện bởi Admin.

        Args:
            review_id: Id của đánh giá cần ẩn.

        Returns:
            Review: Đối tượng Review sau khi được ẩn.

        Raises:
            ReviewNotFoundError: Khi không tìm thấy đánh giá.
        """

        review = ReviewRepository.get_by_id(review_id)

        if review is None:
            raise ReviewNotFoundError('Không tìm thấy đánh giá với id được cung cấp.')

        review.is_visible = False

        return ReviewRepository.update(review)

    @staticmethod
    def show_review(review_id):
        """Hiển thị lại một đánh giá đã bị ẩn trước đó, thực hiện bởi Admin.

        Args:
            review_id: Id của đánh giá cần hiển thị lại.

        Returns:
            Review: Đối tượng Review sau khi được hiển thị lại.

        Raises:
            ReviewNotFoundError: Khi không tìm thấy đánh giá.
        """

        review = ReviewRepository.get_by_id(review_id)

        if review is None:
            raise ReviewNotFoundError('Không tìm thấy đánh giá với id được cung cấp.')

        review.is_visible = True

        return ReviewRepository.update(review)

    @staticmethod
    def admin_delete_review(review_id):
        """Xóa vĩnh viễn một đánh giá, thực hiện bởi Admin.

        Khác với delete_review (dành cho chính chủ đánh giá), phương
        thức này không kiểm tra quyền sở hữu, vì Admin có quyền xóa
        bất kỳ đánh giá vi phạm nào.

        Args:
            review_id: Id của đánh giá cần xóa.

        Raises:
            ReviewNotFoundError: Khi không tìm thấy đánh giá.
        """

        review = ReviewRepository.get_by_id(review_id)

        if review is None:
            raise ReviewNotFoundError('Không tìm thấy đánh giá với id được cung cấp.')

        ReviewRepository.delete(review)