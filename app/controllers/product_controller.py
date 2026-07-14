"""Controller xử lý các Request/Response liên quan đến sản phẩm.

Bao gồm các route công khai (tìm kiếm, xem chi tiết sản phẩm) dành cho
khách hàng, và các route quản trị (tạo/sửa/xóa sản phẩm, quản lý ảnh)
dành cho Admin/Staff. Controller chỉ nhận Request, gọi ProductService,
và trả về Response JSON chuẩn hóa.

RESTful endpoints:
    GET    /api/products                       Tìm kiếm/lọc/phân trang sản phẩm
    GET    /api/products/<slug>                 Xem chi tiết sản phẩm theo slug
    GET    /api/products/<product_id>/related    Sản phẩm liên quan
    GET    /api/products/best-sellers            Sản phẩm bán chạy nhất

    POST   /api/admin/products                  Tạo sản phẩm mới (Admin/Staff)
    PUT    /api/admin/products/<product_id>      Cập nhật sản phẩm (Admin/Staff)
    DELETE /api/admin/products/<product_id>      Xóa sản phẩm (Admin/Staff)
    POST   /api/admin/products/<product_id>/images        Thêm ảnh sản phẩm
    PUT    /api/admin/products/<product_id>/images/<image_id>/primary  Đặt ảnh chính
    DELETE /api/admin/products/<product_id>/images/<image_id>          Xóa ảnh
"""

from flask import Blueprint, request

from app.services.product_service import (
    ProductService,
    ProductNotFoundError,
    DuplicateSkuError,
    DuplicateSlugError,
    InvalidCategoryError,
    InvalidBrandError,
    InvalidSalePriceError,
    ImageNotFoundError,
    MaxImagesExceededError,
    ProductInUseError,
)
from app.services.upload_service import (
    NoFileProvidedError,
    InvalidFileExtensionError,
    FileTooLargeError,
    UploadServiceError,
)
from app.utils.response_helper import success_response, error_response, paginated_response
from app.utils.decorators import staff_or_admin_required

product_bp = Blueprint('product_api', __name__, url_prefix='/api')


@product_bp.route('/products', methods=['GET'])
def search_products():
    """Tìm kiếm và lọc sản phẩm theo nhiều tiêu chí, có phân trang.

    Query string parameters:
        keyword, category_id, brand_id, min_price, max_price,
        frame_shape, frame_material, gender, sort_by, sort_direction,
        page, per_page.

    Returns:
        Response: 200 kèm danh sách sản phẩm và metadata phân trang.
    """

    pagination = ProductService.search_products(
        keyword=request.args.get('keyword'),
        category_id=request.args.get('category_id', type=int),
        brand_id=request.args.get('brand_id', type=int),
        min_price=request.args.get('min_price', type=float),
        max_price=request.args.get('max_price', type=float),
        frame_shape=request.args.get('frame_shape'),
        frame_material=request.args.get('frame_material'),
        gender=request.args.get('gender'),
        sort_by=request.args.get('sort_by', 'created_at'),
        sort_direction=request.args.get('sort_direction', 'desc'),
        page=request.args.get('page', 1, type=int),
        per_page=request.args.get('per_page', 20, type=int),
        include_inactive=False,
    )

    return paginated_response(
        items=pagination.items,
        pagination=pagination,
        message='Lấy danh sách sản phẩm thành công.',
        serializer=lambda product: product.to_dict(include_images=True),
    )


@product_bp.route('/products/best-sellers', methods=['GET'])
def get_best_sellers():
    """Lấy danh sách sản phẩm bán chạy nhất.

    Query string parameters:
        limit (int, tùy chọn): Số lượng sản phẩm tối đa, mặc định 10.

    Returns:
        Response: 200 kèm danh sách sản phẩm bán chạy kèm tổng số lượng đã bán.
    """

    limit = request.args.get('limit', 10, type=int)
    best_sellers = ProductService.get_best_sellers(limit=limit)

    data = [
        {
            'product': item['product'].to_dict(),
            'total_sold': item['total_sold'],
        }
        for item in best_sellers
    ]

    return success_response(message='Lấy danh sách sản phẩm bán chạy thành công.', data=data)


