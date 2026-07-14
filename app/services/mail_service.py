"""Service xử lý toàn bộ business logic liên quan đến gửi email.

Bao gồm: email chào mừng khi đăng ký, email đặt lại mật khẩu, email
xác nhận đơn hàng, và email thông báo cập nhật trạng thái đơn hàng.

Service này gọi Flask-Mail để gửi email thực tế. Mọi lỗi phát sinh
trong quá trình gửi email được bắt lại và ghi log, không được phép làm
gián đoạn luồng nghiệp vụ chính (VD: đặt hàng vẫn phải thành công dù
email xác nhận gửi thất bại do lỗi mạng/SMTP tạm thời).
"""

from flask import current_app, render_template_string
from flask_mail import Message

from app.extensions import mail

# Địa chỉ email hỗ trợ khách hàng, hiển thị trong chữ ký email
SUPPORT_EMAIL_SIGNATURE = 'Eyewear Shop - Hệ thống bán kính mắt trực tuyến'


class MailServiceError(Exception):
    """Lớp ngoại lệ cơ sở cho mọi lỗi nghiệp vụ thuộc MailService."""


class EmailSendFailedError(MailServiceError):
    """Được ném ra khi gửi email thất bại do lỗi kết nối SMTP hoặc cấu
    hình không hợp lệ."""


