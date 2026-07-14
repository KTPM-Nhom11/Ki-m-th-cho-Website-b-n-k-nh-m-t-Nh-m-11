"""Service xử lý toàn bộ business logic liên quan đến sản phẩm kính mắt.

Bao gồm: tìm kiếm/lọc/sắp xếp sản phẩm, quản lý CRUD sản phẩm, quản lý
ảnh sản phẩm (thêm, đặt ảnh chính, xóa), kiểm tra và điều chỉnh tồn
kho, tính toán giá hiển thị, và các truy vấn hỗ trợ (sản phẩm liên
quan, sản phẩm bán chạy).
"""

import re
import unicodedata

from app.models.product_model import Product
from app.models.product_image_model import ProductImage
from app.repositories.product_repository import ProductRepository
from app.repositories.product_image_repository import ProductImageRepository
from app.repositories.category_repository import CategoryRepository
from app.repositories.brand_repository import BrandRepository
from app.services.upload_service import UploadService

# Số lần thử tối đa khi sinh slug duy nhất bằng cách thêm hậu tố số
SLUG_SUFFIX_MAX_ATTEMPTS = 20

# Số lượng ảnh tối đa được phép lưu cho mỗi sản phẩm
MAX_IMAGES_PER_PRODUCT = 8


class ProductServiceError(Exception):
    """Lớp ngoại lệ cơ sở cho mọi lỗi nghiệp vụ thuộc ProductService."""


class ProductNotFoundError(ProductServiceError):
    """Được ném ra khi không tìm thấy sản phẩm với id hoặc slug được
    cung cấp."""


class DuplicateSkuError(ProductServiceError):
    """Được ném ra khi mã SKU đã tồn tại trong hệ thống."""


class DuplicateSlugError(ProductServiceError):
    """Được ném ra khi không thể sinh được slug duy nhất sau nhiều lần thử."""


class InvalidCategoryError(ProductServiceError):
    """Được ném ra khi danh mục được chỉ định không tồn tại."""


class InvalidBrandError(ProductServiceError):
    """Được ném ra khi thương hiệu được chỉ định không tồn tại."""


class InvalidSalePriceError(ProductServiceError):
    """Được ném ra khi giá khuyến mãi không nhỏ hơn giá bán gốc."""


class InsufficientStockError(ProductServiceError):
    """Được ném ra khi số lượng tồn kho không đủ để thực hiện thao tác
    (VD: đặt hàng vượt quá tồn kho hiện có)."""


class ImageNotFoundError(ProductServiceError):
    """Được ném ra khi không tìm thấy ảnh sản phẩm với id được cung cấp."""


class MaxImagesExceededError(ProductServiceError):
    """Được ném ra khi sản phẩm đã đạt giới hạn số lượng ảnh tối đa."""


class ProductInUseError(ProductServiceError):
    """Được ném ra khi cố gắng xóa một sản phẩm đã phát sinh giao dịch
    (đơn hàng), theo ràng buộc RESTRICT ở tầng database."""


