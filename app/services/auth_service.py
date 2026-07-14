"""Service xử lý toàn bộ business logic liên quan đến xác thực người dùng.

Bao gồm: đăng ký tài khoản khách hàng, đăng nhập, đổi mật khẩu, và luồng
quên mật khẩu (sinh token đặt lại mật khẩu, xác minh token, đặt mật khẩu
mới). Service này gọi xuống các Repository để đọc/ghi dữ liệu, không
được phép truy vấn trực tiếp qua db.session hay Model.

Toàn bộ ngoại lệ nghiệp vụ được định nghĩa ngay trong file này, để tầng
Controller có thể bắt (catch) và chuyển đổi thành JSON response phù hợp
mà không cần biết chi tiết triển khai bên trong Service.
"""

from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from flask import current_app

from app.models.user_model import User
from app.models.cart_model import Cart
from app.repositories.user_repository import UserRepository
from app.repositories.role_repository import RoleRepository
from app.repositories.cart_repository import CartRepository

# Độ dài tối thiểu của mật khẩu theo chính sách bảo mật của hệ thống
MIN_PASSWORD_LENGTH = 8

# Salt riêng dùng cho token đặt lại mật khẩu, tránh xung đột nếu sau
# này hệ thống có thêm các loại token khác cũng dùng chung SECRET_KEY
PASSWORD_RESET_SALT = 'password-reset-salt'

# Thời gian hiệu lực mặc định của token đặt lại mật khẩu (tính bằng giây)
PASSWORD_RESET_MAX_AGE_SECONDS = 3600

# Tên vai trò mặc định được gán cho tài khoản đăng ký mới từ Frontend
DEFAULT_CUSTOMER_ROLE_NAME = 'customer'


class AuthServiceError(Exception):
    """Lớp ngoại lệ cơ sở cho mọi lỗi nghiệp vụ thuộc AuthService."""


class EmailAlreadyExistsError(AuthServiceError):
    """Được ném ra khi email đăng ký đã tồn tại trong hệ thống."""


class PhoneAlreadyExistsError(AuthServiceError):
    """Được ném ra khi số điện thoại đăng ký đã tồn tại trong hệ thống."""


class InvalidCredentialsError(AuthServiceError):
    """Được ném ra khi email/mật khẩu đăng nhập không chính xác."""


class AccountInactiveError(AuthServiceError):
    """Được ném ra khi tài khoản đã bị khóa (is_active=False)."""


class PasswordMismatchError(AuthServiceError):
    """Được ném ra khi mật khẩu và mật khẩu xác nhận không khớp nhau."""


class WeakPasswordError(AuthServiceError):
    """Được ném ra khi mật khẩu không đáp ứng chính sách bảo mật tối thiểu."""


class EmailNotFoundError(AuthServiceError):
    """Được ném ra khi không tìm thấy tài khoản với email được cung cấp."""


class InvalidResetTokenError(AuthServiceError):
    """Được ném ra khi token đặt lại mật khẩu không hợp lệ hoặc đã hết hạn."""


class RoleNotConfiguredError(AuthServiceError):
    """Được ném ra khi vai trò mặc định cần thiết chưa được khởi tạo trong hệ thống."""