class MailService:
    """Service chứa toàn bộ business logic liên quan đến gửi email."""

    @staticmethod
    def _send(subject, recipient_email, html_body, fail_silently=True):
        """Gửi một email HTML tới một địa chỉ người nhận.

        Args:
            subject: Tiêu đề email.
            recipient_email: Địa chỉ email người nhận.
            html_body: Nội dung email dạng HTML.
            fail_silently: Nếu True, lỗi gửi email sẽ được ghi log và
                bỏ qua, không ném ngoại lệ ra ngoài (dùng cho các email
                không mang tính bắt buộc như thông báo, xác nhận). Nếu
                False, ngoại lệ EmailSendFailedError sẽ được ném ra
                (dùng cho các luồng bắt buộc phải gửi thành công như
                email đặt lại mật khẩu).

        Raises:
            EmailSendFailedError: Khi gửi email thất bại và
                fail_silently=False.
        """

        try:
            message = Message(
                subject=subject,
                recipients=[recipient_email],
                html=html_body,
            )
            mail.send(message)
        except Exception as error:
            current_app.logger.error(
                f'Gửi email thất bại tới {recipient_email}: {error}'
            )

            if not fail_silently:
                raise EmailSendFailedError(
                    'Không thể gửi email vào lúc này. Vui lòng thử lại sau.'
                ) from error

    @staticmethod
    def send_welcome_email(user):
        """Gửi email chào mừng khi người dùng đăng ký tài khoản thành công.

        Không bắt buộc phải thành công (fail_silently=True), vì việc
        đăng ký tài khoản không nên bị chặn lại chỉ vì email chào mừng
        gửi thất bại.

        Args:
            user: Đối tượng User vừa đăng ký thành công.
        """

        html_body = render_template_string(
            '''
            <h2>Chào mừng {{ full_name }} đến với Eyewear Shop!</h2>
            <p>Cảm ơn bạn đã đăng ký tài khoản tại hệ thống bán kính mắt
            trực tuyến của chúng tôi.</p>
            <p>Email đăng nhập của bạn: <strong>{{ email }}</strong></p>
            <p>Chúc bạn có những trải nghiệm mua sắm tuyệt vời!</p>
            <p>Trân trọng,<br>{{ signature }}</p>
            ''',
            full_name=user.full_name,
            email=user.email,
            signature=SUPPORT_EMAIL_SIGNATURE,
        )

        MailService._send(
            subject='Chào mừng bạn đến với Eyewear Shop',
            recipient_email=user.email,
            html_body=html_body,
            fail_silently=True,
        )

    @staticmethod
    def send_password_reset_email(user, reset_token, reset_url_base):
        """Gửi email chứa liên kết đặt lại mật khẩu.

        Bắt buộc phải thành công (fail_silently=False), vì nếu gửi
        thất bại, người dùng sẽ không có cách nào khác để đặt lại mật
        khẩu, Controller cần biết để thông báo lỗi cho người dùng thử
        lại thay vì báo thành công giả.

        Args:
            user: Đối tượng User cần đặt lại mật khẩu.
            reset_token: Token đặt lại mật khẩu đã được sinh bởi AuthService.
            reset_url_base: Đường dẫn gốc của trang đặt lại mật khẩu
                trên Frontend (VD: 'https://eyewearshop.vn/reset-password').

        Raises:
            EmailSendFailedError: Khi gửi email thất bại.
        """

        reset_link = f'{reset_url_base}?token={reset_token}'

        html_body = render_template_string(
            '''
            <h2>Yêu cầu đặt lại mật khẩu</h2>
            <p>Xin chào {{ full_name }},</p>
            <p>Chúng tôi nhận được yêu cầu đặt lại mật khẩu cho tài
            khoản của bạn. Vui lòng nhấp vào liên kết bên dưới để đặt
            mật khẩu mới:</p>
            <p><a href="{{ reset_link }}">{{ reset_link }}</a></p>
            <p>Liên kết này sẽ hết hạn sau 60 phút. Nếu bạn không yêu
            cầu đặt lại mật khẩu, vui lòng bỏ qua email này.</p>
            <p>Trân trọng,<br>{{ signature }}</p>
            ''',
            full_name=user.full_name,
            reset_link=reset_link,
            signature=SUPPORT_EMAIL_SIGNATURE,
        )

        MailService._send(
            subject='Yêu cầu đặt lại mật khẩu - Eyewear Shop',
            recipient_email=user.email,
            html_body=html_body,
            fail_silently=False,
        )

    @staticmethod
    def send_order_confirmation_email(order):
        """Gửi email xác nhận đơn hàng sau khi đặt hàng thành công.

        Không bắt buộc phải thành công (fail_silently=True), vì việc
        tạo đơn hàng không nên bị coi là thất bại chỉ vì email xác
        nhận gửi lỗi; khách hàng vẫn có thể xem đơn hàng trong lịch
        sử mua hàng trên website.

        Args:
            order: Đối tượng Order vừa được tạo thành công, cần đã có
                sẵn quan hệ user và items được nạp (không lazy load
                lỗi sau khi session đóng).
        """

        items_rows_html = ''.join(
            f'<tr>'
            f'<td>{item.product_name_snapshot}</td>'
            f'<td style="text-align:right">{item.quantity}</td>'
            f'<td style="text-align:right">{float(item.unit_price):,.0f} VND</td>'
            f'<td style="text-align:right">{float(item.line_total):,.0f} VND</td>'
            f'</tr>'
            for item in order.items
        )

        html_body = render_template_string(
            '''
            <h2>Xác nhận đơn hàng #{{ order_code }}</h2>
            <p>Xin chào {{ recipient_name }},</p>
            <p>Cảm ơn bạn đã đặt hàng tại Eyewear Shop. Đơn hàng của
            bạn đã được ghi nhận với thông tin chi tiết như sau:</p>
            <table border="1" cellpadding="8" cellspacing="0" style="border-collapse:collapse; width:100%">
                <thead>
                    <tr>
                        <th>Sản phẩm</th>
                        <th>Số lượng</th>
                        <th>Đơn giá</th>
                        <th>Thành tiền</th>
                    </tr>
                </thead>
                <tbody>
                    {{ items_rows | safe }}
                </tbody>
            </table>
            <p>Tạm tính: {{ subtotal }} VND</p>
            <p>Giảm giá: {{ discount }} VND</p>
            <p>Phí vận chuyển: {{ shipping_fee }} VND</p>
            <p><strong>Tổng cộng: {{ total }} VND</strong></p>
            <p>Địa chỉ giao hàng: {{ address }}</p>
            <p>Phương thức thanh toán: {{ payment_method }}</p>
            <p>Trân trọng,<br>{{ signature }}</p>
            ''',
            order_code=order.order_code,
            recipient_name=order.recipient_name,
            items_rows=items_rows_html,
            subtotal=f'{float(order.subtotal_amount):,.0f}',
            discount=f'{float(order.discount_amount):,.0f}',
            shipping_fee=f'{float(order.shipping_fee):,.0f}',
            total=f'{float(order.total_amount):,.0f}',
            address=order.full_address_snapshot,
            payment_method=(
                'Thanh toán khi nhận hàng (COD)'
                if order.payment_method == 'cod'
                else 'Chuyển khoản ngân hàng'
            ),
            signature=SUPPORT_EMAIL_SIGNATURE,
        )

        recipient_email = order.user.email if order.user else None

        if recipient_email is None:
            current_app.logger.warning(
                f'Không thể gửi email xác nhận đơn hàng {order.order_code}: '
                f'không tìm thấy email người nhận.'
            )
            return

        MailService._send(
            subject=f'Xác nhận đơn hàng #{order.order_code} - Eyewear Shop',
            recipient_email=recipient_email,
            html_body=html_body,
            fail_silently=True,
        )

    @staticmethod
    def send_order_status_update_email(order):
        """Gửi email thông báo khi trạng thái đơn hàng được cập nhật.

        Args:
            order: Đối tượng Order vừa được cập nhật trạng thái.
        """

        status_labels = {
            'pending': 'Chờ xác nhận',
            'confirmed': 'Đã xác nhận',
            'shipping': 'Đang giao hàng',
            'completed': 'Đã hoàn thành',
            'cancelled': 'Đã hủy',
        }
        status_label = status_labels.get(order.status, order.status)

        html_body = render_template_string(
            '''
            <h2>Cập nhật trạng thái đơn hàng #{{ order_code }}</h2>
            <p>Xin chào {{ recipient_name }},</p>
            <p>Đơn hàng của bạn vừa được cập nhật sang trạng thái:
            <strong>{{ status_label }}</strong>.</p>
            <p>Bạn có thể xem chi tiết đơn hàng trong mục "Lịch sử đơn
            hàng" trên tài khoản của mình.</p>
            <p>Trân trọng,<br>{{ signature }}</p>
            ''',
            order_code=order.order_code,
            recipient_name=order.recipient_name,
            status_label=status_label,
            signature=SUPPORT_EMAIL_SIGNATURE,
        )

        recipient_email = order.user.email if order.user else None

        if recipient_email is None:
            current_app.logger.warning(
                f'Không thể gửi email cập nhật trạng thái đơn hàng '
                f'{order.order_code}: không tìm thấy email người nhận.'
            )
            return

        MailService._send(
            subject=f'Cập nhật đơn hàng #{order.order_code} - Eyewear Shop',
            recipient_email=recipient_email,
            html_body=html_body,
            fail_silently=True,
        )

    @staticmethod
    def send_contact_acknowledgement_email(contact):
        """Gửi email xác nhận đã nhận được liên hệ từ khách hàng.

        Args:
            contact: Đối tượng Contact vừa được gửi từ trang "Liên hệ".
        """

        html_body = render_template_string(
            '''
            <h2>Cảm ơn bạn đã liên hệ với Eyewear Shop</h2>
            <p>Xin chào {{ full_name }},</p>
            <p>Chúng tôi đã nhận được nội dung liên hệ của bạn và sẽ
            phản hồi trong thời gian sớm nhất.</p>
            <p>Nội dung bạn đã gửi:</p>
            <blockquote>{{ message }}</blockquote>
            <p>Trân trọng,<br>{{ signature }}</p>
            ''',
            full_name=contact.full_name,
            message=contact.message,
            signature=SUPPORT_EMAIL_SIGNATURE,
        )

        MailService._send(
            subject='Xác nhận đã nhận liên hệ - Eyewear Shop',
            recipient_email=contact.email,
            html_body=html_body,
            fail_silently=True,
        )