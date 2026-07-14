"""Controller xử lý các Request/Response liên quan đến danh mục sản phẩm.

Bao gồm route công khai (xem cây danh mục, chi tiết danh mục) dành cho
khách hàng, và route quản trị (CRUD danh mục) dành cho Admin/Staff.
Controller chỉ nhận Request, gọi CategoryService, và trả về Response
JSON chuẩn hóa.

RESTful endpoints:
    GET    /api/categories                     Cây danh mục công khai
    GET    /api/categories/<slug>                Chi tiết danh mục theo slug

    GET    /api/admin/categories                Danh sách phẳng (Admin/Staff)
    POST   /api/admin/categories                Tạo danh mục mới
    PUT    /api/admin/categories/<category_id>   Cập nhật danh mục
    DELETE /api/admin/categories/<category_id>   Xóa danh mục
"""

from flask import Blueprint, request

from app.services.category_service import (
    CategoryService,
    CategoryNotFoundError,
    DuplicateSlugError,
    InvalidParentCategoryError,
    CategoryInUseError,
)
from app.utils.response_helper import success_response, error_response
from app.utils.decorators import staff_or_admin_required

category_bp = Blueprint('category', __name__, url_prefix='/api')


@category_bp.route('/categories', methods=['GET'])
def get_category_tree():
    """Lấy cây danh mục công khai (chỉ danh mục đang hiển thị).

    Returns:
        Response: 200 kèm danh sách danh mục gốc, mỗi phần tử kèm
            danh sách danh mục con.
    """

    root_categories = CategoryService.get_category_tree(is_active=True)

    data = [category.to_dict(include_children=True) for category in root_categories]

    return success_response(message='Lấy cây danh mục thành công.', data=data)


@category_bp.route('/categories/<string:slug>', methods=['GET'])
def get_category_detail(slug):
    """Xem chi tiết một danh mục theo slug.

    Args:
        slug: Định danh URL của danh mục.

    Returns:
        Response: 200 kèm chi tiết danh mục, 404 nếu không tìm thấy.
    """

    try:
        category = CategoryService.get_category_by_slug(slug)
    except CategoryNotFoundError as error:
        return error_response(message=str(error), status_code=404)

    return success_response(
        message='Lấy chi tiết danh mục thành công.',
        data=category.to_dict(include_children=True),
    )


@category_bp.route('/admin/categories', methods=['GET'])
@staff_or_admin_required
def get_categories_for_admin():
    """Lấy danh sách phẳng toàn bộ danh mục, phục vụ Admin/Staff.

    Query string parameters:
        is_active (tùy chọn, giá trị 'true'/'false').

    Returns:
        Response: 200 kèm danh sách danh mục.
    """

    is_active_raw = request.args.get('is_active')
    is_active = None

    if is_active_raw is not None:
        is_active = is_active_raw.lower() == 'true'

    categories = CategoryService.get_all_categories(is_active=is_active)

    return success_response(
        message='Lấy danh sách danh mục thành công.',
        data=[category.to_dict() for category in categories],
    )


@category_bp.route('/admin/categories', methods=['POST'])
@staff_or_admin_required
def create_category():
    """Tạo một danh mục mới.

    Request JSON body:
        name (str, bắt buộc), description (str, tùy chọn),
        parent_id (int, tùy chọn), is_active (bool, tùy chọn).

    Returns:
        Response: 201 kèm danh mục vừa tạo, 400 nếu thiếu dữ liệu, 404
            nếu danh mục cha không tồn tại, 409 nếu không sinh được
            slug duy nhất.
    """

    payload = request.get_json(silent=True) or {}
    name = payload.get('name', '').strip()

    if not name:
        return error_response(message='Vui lòng cung cấp tên danh mục.', status_code=400)

    try:
        new_category = CategoryService.create_category(
            name=name,
            description=payload.get('description'),
            parent_id=payload.get('parent_id'),
            is_active=payload.get('is_active', True),
        )
    except InvalidParentCategoryError as error:
        return error_response(message=str(error), status_code=404)
    except DuplicateSlugError as error:
        return error_response(message=str(error), status_code=409)

    return success_response(
        message='Tạo danh mục thành công.',
        data=new_category.to_dict(),
        status_code=201,
    )


@category_bp.route('/admin/categories/<int:category_id>', methods=['PUT'])
@staff_or_admin_required
def update_category(category_id):
    """Cập nhật thông tin một danh mục đã tồn tại.

    Args:
        category_id: Id của danh mục cần cập nhật.

    Request JSON body: name, description, parent_id, is_active (tùy chọn).

    Returns:
        Response: 200 kèm danh mục sau khi cập nhật, 400 nếu danh mục
            cha không hợp lệ, 404 nếu không tìm thấy, 409 nếu không
            sinh được slug duy nhất.
    """

    payload = request.get_json(silent=True) or {}

    try:
        updated_category = CategoryService.update_category(
            category_id=category_id,
            name=payload.get('name'),
            description=payload.get('description'),
            parent_id=payload.get('parent_id'),
            is_active=payload.get('is_active'),
        )
    except CategoryNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except InvalidParentCategoryError as error:
        return error_response(message=str(error), status_code=400)
    except DuplicateSlugError as error:
        return error_response(message=str(error), status_code=409)

    return success_response(
        message='Cập nhật danh mục thành công.',
        data=updated_category.to_dict(),
    )


@category_bp.route('/admin/categories/<int:category_id>', methods=['DELETE'])
@staff_or_admin_required
def delete_category(category_id):
    """Xóa một danh mục khỏi hệ thống.

    Args:
        category_id: Id của danh mục cần xóa.

    Returns:
        Response: 200 nếu xóa thành công, 404 nếu không tìm thấy, 409
            nếu còn sản phẩm hoặc danh mục con tham chiếu tới.
    """

    try:
        CategoryService.delete_category(category_id)
    except CategoryNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except CategoryInUseError as error:
        return error_response(message=str(error), status_code=409)

    return success_response(message='Xóa danh mục thành công.')