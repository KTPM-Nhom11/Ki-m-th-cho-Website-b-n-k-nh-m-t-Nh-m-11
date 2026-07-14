"""Repository xử lý truy vấn dữ liệu cho bảng order_items.

Repository chỉ chứa các câu truy vấn CRUD thuần túy tới database,
không chứa bất kỳ business logic nào. Mọi quy tắc nghiệp vụ (VD: tính
line_total, tạo snapshot tên/giá sản phẩm) thuộc trách nhiệm của tầng
Service.
"""

from app.extensions import db
from app.models.order_item_model import OrderItem


class OrderItemRepository:
    """Repository thao tác dữ liệu với Model OrderItem."""

    @staticmethod
    def get_by_id(order_item_id):
        """Lấy một OrderItem theo id.

        Args:
            order_item_id: Id của dòng đơn hàng cần lấy.

        Returns:
            OrderItem hoặc None nếu không tìm thấy.
        """

        return db.session.get(OrderItem, order_item_id)

    @staticmethod
    def get_by_order_id(order_id):
        """Lấy toàn bộ dòng sản phẩm thuộc một đơn hàng.

        Args:
            order_id: Id của đơn hàng cần lấy chi tiết.

        Returns:
            list[OrderItem]: Danh sách OrderItem thuộc đơn hàng được
                chỉ định.
        """

        return OrderItem.query.filter_by(order_id=order_id).all()

    @staticmethod
    def get_by_user_and_product(user_id, product_id):
        """Lấy danh sách dòng đơn hàng mà một người dùng đã mua một sản phẩm cụ thể.

        Phục vụ Service kiểm tra điều kiện "đã mua hàng" (verified
        purchase) trước khi cho phép người dùng viết đánh giá sản phẩm.

        Args:
            user_id: Id của người dùng cần kiểm tra.
            product_id: Id của sản phẩm cần kiểm tra.

        Returns:
            list[OrderItem]: Danh sách OrderItem khớp điều kiện, kèm
                thông tin Order liên quan (join sẵn để Service không
                cần truy vấn thêm).
        """

        from app.models.order_model import Order

        return (
            OrderItem.query
            .join(Order, Order.id == OrderItem.order_id)
            .filter(Order.user_id == user_id)
            .filter(OrderItem.product_id == product_id)
            .all()
        )

    @staticmethod
    def get_unreviewed_by_user_and_product(user_id, product_id):
        """Lấy dòng đơn hàng chưa được đánh giá của một người dùng cho
        một sản phẩm cụ thể.

        Args:
            user_id: Id của người dùng cần kiểm tra.
            product_id: Id của sản phẩm cần kiểm tra.

        Returns:
            OrderItem hoặc None: Dòng đơn hàng đầu tiên chưa có Review
                liên kết, hoặc None nếu không tồn tại.
        """

        from app.models.order_model import Order
        from app.models.review_model import Review

        return (
            OrderItem.query
            .join(Order, Order.id == OrderItem.order_id)
            .outerjoin(Review, Review.order_item_id == OrderItem.id)
            .filter(Order.user_id == user_id)
            .filter(OrderItem.product_id == product_id)
            .filter(Review.id.is_(None))
            .first()
        )

    @staticmethod
    def sum_quantity_by_product(product_id, excluded_statuses=None):
        """Tính tổng số lượng một sản phẩm đã được bán ra qua các đơn hàng.

        Args:
            product_id: Id của sản phẩm cần tính tổng số lượng đã bán.
            excluded_statuses: Danh sách trạng thái đơn hàng cần loại
                trừ khỏi kết quả tính, mặc định loại trừ 'cancelled'.

        Returns:
            int: Tổng số lượng đã bán, trả về 0 nếu chưa có đơn hàng nào.
        """

        from app.models.order_model import Order

        if excluded_statuses is None:
            excluded_statuses = ['cancelled']

        total = (
            db.session.query(db.func.sum(OrderItem.quantity))
            .join(Order, Order.id == OrderItem.order_id)
            .filter(OrderItem.product_id == product_id)
            .filter(Order.status.notin_(excluded_statuses))
            .scalar()
        )

        return total if total is not None else 0

    @staticmethod
    def create(order_item):
        """Thêm một OrderItem mới vào database.

        Args:
            order_item: Đối tượng OrderItem đã được khởi tạo, chưa lưu.

        Returns:
            OrderItem: Đối tượng OrderItem đã được lưu, kèm id tự sinh.
        """

        db.session.add(order_item)
        db.session.commit()

        return order_item

    @staticmethod
    def bulk_create(order_items):
        """Thêm nhiều OrderItem cùng lúc vào database.

        Dùng khi tạo đơn hàng từ giỏ hàng có nhiều dòng sản phẩm, giúp
        giảm số lần commit so với việc gọi create() lặp lại nhiều lần.

        Args:
            order_items: Danh sách các đối tượng OrderItem đã khởi tạo,
                chưa lưu vào database.

        Returns:
            list[OrderItem]: Danh sách OrderItem đã được lưu.
        """

        db.session.add_all(order_items)
        db.session.commit()

        return order_items

    @staticmethod
    def update(order_item):
        """Lưu lại các thay đổi của một OrderItem đã tồn tại.

        Args:
            order_item: Đối tượng OrderItem đã được chỉnh sửa thuộc tính.

        Returns:
            OrderItem: Đối tượng OrderItem sau khi được cập nhật.
        """

        db.session.commit()

        return order_item

    @staticmethod
    def delete(order_item):
        """Xóa một OrderItem khỏi database.

        Args:
            order_item: Đối tượng OrderItem cần xóa.
        """

        db.session.delete(order_item)
        db.session.commit()