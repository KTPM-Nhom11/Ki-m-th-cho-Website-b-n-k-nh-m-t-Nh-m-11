"""Controller xử lý các Request/Response liên quan đến đánh giá sản phẩm.

Bao gồm các route công khai (xem đánh giá, tổng quan điểm trung bình),
route dành cho khách hàng đã đăng nhập (viết/sửa/xóa đánh giá của
chính mình), và route quản trị (kiểm duyệt đánh giá vi phạm) dành cho
Admin/Staff. Controller chỉ nhận Request, gọi ReviewService, và trả về
Response JSON chuẩn hóa.

RESTful endpoints:
    GET    /api/products/<product_id>/reviews          Xem đánh giá của sản phẩm
    GET    /api/products/<product_id>/reviews/summary   Tổng quan điểm đánh giá

    POST   /api/reviews                    Tạo đánh giá mới
    GET    /api/reviews/me                 Xem đánh giá của bản thân
    PUT    /api/reviews/<review_id>         Sửa đánh giá của bản thân
    DELETE /api/reviews/<review_id>         Xóa đánh giá của bản thân

    GET    /api/admin/reviews              Xem toàn bộ đánh giá (Admin/Staff)
    PUT    /api/admin/reviews/<review_id>/hide   Ẩn đánh giá vi phạm
    PUT    /api/admin/reviews/<review_id>/show   Hiển thị lại đánh giá
    DELETE /api/admin/reviews/<review_id>        Xóa vĩnh viễn đánh giá
"""

from flask import Blueprint, request
from flask_login import login_required, current_user

from app.services.review_service import (
    ReviewService,
    ProductNotFoundError,
    NoVerifiedPurchaseError,
    ReviewNotFoundError,
    ReviewOwnershipError,
)
from app.utils.response_helper import success_response, error_response, paginated_response
from app.utils.decorators import staff_or_admin_required

review_bp = Blueprint('review', __name__, url_prefix='/api')


@review_bp.route('/products/<int:product_id>/reviews', methods=['GET'])
def get_product_reviews(product_id):
    """Xem danh sách đánh giá của một sản phẩm, có phân trang.

    Args:
        product_id: Id của sản phẩm cần xem đánh giá.

    Query string parameters:
        page, per_page (tùy chọn).

    Returns:
        Response: 200 kèm danh sách đánh giá và metadata phân trang.
    """

    pagination = ReviewService.get_product_reviews(
        product_id=product_id,
        page=request.args.get('page', 1, type=int),
        per_page=request.args.get('per_page', 10, type=int),
        only_visible=True,
    )

    return paginated_response(
        items=pagination.items,
        pagination=pagination,
        message='Lấy danh sách đánh giá thành công.',
        serializer=lambda review: review.to_dict(),
    )


@review_bp.route('/products/<int:product_id>/reviews/summary', methods=['GET'])
def get_product_rating_summary(product_id):
    """Lấy tổng quan đánh giá của một sản phẩm: điểm trung bình, tổng
    số đánh giá, phân bố theo từng mức sao.

    Args:
        product_id: Id của sản phẩm cần lấy tổng quan.

    Returns:
        Response: 200 kèm dữ liệu tổng quan đánh giá.
    """

    summary = ReviewService.get_product_rating_summary(product_id)

    return success_response(message='Lấy tổng quan đánh giá thành công.', data=summary)


@review_bp.route('/reviews', methods=['POST'])
@login_required
def create_review():
    """Tạo một đánh giá mới cho sản phẩm.

    Request JSON body:
        product_id (int): Id của sản phẩm cần đánh giá.
        rating (int): Điểm đánh giá từ 1 đến 5.
        comment (str, tùy chọn): Nội dung bình luận.

    Returns:
        Response: 201 kèm đánh giá vừa tạo, 400 nếu thiếu dữ liệu, 403
            nếu chưa mua hàng hoặc đã đánh giá hết số lần mua, 404 nếu
            sản phẩm không tồn tại.
    """

    payload = request.get_json(silent=True) or {}

    product_id = payload.get('product_id')
    rating = payload.get('rating')
    comment = payload.get('comment')

    if not product_id or rating is None:
        return error_response(
            message='Vui lòng cung cấp product_id và rating.', status_code=400
        )

    try:
        new_review = ReviewService.create_review(
            user_id=current_user.id, product_id=product_id, rating=rating, comment=comment
        )
    except ProductNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except NoVerifiedPurchaseError as error:
        return error_response(message=str(error), status_code=403)
    except ValueError as error:
        return error_response(message=str(error), status_code=400)

    return success_response(
        message='Đánh giá sản phẩm thành công.',
        data=new_review.to_dict(),
        status_code=201,
    )


@review_bp.route('/reviews/me', methods=['GET'])
@login_required
def get_my_reviews():
    """Xem toàn bộ đánh giá do người dùng đang đăng nhập viết.

    Returns:
        Response: 200 kèm danh sách đánh giá của bản thân.
    """

    reviews = ReviewService.get_user_reviews(current_user.id)

    return success_response(
        message='Lấy danh sách đánh giá của bạn thành công.',
        data=[review.to_dict() for review in reviews],
    )


