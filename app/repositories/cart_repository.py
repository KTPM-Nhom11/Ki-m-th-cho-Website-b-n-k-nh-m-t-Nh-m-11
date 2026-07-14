"""Repository xử lý truy vấn dữ liệu cho bảng cart.

Repository chỉ chứa các câu truy vấn CRUD thuần túy tới database,
không chứa bất kỳ business logic nào. Mọi quy tắc nghiệp vụ (VD: tính
tổng tiền giỏ hàng, kiểm tra tồn kho trước khi thêm sản phẩm) thuộc
trách nhiệm của tầng Service.
"""

from app.extensions import db
from app.models.cart_model import Cart


class CartRepository:
    """Repository thao tác dữ liệu với Model Cart."""

    @staticmethod
    def get_by_id(cart_id):
        """Lấy một Cart theo id.

        Args:
            cart_id: Id của giỏ hàng cần lấy.

        Returns:
            Cart hoặc None nếu không tìm thấy.
        """

        return db.session.get(Cart, cart_id)

    @staticmethod
    def get_by_user_id(user_id):
        """Lấy giỏ hàng của một người dùng cụ thể.

        Args:
            user_id: Id của người dùng cần lấy giỏ hàng.

        Returns:
            Cart hoặc None nếu người dùng chưa có giỏ hàng.
        """

        return Cart.query.filter_by(user_id=user_id).first()

    @staticmethod
    def exists_by_user_id(user_id):
        """Kiểm tra một người dùng đã có giỏ hàng hay chưa.

        Args:
            user_id: Id của người dùng cần kiểm tra.

        Returns:
            bool: True nếu người dùng đã có giỏ hàng, ngược lại False.
        """

        return Cart.query.filter_by(user_id=user_id).first() is not None

    @staticmethod
    def create(cart):
        """Thêm một Cart mới vào database.

        Args:
            cart: Đối tượng Cart đã được khởi tạo, chưa lưu vào database.

        Returns:
            Cart: Đối tượng Cart đã được lưu, kèm id được sinh tự động.
        """

        db.session.add(cart)
        db.session.commit()

        return cart

    @staticmethod
    def update(cart):
        """Lưu lại các thay đổi của một Cart đã tồn tại.

        Args:
            cart: Đối tượng Cart đã được chỉnh sửa thuộc tính.

        Returns:
            Cart: Đối tượng Cart sau khi được cập nhật.
        """

        db.session.commit()

        return cart

    @staticmethod
    def delete(cart):
        """Xóa một Cart khỏi database.

        Args:
            cart: Đối tượng Cart cần xóa.
        """

        db.session.delete(cart)
        db.session.commit()

    @staticmethod
    def touch_updated_at(cart):
        """Cập nhật lại thời điểm updated_at của giỏ hàng.

        Được gọi mỗi khi có thay đổi trên các dòng cart_items (thêm,
        sửa, xóa sản phẩm), để phản ánh đúng thời điểm giỏ hàng được
        tương tác lần cuối. Đây là thao tác cập nhật dữ liệu thuần
        túy, không chứa điều kiện nghiệp vụ.

        Args:
            cart: Đối tượng Cart cần cập nhật thời gian.

        Returns:
            Cart: Đối tượng Cart sau khi được cập nhật.
        """

        db.session.commit()

        return cart