@product_bp.route('/products/<string:slug>', methods=['GET'])
def get_product_detail(slug):
    """Xem chi tiết một sản phẩm theo slug, tự động tăng lượt xem.

    Args:
        slug: Định danh URL của sản phẩm.

    Returns:
        Response: 200 kèm thông tin chi tiết sản phẩm, 404 nếu không tìm thấy.
    """

    try:
        product = ProductService.get_product_detail_by_slug(slug, increment_view=True)
    except ProductNotFoundError as error:
        return error_response(message=str(error), status_code=404)

    return success_response(
        message='Lấy chi tiết sản phẩm thành công.',
        data=product.to_dict(include_images=True),
    )


@product_bp.route('/products/<int:product_id>/related', methods=['GET'])
def get_related_products(product_id):
    """Lấy danh sách sản phẩm liên quan tới một sản phẩm cụ thể.

    Args:
        product_id: Id của sản phẩm hiện tại.

    Query string parameters:
        limit (int, tùy chọn): Số lượng sản phẩm tối đa, mặc định 8.

    Returns:
        Response: 200 kèm danh sách sản phẩm liên quan, 404 nếu không
            tìm thấy sản phẩm hiện tại.
    """

    limit = request.args.get('limit', 8, type=int)

    try:
        related_products = ProductService.get_related_products(product_id, limit=limit)
    except ProductNotFoundError as error:
        return error_response(message=str(error), status_code=404)

    return success_response(
        message='Lấy sản phẩm liên quan thành công.',
        data=[product.to_dict() for product in related_products],
    )


@product_bp.route('/admin/products', methods=['GET'])
@staff_or_admin_required
def get_products_for_admin():
    """Lấy danh sách toàn bộ sản phẩm (kể cả ngừng bán), phục vụ trang
    quản trị.

    Query string parameters: giống search_products, kèm trạng thái
    include_inactive luôn được bật ngầm định.

    Returns:
        Response: 200 kèm danh sách sản phẩm và metadata phân trang.
    """

    pagination = ProductService.search_products(
        keyword=request.args.get('keyword'),
        category_id=request.args.get('category_id', type=int),
        brand_id=request.args.get('brand_id', type=int),
        sort_by=request.args.get('sort_by', 'created_at'),
        sort_direction=request.args.get('sort_direction', 'desc'),
        page=request.args.get('page', 1, type=int),
        per_page=request.args.get('per_page', 20, type=int),
        include_inactive=True,
    )

    return paginated_response(
        items=pagination.items,
        pagination=pagination,
        message='Lấy danh sách sản phẩm thành công.',
        serializer=lambda product: product.to_dict(include_images=True),
    )


@product_bp.route('/admin/products', methods=['POST'])
@staff_or_admin_required
def create_product():
    """Tạo một sản phẩm mới trong hệ thống.

    Request JSON body:
        name, category_id, brand_id, sku, price (bắt buộc),
        description, frame_shape, frame_material, gender, sale_price,
        stock_quantity, is_active (tùy chọn).

    Returns:
        Response: 201 kèm sản phẩm vừa tạo, 400/404/409 nếu thất bại.
    """

    payload = request.get_json(silent=True) or {}

    required_fields = ('name', 'category_id', 'brand_id', 'sku', 'price')
    missing_fields = [field for field in required_fields if payload.get(field) in (None, '')]

    if missing_fields:
        return error_response(
            message=f'Thiếu các trường bắt buộc: {", ".join(missing_fields)}.',
            status_code=400,
        )

    try:
        new_product = ProductService.create_product(
            name=payload.get('name'),
            category_id=payload.get('category_id'),
            brand_id=payload.get('brand_id'),
            sku=payload.get('sku'),
            price=payload.get('price'),
            description=payload.get('description'),
            frame_shape=payload.get('frame_shape'),
            frame_material=payload.get('frame_material'),
            gender=payload.get('gender', 'unisex'),
            sale_price=payload.get('sale_price'),
            stock_quantity=payload.get('stock_quantity', 0),
            is_active=payload.get('is_active', True),
        )
    except (InvalidCategoryError, InvalidBrandError) as error:
        return error_response(message=str(error), status_code=404)
    except (DuplicateSkuError, DuplicateSlugError) as error:
        return error_response(message=str(error), status_code=409)
    except InvalidSalePriceError as error:
        return error_response(message=str(error), status_code=400)

    return success_response(
        message='Tạo sản phẩm thành công.',
        data=new_product.to_dict(),
        status_code=201,
    )


