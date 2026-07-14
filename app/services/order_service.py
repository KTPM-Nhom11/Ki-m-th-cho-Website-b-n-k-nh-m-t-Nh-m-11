"""Service xử lý toàn bộ business logic liên quan đến đơn hàng.

Đây là Service quan trọng nhất hệ thống, điều phối luồng đặt hàng từ
giỏ hàng: kiểm tra tồn kho lần cuối, tạo đơn hàng kèm snapshot thông
tin giao hàng và sản phẩm, trừ tồn kho, làm trống giỏ hàng, gửi email
xác nhận. Ngoài ra còn xử lý luồng hủy đơn (hoàn lại tồn kho) và quản
lý trạng thái đơn hàng dành cho Admin.

Lưu ý về tính toàn vẹn giao dịch: vì mỗi Repository tự thực hiện commit
riêng lẻ, các thao tác nhiều bước (tạo đơn, tạo chi tiết đơn, trừ tồn
kho, xóa giỏ hàng) không hoàn toàn atomic ở cấp cơ sở dữ liệu. Service
giảm thiểu rủi ro bằng cách kiểm tra tồn kho đầy đủ trước khi bắt đầu
ghi dữ liệu, và thực hiện hành động bù trừ (compensating action) khi
phát hiện lỗi giữa chừng.
"""

import random
import string
from datetime import datetime
from decimal import Decimal

from app.models.order_model import Order, ALLOWED_STATUS_TRANSITIONS
from app.models.order_item_model import OrderItem
from app.repositories.order_repository import OrderRepository
from app.repositories.order_item_repository import OrderItemRepository
from app.repositories.product_repository import ProductRepository
from app.repositories.shipping_address_repository import ShippingAddressRepository
from app.services.cart_service import CartService
from app.services.mail_service import MailService

# Ngưỡng tổng tiền hàng để áp dụng miễn phí vận chuyển
FREE_SHIPPING_THRESHOLD = Decimal('2000000')

# Phí vận chuyển tiêu chuẩn khi chưa đạt ngưỡng miễn phí
STANDARD_SHIPPING_FEE = Decimal('30000')

# Ngưỡng tổng tiền hàng để áp dụng giảm giá cố định
DISCOUNT_THRESHOLD = Decimal('5000000')

# Số tiền giảm giá cố định khi đạt ngưỡng DISCOUNT_THRESHOLD
DISCOUNT_AMOUNT = Decimal('200000')

# Tiền tố mã đơn hàng
ORDER_CODE_PREFIX = 'ORD'

# Số lần thử tối đa khi sinh mã đơn hàng duy nhất
ORDER_CODE_MAX_ATTEMPTS = 10

# Vai trò được phép chuyển đơn hàng sang các trạng thái do hệ thống quản trị
ADMIN_ONLY_STATUSES = {'confirmed', 'shipping', 'completed'}


class OrderServiceError(Exception):
    """Lớp ngoại lệ cơ sở cho mọi lỗi nghiệp vụ thuộc OrderService."""


class EmptyCartError(OrderServiceError):
    """Được ném ra khi giỏ hàng trống, không thể tiến hành đặt hàng."""


class AddressNotFoundError(OrderServiceError):
    """Được ném ra khi địa chỉ giao hàng không tồn tại."""


class AddressOwnershipError(OrderServiceError):
    """Được ném ra khi địa chỉ giao hàng không thuộc sở hữu của người
    dùng đặt hàng."""


class InsufficientStockError(OrderServiceError):
    """Được ném ra khi tồn kho không đủ đáp ứng tại thời điểm tạo đơn
    hàng (kiểm tra lần cuối, có thể khác với lúc thêm vào giỏ)."""


class OrderNotFoundError(OrderServiceError):
    """Được ném ra khi không tìm thấy đơn hàng với id hoặc mã đơn hàng
    được cung cấp."""


class OrderOwnershipError(OrderServiceError):
    """Được ném ra khi người dùng cố gắng thao tác trên đơn hàng không
    thuộc sở hữu của chính mình."""


