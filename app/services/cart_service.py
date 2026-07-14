"""Service xử lý toàn bộ business logic liên quan đến giỏ hàng.

Bao gồm: lấy/khởi tạo giỏ hàng của người dùng, thêm sản phẩm vào giỏ
(kèm kiểm tra tồn kho), cập nhật số lượng, xóa sản phẩm khỏi giỏ, làm
trống giỏ hàng, và tính toán tổng tiền tạm tính.
"""

from app.models.cart_model import Cart
from app.models.cart_item_model import CartItem
from app.repositories.cart_repository import CartRepository
from app.repositories.cart_item_repository import CartItemRepository
from app.repositories.product_repository import ProductRepository

# Số lượng tối đa được phép cho một dòng sản phẩm trong giỏ hàng, nhằm
# tránh trường hợp đặt số lượng bất hợp lý
MAX_QUANTITY_PER_ITEM = 20


class CartServiceError(Exception):
    """Lớp ngoại lệ cơ sở cho mọi lỗi nghiệp vụ thuộc CartService."""


class ProductNotFoundError(CartServiceError):
    """Được ném ra khi sản phẩm cần thêm vào giỏ không tồn tại."""


class ProductInactiveError(CartServiceError):
    """Được ném ra khi sản phẩm đã ngừng bán (is_active=False)."""


class InsufficientStockError(CartServiceError):
    """Được ném ra khi số lượng tồn kho không đủ đáp ứng yêu cầu."""


class InvalidQuantityError(CartServiceError):
    """Được ném ra khi số lượng được yêu cầu không hợp lệ (nhỏ hơn 1
    hoặc vượt quá MAX_QUANTITY_PER_ITEM)."""


class CartItemNotFoundError(CartServiceError):
    """Được ném ra khi không tìm thấy dòng sản phẩm trong giỏ hàng."""


class CartItemOwnershipError(CartServiceError):
    """Được ném ra khi người dùng cố gắng thao tác trên dòng giỏ hàng
    không thuộc sở hữu của chính mình."""


