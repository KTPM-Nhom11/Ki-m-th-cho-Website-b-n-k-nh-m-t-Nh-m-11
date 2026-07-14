"""Controller xử lý các Request/Response liên quan đến xác thực người dùng.

Controller chỉ đảm nhiệm việc nhận dữ liệu từ Request, gọi Service
tương ứng, và trả về Response dưới dạng JSON chuẩn hóa. Toàn bộ business
logic (kiểm tra trùng email, băm mật khẩu, sinh token...) được xử lý
hoàn toàn bên trong AuthService, Controller không được phép chứa bất
kỳ quy tắc nghiệp vụ nào.

RESTful endpoints:
    POST   /api/auth/register          Đăng ký tài khoản khách hàng
    POST   /api/auth/login             Đăng nhập
    POST   /api/auth/logout            Đăng xuất
    GET    /api/auth/me                Lấy thông tin tài khoản đang đăng nhập
    POST   /api/auth/change-password   Đổi mật khẩu
    POST   /api/auth/forgot-password   Yêu cầu đặt lại mật khẩu (gửi email)
    POST   /api/auth/reset-password    Đặt lại mật khẩu bằng token
"""

from flask import Blueprint, request, url_for
from flask_login import login_user, logout_user, login_required, current_user

from app.services.auth_service import (
    AuthService,
    AuthServiceError,
    EmailAlreadyExistsError,
    PhoneAlreadyExistsError,
    InvalidCredentialsError,
    AccountInactiveError,
    PasswordMismatchError,
    WeakPasswordError,
    EmailNotFoundError,
    InvalidResetTokenError,
    RoleNotConfiguredError,
)
from app.services.mail_service import MailService
from app.utils.response_helper import success_response, error_response

auth_bp = Blueprint('auth_api', __name__, url_prefix='/api/auth')


@auth_bp.route('/register', methods=['POST'])
def register():
    """Đăng ký một tài khoản khách hàng mới.

    Request JSON body:
        full_name (str): Họ tên đầy đủ.
        email (str): Địa chỉ email dùng để đăng nhập.
        phone (str, tùy chọn): Số điện thoại.
        password (str): Mật khẩu.
        confirm_password (str): Mật khẩu xác nhận.

    Returns:
        Response: 201 kèm thông tin tài khoản vừa tạo nếu thành công,
            400/409 kèm thông báo lỗi nếu thất bại.
    """

    payload = request.get_json(silent=True) or {}

    full_name = payload.get('full_name', '').strip()
    email = payload.get('email', '').strip()
    phone = payload.get('phone')
    password = payload.get('password', '')
    confirm_password = payload.get('confirm_password', '')

    if not full_name or not email or not password:
        return error_response(
            message='Vui lòng cung cấp đầy đủ họ tên, email và mật khẩu.',
            status_code=400,
        )

    try:
        new_user = AuthService.register_customer(
            full_name=full_name,
            email=email,
            phone=phone,
            password=password,
            confirm_password=confirm_password,
        )
    except (PasswordMismatchError, WeakPasswordError) as error:
        return error_response(message=str(error), status_code=400)
    except (EmailAlreadyExistsError, PhoneAlreadyExistsError) as error:
        return error_response(message=str(error), status_code=409)
    except RoleNotConfiguredError as error:
        return error_response(message=str(error), status_code=500)
    except AuthServiceError as error:
        return error_response(message=str(error), status_code=500)

    try:
        MailService.send_welcome_email(new_user)
    except Exception:
        pass

    return success_response(
        message='Đăng ký tài khoản thành công.',
        data=new_user.to_dict(),
        status_code=201,
    )


@auth_bp.route('/login', methods=['POST'])
def login():
    """Đăng nhập vào hệ thống bằng email và mật khẩu.

    Request JSON body:
        email (str): Địa chỉ email đăng nhập.
        password (str): Mật khẩu.
        remember (bool, tùy chọn): Ghi nhớ đăng nhập, mặc định False.

    Returns:
        Response: 200 kèm thông tin tài khoản nếu đăng nhập thành
            công, 401 nếu sai thông tin đăng nhập, 403 nếu tài khoản
            bị khóa.
    """

    payload = request.get_json(silent=True) or {}

    email = payload.get('email', '').strip()
    password = payload.get('password', '')
    remember = bool(payload.get('remember', False))

    if not email or not password:
        return error_response(
            message='Vui lòng cung cấp đầy đủ email và mật khẩu.',
            status_code=400,
        )

    try:
        user = AuthService.authenticate(email=email, password=password)
    except InvalidCredentialsError as error:
        return error_response(message=str(error), status_code=401)
    except AccountInactiveError as error:
        return error_response(message=str(error), status_code=403)

    login_user(user, remember=remember)

    return success_response(
        message='Đăng nhập thành công.',
        data=user.to_dict(),
        status_code=200,
    )