class OrderNotCancellableError(OrderServiceError):
    """Được ném ra khi đơn hàng không còn ở trạng thái cho phép hủy."""


class InvalidStatusTransitionError(OrderServiceError):
    """Được ném ra khi yêu cầu chuyển trạng thái đơn hàng không hợp lệ."""


class OrderCreationFailedError(OrderServiceError):
    """Được ném ra khi có lỗi hệ thống trong quá trình tạo đơn hàng,
    sau khi đã thực hiện hành động bù trừ để giữ dữ liệu nhất quán."""


class OrderService:
    """Service chứa toàn bộ business logic liên quan đến đơn hàng."""

    @staticmethod
    def _generate_unique_order_code():
        """Sinh một mã đơn hàng duy nhất dựa trên thời gian và ký tự
        ngẫu nhiên.

        Định dạng: ORD + YYYYMMDDHHMMSS + 4 ký tự ngẫu nhiên (VD:
        ORD20260708153045A1B2).

        Returns:
            str: Mã đơn hàng duy nhất trong hệ thống.

        Raises:
            OrderCreationFailedError: Khi không thể sinh mã duy nhất
                sau ORDER_CODE_MAX_ATTEMPTS lần thử.
        """

        for _ in range(ORDER_CODE_MAX_ATTEMPTS):
            timestamp_part = datetime.utcnow().strftime('%Y%m%d%H%M%S')
            random_part = ''.join(
                random.choices(string.ascii_uppercase + string.digits, k=4)
            )
            candidate_code = f'{ORDER_CODE_PREFIX}{timestamp_part}{random_part}'

            if not OrderRepository.exists_by_order_code(candidate_code):
                return candidate_code

        raise OrderCreationFailedError(
            'Không thể sinh mã đơn hàng duy nhất. Vui lòng thử lại.'
        )

    @staticmethod
    def _calculate_shipping_fee(subtotal_amount):
        """Tính phí vận chuyển dựa trên tổng tiền hàng.

        Áp dụng miễn phí vận chuyển khi tổng tiền hàng đạt ngưỡng
        FREE_SHIPPING_THRESHOLD.

        Args:
            subtotal_amount: Tổng tiền hàng trước khi cộng phí vận chuyển.

        Returns:
            Decimal: Phí vận chuyển áp dụng cho đơn hàng.
        """

        if subtotal_amount >= FREE_SHIPPING_THRESHOLD:
            return Decimal('0')

        return STANDARD_SHIPPING_FEE

    @staticmethod
    def _calculate_discount(subtotal_amount):
        """Tính số tiền được giảm giá dựa trên tổng tiền hàng.

        Áp dụng giảm giá cố định DISCOUNT_AMOUNT khi tổng tiền hàng
        đạt ngưỡng DISCOUNT_THRESHOLD. Đây là chính sách khuyến mãi
        đơn giản của hệ thống hiện tại (không có bảng promotions
        riêng); nếu hệ thống mở rộng thêm mã giảm giá theo người dùng
        nhập, logic này sẽ được thay thế bởi PromotionService.

        Args:
            subtotal_amount: Tổng tiền hàng trước khi trừ giảm giá.

        Returns:
            Decimal: Số tiền được giảm giá.
        """

        if subtotal_amount >= DISCOUNT_THRESHOLD:
            return DISCOUNT_AMOUNT

        return Decimal('0')

    @staticmethod
    def create_order_from_cart(user_id, shipping_address_id, payment_method='cod', note=None):
        """Tạo một đơn hàng mới từ giỏ hàng hiện tại của người dùng.

        Quy trình nghiệp vụ:
            1. Kiểm tra giỏ hàng hợp lệ (không rỗng, sản phẩm còn bán,
               đủ tồn kho) thông qua CartService.
            2. Kiểm tra địa chỉ giao hàng tồn tại và thuộc sở hữu người dùng.
            3. Tính tổng tiền hàng, phí vận chuyển, giảm giá, tổng cộng.
            4. Sinh mã đơn hàng duy nhất.
            5. Tạo Order kèm snapshot thông tin địa chỉ giao hàng.
            6. Tạo các OrderItem kèm snapshot tên và giá sản phẩm.
            7. Trừ tồn kho của từng sản phẩm.
            8. Làm trống giỏ hàng.
            9. Gửi email xác nhận đơn hàng (không chặn luồng nếu thất bại).

        Args:
            user_id: Id của người dùng đặt hàng.
            shipping_address_id: Id của địa chỉ giao hàng đã lưu.
            payment_method: Phương thức thanh toán ('cod' hoặc
                'bank_transfer'), mặc định 'cod'.
            note: Ghi chú thêm của khách hàng, có thể là None.

        Returns:
            Order: Đối tượng Order vừa được tạo thành công, kèm danh
                sách items đã được nạp sẵn.

        Raises:
            EmptyCartError: Khi giỏ hàng đang trống.
            AddressNotFoundError: Khi địa chỉ giao hàng không tồn tại.
            AddressOwnershipError: Khi địa chỉ không thuộc sở hữu của
                người dùng đặt hàng.
            InsufficientStockError: Khi có sản phẩm không đủ tồn kho
                tại thời điểm tạo đơn.
            OrderCreationFailedError: Khi có lỗi hệ thống trong quá
                trình tạo đơn hàng.
        """

        try:
            cart_items = CartService.validate_cart_before_checkout(user_id)
        except Exception as error:
            if 'trống' in str(error):
                raise EmptyCartError(str(error)) from error
            raise InsufficientStockError(str(error)) from error

        address = ShippingAddressRepository.get_by_id(shipping_address_id)

        if address is None:
            raise AddressNotFoundError('Không tìm thấy địa chỉ giao hàng được chỉ định.')

        if address.user_id != user_id:
            raise AddressOwnershipError('Địa chỉ giao hàng này không thuộc sở hữu của bạn.')

        subtotal_amount = sum(
            (Decimal(str(item.unit_price)) * item.quantity for item in cart_items),
            Decimal('0'),
        )
        shipping_fee = OrderService._calculate_shipping_fee(subtotal_amount)
        discount_amount = OrderService._calculate_discount(subtotal_amount)
        total_amount = subtotal_amount + shipping_fee - discount_amount

        order_code = OrderService._generate_unique_order_code()

        new_order = Order(
            order_code=order_code,
            user_id=user_id,
            shipping_address_id=shipping_address_id,
            recipient_name=address.recipient_name,
            recipient_phone=address.recipient_phone,
            full_address_snapshot=address.full_address,
            payment_method=payment_method,
            status='pending',
            subtotal_amount=subtotal_amount,
            discount_amount=discount_amount,
            shipping_fee=shipping_fee,
            total_amount=total_amount,
            note=note,
        )

        created_order = OrderRepository.create(new_order)

        decreased_products = []

        try:
            order_items = []

            for cart_item in cart_items:
                product = ProductRepository.get_by_id(cart_item.product_id)
                line_total = Decimal(str(cart_item.unit_price)) * cart_item.quantity

                order_items.append(
                    OrderItem(
                        order_id=created_order.id,
                        product_id=cart_item.product_id,
                        product_name_snapshot=product.name,
                        unit_price=cart_item.unit_price,
                        quantity=cart_item.quantity,
                        line_total=line_total,
                    )
                )

            OrderItemRepository.bulk_create(order_items)

            for cart_item in cart_items:
                ProductRepository.decrease_stock(cart_item.product_id, cart_item.quantity)
                decreased_products.append((cart_item.product_id, cart_item.quantity))

            CartService.clear_cart(user_id)

        except Exception as error:
            for product_id, quantity in decreased_products:
                ProductRepository.increase_stock(product_id, quantity)

            OrderRepository.delete(created_order)

            raise OrderCreationFailedError(
                'Không thể hoàn tất tạo đơn hàng do lỗi hệ thống. Vui lòng thử lại.'
            ) from error

        try:
            MailService.send_order_confirmation_email(created_order)
        except Exception:
            pass

        return created_order

    @staticmethod
    def get_order_by_id(order_id):
        """Lấy thông tin một đơn hàng theo id.

        Args:
            order_id: Id của đơn hàng cần lấy.

        Returns:
            Order: Đối tượng Order tương ứng.

        Raises:
            OrderNotFoundError: Khi không tìm thấy đơn hàng.
        """

        order = OrderRepository.get_by_id(order_id)

        if order is None:
            raise OrderNotFoundError('Không tìm thấy đơn hàng với id được cung cấp.')

        return order

    @staticmethod
    def get_order_for_user(user_id, order_id):
        """Lấy thông tin một đơn hàng, xác minh đơn hàng thuộc sở hữu
        của người dùng.

        Args:
            user_id: Id của người dùng yêu cầu xem đơn hàng.
            order_id: Id của đơn hàng cần lấy.

        Returns:
            Order: Đối tượng Order tương ứng.

        Raises:
            OrderNotFoundError: Khi không tìm thấy đơn hàng.
            OrderOwnershipError: Khi đơn hàng không thuộc sở hữu của
                người dùng.
        """

        order = OrderService.get_order_by_id(order_id)

        if order.user_id != user_id:
            raise OrderOwnershipError('Đơn hàng này không thuộc sở hữu của bạn.')

        return order

    @staticmethod
    def get_order_history(user_id, page=1, per_page=10, status=None):
        """Lấy lịch sử đơn hàng của một người dùng, có phân trang.

        Args:
            user_id: Id của người dùng cần lấy lịch sử đơn hàng.
            page: Số trang hiện tại.
            per_page: Số lượng bản ghi trên mỗi trang.
            status: Lọc theo trạng thái đơn hàng, bỏ qua nếu None.

        Returns:
            Pagination: Đối tượng phân trang chứa danh sách Order.
        """

        return OrderRepository.get_by_user_id(
            user_id=user_id, page=page, per_page=per_page, status=status
        )

    @staticmethod
    def cancel_order(user_id, order_id):
        """Hủy một đơn hàng theo yêu cầu của khách hàng.

        Chỉ cho phép hủy khi đơn hàng đang ở trạng thái 'pending' (chờ
        xác nhận), theo đúng quy tắc nghiệp vụ đã định nghĩa tại
        Order.is_cancellable. Khi hủy thành công, tồn kho của toàn bộ
        sản phẩm trong đơn hàng được hoàn lại.

        Args:
            user_id: Id của người dùng yêu cầu hủy đơn.
            order_id: Id của đơn hàng cần hủy.

        Returns:
            Order: Đối tượng Order sau khi được hủy.

        Raises:
            OrderNotFoundError: Khi không tìm thấy đơn hàng.
            OrderOwnershipError: Khi đơn hàng không thuộc sở hữu của
                người dùng.
            OrderNotCancellableError: Khi đơn hàng không còn ở trạng
                thái cho phép hủy.
        """

        order = OrderService.get_order_for_user(user_id, order_id)

        if not order.is_cancellable:
            raise OrderNotCancellableError(
                f'Đơn hàng đang ở trạng thái "{order.status}", không thể hủy. '
                f'Chỉ có thể hủy đơn hàng đang chờ xác nhận.'
            )

        order.status = 'cancelled'
        updated_order = OrderRepository.update(order)

        order_items = OrderItemRepository.get_by_order_id(order_id)

        for item in order_items:
            ProductRepository.increase_stock(item.product_id, item.quantity)

        try:
            MailService.send_order_status_update_email(updated_order)
        except Exception:
            pass

        return updated_order

    @staticmethod
    def get_orders_for_admin(page=1, per_page=20, status=None, start_date=None, end_date=None):
        """Lấy danh sách toàn bộ đơn hàng có phân trang, phục vụ Admin.

        Args:
            page: Số trang hiện tại.
            per_page: Số lượng bản ghi trên mỗi trang.
            status: Lọc theo trạng thái đơn hàng, bỏ qua nếu None.
            start_date: Lọc đơn hàng từ ngày này, bỏ qua nếu None.
            end_date: Lọc đơn hàng đến ngày này, bỏ qua nếu None.

        Returns:
            Pagination: Đối tượng phân trang chứa danh sách Order.
        """

        return OrderRepository.get_paginated(
            page=page,
            per_page=per_page,
            status=status,
            start_date=start_date,
            end_date=end_date,
        )

    @staticmethod
    def update_order_status(order_id, new_status, updated_by_admin=True):
        """Cập nhật trạng thái của một đơn hàng, thực hiện bởi Admin.

        Việc kiểm tra luồng chuyển trạng thái hợp lệ (VD: không thể
        chuyển từ 'completed' sang trạng thái khác) đã được đảm bảo ở
        tầng Model thông qua ALLOWED_STATUS_TRANSITIONS. Service bổ
        sung thêm việc hoàn lại tồn kho khi đơn hàng bị hủy, và gửi
        email thông báo cho khách hàng.

        Args:
            order_id: Id của đơn hàng cần cập nhật trạng thái.
            new_status: Trạng thái mới.
            updated_by_admin: Đánh dấu thao tác được thực hiện bởi
                Admin, hiện tại chưa dùng để phân quyền chi tiết
                nhưng giữ lại tham số cho khả năng mở rộng phân
                quyền theo vai trò trong tương lai.

        Returns:
            Order: Đối tượng Order sau khi trạng thái được cập nhật.

        Raises:
            OrderNotFoundError: Khi không tìm thấy đơn hàng.
            InvalidStatusTransitionError: Khi việc chuyển trạng thái
                không hợp lệ theo sơ đồ ALLOWED_STATUS_TRANSITIONS.
        """

        order = OrderService.get_order_by_id(order_id)
        previous_status = order.status

        allowed_next_statuses = ALLOWED_STATUS_TRANSITIONS.get(previous_status, set())

        if new_status != previous_status and new_status not in allowed_next_statuses:
            raise InvalidStatusTransitionError(
                f'Không thể chuyển trạng thái đơn hàng từ "{previous_status}" '
                f'sang "{new_status}".'
            )

        try:
            order.status = new_status
        except ValueError as error:
            raise InvalidStatusTransitionError(str(error)) from error

        updated_order = OrderRepository.update(order)

        if new_status == 'cancelled' and previous_status != 'cancelled':
            order_items = OrderItemRepository.get_by_order_id(order_id)

            for item in order_items:
                ProductRepository.increase_stock(item.product_id, item.quantity)

        try:
            MailService.send_order_status_update_email(updated_order)
        except Exception:
            pass

        return updated_order

    @staticmethod
    def get_dashboard_statistics(start_date, end_date):
        """Tổng hợp số liệu thống kê đơn hàng phục vụ Dashboard Admin.

        Args:
            start_date: Thời điểm bắt đầu thống kê.
            end_date: Thời điểm kết thúc thống kê.

        Returns:
            dict: Bao gồm 'total_revenue' (Decimal), và số lượng đơn
                hàng theo từng trạng thái ('pending_count',
                'confirmed_count', 'shipping_count', 'completed_count',
                'cancelled_count').
        """

        return {
            'total_revenue': OrderRepository.sum_revenue_between(start_date, end_date),
            'pending_count': OrderRepository.count_by_status('pending'),
            'confirmed_count': OrderRepository.count_by_status('confirmed'),
            'shipping_count': OrderRepository.count_by_status('shipping'),
            'completed_count': OrderRepository.count_by_status('completed'),
            'cancelled_count': OrderRepository.count_by_status('cancelled'),
        }