class AuthService:
    """Service chứa toàn bộ business logic liên quan đến xác thực."""

    @staticmethod
    def _validate_password_strength(password):
        """Kiểm tra mật khẩu đáp ứng chính sách bảo mật tối thiểu.

        Chính sách hiện tại yêu cầu mật khẩu có độ dài tối thiểu
        MIN_PASSWORD_LENGTH ký tự. Đây là quy tắc nghiệp vụ (business
        rule) nên được đặt tại Service, không đặt tại Model, vì Model
        chỉ nên đảm bảo tính toàn vẹn cấu trúc dữ liệu.

        Args:
            password: Mật khẩu dạng văn bản thuần cần kiểm tra.

        Raises:
            WeakPasswordError: Khi mật khẩu không đủ độ dài tối thiểu.
        """

        if password is None or len(password) < MIN_PASSWORD_LENGTH:
            raise WeakPasswordError(
                f'Mật khẩu phải có tối thiểu {MIN_PASSWORD_LENGTH} ký tự.'
            )

    @staticmethod
    def _get_serializer():
        """Khởi tạo bộ mã hóa/giải mã token dựa trên SECRET_KEY của ứng dụng.

        Returns:
            URLSafeTimedSerializer: Đối tượng phục vụ sinh và xác minh
                token có thời hạn (dùng cho luồng quên mật khẩu).
        """

        return URLSafeTimedSerializer(current_app.config['SECRET_KEY'])

    @staticmethod
    def register_customer(full_name, email, phone, password, confirm_password):
        """Đăng ký một tài khoản khách hàng mới trong hệ thống.

        Quy trình nghiệp vụ:
            1. Kiểm tra mật khẩu và mật khẩu xác nhận phải khớp nhau.
            2. Kiểm tra mật khẩu đáp ứng chính sách bảo mật tối thiểu.
            3. Kiểm tra email chưa được sử dụng bởi tài khoản khác.
            4. Kiểm tra số điện thoại (nếu có) chưa được sử dụng.
            5. Tạo User với vai trò mặc định là 'customer'.
            6. Khởi tạo giỏ hàng trống cho tài khoản mới.

        Args:
            full_name: Họ tên đầy đủ của khách hàng.
            email: Địa chỉ email dùng để đăng nhập.
            phone: Số điện thoại, có thể là None hoặc chuỗi rỗng.
            password: Mật khẩu dạng văn bản thuần do người dùng nhập.
            confirm_password: Mật khẩu xác nhận, phải khớp với password.

        Returns:
            User: Đối tượng User vừa được tạo thành công.

        Raises:
            PasswordMismatchError: Khi password và confirm_password
                không khớp nhau.
            WeakPasswordError: Khi mật khẩu không đủ độ dài tối thiểu.
            EmailAlreadyExistsError: Khi email đã được sử dụng.
            PhoneAlreadyExistsError: Khi số điện thoại đã được sử dụng.
            RoleNotConfiguredError: Khi vai trò 'customer' chưa được
                khởi tạo trong bảng roles.
            AuthServiceError: Khi không thể khởi tạo giỏ hàng cho tài
                khoản mới (lỗi hệ thống), tài khoản vừa tạo sẽ được
                xóa để đảm bảo tính nhất quán dữ liệu.
        """

        if password != confirm_password:
            raise PasswordMismatchError('Mật khẩu xác nhận không khớp với mật khẩu đã nhập.')

        AuthService._validate_password_strength(password)

        normalized_email = email.strip().lower() if email else email

        if UserRepository.exists_by_email(normalized_email):
            raise EmailAlreadyExistsError('Email này đã được sử dụng để đăng ký tài khoản khác.')

        normalized_phone = phone.strip() if phone else None

        if normalized_phone and UserRepository.exists_by_phone(normalized_phone):
            raise PhoneAlreadyExistsError('Số điện thoại này đã được sử dụng để đăng ký tài khoản khác.')

        customer_role = RoleRepository.get_by_name(DEFAULT_CUSTOMER_ROLE_NAME)

        if customer_role is None:
            raise RoleNotConfiguredError(
                f"Vai trò '{DEFAULT_CUSTOMER_ROLE_NAME}' chưa được khởi tạo trong hệ thống."
            )

        new_user = User(
            role_id=customer_role.id,
            full_name=full_name,
            email=normalized_email,
            phone=normalized_phone,
        )
        new_user.set_password(password)

        created_user = UserRepository.create(new_user)

        try:
            new_cart = Cart(user_id=created_user.id)
            CartRepository.create(new_cart)
        except Exception as error:
            UserRepository.delete(created_user)
            raise AuthServiceError(
                'Không thể khởi tạo giỏ hàng cho tài khoản mới. Vui lòng thử lại.'
            ) from error

        return created_user

    @staticmethod
    def authenticate(email, password):
        """Xác thực thông tin đăng nhập của người dùng.

        Không thực hiện thao tác login_user() của Flask-Login tại đây,
        vì việc thiết lập phiên đăng nhập (session) thuộc trách nhiệm
        của tầng Controller sau khi nhận kết quả xác thực thành công
        từ Service.

        Args:
            email: Địa chỉ email dùng để đăng nhập.
            password: Mật khẩu dạng văn bản thuần do người dùng nhập.

        Returns:
            User: Đối tượng User nếu xác thực thành công.

        Raises:
            InvalidCredentialsError: Khi email không tồn tại hoặc mật
                khẩu không chính xác.
            AccountInactiveError: Khi tài khoản đã bị khóa.
        """

        normalized_email = email.strip().lower() if email else email
        user = UserRepository.get_by_email(normalized_email)

        if user is None or not user.check_password(password):
            raise InvalidCredentialsError('Email hoặc mật khẩu không chính xác.')

        if not user.is_active:
            raise AccountInactiveError('Tài khoản của bạn đã bị khóa. Vui lòng liên hệ quản trị viên.')

        return user

    @staticmethod
    def change_password(user, current_password, new_password, confirm_new_password):
        """Đổi mật khẩu cho một người dùng đã đăng nhập.

        Args:
            user: Đối tượng User hiện đang đăng nhập.
            current_password: Mật khẩu hiện tại để xác minh danh tính.
            new_password: Mật khẩu mới.
            confirm_new_password: Xác nhận mật khẩu mới, phải khớp
                với new_password.

        Returns:
            User: Đối tượng User sau khi mật khẩu đã được cập nhật.

        Raises:
            InvalidCredentialsError: Khi mật khẩu hiện tại không chính xác.
            PasswordMismatchError: Khi mật khẩu mới và xác nhận không khớp.
            WeakPasswordError: Khi mật khẩu mới không đủ độ dài tối thiểu.
        """

        if not user.check_password(current_password):
            raise InvalidCredentialsError('Mật khẩu hiện tại không chính xác.')

        if new_password != confirm_new_password:
            raise PasswordMismatchError('Mật khẩu mới và mật khẩu xác nhận không khớp nhau.')

        AuthService._validate_password_strength(new_password)

        user.set_password(new_password)

        return UserRepository.update(user)

    @staticmethod
    def generate_password_reset_token(email):
        """Sinh token đặt lại mật khẩu cho một tài khoản theo email.

        Token được sinh dựa trên itsdangerous.URLSafeTimedSerializer,
        không cần lưu trữ vào database (stateless token), tự chứa
        thông tin thời điểm sinh để phục vụ kiểm tra hết hạn khi xác
        minh sau này.

        Args:
            email: Địa chỉ email của tài khoản cần đặt lại mật khẩu.

        Returns:
            tuple[str, User]: Cặp gồm token đã sinh và đối tượng User
                tương ứng, phục vụ Controller gọi MailService gửi email
                kèm liên kết đặt lại mật khẩu.

        Raises:
            EmailNotFoundError: Khi không tìm thấy tài khoản với email
                được cung cấp.
        """

        normalized_email = email.strip().lower() if email else email
        user = UserRepository.get_by_email(normalized_email)

        if user is None:
            raise EmailNotFoundError('Không tìm thấy tài khoản với email này trong hệ thống.')

        serializer = AuthService._get_serializer()
        token = serializer.dumps(user.email, salt=PASSWORD_RESET_SALT)

        return token, user

    @staticmethod
    def verify_password_reset_token(token, max_age_seconds=PASSWORD_RESET_MAX_AGE_SECONDS):
        """Xác minh tính hợp lệ của token đặt lại mật khẩu.

        Args:
            token: Chuỗi token cần xác minh.
            max_age_seconds: Thời gian hiệu lực tối đa của token tính
                bằng giây, mặc định PASSWORD_RESET_MAX_AGE_SECONDS.

        Returns:
            User: Đối tượng User tương ứng với token hợp lệ.

        Raises:
            InvalidResetTokenError: Khi token đã hết hạn, bị giả mạo,
                hoặc không tương ứng với tài khoản nào trong hệ thống.
        """

        serializer = AuthService._get_serializer()

        try:
            email = serializer.loads(
                token, salt=PASSWORD_RESET_SALT, max_age=max_age_seconds
            )
        except SignatureExpired as error:
            raise InvalidResetTokenError(
                'Liên kết đặt lại mật khẩu đã hết hạn. Vui lòng yêu cầu lại.'
            ) from error
        except BadSignature as error:
            raise InvalidResetTokenError(
                'Liên kết đặt lại mật khẩu không hợp lệ.'
            ) from error

        user = UserRepository.get_by_email(email)

        if user is None:
            raise InvalidResetTokenError('Tài khoản liên kết với token này không còn tồn tại.')

        return user

    @staticmethod
    def reset_password(token, new_password, confirm_new_password):
        """Đặt lại mật khẩu mới cho tài khoản dựa trên token hợp lệ.

        Args:
            token: Token đặt lại mật khẩu đã được gửi qua email.
            new_password: Mật khẩu mới.
            confirm_new_password: Xác nhận mật khẩu mới, phải khớp
                với new_password.

        Returns:
            User: Đối tượng User sau khi mật khẩu đã được cập nhật.

        Raises:
            InvalidResetTokenError: Khi token không hợp lệ hoặc đã hết hạn.
            PasswordMismatchError: Khi mật khẩu mới và xác nhận không khớp.
            WeakPasswordError: Khi mật khẩu mới không đủ độ dài tối thiểu.
        """

        user = AuthService.verify_password_reset_token(token)

        if new_password != confirm_new_password:
            raise PasswordMismatchError('Mật khẩu mới và mật khẩu xác nhận không khớp nhau.')

        AuthService._validate_password_strength(new_password)

        user.set_password(new_password)

        return UserRepository.update(user)

    @staticmethod
    def deactivate_account(user):
        """Khóa một tài khoản người dùng, ngăn không cho đăng nhập tiếp.

        Thường được gọi bởi Admin thông qua UserService, không phải
        do chính người dùng tự thực hiện.

        Args:
            user: Đối tượng User cần khóa.

        Returns:
            User: Đối tượng User sau khi được cập nhật trạng thái.
        """

        user.is_active_flag = False

        return UserRepository.update(user)

    @staticmethod
    def activate_account(user):
        """Mở khóa một tài khoản người dùng đã bị khóa trước đó.

        Args:
            user: Đối tượng User cần mở khóa.

        Returns:
            User: Đối tượng User sau khi được cập nhật trạng thái.
        """

        user.is_active_flag = True

        return UserRepository.update(user)