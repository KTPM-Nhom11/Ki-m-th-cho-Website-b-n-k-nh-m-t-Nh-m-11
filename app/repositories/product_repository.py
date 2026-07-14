"""Repository xử lý truy vấn dữ liệu cho bảng products.

Repository chỉ chứa các câu truy vấn CRUD và tìm kiếm/lọc/sắp xếp
thuần túy tới database, không chứa bất kỳ business logic nào. Mọi quy
tắc nghiệp vụ (VD: tính giá sau khuyến mãi, kiểm tra tồn kho trước khi
đặt hàng) thuộc trách nhiệm của tầng Service.
"""

from app.extensions import db
from app.models.product_model import Product


class ProductRepository:
    """Repository thao tác dữ liệu với Model Product."""

    @staticmethod
    def get_by_id(product_id):
        """Lấy một Product theo id.

        Args:
            product_id: Id của sản phẩm cần lấy.

        Returns:
            Product hoặc None nếu không tìm thấy.
        """

        return db.session.get(Product, product_id)

    @staticmethod
    def get_by_slug(slug):
        """Lấy một Product theo slug.

        Args:
            slug: Định danh URL của sản phẩm cần tìm.

        Returns:
            Product hoặc None nếu không tìm thấy.
        """

        return Product.query.filter_by(slug=slug.strip().lower()).first()

    @staticmethod
    def get_by_sku(sku):
        """Lấy một Product theo mã SKU.

        Args:
            sku: Mã quản lý kho cần tìm.

        Returns:
            Product hoặc None nếu không tìm thấy.
        """

        return Product.query.filter_by(sku=sku.strip().upper()).first()

    @staticmethod
    def exists_by_slug(slug, exclude_id=None):
        """Kiểm tra slug đã tồn tại trong hệ thống hay chưa.

        Args:
            slug: Định danh URL cần kiểm tra.
            exclude_id: Id sản phẩm cần loại trừ khỏi kiểm tra.

        Returns:
            bool: True nếu slug đã tồn tại, ngược lại False.
        """

        query = Product.query.filter(
            db.func.lower(Product.slug) == slug.strip().lower()
        )

        if exclude_id is not None:
            query = query.filter(Product.id != exclude_id)

        return query.first() is not None

    @staticmethod
    def exists_by_sku(sku, exclude_id=None):
        """Kiểm tra mã SKU đã tồn tại trong hệ thống hay chưa.

        Args:
            sku: Mã quản lý kho cần kiểm tra.
            exclude_id: Id sản phẩm cần loại trừ khỏi kiểm tra.

        Returns:
            bool: True nếu SKU đã tồn tại, ngược lại False.
        """

        query = Product.query.filter(
            db.func.upper(Product.sku) == sku.strip().upper()
        )

        if exclude_id is not None:
            query = query.filter(Product.id != exclude_id)

        return query.first() is not None

    @staticmethod
    def search(
        keyword=None,
        category_id=None,
        brand_id=None,
        min_price=None,
        max_price=None,
        frame_shape=None,
        frame_material=None,
        gender=None,
        is_active=True,
        sort_by='created_at',
        sort_direction='desc',
        page=1,
        per_page=20,
    ):
        """Tìm kiếm và lọc sản phẩm theo nhiều tiêu chí kết hợp.

        Đây là truy vấn tìm kiếm thuần túy, không tính toán giá hiển
        thị hay kiểm tra tồn kho theo nghiệp vụ; các xử lý đó thuộc về
        Service sau khi nhận kết quả từ Repository.

        Args:
            keyword: Từ khóa tìm theo tên sản phẩm, bỏ qua nếu None.
            category_id: Lọc theo danh mục, bỏ qua nếu None.
            brand_id: Lọc theo thương hiệu, bỏ qua nếu None.
            min_price: Giá tối thiểu, bỏ qua nếu None.
            max_price: Giá tối đa, bỏ qua nếu None.
            frame_shape: Lọc theo hình dáng gọng, bỏ qua nếu None.
            frame_material: Lọc theo chất liệu gọng, bỏ qua nếu None.
            gender: Lọc theo giới tính phù hợp, bỏ qua nếu None.
            is_active: Lọc theo trạng thái hiển thị, mặc định chỉ lấy
                sản phẩm đang bán (True). Truyền None để lấy cả hai.
            sort_by: Tên trường sắp xếp ('price', 'created_at',
                'view_count', 'name'). Mặc định 'created_at'.
            sort_direction: Chiều sắp xếp ('asc' hoặc 'desc'). Mặc định 'desc'.
            page: Số trang hiện tại.
            per_page: Số lượng bản ghi trên mỗi trang.

        Returns:
            Pagination: Đối tượng phân trang của SQLAlchemy chứa danh
                sách Product khớp điều kiện của trang hiện tại.
        """

        query = Product.query

        if is_active is not None:
            query = query.filter(Product.is_active == is_active)

        if keyword:
            keyword_pattern = f'%{keyword.strip()}%'
            query = query.filter(Product.name.ilike(keyword_pattern))

        if category_id is not None:
            query = query.filter(Product.category_id == category_id)

        if brand_id is not None:
            query = query.filter(Product.brand_id == brand_id)

        if min_price is not None:
            query = query.filter(Product.price >= min_price)

        if max_price is not None:
            query = query.filter(Product.price <= max_price)

        if frame_shape:
            query = query.filter(Product.frame_shape == frame_shape.strip())

        if frame_material:
            query = query.filter(Product.frame_material == frame_material.strip())

        if gender:
            query = query.filter(Product.gender == gender.strip().lower())

        sortable_columns = {
            'price': Product.price,
            'created_at': Product.created_at,
            'view_count': Product.view_count,
            'name': Product.name,
        }
        sort_column = sortable_columns.get(sort_by, Product.created_at)

        if sort_direction == 'asc':
            query = query.order_by(sort_column.asc())
        else:
            query = query.order_by(sort_column.desc())

        return query.paginate(page=page, per_page=per_page, error_out=False)

    @staticmethod
    def get_related_products(category_id, exclude_product_id, limit=8):
        """Lấy danh sách sản phẩm liên quan cùng danh mục.

        Args:
            category_id: Id danh mục dùng để tìm sản phẩm liên quan.
            exclude_product_id: Id sản phẩm hiện tại cần loại trừ khỏi
                kết quả.
            limit: Số lượng sản phẩm tối đa cần lấy.

        Returns:
            list[Product]: Danh sách sản phẩm liên quan, đang hiển thị,
                sắp xếp theo lượt xem giảm dần.
        """

        return (
            Product.query
            .filter(Product.category_id == category_id)
            .filter(Product.id != exclude_product_id)
            .filter(Product.is_active.is_(True))
            .order_by(Product.view_count.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_best_sellers(limit=10):
        """Lấy danh sách sản phẩm bán chạy nhất dựa trên số lượng đã bán.

        Truy vấn tổng hợp số lượng bán ra từ order_items, chỉ tính các
        đơn hàng không ở trạng thái 'cancelled'. Đây vẫn là truy vấn
        dữ liệu thuần túy (aggregation), không phải business logic.

        Args:
            limit: Số lượng sản phẩm tối đa cần lấy.

        Returns:
            list[tuple]: Danh sách các tuple (Product, tổng_số_lượng_bán),
                sắp xếp theo tổng số lượng bán giảm dần.
        """

        from app.models.order_item_model import OrderItem
        from app.models.order_model import Order

        sold_subq = (
        db.session.query(
            OrderItem.product_id.label('product_id'),
            db.func.sum(OrderItem.quantity).label('total_sold'),
        )
        .join(Order, Order.id == OrderItem.order_id)
        .filter(Order.status != 'cancelled')
        .group_by(OrderItem.product_id)
        .subquery()
    )

        return (
        db.session.query(Product, sold_subq.c.total_sold)
        .join(sold_subq, sold_subq.c.product_id == Product.id)
        .order_by(sold_subq.c.total_sold.desc())
        .limit(limit)
        .all()
    )

    @staticmethod
    def increment_view_count(product_id):
        """Tăng số lượt xem của một sản phẩm thêm 1 đơn vị.

        Đây là thao tác cập nhật dữ liệu thuần túy (increment), không
        chứa điều kiện nghiệp vụ, nên được đặt tại Repository.

        Args:
            product_id: Id của sản phẩm cần tăng lượt xem.
        """

        product = db.session.get(Product, product_id)

        if product is not None:
            product.view_count = product.view_count + 1
            db.session.commit()

    @staticmethod
    def decrease_stock(product_id, quantity):
        """Giảm số lượng tồn kho của sản phẩm sau khi đặt hàng thành công.

        Đây là thao tác cập nhật dữ liệu thuần túy. Việc kiểm tra tồn
        kho có đủ để trừ hay không phải được thực hiện ở tầng Service
        trước khi gọi phương thức này.

        Args:
            product_id: Id của sản phẩm cần giảm tồn kho.
            quantity: Số lượng cần giảm.

        Returns:
            Product hoặc None: Đối tượng Product sau khi cập nhật, hoặc
                None nếu không tìm thấy sản phẩm.
        """

        product = db.session.get(Product, product_id)

        if product is not None:
            product.stock_quantity = product.stock_quantity - quantity
            db.session.commit()

        return product

    @staticmethod
    def increase_stock(product_id, quantity):
        """Tăng số lượng tồn kho của sản phẩm (VD: khi hủy đơn hàng).

        Args:
            product_id: Id của sản phẩm cần tăng tồn kho.
            quantity: Số lượng cần tăng.

        Returns:
            Product hoặc None: Đối tượng Product sau khi cập nhật, hoặc
                None nếu không tìm thấy sản phẩm.
        """

        product = db.session.get(Product, product_id)

        if product is not None:
            product.stock_quantity = product.stock_quantity + quantity
            db.session.commit()

        return product

    @staticmethod
    def create(product):
        """Thêm một Product mới vào database.

        Args:
            product: Đối tượng Product đã được khởi tạo, chưa lưu.

        Returns:
            Product: Đối tượng Product đã được lưu, kèm id tự sinh.
        """

        db.session.add(product)
        db.session.commit()

        return product

    @staticmethod
    def update(product):
        """Lưu lại các thay đổi của một Product đã tồn tại.

        Args:
            product: Đối tượng Product đã được chỉnh sửa thuộc tính.

        Returns:
            Product: Đối tượng Product sau khi được cập nhật.
        """

        db.session.commit()

        return product

    @staticmethod
    def delete(product):
        """Xóa một Product khỏi database.

        Args:
            product: Đối tượng Product cần xóa.
        """

        db.session.delete(product)
        db.session.commit()

    @staticmethod
    def count_all(is_active=None):
        """Đếm tổng số sản phẩm hiện có trong hệ thống.

        Args:
            is_active: Lọc theo trạng thái hiển thị, bỏ qua nếu None.

        Returns:
            int: Tổng số bản ghi Product khớp điều kiện.
        """

        query = Product.query

        if is_active is not None:
            query = query.filter(Product.is_active == is_active)

        return query.count()