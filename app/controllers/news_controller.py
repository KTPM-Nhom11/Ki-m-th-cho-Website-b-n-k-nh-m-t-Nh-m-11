"""Controller xử lý các Request/Response liên quan đến bài viết tin tức.

Bao gồm các route công khai (xem danh sách/chi tiết bài viết đã xuất
bản) dành cho khách hàng, và các route quản trị (tạo/sửa/xóa bài viết,
xuất bản/gỡ xuất bản) dành cho Admin/Staff. Controller chỉ nhận
Request, gọi NewsService, và trả về Response JSON chuẩn hóa.

RESTful endpoints:
    GET    /api/news                       Danh sách bài viết đã xuất bản
    GET    /api/news/recent                Bài viết mới nhất
    GET    /api/news/<slug>                 Chi tiết bài viết theo slug

    GET    /api/admin/news                 Danh sách toàn bộ bài viết (Admin/Staff)
    POST   /api/admin/news                 Tạo bài viết mới
    PUT    /api/admin/news/<news_id>        Cập nhật bài viết
    PUT    /api/admin/news/<news_id>/publish     Xuất bản bài viết
    PUT    /api/admin/news/<news_id>/unpublish   Gỡ xuất bản bài viết
    DELETE /api/admin/news/<news_id>        Xóa bài viết
"""

from flask import Blueprint, request
from flask_login import current_user

from app.services.news_service import (
    NewsService,
    NewsNotFoundError,
    DuplicateSlugError,
    InvalidAuthorError,
)
from app.utils.response_helper import success_response, error_response, paginated_response
from app.utils.decorators import staff_or_admin_required

news_bp = Blueprint('news_api', __name__, url_prefix='/api')


@news_bp.route('/news', methods=['GET'])
def get_published_news():
    """Lấy danh sách bài viết đã xuất bản, có phân trang.

    Query string parameters:
        page, per_page (tùy chọn).

    Returns:
        Response: 200 kèm danh sách bài viết và metadata phân trang.
    """

    pagination = NewsService.get_published_news_paginated(
        page=request.args.get('page', 1, type=int),
        per_page=request.args.get('per_page', 10, type=int),
    )

    return paginated_response(
        items=pagination.items,
        pagination=pagination,
        message='Lấy danh sách bài viết thành công.',
        serializer=lambda news: news.to_dict(),
    )


@news_bp.route('/news/recent', methods=['GET'])
def get_recent_news():
    """Lấy danh sách bài viết mới xuất bản gần đây nhất.

    Query string parameters:
        limit (int, tùy chọn): Số lượng bài viết tối đa, mặc định 5.

    Returns:
        Response: 200 kèm danh sách bài viết mới nhất.
    """

    limit = request.args.get('limit', 5, type=int)
    recent_news = NewsService.get_recent_news(limit=limit)

    return success_response(
        message='Lấy danh sách bài viết mới nhất thành công.',
        data=[news.to_dict() for news in recent_news],
    )


@news_bp.route('/news/<string:slug>', methods=['GET'])
def get_news_detail(slug):
    """Xem chi tiết một bài viết đã xuất bản theo slug.

    Args:
        slug: Định danh URL của bài viết.

    Returns:
        Response: 200 kèm chi tiết bài viết, 404 nếu không tìm thấy
            hoặc bài viết chưa được xuất bản.
    """

    try:
        news = NewsService.get_published_news_by_slug(slug)
    except NewsNotFoundError as error:
        return error_response(message=str(error), status_code=404)

    return success_response(message='Lấy chi tiết bài viết thành công.', data=news.to_dict())


@news_bp.route('/admin/news', methods=['GET'])
@staff_or_admin_required
def get_news_for_admin():
    """Lấy danh sách toàn bộ bài viết có phân trang, phục vụ Admin/Staff.

    Query string parameters:
        page, per_page, is_published (tùy chọn, giá trị 'true'/'false').

    Returns:
        Response: 200 kèm danh sách bài viết và metadata phân trang.
    """

    is_published_raw = request.args.get('is_published')
    is_published = None

    if is_published_raw is not None:
        is_published = is_published_raw.lower() == 'true'

    pagination = NewsService.get_news_for_admin(
        page=request.args.get('page', 1, type=int),
        per_page=request.args.get('per_page', 20, type=int),
        is_published=is_published,
    )

    return paginated_response(
        items=pagination.items,
        pagination=pagination,
        message='Lấy danh sách bài viết thành công.',
        serializer=lambda news: news.to_dict(),
    )