class CartService:
    """Service chứa toàn bộ business logic liên quan đến giỏ hàng."""

    @staticmethod
    def _validate_quantity(quantity):
        """Kiểm tra số lượng nằm trong khoảng hợp lệ.

        Args:
            quantity: Số lượng cần kiểm tra.

        Raises:
            InvalidQuantityError: Khi số lượng nhỏ hơn 1 hoặc vượt quá
                MAX_QUANTITY_PER_ITEM.
        """

        if quantity is None or quantity < 1:
            raise InvalidQuantityError('Số lượng sản phẩm phải lớn hơn hoặc bằng 1.')

        if quantity > MAX_QUANTITY_PER_ITEM:
            raise InvalidQuantityError(
                f'Số lượng sản phẩm không được vượt quá {MAX_QUANTITY_PER_ITEM} mỗi lần đặt.'
            )

    @staticmethod
    def get_or_create_cart(user_id):
        """Lấy giỏ hàng của người dùng, tự động tạo mới nếu chưa có.

        Trường hợp chưa có giỏ hàng thường không nên xảy ra với tài
        khoản đăng ký qua AuthService (đã tự động tạo giỏ hàng), nhưng
        phương thức này vẫn đảm bảo tính an toàn cho các trường hợp dữ
        liệu cũ hoặc được tạo bằng đường khác (VD: seed data, import).

        Args:
            user_id: Id của người dùng cần lấy giỏ hàng.

        Returns:
            Cart: Đối tượng Cart của người dùng.
        """

        cart = CartRepository.get_by_user_id(user_id)

        if cart is None:
            cart = CartRepository.create(Cart(user_id=user_id))

        return cart

    @staticmethod
    def get_cart_items(user_id):
        """Lấy toàn bộ danh sách dòng sản phẩm trong giỏ hàng của người dùng.

        Args:
            user_id: Id của người dùng cần lấy giỏ hàng.

        Returns:
            list[CartItem]: Danh sách dòng sản phẩm trong giỏ hàng.
        """

        cart = CartService.get_or_create_cart(user_id)

        return CartItemRepository.get_by_cart_id(cart.id)

    @staticmethod
    def add_item(user_id, product_id, quantity=1):
        """Thêm một sản phẩm vào giỏ hàng của người dùng.

        Quy trình nghiệp vụ:
            1. Kiểm tra số lượng yêu cầu hợp lệ.
            2. Kiểm tra sản phẩm tồn tại và đang được bán.
            3. Nếu sản phẩm đã có trong giỏ, cộng dồn số lượng (không
               vượt quá tồn kho và MAX_QUANTITY_PER_ITEM); nếu chưa có,
               tạo dòng mới với giá hiện tại của sản phẩm (snapshot).
            4. Kiểm tra tồn kho đủ đáp ứng tổng số lượng sau khi cộng dồn.

        Args:
            user_id: Id của người dùng thực hiện thêm vào giỏ.
            product_id: Id của sản phẩm cần thêm.
            quantity: Số lượng cần thêm, mặc định 1.

        Returns:
            CartItem: Đối tượng dòng sản phẩm trong giỏ hàng sau khi
                được thêm hoặc cập nhật.

        Raises:
            InvalidQuantityError: Khi số lượng không hợp lệ.
            ProductNotFoundError: Khi sản phẩm không tồn tại.
            ProductInactiveError: Khi sản phẩm đã ngừng bán.
            InsufficientStockError: Khi tồn kho không đủ đáp ứng.
        """

        CartService._validate_quantity(quantity)

        product = ProductRepository.get_by_id(product_id)

        if product is None:
            raise ProductNotFoundError('Sản phẩm không tồn tại hoặc đã bị gỡ khỏi hệ thống.')

        if not product.is_active:
            raise ProductInactiveError('Sản phẩm này hiện đã ngừng kinh doanh.')

        cart = CartService.get_or_create_cart(user_id)
        existing_item = CartItemRepository.get_by_cart_and_product(cart.id, product_id)

        if existing_item is not None:
            new_quantity = existing_item.quantity + quantity

            if new_quantity > MAX_QUANTITY_PER_ITEM:
                raise InvalidQuantityError(
                    f'Tổng số lượng sản phẩm trong giỏ không được vượt quá {MAX_QUANTITY_PER_ITEM}.'
                )

            if product.stock_quantity < new_quantity:
                raise InsufficientStockError(
                    f'Sản phẩm "{product.name}" chỉ còn {product.stock_quantity} '
                    f'sản phẩm trong kho.'
                )

            existing_item.quantity = new_quantity
            existing_item.unit_price = product.current_price
            updated_item = CartItemRepository.update(existing_item)
            CartRepository.touch_updated_at(cart)

            return updated_item

        if product.stock_quantity < quantity:
            raise InsufficientStockError(
                f'Sản phẩm "{product.name}" chỉ còn {product.stock_quantity} '
                f'sản phẩm trong kho.'
            )

        new_item = CartItem(
            cart_id=cart.id,
            product_id=product_id,
            quantity=quantity,
            unit_price=product.current_price,
        )

        created_item = CartItemRepository.create(new_item)
        CartRepository.touch_updated_at(cart)

        return created_item

    @staticmethod
    def _get_owned_cart_item(user_id, cart_item_id):
        """Lấy một dòng giỏ hàng và xác minh dòng đó thuộc giỏ hàng của
        người dùng.

        Args:
            user_id: Id của người dùng yêu cầu thao tác.
            cart_item_id: Id của dòng giỏ hàng cần lấy.

        Returns:
            CartItem: Đối tượng dòng giỏ hàng khớp điều kiện.

        Raises:
            CartItemNotFoundError: Khi không tìm thấy dòng giỏ hàng.
            CartItemOwnershipError: Khi dòng giỏ hàng không thuộc sở
                hữu của người dùng được chỉ định.
        """

        cart_item = CartItemRepository.get_by_id(cart_item_id)

        if cart_item is None:
            raise CartItemNotFoundError('Không tìm thấy sản phẩm trong giỏ hàng.')

        cart = CartRepository.get_by_id(cart_item.cart_id)

        if cart is None or cart.user_id != user_id:
            raise CartItemOwnershipError('Sản phẩm này không thuộc giỏ hàng của bạn.')

        return cart_item

    @staticmethod
    def update_item_quantity(user_id, cart_item_id, quantity):
        """Cập nhật số lượng của một dòng sản phẩm trong giỏ hàng.

        Args:
            user_id: Id của người dùng yêu cầu cập nhật.
            cart_item_id: Id của dòng giỏ hàng cần cập nhật.
            quantity: Số lượng mới.

        Returns:
            CartItem: Đối tượng dòng giỏ hàng sau khi được cập nhật.

        Raises:
            InvalidQuantityError: Khi số lượng mới không hợp lệ.
            CartItemNotFoundError: Khi không tìm thấy dòng giỏ hàng.
            CartItemOwnershipError: Khi dòng giỏ hàng không thuộc sở
                hữu của người dùng.
            InsufficientStockError: Khi tồn kho không đủ đáp ứng số
                lượng mới.
        """

        CartService._validate_quantity(quantity)

        cart_item = CartService._get_owned_cart_item(user_id, cart_item_id)
        product = ProductRepository.get_by_id(cart_item.product_id)

        if product is not None and product.stock_quantity < quantity:
            raise InsufficientStockError(
                f'Sản phẩm "{product.name}" chỉ còn {product.stock_quantity} '
                f'sản phẩm trong kho.'
            )

        cart_item.quantity = quantity
        updated_item = CartItemRepository.update(cart_item)

        cart = CartRepository.get_by_id(cart_item.cart_id)
        CartRepository.touch_updated_at(cart)

        return updated_item

    @staticmethod
    def remove_item(user_id, cart_item_id):
        """Xóa một dòng sản phẩm khỏi giỏ hàng.

        Args:
            user_id: Id của người dùng yêu cầu xóa.
            cart_item_id: Id của dòng giỏ hàng cần xóa.

        Raises:
            CartItemNotFoundError: Khi không tìm thấy dòng giỏ hàng.
            CartItemOwnershipError: Khi dòng giỏ hàng không thuộc sở
                hữu của người dùng.
        """

        cart_item = CartService._get_owned_cart_item(user_id, cart_item_id)
        cart_id = cart_item.cart_id

        CartItemRepository.delete(cart_item)

        cart = CartRepository.get_by_id(cart_id)
        CartRepository.touch_updated_at(cart)

    @staticmethod
    def clear_cart(user_id):
        """Làm trống toàn bộ giỏ hàng của người dùng.

        Thường được gọi sau khi đơn hàng được tạo thành công từ giỏ
        hàng hiện tại.

        Args:
            user_id: Id của người dùng cần làm trống giỏ hàng.
        """

        cart = CartService.get_or_create_cart(user_id)
        CartItemRepository.delete_all_by_cart_id(cart.id)
        CartRepository.touch_updated_at(cart)

    @staticmethod
    def get_cart_summary(user_id):
        """Lấy thông tin tổng quan giỏ hàng: danh sách sản phẩm, tổng
        số lượng, tổng tiền tạm tính.

        Args:
            user_id: Id của người dùng cần lấy tổng quan giỏ hàng.

        Returns:
            dict: Bao gồm 'items' (list[CartItem]), 'total_quantity'
                (int), và 'total_amount' (Decimal).
        """

        cart = CartService.get_or_create_cart(user_id)
        items = CartItemRepository.get_by_cart_id(cart.id)

        return {
            'items': items,
            'total_quantity': cart.total_quantity,
            'total_amount': cart.total_amount,
        }

    @staticmethod
    def validate_cart_before_checkout(user_id):
        """Kiểm tra toàn bộ giỏ hàng còn hợp lệ trước khi tiến hành đặt hàng.

        Quy trình kiểm tra:
            1. Giỏ hàng không được rỗng.
            2. Từng sản phẩm trong giỏ vẫn đang được bán (is_active).
            3. Từng sản phẩm còn đủ tồn kho theo số lượng trong giỏ.

        Đây là bước kiểm tra sơ bộ trước khi chuyển sang OrderService
        để tạo đơn hàng chính thức; OrderService vẫn sẽ kiểm tra lại
        tồn kho lần cuối tại thời điểm tạo đơn để tránh race condition.

        Args:
            user_id: Id của người dùng cần kiểm tra giỏ hàng.

        Returns:
            list[CartItem]: Danh sách dòng sản phẩm hợp lệ trong giỏ hàng.

        Raises:
            CartServiceError: Khi giỏ hàng đang trống.
            ProductInactiveError: Khi có sản phẩm trong giỏ đã ngừng bán.
            InsufficientStockError: Khi có sản phẩm không đủ tồn kho.
        """

        items = CartService.get_cart_items(user_id)

        if not items:
            raise CartServiceError('Giỏ hàng của bạn đang trống, không thể tiến hành đặt hàng.')

        for item in items:
            product = ProductRepository.get_by_id(item.product_id)

            if product is None or not product.is_active:
                product_name = product.name if product else 'không xác định'
                raise ProductInactiveError(
                    f'Sản phẩm "{product_name}" hiện không còn được bán. '
                    f'Vui lòng xóa khỏi giỏ hàng để tiếp tục.'
                )

            if product.stock_quantity < item.quantity:
                raise InsufficientStockError(
                    f'Sản phẩm "{product.name}" chỉ còn {product.stock_quantity} '
                    f'sản phẩm trong kho, giỏ hàng của bạn đang yêu cầu {item.quantity}.'
                )

        return items