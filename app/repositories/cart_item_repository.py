"""Repository xử lý truy vấn dữ liệu cho bảng cart_items.

Repository chỉ chứa các câu truy vấn CRUD thuần túy tới database,
không chứa bất kỳ business logic nào. Mọi quy tắc nghiệp vụ (VD: kiểm
tra tồn kho trước khi tăng số lượng, tính tổng tiền dòng sản phẩm)
thuộc trách nhiệm của tầng Service.
"""

from app.extensions import db
from app.models.cart_item_model import CartItem


class CartItemRepository:
    """Repository thao tác dữ liệu với Model CartItem."""

    @staticmethod
    def get_by_id(cart_item_id):
        """Lấy một CartItem theo id.

        Args:
            cart_item_id: Id của dòng giỏ hàng cần lấy.

        Returns:
            CartItem hoặc None nếu không tìm thấy.
        """

        return db.session.get(CartItem, cart_item_id)

    @staticmethod
    def get_by_cart_id(cart_id):
        """Lấy toàn bộ dòng sản phẩm thuộc một giỏ hàng.

        Args:
            cart_id: Id của giỏ hàng cần lấy danh sách sản phẩm.

        Returns:
            list[CartItem]: Danh sách CartItem, sắp xếp theo thời gian
                thêm vào giỏ gần nhất trước.
        """

        return (
            CartItem.query
            .filter_by(cart_id=cart_id)
            .order_by(CartItem.created_at.desc())
            .all()
        )

    @staticmethod
    def get_by_cart_and_product(cart_id, product_id):
        """Lấy dòng sản phẩm cụ thể trong giỏ hàng theo cart_id và product_id.

        Dùng để kiểm tra sản phẩm đã tồn tại trong giỏ hàng hay chưa
        trước khi quyết định thêm dòng mới hoặc cập nhật số lượng dòng
        hiện có (tuân theo ràng buộc UNIQUE trên cặp cart_id, product_id).

        Args:
            cart_id: Id của giỏ hàng.
            product_id: Id của sản phẩm cần tìm trong giỏ hàng.

        Returns:
            CartItem hoặc None nếu sản phẩm chưa có trong giỏ hàng.
        """

        return CartItem.query.filter_by(
            cart_id=cart_id, product_id=product_id
        ).first()

    @staticmethod
    def count_by_cart_id(cart_id):
        """Đếm số dòng sản phẩm khác nhau hiện có trong một giỏ hàng.

        Args:
            cart_id: Id của giỏ hàng cần đếm.

        Returns:
            int: Số lượng CartItem thuộc giỏ hàng được chỉ định.
        """

        return CartItem.query.filter_by(cart_id=cart_id).count()

    @staticmethod
    def create(cart_item):
        """Thêm một CartItem mới vào database.

        Args:
            cart_item: Đối tượng CartItem đã được khởi tạo, chưa lưu.

        Returns:
            CartItem: Đối tượng CartItem đã được lưu, kèm id tự sinh.
        """

        db.session.add(cart_item)
        db.session.commit()

        return cart_item

    @staticmethod
    def update(cart_item):
        """Lưu lại các thay đổi của một CartItem đã tồn tại.

        Args:
            cart_item: Đối tượng CartItem đã được chỉnh sửa thuộc tính.

        Returns:
            CartItem: Đối tượng CartItem sau khi được cập nhật.
        """

        db.session.commit()

        return cart_item

    @staticmethod
    def delete(cart_item):
        """Xóa một CartItem khỏi database.

        Args:
            cart_item: Đối tượng CartItem cần xóa.
        """

        db.session.delete(cart_item)
        db.session.commit()

    @staticmethod
    def delete_all_by_cart_id(cart_id):
        """Xóa toàn bộ dòng sản phẩm thuộc một giỏ hàng.

        Thường được gọi sau khi đơn hàng được tạo thành công từ giỏ
        hàng hiện tại, để làm trống giỏ hàng của khách.

        Args:
            cart_id: Id của giỏ hàng cần làm trống.
        """

        CartItem.query.filter_by(cart_id=cart_id).delete()
        db.session.commit()