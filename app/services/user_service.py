"""Service xử lý toàn bộ business logic liên quan đến hồ sơ người dùng
và quản lý địa chỉ giao hàng.

Bao gồm: xem/cập nhật thông tin cá nhân, quản lý danh sách địa chỉ
giao hàng (thêm, sửa, xóa, đặt mặc định), và các thao tác quản trị tài
khoản dành cho Admin (khóa/mở khóa, phân trang danh sách khách hàng).
"""

from app.models.shipping_address_model import ShippingAddress
from app.repositories.user_repository import UserRepository
from app.repositories.shipping_address_repository import ShippingAddressRepository
from app.repositories.role_repository import RoleRepository

# Số lượng địa chỉ giao hàng tối đa mỗi người dùng được phép lưu, nhằm
# tránh lạm dụng tính năng và giữ trải nghiệm chọn địa chỉ gọn gàng
MAX_ADDRESSES_PER_USER = 10


class UserServiceError(Exception):
    """Lớp ngoại lệ cơ sở cho mọi lỗi nghiệp vụ thuộc UserService."""


class UserNotFoundError(UserServiceError):
    """Được ném ra khi không tìm thấy người dùng với id được cung cấp."""


class AddressNotFoundError(UserServiceError):
    """Được ném ra khi không tìm thấy địa chỉ với id được cung cấp."""


class AddressOwnershipError(UserServiceError):
    """Được ném ra khi người dùng cố gắng thao tác trên địa chỉ không
    thuộc sở hữu của chính mình."""


class MaxAddressLimitExceededError(UserServiceError):
    """Được ném ra khi người dùng đã đạt giới hạn số lượng địa chỉ tối đa."""


class AddressInUseError(UserServiceError):
    """Được ném ra khi cố gắng xóa một địa chỉ đang được tham chiếu bởi
    ít nhất một đơn hàng."""


class EmailAlreadyExistsError(UserServiceError):
    """Được ném ra khi email mới muốn cập nhật đã được sử dụng bởi tài
    khoản khác."""


class PhoneAlreadyExistsError(UserServiceError):
    """Được ném ra khi số điện thoại mới muốn cập nhật đã được sử dụng
    bởi tài khoản khác."""


class RoleNotFoundError(UserServiceError):
    """Được ném ra khi vai trò được chỉ định không tồn tại trong hệ thống."""


