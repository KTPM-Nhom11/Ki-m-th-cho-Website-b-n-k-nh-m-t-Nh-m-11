"""Repository xử lý truy vấn dữ liệu cho bảng orders.

Repository chỉ chứa các câu truy vấn CRUD, tìm kiếm và thống kê thuần
túy tới database, không chứa bất kỳ business logic nào. Mọi quy tắc
nghiệp vụ (VD: kiểm tra luồng chuyển trạng thái, tính tổng tiền, trừ
tồn kho) thuộc trách nhiệm của tầng Service.
"""

from app.extensions import db
from app.models.order_model import Order


class OrderRepository:
    """Repository thao tác dữ liệu với Model Order."""

    @staticmethod
    def get_by_id(order_id):
        """Lấy một Order theo id.

        Args:
            order_id: Id của đơn hàng cần lấy.

        Returns:
            Order hoặc None nếu không tìm thấy.
        """

        return db.session.get(Order, order_id)

    @staticmethod
    def get_by_order_code(order_code):
        """Lấy một Order theo mã đơn hàng.

        Args:
            order_code: Mã đơn hàng hiển thị cho khách hàng.

        Returns:
            Order hoặc None nếu không tìm thấy.
        """

        return Order.query.filter_by(order_code=order_code.strip().upper()).first()

    @staticmethod
    def exists_by_order_code(order_code):
        """Kiểm tra mã đơn hàng đã tồn tại trong hệ thống hay chưa.

        Dùng để đảm bảo mã đơn hàng sinh tự động không bị trùng lặp.

        Args:
            order_code: Mã đơn hàng cần kiểm tra.

        Returns:
            bool: True nếu mã đơn hàng đã tồn tại, ngược lại False.
        """

        return Order.query.filter_by(
            order_code=order_code.strip().upper()
        ).first() is not None

    @staticmethod
    def get_by_user_id(user_id, page=1, per_page=10, status=None):
        """Lấy danh sách đơn hàng của một người dùng, có phân trang.

        Args:
            user_id: Id của người dùng cần lấy lịch sử đơn hàng.
            page: Số trang hiện tại.
            per_page: Số lượng bản ghi trên mỗi trang.
            status: Lọc theo trạng thái đơn hàng cụ thể, bỏ qua nếu None.

        Returns:
            Pagination: Đối tượng phân trang chứa danh sách Order của
                người dùng, sắp xếp theo thời gian tạo mới nhất trước.
        """

        query = Order.query.filter_by(user_id=user_id)

        if status is not None:
            query = query.filter(Order.status == status)

        query = query.order_by(Order.created_at.desc())

        return query.paginate(page=page, per_page=per_page, error_out=False)

    @staticmethod
    def get_paginated(page=1, per_page=20, status=None, start_date=None, end_date=None):
        """Lấy danh sách toàn bộ đơn hàng có phân trang, phục vụ Admin.

        Args:
            page: Số trang hiện tại.
            per_page: Số lượng bản ghi trên mỗi trang.
            status: Lọc theo trạng thái đơn hàng, bỏ qua nếu None.
            start_date: Lọc đơn hàng từ ngày này, bỏ qua nếu None.
            end_date: Lọc đơn hàng đến ngày này, bỏ qua nếu None.

        Returns:
            Pagination: Đối tượng phân trang chứa danh sách Order khớp
                điều kiện lọc, sắp xếp theo thời gian tạo mới nhất trước.
        """

        query = Order.query

        if status is not None:
            query = query.filter(Order.status == status)

        if start_date is not None:
            query = query.filter(Order.created_at >= start_date)

        if end_date is not None:
            query = query.filter(Order.created_at <= end_date)

        query = query.order_by(Order.created_at.desc())

        return query.paginate(page=page, per_page=per_page, error_out=False)

    @staticmethod
    def count_by_status(status):
        """Đếm số lượng đơn hàng theo một trạng thái cụ thể.

        Args:
            status: Trạng thái đơn hàng cần đếm.

        Returns:
            int: Số lượng Order khớp trạng thái được chỉ định.
        """

        return Order.query.filter_by(status=status).count()

    @staticmethod
    def sum_revenue_between(start_date, end_date, excluded_statuses=None):
        """Tính tổng doanh thu (total_amount) trong một khoảng thời gian.

        Phục vụ thống kê Dashboard Admin (doanh thu theo ngày/tháng/năm).
        Mặc định loại trừ các đơn hàng đã hủy khỏi doanh thu.

        Args:
            start_date: Thời điểm bắt đầu tính doanh thu.
            end_date: Thời điểm kết thúc tính doanh thu.
            excluded_statuses: Danh sách trạng thái cần loại trừ, mặc
                định loại trừ 'cancelled' nếu không truyền vào.

        Returns:
            Decimal: Tổng doanh thu trong khoảng thời gian, trả về 0
                nếu không có đơn hàng nào khớp điều kiện.
        """

        if excluded_statuses is None:
            excluded_statuses = ['cancelled']

        total = (
            db.session.query(db.func.sum(Order.total_amount))
            .filter(Order.created_at >= start_date)
            .filter(Order.created_at <= end_date)
            .filter(Order.status.notin_(excluded_statuses))
            .scalar()
        )

        return total if total is not None else 0

    @staticmethod
    def create(order):
        """Thêm một Order mới vào database.

        Args:
            order: Đối tượng Order đã được khởi tạo, chưa lưu vào database.

        Returns:
            Order: Đối tượng Order đã được lưu, kèm id được sinh tự động.
        """

        db.session.add(order)
        db.session.commit()

        return order

    @staticmethod
    def update(order):
        """Lưu lại các thay đổi của một Order đã tồn tại.

        Args:
            order: Đối tượng Order đã được chỉnh sửa thuộc tính (VD:
                thay đổi status).

        Returns:
            Order: Đối tượng Order sau khi được cập nhật.
        """

        db.session.commit()

        return order

    @staticmethod
    def delete(order):
        """Xóa một Order khỏi database.

        Lưu ý: theo thiết kế database, thao tác xóa Order hiếm khi
        được sử dụng trong thực tế nghiệp vụ (nên hủy đơn thay vì xóa
        để giữ lịch sử), phương thức này chỉ phục vụ mục đích quản trị
        đặc biệt hoặc kiểm thử.

        Args:
            order: Đối tượng Order cần xóa.
        """

        db.session.delete(order)
        db.session.commit()