@product_bp.route('/admin/products/<int:product_id>', methods=['PUT'])
@staff_or_admin_required
def update_product(product_id):
    """Cập nhật thông tin một sản phẩm đã tồn tại.

    Args:
        product_id: Id của sản phẩm cần cập nhật.

    Request JSON body: các trường cần cập nhật (partial update), hỗ
        trợ name, category_id, brand_id, sku, price, sale_price,
        description, frame_shape, frame_material, gender,
        stock_quantity, is_active.

    Returns:
        Response: 200 kèm sản phẩm sau khi cập nhật, 400/404/409 nếu thất bại.
    """

    payload = request.get_json(silent=True) or {}

    try:
        updated_product = ProductService.update_product(product_id, **payload)
    except ProductNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except (InvalidCategoryError, InvalidBrandError) as error:
        return error_response(message=str(error), status_code=404)
    except (DuplicateSkuError, DuplicateSlugError) as error:
        return error_response(message=str(error), status_code=409)
    except InvalidSalePriceError as error:
        return error_response(message=str(error), status_code=400)

    return success_response(
        message='Cập nhật sản phẩm thành công.',
        data=updated_product.to_dict(),
    )


@product_bp.route('/admin/products/<int:product_id>', methods=['DELETE'])
@staff_or_admin_required
def delete_product(product_id):
    """Xóa một sản phẩm khỏi hệ thống.

    Args:
        product_id: Id của sản phẩm cần xóa.

    Returns:
        Response: 200 nếu xóa thành công, 404 nếu không tìm thấy, 409
            nếu sản phẩm đã phát sinh đơn hàng.
    """

    try:
        ProductService.delete_product(product_id)
    except ProductNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except ProductInUseError as error:
        return error_response(message=str(error), status_code=409)

    return success_response(message='Xóa sản phẩm thành công.')


@product_bp.route('/admin/products/<int:product_id>/images', methods=['POST'])
@staff_or_admin_required
def add_product_image(product_id):
    """Thêm một ảnh mới cho sản phẩm.

    Args:
        product_id: Id của sản phẩm cần thêm ảnh.

    Request: multipart/form-data với field 'image' chứa file ảnh, và
        field 'is_primary' (tùy chọn, giá trị 'true'/'false').

    Returns:
        Response: 201 kèm ảnh vừa được thêm, 400/404/409 nếu thất bại.
    """

    file_storage = request.files.get('image')
    is_primary = request.form.get('is_primary', 'false').lower() == 'true'

    try:
        new_image = ProductService.add_product_image(
            product_id=product_id, file_storage=file_storage, is_primary=is_primary
        )
    except ProductNotFoundError as error:
        return error_response(message=str(error), status_code=404)
    except MaxImagesExceededError as error:
        return error_response(message=str(error), status_code=409)
    except NoFileProvidedError as error:
        return error_response(message=str(error), status_code=400)
    except InvalidFileExtensionError as error:
        return error_response(message=str(error), status_code=400)
    except FileTooLargeError as error:
        return error_response(message=str(error), status_code=400)
    except UploadServiceError as error:
        return error_response(message=str(error), status_code=500)

    return success_response(
        message='Thêm ảnh sản phẩm thành công.',
        data=new_image.to_dict(),
        status_code=201,
    )


@product_bp.route('/admin/products/<int:product_id>/images/<int:image_id>/primary', methods=['PUT'])
@staff_or_admin_required
def set_primary_image(product_id, image_id):
    """Đặt một ảnh làm ảnh đại diện chính của sản phẩm.

    Args:
        product_id: Id của sản phẩm.
        image_id: Id của ảnh cần đặt làm ảnh chính.

    Returns:
        Response: 200 kèm ảnh sau khi được đặt làm ảnh chính, 404 nếu
            không tìm thấy.
    """

    try:
        image = ProductService.set_primary_image(product_id, image_id)
    except ImageNotFoundError as error:
        return error_response(message=str(error), status_code=404)

    return success_response(
        message='Đặt ảnh đại diện chính thành công.',
        data=image.to_dict(),
    )


@product_bp.route('/admin/products/<int:product_id>/images/<int:image_id>', methods=['DELETE'])
@staff_or_admin_required
def delete_product_image(product_id, image_id):
    """Xóa một ảnh khỏi sản phẩm.

    Args:
        product_id: Id của sản phẩm.
        image_id: Id của ảnh cần xóa.

    Returns:
        Response: 200 nếu xóa thành công, 404 nếu không tìm thấy.
    """

    try:
        ProductService.delete_product_image(product_id, image_id)
    except ImageNotFoundError as error:
        return error_response(message=str(error), status_code=404)

    return success_response(message='Xóa ảnh sản phẩm thành công.')