class ProductService:
    """Service chứa toàn bộ business logic liên quan đến sản phẩm."""

    @staticmethod
    def _slugify(text_value):
        """Chuyển đổi một chuỗi văn bản thành slug hợp lệ.

        Args:
            text_value: Chuỗi văn bản gốc cần chuyển đổi (VD: tên sản phẩm).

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
        """Sinh một slug duy nhất dựa trên tên sản phẩm.

        Args:
            name: Tên sản phẩm dùng làm cơ sở sinh slug.
            exclude_id: Id sản phẩm cần loại trừ khi kiểm tra trùng.

        Returns:
            str: Slug duy nhất trong hệ thống.

        Raises:
            DuplicateSlugError: Khi không thể sinh được slug duy nhất
                sau SLUG_SUFFIX_MAX_ATTEMPTS lần thử.
        """

        base_slug = ProductService._slugify(name)

        if not ProductRepository.exists_by_slug(base_slug, exclude_id=exclude_id):
            return base_slug

        for attempt in range(2, SLUG_SUFFIX_MAX_ATTEMPTS + 2):
            candidate_slug = f'{base_slug}-{attempt}'

            if not ProductRepository.exists_by_slug(candidate_slug, exclude_id=exclude_id):
                return candidate_slug

        raise DuplicateSlugError(
            'Không thể sinh slug duy nhất cho sản phẩm này. Vui lòng đặt tên khác.'
        )

    @staticmethod
    def _validate_price_rule(price, sale_price):
        """Kiểm tra quy tắc nghiệp vụ giữa giá gốc và giá khuyến mãi.

        Args:
            price: Giá bán gốc.
            sale_price: Giá khuyến mãi, có thể là None.

        Raises:
            InvalidSalePriceError: Khi sale_price không nhỏ hơn price.
        """

        if sale_price is not None and price is not None and sale_price >= price:
            raise InvalidSalePriceError('Giá khuyến mãi phải nhỏ hơn giá bán gốc.')

    @staticmethod
    def get_product_by_id(product_id):
        """Lấy thông tin một sản phẩm theo id.

        Args:
            product_id: Id của sản phẩm cần lấy.

        Returns:
            Product: Đối tượng Product tương ứng.

        Raises:
            ProductNotFoundError: Khi không tìm thấy sản phẩm.
        """

        product = ProductRepository.get_by_id(product_id)

        if product is None:
            raise ProductNotFoundError('Không tìm thấy sản phẩm với id được cung cấp.')

        return product

    @staticmethod
    def get_product_detail_by_slug(slug, increment_view=True):
        """Lấy thông tin chi tiết một sản phẩm theo slug, phục vụ trang
        chi tiết sản phẩm.

        Args:
            slug: Định danh URL của sản phẩm cần lấy.
            increment_view: Nếu True, tự động tăng lượt xem của sản
                phẩm thêm 1 đơn vị mỗi lần gọi. Mặc định True, dùng
                False khi chỉ cần lấy dữ liệu cho mục đích quản trị.

        Returns:
            Product: Đối tượng Product tương ứng.

        Raises:
            ProductNotFoundError: Khi không tìm thấy sản phẩm.
        """

        product = ProductRepository.get_by_slug(slug)

        if product is None:
            raise ProductNotFoundError('Không tìm thấy sản phẩm với slug được cung cấp.')

        if increment_view:
            ProductRepository.increment_view_count(product.id)

        return product

    @staticmethod
    def search_products(
        keyword=None,
        category_id=None,
        brand_id=None,
        min_price=None,
        max_price=None,
        frame_shape=None,
        frame_material=None,
        gender=None,
        sort_by='created_at',
        sort_direction='desc',
        page=1,
        per_page=20,
        include_inactive=False,
    ):
        """Tìm kiếm và lọc sản phẩm theo nhiều tiêu chí kết hợp.

        Args:
            keyword: Từ khóa tìm theo tên sản phẩm.
            category_id: Lọc theo danh mục.
            brand_id: Lọc theo thương hiệu.
            min_price: Giá tối thiểu.
            max_price: Giá tối đa.
            frame_shape: Lọc theo hình dáng gọng.
            frame_material: Lọc theo chất liệu gọng.
            gender: Lọc theo giới tính phù hợp.
            sort_by: Trường sắp xếp ('price', 'created_at', 'view_count', 'name').
            sort_direction: Chiều sắp xếp ('asc' hoặc 'desc').
            page: Số trang hiện tại.
            per_page: Số lượng bản ghi trên mỗi trang.
            include_inactive: Nếu True, bao gồm cả sản phẩm ngừng bán
                (dùng cho trang quản trị Admin). Mặc định False, chỉ
                trả về sản phẩm đang bán cho khách hàng.

        Returns:
            Pagination: Đối tượng phân trang chứa danh sách Product
                khớp điều kiện.
        """

        is_active_filter = None if include_inactive else True

        return ProductRepository.search(
            keyword=keyword,
            category_id=category_id,
            brand_id=brand_id,
            min_price=min_price,
            max_price=max_price,
            frame_shape=frame_shape,
            frame_material=frame_material,
            gender=gender,
            is_active=is_active_filter,
            sort_by=sort_by,
            sort_direction=sort_direction,
            page=page,
            per_page=per_page,
        )

    @staticmethod
    def get_related_products(product_id, limit=8):
        """Lấy danh sách sản phẩm liên quan tới một sản phẩm cụ thể.

        Args:
            product_id: Id của sản phẩm hiện tại.
            limit: Số lượng sản phẩm liên quan tối đa cần lấy.

        Returns:
            list[Product]: Danh sách sản phẩm cùng danh mục, không bao
                gồm chính sản phẩm hiện tại.

        Raises:
            ProductNotFoundError: Khi không tìm thấy sản phẩm hiện tại.
        """

        product = ProductService.get_product_by_id(product_id)

        return ProductRepository.get_related_products(
            category_id=product.category_id,
            exclude_product_id=product_id,
            limit=limit,
        )

    @staticmethod
    def get_best_sellers(limit=10):
        """Lấy danh sách sản phẩm bán chạy nhất, kèm tổng số lượng đã bán.

        Args:
            limit: Số lượng sản phẩm tối đa cần lấy.

        Returns:
            list[dict]: Danh sách dict gồm thông tin sản phẩm và tổng
                số lượng đã bán, đã được chuyển đổi từ tuple thô của
                Repository sang định dạng dễ sử dụng cho Controller.
        """

        raw_results = ProductRepository.get_best_sellers(limit=limit)

        return [
            {'product': product, 'total_sold': int(total_sold)}
            for product, total_sold in raw_results
        ]

    @staticmethod
    def create_product(
        name,
        category_id,
        brand_id,
        sku,
        price,
        description=None,
        frame_shape=None,
        frame_material=None,
        gender='unisex',
        sale_price=None,
        stock_quantity=0,
        is_active=True,
    ):
        """Tạo một sản phẩm mới trong hệ thống.

        Quy trình nghiệp vụ:
            1. Kiểm tra danh mục và thương hiệu tồn tại.
            2. Kiểm tra mã SKU chưa tồn tại.
            3. Kiểm tra giá khuyến mãi (nếu có) nhỏ hơn giá gốc.
            4. Sinh slug tự động và đảm bảo duy nhất dựa trên tên.
            5. Tạo và lưu sản phẩm mới.

        Args:
            name: Tên sản phẩm.
            category_id: Id danh mục sản phẩm thuộc về.
            brand_id: Id thương hiệu sản phẩm thuộc về.
            sku: Mã quản lý kho.
            price: Giá bán gốc.
            description: Mô tả chi tiết, có thể là None.
            frame_shape: Hình dáng gọng, có thể là None.
            frame_material: Chất liệu gọng, có thể là None.
            gender: Giới tính phù hợp, mặc định 'unisex'.
            sale_price: Giá khuyến mãi, có thể là None.
            stock_quantity: Số lượng tồn kho ban đầu, mặc định 0.
            is_active: Trạng thái hiển thị ban đầu, mặc định True.

        Returns:
            Product: Đối tượng Product vừa được tạo.

        Raises:
            InvalidCategoryError: Khi danh mục không tồn tại.
            InvalidBrandError: Khi thương hiệu không tồn tại.
            DuplicateSkuError: Khi mã SKU đã tồn tại.
            InvalidSalePriceError: Khi giá khuyến mãi không hợp lệ.
            DuplicateSlugError: Khi không thể sinh slug duy nhất.
        """

        if CategoryRepository.get_by_id(category_id) is None:
            raise InvalidCategoryError('Danh mục được chỉ định không tồn tại.')

        if BrandRepository.get_by_id(brand_id) is None:
            raise InvalidBrandError('Thương hiệu được chỉ định không tồn tại.')

        if ProductRepository.exists_by_sku(sku):
            raise DuplicateSkuError('Mã SKU này đã tồn tại trong hệ thống.')

        ProductService._validate_price_rule(price, sale_price)

        unique_slug = ProductService._generate_unique_slug(name)

        new_product = Product(
            category_id=category_id,
            brand_id=brand_id,
            name=name,
            slug=unique_slug,
            sku=sku,
            description=description,
            frame_shape=frame_shape,
            frame_material=frame_material,
            gender=gender,
            price=price,
            sale_price=sale_price,
            stock_quantity=stock_quantity,
            is_active=is_active,
        )

        return ProductRepository.create(new_product)

    @staticmethod
    def update_product(product_id, **fields):
        """Cập nhật thông tin một sản phẩm đã tồn tại.

        Chỉ những trường được truyền vào (khác None) mới được cập nhật.
        Hỗ trợ cập nhật: name, category_id, brand_id, sku, price,
        sale_price, description, frame_shape, frame_material, gender,
        stock_quantity, is_active.

        Args:
            product_id: Id của sản phẩm cần cập nhật.
            **fields: Các trường cần cập nhật dưới dạng keyword argument.

        Returns:
            Product: Đối tượng Product sau khi được cập nhật.

        Raises:
            ProductNotFoundError: Khi không tìm thấy sản phẩm.
            InvalidCategoryError: Khi category_id mới không tồn tại.
            InvalidBrandError: Khi brand_id mới không tồn tại.
            DuplicateSkuError: Khi sku mới đã tồn tại.
            InvalidSalePriceError: Khi giá khuyến mãi mới không hợp lệ.
            DuplicateSlugError: Khi không thể sinh slug duy nhất cho
                tên mới.
        """

        product = ProductService.get_product_by_id(product_id)

        category_id = fields.get('category_id')
        if category_id is not None:
            if CategoryRepository.get_by_id(category_id) is None:
                raise InvalidCategoryError('Danh mục được chỉ định không tồn tại.')
            product.category_id = category_id

        brand_id = fields.get('brand_id')
        if brand_id is not None:
            if BrandRepository.get_by_id(brand_id) is None:
                raise InvalidBrandError('Thương hiệu được chỉ định không tồn tại.')
            product.brand_id = brand_id

        sku = fields.get('sku')
        if sku is not None and sku != product.sku:
            if ProductRepository.exists_by_sku(sku, exclude_id=product_id):
                raise DuplicateSkuError('Mã SKU này đã tồn tại trong hệ thống.')
            product.sku = sku

        name = fields.get('name')
        if name is not None and name != product.name:
            product.name = name
            product.slug = ProductService._generate_unique_slug(name, exclude_id=product_id)

        new_price = fields.get('price', product.price)
        new_sale_price = fields.get('sale_price', product.sale_price)

        if 'price' in fields or 'sale_price' in fields:
            ProductService._validate_price_rule(new_price, new_sale_price)

            if 'price' in fields:
                product.price = fields['price']

            if 'sale_price' in fields:
                product.sale_price = fields['sale_price']

        simple_fields = (
            'description', 'frame_shape', 'frame_material', 'gender',
            'stock_quantity', 'is_active',
        )

        for field_name in simple_fields:
            if field_name in fields and fields[field_name] is not None:
                setattr(product, field_name, fields[field_name])

        return ProductRepository.update(product)

    @staticmethod
    def delete_product(product_id):
        """Xóa một sản phẩm khỏi hệ thống.

        Chỉ cho phép xóa khi sản phẩm chưa phát sinh bất kỳ đơn hàng
        nào (ràng buộc RESTRICT trên order_items.product_id ở tầng
        database). Toàn bộ ảnh vật lý của sản phẩm cũng được xóa khỏi
        thư mục upload trước khi xóa bản ghi.

        Args:
            product_id: Id của sản phẩm cần xóa.

        Raises:
            ProductNotFoundError: Khi không tìm thấy sản phẩm.
            ProductInUseError: Khi sản phẩm đã phát sinh đơn hàng.
        """

        product = ProductService.get_product_by_id(product_id)

        if product.order_items.count() > 0:
            raise ProductInUseError(
                'Không thể xóa sản phẩm này vì đã phát sinh đơn hàng. '
                'Vui lòng chuyển sang trạng thái ngừng bán thay vì xóa.'
            )

        images = ProductImageRepository.get_by_product_id(product_id)

        for image in images:
            UploadService.delete_product_image(image.image_url)

        ProductRepository.delete(product)

    @staticmethod
    def check_stock_availability(product_id, requested_quantity):
        """Kiểm tra tồn kho có đủ để đáp ứng số lượng yêu cầu hay không.

        Args:
            product_id: Id của sản phẩm cần kiểm tra.
            requested_quantity: Số lượng cần kiểm tra tồn kho.

        Returns:
            Product: Đối tượng Product nếu tồn kho đủ đáp ứng.

        Raises:
            ProductNotFoundError: Khi không tìm thấy sản phẩm.
            InsufficientStockError: Khi tồn kho không đủ đáp ứng số
                lượng yêu cầu.
        """

        product = ProductService.get_product_by_id(product_id)

        if product.stock_quantity < requested_quantity:
            raise InsufficientStockError(
                f'Sản phẩm "{product.name}" chỉ còn {product.stock_quantity} '
                f'sản phẩm trong kho, không đủ đáp ứng số lượng yêu cầu.'
            )

        return product

    @staticmethod
    def add_product_image(product_id, file_storage, is_primary=False):
        """Thêm một ảnh mới cho sản phẩm.

        Quy trình nghiệp vụ:
            1. Kiểm tra sản phẩm tồn tại.
            2. Kiểm tra chưa vượt quá giới hạn số lượng ảnh tối đa.
            3. Tải file ảnh lên hệ thống thông qua UploadService.
            4. Nếu đây là ảnh đầu tiên, tự động đặt làm ảnh chính bất
               kể tham số is_primary truyền vào.
            5. Nếu is_primary=True, bỏ đánh dấu ảnh chính của các ảnh
               khác trước khi thêm ảnh mới.

        Args:
            product_id: Id của sản phẩm cần thêm ảnh.
            file_storage: Đối tượng file từ request (werkzeug FileStorage).
            is_primary: Có đặt làm ảnh chính hay không.

        Returns:
            ProductImage: Đối tượng ảnh vừa được tạo.

        Raises:
            ProductNotFoundError: Khi không tìm thấy sản phẩm.
            MaxImagesExceededError: Khi sản phẩm đã đạt giới hạn số
                lượng ảnh tối đa.
        """

        ProductService.get_product_by_id(product_id)

        current_image_count = ProductImageRepository.count_by_product_id(product_id)

        if current_image_count >= MAX_IMAGES_PER_PRODUCT:
            raise MaxImagesExceededError(
                f'Sản phẩm chỉ được phép có tối đa {MAX_IMAGES_PER_PRODUCT} ảnh.'
            )

        image_url = UploadService.save_product_image(file_storage)

        is_first_image = current_image_count == 0
        should_be_primary = is_primary or is_first_image

        if should_be_primary:
            ProductImageRepository.unset_primary_for_product(product_id)

        new_image = ProductImage(
            product_id=product_id,
            image_url=image_url,
            is_primary=should_be_primary,
            sort_order=current_image_count,
        )

        return ProductImageRepository.create(new_image)

    @staticmethod
    def set_primary_image(product_id, image_id):
        """Đặt một ảnh làm ảnh đại diện chính của sản phẩm.

        Args:
            product_id: Id của sản phẩm.
            image_id: Id của ảnh cần đặt làm ảnh chính.

        Returns:
            ProductImage: Đối tượng ảnh sau khi được đặt làm ảnh chính.

        Raises:
            ImageNotFoundError: Khi không tìm thấy ảnh, hoặc ảnh không
                thuộc về sản phẩm được chỉ định.
        """

        image = ProductImageRepository.get_by_id(image_id)

        if image is None or image.product_id != product_id:
            raise ImageNotFoundError('Không tìm thấy ảnh thuộc sản phẩm này.')

        if not image.is_primary:
            ProductImageRepository.unset_primary_for_product(product_id)
            image.is_primary = True
            ProductImageRepository.update(image)

        return image

    @staticmethod
    def delete_product_image(product_id, image_id):
        """Xóa một ảnh khỏi sản phẩm.

        Nếu ảnh bị xóa là ảnh chính và sản phẩm vẫn còn ảnh khác, tự
        động đặt ảnh đầu tiên trong số còn lại làm ảnh chính mới.

        Args:
            product_id: Id của sản phẩm.
            image_id: Id của ảnh cần xóa.

        Raises:
            ImageNotFoundError: Khi không tìm thấy ảnh, hoặc ảnh không
                thuộc về sản phẩm được chỉ định.
        """

        image = ProductImageRepository.get_by_id(image_id)

        if image is None or image.product_id != product_id:
            raise ImageNotFoundError('Không tìm thấy ảnh thuộc sản phẩm này.')

        was_primary = image.is_primary
        image_url = image.image_url

        ProductImageRepository.delete(image)
        UploadService.delete_product_image(image_url)

        if was_primary:
            remaining_images = ProductImageRepository.get_by_product_id(product_id)

            if remaining_images:
                new_primary_image = remaining_images[0]
                new_primary_image.is_primary = True
                ProductImageRepository.update(new_primary_image)