@review_bp.route('/reviews/<int:review_id>', methods=['PUT'])
@login_required
def update_review(review_id):
    """Sửa nội dung một đánh giá của người dùng đang đăng nhập.

    Args:
        review_id: Id của đánh giá cần sửa.

    Request JSON body:
        rating (int, tùy chọn): Điểm đánh giá mới.
        comment (str, tùy chọn): Nội dung bình luận mới.

    Returns:
        Response: 200 kèm đánh giá sau khi sửa, 403 nếu không thuộc sở
            hữu, 404 nếu không tìm thấy.
    """

    payload = request.get_json(silent=True) or {}

    try:
        updated_review = ReviewService.update_review(
            user_id=current_user.id,
            review_id=review_id,
            rating=payload.get('rating'),
            comment=payload.get('comment'),
        )
    except ReviewNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except ReviewOwnershipError as error:
        return error_response(message=str(error), status_code=403)
    except ValueError as error:
        return error_response(message=str(error), status_code=400)

    return success_response(
        message='Cập nhật đánh giá thành công.',
        data=updated_review.to_dict(),
    )


@review_bp.route('/reviews/<int:review_id>', methods=['DELETE'])
@login_required
def delete_review(review_id):
    """Xóa một đánh giá của người dùng đang đăng nhập.

    Args:
        review_id: Id của đánh giá cần xóa.

    Returns:
        Response: 200 nếu xóa thành công, 403 nếu không thuộc sở hữu,
            404 nếu không tìm thấy.
    """

    try:
        ReviewService.delete_review(current_user.id, review_id)
    except ReviewNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except ReviewOwnershipError as error:
        return error_response(message=str(error), status_code=403)

    return success_response(message='Xóa đánh giá thành công.')


@review_bp.route('/admin/reviews', methods=['GET'])
@staff_or_admin_required
def get_reviews_for_admin():
    """Lấy danh sách toàn bộ đánh giá có phân trang, phục vụ Admin/Staff.

    Query string parameters:
        page, per_page, is_visible (tùy chọn, giá trị 'true'/'false').

    Returns:
        Response: 200 kèm danh sách đánh giá và metadata phân trang.
    """

    is_visible_raw = request.args.get('is_visible')
    is_visible = None

    if is_visible_raw is not None:
        is_visible = is_visible_raw.lower() == 'true'

    pagination = ReviewService.get_reviews_for_admin(
        page=request.args.get('page', 1, type=int),
        per_page=request.args.get('per_page', 20, type=int),
        is_visible=is_visible,
    )

    return paginated_response(
        items=pagination.items,
        pagination=pagination,
        message='Lấy danh sách đánh giá thành công.',
        serializer=lambda review: review.to_dict(),
    )


@review_bp.route('/admin/reviews/<int:review_id>/hide', methods=['PUT'])
@staff_or_admin_required
def hide_review(review_id):
    """Ẩn một đánh giá vi phạm, thực hiện bởi Admin/Staff.

    Args:
        review_id: Id của đánh giá cần ẩn.

    Returns:
        Response: 200 kèm đánh giá sau khi được ẩn, 404 nếu không tìm thấy.
    """

    try:
        hidden_review = ReviewService.hide_review(review_id)
    except ReviewNotFoundError as error:
        return error_response(message=str(error), status_code=404)

    return success_response(message='Ẩn đánh giá thành công.', data=hidden_review.to_dict())


@review_bp.route('/admin/reviews/<int:review_id>/show', methods=['PUT'])
@staff_or_admin_required
def show_review(review_id):
    """Hiển thị lại một đánh giá đã bị ẩn, thực hiện bởi Admin/Staff.

    Args:
        review_id: Id của đánh giá cần hiển thị lại.

    Returns:
        Response: 200 kèm đánh giá sau khi hiển thị lại, 404 nếu không
            tìm thấy.
    """

    try:
        shown_review = ReviewService.show_review(review_id)
    except ReviewNotFoundError as error:
        return error_response(message=str(error), status_code=404)

    return success_response(message='Hiển thị lại đánh giá thành công.', data=shown_review.to_dict())


@review_bp.route('/admin/reviews/<int:review_id>', methods=['DELETE'])
@staff_or_admin_required
def admin_delete_review(review_id):
    """Xóa vĩnh viễn một đánh giá, thực hiện bởi Admin/Staff.

    Args:
        review_id: Id của đánh giá cần xóa.

    Returns:
        Response: 200 nếu xóa thành công, 404 nếu không tìm thấy.
    """

    try:
        ReviewService.admin_delete_review(review_id)
    except ReviewNotFoundError as error:
        return error_response(message=str(error), status_code=404)

    return success_response(message='Xóa đánh giá thành công.')