@news_bp.route('/admin/news', methods=['POST'])
@staff_or_admin_required
def create_news():
    """Tạo một bài viết mới, thực hiện bởi Admin/Staff.

    Request JSON body:
        title (str), content (str) bắt buộc.
        summary (str, tùy chọn), thumbnail_url (str, tùy chọn),
        publish_immediately (bool, tùy chọn, mặc định False).

    Returns:
        Response: 201 kèm bài viết vừa tạo, 400 nếu thiếu dữ liệu, 403
            nếu tác giả không có quyền, 409 nếu không sinh được slug
            duy nhất.
    """

    payload = request.get_json(silent=True) or {}

    title = payload.get('title', '').strip()
    content = payload.get('content', '').strip()

    if not title or not content:
        return error_response(
            message='Vui lòng cung cấp đầy đủ title và content.', status_code=400
        )

    try:
        new_news = NewsService.create_news(
            author_id=current_user.id,
            title=title,
            content=content,
            summary=payload.get('summary'),
            thumbnail_url=payload.get('thumbnail_url'),
            publish_immediately=payload.get('publish_immediately', False),
        )
    except InvalidAuthorError as error:
        return error_response(message=str(error), status_code=403)
    except DuplicateSlugError as error:
        return error_response(message=str(error), status_code=409)

    return success_response(
        message='Tạo bài viết thành công.',
        data=new_news.to_dict(),
        status_code=201,
    )


@news_bp.route('/admin/news/<int:news_id>', methods=['PUT'])
@staff_or_admin_required
def update_news(news_id):
    """Cập nhật nội dung một bài viết đã tồn tại.

    Args:
        news_id: Id của bài viết cần cập nhật.

    Request JSON body: title, content, summary, thumbnail_url (tùy chọn).

    Returns:
        Response: 200 kèm bài viết sau khi cập nhật, 404 nếu không tìm
            thấy, 409 nếu không sinh được slug duy nhất.
    """

    payload = request.get_json(silent=True) or {}

    try:
        updated_news = NewsService.update_news(
            news_id=news_id,
            title=payload.get('title'),
            content=payload.get('content'),
            summary=payload.get('summary'),
            thumbnail_url=payload.get('thumbnail_url'),
        )
    except NewsNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except DuplicateSlugError as error:
        return error_response(message=str(error), status_code=409)

    return success_response(
        message='Cập nhật bài viết thành công.',
        data=updated_news.to_dict(),
    )


@news_bp.route('/admin/news/<int:news_id>/publish', methods=['PUT'])
@staff_or_admin_required
def publish_news(news_id):
    """Xuất bản một bài viết, đưa từ trạng thái lưu nháp sang công khai.

    Args:
        news_id: Id của bài viết cần xuất bản.

    Returns:
        Response: 200 kèm bài viết sau khi xuất bản, 404 nếu không tìm thấy.
    """

    try:
        published_news = NewsService.publish_news(news_id)
    except NewsNotFoundError as error:
        return error_response(message=str(error), status_code=404)

    return success_response(
        message='Xuất bản bài viết thành công.',
        data=published_news.to_dict(),
    )


@news_bp.route('/admin/news/<int:news_id>/unpublish', methods=['PUT'])
@staff_or_admin_required
def unpublish_news(news_id):
    """Gỡ xuất bản một bài viết, đưa về trạng thái lưu nháp.

    Args:
        news_id: Id của bài viết cần gỡ xuất bản.

    Returns:
        Response: 200 kèm bài viết sau khi gỡ xuất bản, 404 nếu không
            tìm thấy.
    """

    try:
        unpublished_news = NewsService.unpublish_news(news_id)
    except NewsNotFoundError as error:
        return error_response(message=str(error), status_code=404)

    return success_response(
        message='Gỡ xuất bản bài viết thành công.',
        data=unpublished_news.to_dict(),
    )


@news_bp.route('/admin/news/<int:news_id>', methods=['DELETE'])
@staff_or_admin_required
def delete_news(news_id):
    """Xóa một bài viết khỏi hệ thống.

    Args:
        news_id: Id của bài viết cần xóa.

    Returns:
        Response: 200 nếu xóa thành công, 404 nếu không tìm thấy.
    """

    try:
        NewsService.delete_news(news_id)
    except NewsNotFoundError as error:
        return error_response(message=str(error), status_code=404)

    return success_response(message='Xóa bài viết thành công.')