class UserService:
    """Service chứa toàn bộ business logic liên quan đến hồ sơ người
    dùng và địa chỉ giao hàng."""

    @staticmethod
    def get_user_by_id(user_id):
        """Lấy thông tin một người dùng theo id.

        Args:
            user_id: Id của người dùng cần lấy.

        Returns:
            User: Đối tượng User tương ứng.

        Raises:
            UserNotFoundError: Khi không tìm thấy người dùng.
        """

        user = UserRepository.get_by_id(user_id)

        if user is None:
            raise UserNotFoundError('Không tìm thấy người dùng với id được cung cấp.')

        return user

    @staticmethod
    def update_profile(user_id, full_name=None, phone=None, gender=None, date_of_birth=None, avatar_url=None):
        """Cập nhật thông tin hồ sơ cá nhân của người dùng.

        Chỉ những trường được truyền vào (khác None) mới được cập nhật,
        cho phép Controller gửi cập nhật một phần (partial update).

        Args:
            user_id: Id của người dùng cần cập nhật.
            full_name: Họ tên mới, bỏ qua nếu None.
            phone: Số điện thoại mới, bỏ qua nếu None.
            gender: Giới tính mới, bỏ qua nếu None.
            date_of_birth: Ngày sinh mới, bỏ qua nếu None.
            avatar_url: Đường dẫn ảnh đại diện mới, bỏ qua nếu None.

        Returns:
            User: Đối tượng User sau khi được cập nhật.

        Raises:
            UserNotFoundError: Khi không tìm thấy người dùng.
            PhoneAlreadyExistsError: Khi số điện thoại mới đã được sử
                dụng bởi tài khoản khác.
        """

        user = UserService.get_user_by_id(user_id)

        if phone is not None:
            normalized_phone = phone.strip() if phone else None

            if normalized_phone:
                existing_user = UserRepository.get_by_phone(normalized_phone)

                if existing_user is not None and existing_user.id != user.id:
                    raise PhoneAlreadyExistsError(
                        'Số điện thoại này đã được sử dụng bởi tài khoản khác.'
                    )

            user.phone = normalized_phone

        if full_name is not None:
            user.full_name = full_name

        if gender is not None:
            user.gender = gender

        if date_of_birth is not None:
            user.date_of_birth = date_of_birth

        if avatar_url is not None:
            user.avatar_url = avatar_url

        return UserRepository.update(user)

    @staticmethod
    def get_addresses(user_id):
        """Lấy danh sách toàn bộ địa chỉ giao hàng của một người dùng.

        Args:
            user_id: Id của người dùng cần lấy danh sách địa chỉ.

        Returns:
            list[ShippingAddress]: Danh sách địa chỉ, địa chỉ mặc định
                được xếp lên đầu.

        Raises:
            UserNotFoundError: Khi không tìm thấy người dùng.
        """

        UserService.get_user_by_id(user_id)

        return ShippingAddressRepository.get_by_user_id(user_id)

    @staticmethod
    def add_address(user_id, recipient_name, recipient_phone, province, district, ward, detail_address, is_default=False):
        """Thêm một địa chỉ giao hàng mới cho người dùng.

        Quy trình nghiệp vụ:
            1. Kiểm tra người dùng tồn tại.
            2. Kiểm tra chưa vượt quá giới hạn số lượng địa chỉ tối đa.
            3. Nếu đây là địa chỉ đầu tiên của người dùng, tự động đặt
               làm địa chỉ mặc định bất kể tham số is_default truyền vào.
            4. Nếu is_default=True, bỏ đánh dấu mặc định của các địa
               chỉ khác trước khi thêm địa chỉ mới.

        Args:
            user_id: Id của người dùng sở hữu địa chỉ.
            recipient_name: Tên người nhận hàng.
            recipient_phone: Số điện thoại người nhận hàng.
            province: Tỉnh/Thành phố.
            district: Quận/Huyện.
            ward: Phường/Xã.
            detail_address: Địa chỉ chi tiết.
            is_default: Có đặt làm địa chỉ mặc định hay không.

        Returns:
            ShippingAddress: Đối tượng địa chỉ vừa được tạo.

        Raises:
            UserNotFoundError: Khi không tìm thấy người dùng.
            MaxAddressLimitExceededError: Khi người dùng đã đạt giới
                hạn số lượng địa chỉ tối đa.
        """

        UserService.get_user_by_id(user_id)

        current_address_count = ShippingAddressRepository.count_by_user_id(user_id)

        if current_address_count >= MAX_ADDRESSES_PER_USER:
            raise MaxAddressLimitExceededError(
                f'Bạn chỉ có thể lưu tối đa {MAX_ADDRESSES_PER_USER} địa chỉ giao hàng.'
            )

        is_first_address = current_address_count == 0
        should_be_default = is_default or is_first_address

        if should_be_default:
            ShippingAddressRepository.unset_default_for_user(user_id)

        new_address = ShippingAddress(
            user_id=user_id,
            recipient_name=recipient_name,
            recipient_phone=recipient_phone,
            province=province,
            district=district,
            ward=ward,
            detail_address=detail_address,
            is_default=should_be_default,
        )

        return ShippingAddressRepository.create(new_address)

    @staticmethod
    def _get_owned_address(user_id, address_id):
        """Lấy một địa chỉ và xác minh địa chỉ đó thuộc sở hữu của người dùng.

        Phương thức nội bộ, dùng chung cho update_address, delete_address,
        set_default_address.

        Args:
            user_id: Id của người dùng yêu cầu thao tác.
            address_id: Id của địa chỉ cần lấy.

        Returns:
            ShippingAddress: Đối tượng địa chỉ khớp điều kiện.

        Raises:
            AddressNotFoundError: Khi không tìm thấy địa chỉ.
            AddressOwnershipError: Khi địa chỉ không thuộc sở hữu của
                người dùng được chỉ định.
        """

        address = ShippingAddressRepository.get_by_id(address_id)

        if address is None:
            raise AddressNotFoundError('Không tìm thấy địa chỉ giao hàng.')

        if address.user_id != user_id:
            raise AddressOwnershipError('Địa chỉ này không thuộc sở hữu của bạn.')

        return address

    @staticmethod
    def update_address(user_id, address_id, recipient_name=None, recipient_phone=None, province=None, district=None, ward=None, detail_address=None):
        """Cập nhật thông tin một địa chỉ giao hàng đã tồn tại.

        Chỉ những trường được truyền vào (khác None) mới được cập nhật.

        Args:
            user_id: Id của người dùng yêu cầu cập nhật.
            address_id: Id của địa chỉ cần cập nhật.
            recipient_name: Tên người nhận mới, bỏ qua nếu None.
            recipient_phone: Số điện thoại mới, bỏ qua nếu None.
            province: Tỉnh/Thành phố mới, bỏ qua nếu None.
            district: Quận/Huyện mới, bỏ qua nếu None.
            ward: Phường/Xã mới, bỏ qua nếu None.
            detail_address: Địa chỉ chi tiết mới, bỏ qua nếu None.

        Returns:
            ShippingAddress: Đối tượng địa chỉ sau khi được cập nhật.

        Raises:
            AddressNotFoundError: Khi không tìm thấy địa chỉ.
            AddressOwnershipError: Khi địa chỉ không thuộc sở hữu của
                người dùng.
        """

        address = UserService._get_owned_address(user_id, address_id)

        if recipient_name is not None:
            address.recipient_name = recipient_name

        if recipient_phone is not None:
            address.recipient_phone = recipient_phone

        if province is not None:
            address.province = province

        if district is not None:
            address.district = district

        if ward is not None:
            address.ward = ward

        if detail_address is not None:
            address.detail_address = detail_address

        return ShippingAddressRepository.update(address)

    @staticmethod
    def set_default_address(user_id, address_id):
        """Đặt một địa chỉ làm địa chỉ mặc định của người dùng.

        Args:
            user_id: Id của người dùng yêu cầu thao tác.
            address_id: Id của địa chỉ cần đặt làm mặc định.

        Returns:
            ShippingAddress: Đối tượng địa chỉ sau khi được đặt mặc định.

        Raises:
            AddressNotFoundError: Khi không tìm thấy địa chỉ.
            AddressOwnershipError: Khi địa chỉ không thuộc sở hữu của
                người dùng.
        """

        address = UserService._get_owned_address(user_id, address_id)

        if not address.is_default:
            ShippingAddressRepository.unset_default_for_user(user_id)
            address.is_default = True
            ShippingAddressRepository.update(address)

        return address

    @staticmethod
    def delete_address(user_id, address_id):
        """Xóa một địa chỉ giao hàng của người dùng.

        Nếu địa chỉ bị xóa là địa chỉ mặc định và người dùng vẫn còn
        địa chỉ khác, tự động đặt địa chỉ được tạo gần đây nhất trong
        số còn lại làm địa chỉ mặc định mới.

        Args:
            user_id: Id của người dùng yêu cầu xóa.
            address_id: Id của địa chỉ cần xóa.

        Raises:
            AddressNotFoundError: Khi không tìm thấy địa chỉ.
            AddressOwnershipError: Khi địa chỉ không thuộc sở hữu của
                người dùng.
            AddressInUseError: Khi địa chỉ đang được tham chiếu bởi ít
                nhất một đơn hàng (ràng buộc RESTRICT ở tầng database).
        """

        address = UserService._get_owned_address(user_id, address_id)

        orders_using_address = ShippingAddressRepository.count_orders_using_address(address_id)

        if orders_using_address > 0:
            raise AddressInUseError(
                'Không thể xóa địa chỉ này vì đã được sử dụng trong ít nhất một đơn hàng.'
            )

        was_default = address.is_default

        ShippingAddressRepository.delete(address)

        if was_default:
            remaining_addresses = ShippingAddressRepository.get_by_user_id(user_id)

            if remaining_addresses:
                new_default_address = remaining_addresses[0]
                new_default_address.is_default = True
                ShippingAddressRepository.update(new_default_address)

    @staticmethod
    def get_customers_paginated(page=1, per_page=20, is_active=None, search_keyword=None):
        """Lấy danh sách khách hàng có phân trang, phục vụ trang quản
        lý người dùng của Admin.

        Args:
            page: Số trang hiện tại.
            per_page: Số lượng bản ghi trên mỗi trang.
            is_active: Lọc theo trạng thái kích hoạt, bỏ qua nếu None.
            search_keyword: Tìm theo họ tên hoặc email, bỏ qua nếu None.

        Returns:
            Pagination: Đối tượng phân trang chứa danh sách User có
                vai trò 'customer'.

        Raises:
            RoleNotFoundError: Khi vai trò 'customer' chưa được khởi
                tạo trong hệ thống.
        """

        customer_role = RoleRepository.get_by_name('customer')

        if customer_role is None:
            raise RoleNotFoundError("Vai trò 'customer' chưa được khởi tạo trong hệ thống.")

        return UserRepository.get_paginated(
            page=page,
            per_page=per_page,
            role_id=customer_role.id,
            is_active=is_active,
            search_keyword=search_keyword,
        )

    @staticmethod
    def lock_account(user_id):
        """Khóa tài khoản của một người dùng, thực hiện bởi Admin.

        Args:
            user_id: Id của người dùng cần khóa tài khoản.

        Returns:
            User: Đối tượng User sau khi được khóa.

        Raises:
            UserNotFoundError: Khi không tìm thấy người dùng.
        """

        user = UserService.get_user_by_id(user_id)
        user.is_active_flag = False

        return UserRepository.update(user)

    @staticmethod
    def unlock_account(user_id):
        """Mở khóa tài khoản của một người dùng, thực hiện bởi Admin.

        Args:
            user_id: Id của người dùng cần mở khóa tài khoản.

        Returns:
            User: Đối tượng User sau khi được mở khóa.

        Raises:
            UserNotFoundError: Khi không tìm thấy người dùng.
        """

        user = UserService.get_user_by_id(user_id)
        user.is_active_flag = True

        return UserRepository.update(user)

    @staticmethod
    def change_user_role(user_id, role_name):
        """Thay đổi vai trò của một người dùng, thực hiện bởi Admin.

        Args:
            user_id: Id của người dùng cần thay đổi vai trò.
            role_name: Tên vai trò mới (VD: 'staff', 'customer').

        Returns:
            User: Đối tượng User sau khi vai trò được cập nhật.

        Raises:
            UserNotFoundError: Khi không tìm thấy người dùng.
            RoleNotFoundError: Khi vai trò mới không tồn tại trong hệ thống.
        """

        user = UserService.get_user_by_id(user_id)
        new_role = RoleRepository.get_by_name(role_name)

        if new_role is None:
            raise RoleNotFoundError(f"Vai trò '{role_name}' không tồn tại trong hệ thống.")

        user.role_id = new_role.id

        return UserRepository.update(user)