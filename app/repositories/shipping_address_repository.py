"""Repository xử lý truy vấn dữ liệu cho bảng shipping_addresses.

Repository chỉ chứa các câu truy vấn CRUD thuần túy tới database,
không chứa bất kỳ business logic nào. Mọi quy tắc nghiệp vụ (VD: đảm
bảo chỉ có một địa chỉ mặc định cho mỗi người dùng) thuộc trách nhiệm
của tầng Service.
"""

from app.extensions import db
from app.models.shipping_address_model import ShippingAddress


class ShippingAddressRepository:
    """Repository thao tác dữ liệu với Model ShippingAddress."""

    @staticmethod
    def get_by_id(address_id):
        """Lấy một ShippingAddress theo id.

        Args:
            address_id: Id của địa chỉ cần lấy.

        Returns:
            ShippingAddress hoặc None nếu không tìm thấy.
        """

        return db.session.get(ShippingAddress, address_id)

    @staticmethod
    def get_by_user_id(user_id):
        """Lấy toàn bộ địa chỉ giao hàng của một người dùng.

        Args:
            user_id: Id của người dùng cần lấy địa chỉ.

        Returns:
            list[ShippingAddress]: Danh sách địa chỉ, địa chỉ mặc định
                được sắp xếp lên đầu, sau đó theo thời gian tạo mới nhất.
        """

        return (
            ShippingAddress.query
            .filter_by(user_id=user_id)
            .order_by(ShippingAddress.is_default.desc(), ShippingAddress.created_at.desc())
            .all()
        )

    @staticmethod
    def get_default_address(user_id):
        """Lấy địa chỉ mặc định của một người dùng.

        Args:
            user_id: Id của người dùng cần lấy địa chỉ mặc định.

        Returns:
            ShippingAddress hoặc None nếu người dùng chưa có địa chỉ
                mặc định.
        """

        return (
            ShippingAddress.query
            .filter_by(user_id=user_id, is_default=True)
            .first()
        )

    @staticmethod
    def count_by_user_id(user_id):
        """Đếm số lượng địa chỉ hiện có của một người dùng.

        Args:
            user_id: Id của người dùng cần đếm địa chỉ.

        Returns:
            int: Số lượng ShippingAddress thuộc người dùng được chỉ định.
        """

        return ShippingAddress.query.filter_by(user_id=user_id).count()

    @staticmethod
    def unset_default_for_user(user_id):
        """Bỏ đánh dấu địa chỉ mặc định của toàn bộ địa chỉ thuộc một user.

        Thao tác này thường được gọi trước khi đánh dấu một địa chỉ
        khác làm địa chỉ mặc định mới, đảm bảo mỗi người dùng chỉ có
        duy nhất một địa chỉ mặc định tại một thời điểm.

        Args:
            user_id: Id của người dùng cần bỏ đánh dấu địa chỉ mặc định.
        """

        ShippingAddress.query.filter_by(
            user_id=user_id, is_default=True
        ).update({'is_default': False})

        db.session.commit()

    @staticmethod
    def create(address):
        """Thêm một ShippingAddress mới vào database.

        Args:
            address: Đối tượng ShippingAddress đã khởi tạo, chưa lưu.

        Returns:
            ShippingAddress: Đối tượng đã được lưu, kèm id tự sinh.
        """

        db.session.add(address)
        db.session.commit()

        return address

    @staticmethod
    def update(address):
        """Lưu lại các thay đổi của một ShippingAddress đã tồn tại.

        Args:
            address: Đối tượng ShippingAddress đã được chỉnh sửa.

        Returns:
            ShippingAddress: Đối tượng sau khi được cập nhật.
        """

        db.session.commit()

        return address

    @staticmethod
    def delete(address):
        """Xóa một ShippingAddress khỏi database.

        Args:
            address: Đối tượng ShippingAddress cần xóa.
        """

        db.session.delete(address)
        db.session.commit()

    @staticmethod
    def count_orders_using_address(address_id):
        """Đếm số lượng đơn hàng đang tham chiếu tới một địa chỉ cụ thể.

        Phương thức này phục vụ Service kiểm tra trước khi cho phép
        xóa địa chỉ, vì database áp dụng ràng buộc RESTRICT trên khóa
        ngoại shipping_address_id trong bảng orders.

        Args:
            address_id: Id của địa chỉ cần đếm đơn hàng liên quan.

        Returns:
            int: Số lượng Order đang tham chiếu tới địa chỉ này.
        """

        from app.models.order_model import Order

        return Order.query.filter_by(shipping_address_id=address_id).count()