@auth_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    """Đăng xuất khỏi hệ thống, hủy phiên đăng nhập hiện tại.

    Returns:
        Response: 200 kèm thông báo đăng xuất thành công.
    """

    logout_user()

    return success_response(message='Đăng xuất thành công.', status_code=200)


@auth_bp.route('/me', methods=['GET'])
@login_required
def get_current_user():
    """Lấy thông tin tài khoản của người dùng đang đăng nhập.

    Returns:
        Response: 200 kèm thông tin tài khoản hiện tại.
    """

    return success_response(
        message='Lấy thông tin tài khoản thành công.',
        data=current_user.to_dict(),
        status_code=200,
    )


@auth_bp.route('/change-password', methods=['POST'])
@login_required
def change_password():
    """Đổi mật khẩu cho tài khoản đang đăng nhập.

    Request JSON body:
        current_password (str): Mật khẩu hiện tại.
        new_password (str): Mật khẩu mới.
        confirm_new_password (str): Xác nhận mật khẩu mới.

    Returns:
        Response: 200 nếu đổi mật khẩu thành công, 400/401 nếu thất bại.
    """

    payload = request.get_json(silent=True) or {}

    current_password = payload.get('current_password', '')
    new_password = payload.get('new_password', '')
    confirm_new_password = payload.get('confirm_new_password', '')

    try:
        AuthService.change_password(
            user=current_user,
            current_password=current_password,
            new_password=new_password,
            confirm_new_password=confirm_new_password,
        )
    except InvalidCredentialsError as error:
        return error_response(message=str(error), status_code=401)
    except (PasswordMismatchError, WeakPasswordError) as error:
        return error_response(message=str(error), status_code=400)

    return success_response(message='Đổi mật khẩu thành công.', status_code=200)


@auth_bp.route('/forgot-password', methods=['POST'])
def forgot_password():
    """Yêu cầu đặt lại mật khẩu, gửi email chứa liên kết đặt lại.

    Request JSON body:
        email (str): Địa chỉ email của tài khoản cần đặt lại mật khẩu.

    Returns:
        Response: 200 nếu email được gửi thành công, 404 nếu không
            tìm thấy tài khoản, 500 nếu gửi email thất bại.

    Lưu ý bảo mật: Trong môi trường production, thông thường Controller
    nên trả về cùng một thông báo thành công bất kể email có tồn tại
    hay không, để tránh lộ thông tin email nào đã đăng ký. Ở đây trả
    lỗi 404 rõ ràng để thuận tiện cho việc kiểm thử trong phạm vi bài
    tập lớn.
    """

    payload = request.get_json(silent=True) or {}
    email = payload.get('email', '').strip()

    if not email:
        return error_response(message='Vui lòng cung cấp địa chỉ email.', status_code=400)

    try:
        token, user = AuthService.generate_password_reset_token(email)
    except EmailNotFoundError as error:
        return error_response(message=str(error), status_code=404)

    reset_url_base = payload.get('reset_url_base') or url_for(
        'auth.reset_password', _external=True
    )

    try:
        MailService.send_password_reset_email(user, token, reset_url_base)
    except Exception as error:
        return error_response(
            message='Không thể gửi email đặt lại mật khẩu. Vui lòng thử lại sau.',
            status_code=500,
        )

    return success_response(
        message='Liên kết đặt lại mật khẩu đã được gửi tới email của bạn.',
        status_code=200,
    )


@auth_bp.route('/reset-password', methods=['POST'])
def reset_password():
    """Đặt lại mật khẩu mới dựa trên token đã nhận qua email.

    Request JSON body:
        token (str): Token đặt lại mật khẩu.
        new_password (str): Mật khẩu mới.
        confirm_new_password (str): Xác nhận mật khẩu mới.

    Returns:
        Response: 200 nếu đặt lại mật khẩu thành công, 400 nếu token
            không hợp lệ/hết hạn hoặc mật khẩu không hợp lệ.
    """

    payload = request.get_json(silent=True) or {}

    token = payload.get('token', '')
    new_password = payload.get('new_password', '')
    confirm_new_password = payload.get('confirm_new_password', '')

    if not token:
        return error_response(message='Thiếu token đặt lại mật khẩu.', status_code=400)

    try:
        AuthService.reset_password(
            token=token,
            new_password=new_password,
            confirm_new_password=confirm_new_password,
        )
    except InvalidResetTokenError as error:
        return error_response(message=str(error), status_code=400)
    except (PasswordMismatchError, WeakPasswordError) as error:
        return error_response(message=str(error), status_code=400)

    return success_response(message='Đặt lại mật khẩu thành công.', status_code=200)