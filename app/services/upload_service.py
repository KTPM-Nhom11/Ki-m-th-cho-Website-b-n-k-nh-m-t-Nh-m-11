"""Service xử lý toàn bộ business logic liên quan đến việc tải lên
(upload) và quản lý file ảnh sản phẩm.

Đây là Service duy nhất không gọi tới Repository, vì thao tác của nó
là quản lý hệ thống file (filesystem), không phải truy vấn cơ sở dữ
liệu. Các quy tắc nghiệp vụ ở đây bao gồm: kiểm tra định dạng file hợp
lệ, giới hạn dung lượng, sinh tên file duy nhất để tránh trùng lặp và
tấn công path traversal.
"""

import os
import uuid

from flask import current_app
from werkzeug.utils import secure_filename


class UploadServiceError(Exception):
    """Lớp ngoại lệ cơ sở cho mọi lỗi nghiệp vụ thuộc UploadService."""


class NoFileProvidedError(UploadServiceError):
    """Được ném ra khi không có file nào được cung cấp để tải lên."""


class InvalidFileExtensionError(UploadServiceError):
    """Được ném ra khi định dạng file không nằm trong danh sách cho phép."""


class FileTooLargeError(UploadServiceError):
    """Được ném ra khi dung lượng file vượt quá giới hạn cho phép."""


class UploadService:
    """Service chứa toàn bộ business logic liên quan đến upload file ảnh."""

    @staticmethod
    def _get_allowed_extensions():
        """Lấy danh sách định dạng file được phép từ cấu hình ứng dụng.

        Returns:
            set[str]: Tập hợp các đuôi file hợp lệ (không kèm dấu chấm).
        """

        return current_app.config.get('ALLOWED_IMAGE_EXTENSIONS', {'png', 'jpg', 'jpeg', 'webp'})

    @staticmethod
    def _get_upload_folder():
        """Lấy đường dẫn thư mục lưu trữ ảnh sản phẩm từ cấu hình ứng dụng.

        Returns:
            str: Đường dẫn tuyệt đối tới thư mục upload.
        """

        return current_app.config['UPLOAD_FOLDER']

    @staticmethod
    def _get_max_content_length():
        """Lấy giới hạn dung lượng file tối đa từ cấu hình ứng dụng.

        Returns:
            int: Dung lượng tối đa tính bằng byte.
        """

        return current_app.config.get('MAX_CONTENT_LENGTH', 5242880)

    @staticmethod
    def _extract_extension(filename):
        """Trích xuất đuôi file từ tên file, chuyển về chữ thường.

        Args:
            filename: Tên file gốc.

        Returns:
            str: Đuôi file không kèm dấu chấm, chuỗi rỗng nếu không có.
        """

        if '.' not in filename:
            return ''

        return filename.rsplit('.', 1)[1].lower()

    @staticmethod
    def _validate_file(file_storage):
        """Kiểm tra file tải lên hợp lệ về định dạng và dung lượng.

        Args:
            file_storage: Đối tượng file từ request (werkzeug FileStorage).

        Raises:
            NoFileProvidedError: Khi không có file hoặc tên file rỗng.
            InvalidFileExtensionError: Khi đuôi file không được phép.
            FileTooLargeError: Khi dung lượng file vượt quá giới hạn.
        """

        if file_storage is None or file_storage.filename == '':
            raise NoFileProvidedError('Vui lòng chọn một file ảnh để tải lên.')

        extension = UploadService._extract_extension(file_storage.filename)
        allowed_extensions = UploadService._get_allowed_extensions()

        if extension not in allowed_extensions:
            raise InvalidFileExtensionError(
                f'Định dạng file không được hỗ trợ. Chỉ chấp nhận: {", ".join(sorted(allowed_extensions))}.'
            )

        file_storage.stream.seek(0, os.SEEK_END)
        file_size = file_storage.stream.tell()
        file_storage.stream.seek(0)

        max_size = UploadService._get_max_content_length()

        if file_size > max_size:
            max_size_mb = max_size / (1024 * 1024)
            raise FileTooLargeError(
                f'Dung lượng file vượt quá giới hạn cho phép ({max_size_mb:.1f}MB).'
            )

    @staticmethod
    def _generate_unique_filename(original_filename):
        """Sinh một tên file duy nhất dựa trên tên file gốc.

        Sử dụng UUID4 kết hợp với tên file gốc đã được làm sạch
        (secure_filename) để tránh trùng lặp và ngăn chặn tấn công
        path traversal thông qua tên file độc hại.

        Args:
            original_filename: Tên file gốc do người dùng tải lên.

        Returns:
            str: Tên file duy nhất, an toàn để lưu trữ trên server.
        """

        extension = UploadService._extract_extension(original_filename)
        safe_base_name = secure_filename(original_filename.rsplit('.', 1)[0])[:50]
        unique_id = uuid.uuid4().hex[:12]

        return f'{safe_base_name}-{unique_id}.{extension}'

    @staticmethod
    def save_product_image(file_storage):
        """Lưu một file ảnh sản phẩm vào thư mục upload.

        Quy trình nghiệp vụ:
            1. Kiểm tra file hợp lệ (định dạng, dung lượng).
            2. Sinh tên file duy nhất để tránh ghi đè file cũ.
            3. Lưu file vào thư mục cấu hình sẵn (UPLOAD_FOLDER).
            4. Trả về đường dẫn tương đối để lưu vào cột image_url
               của bảng product_images.

        Args:
            file_storage: Đối tượng file từ request (werkzeug FileStorage),
                thường lấy từ request.files['image'] tại Controller.

        Returns:
            str: Đường dẫn tương đối của ảnh đã lưu (VD:
                '/static/uploads/products/ray-ban-abc123.jpg'), dùng
                để lưu vào database và hiển thị trên giao diện.

        Raises:
            NoFileProvidedError: Khi không có file hoặc tên file rỗng.
            InvalidFileExtensionError: Khi đuôi file không được phép.
            FileTooLargeError: Khi dung lượng file vượt quá giới hạn.
            UploadServiceError: Khi có lỗi hệ thống trong quá trình
                ghi file (VD: hết dung lượng đĩa, không có quyền ghi).
        """

        UploadService._validate_file(file_storage)

        unique_filename = UploadService._generate_unique_filename(file_storage.filename)
        upload_folder = UploadService._get_upload_folder()
        absolute_path = os.path.join(upload_folder, unique_filename)

        try:
            os.makedirs(upload_folder, exist_ok=True)
            file_storage.save(absolute_path)
        except OSError as error:
            raise UploadServiceError(
                'Không thể lưu file ảnh do lỗi hệ thống. Vui lòng thử lại.'
            ) from error

        return f'/static/uploads/products/{unique_filename}'

    @staticmethod
    def delete_product_image(image_url):
        """Xóa một file ảnh sản phẩm khỏi hệ thống dựa trên đường dẫn.

        Phương thức này không ném ngoại lệ nếu file không tồn tại trên
        đĩa (VD: đã bị xóa thủ công trước đó), vì mục tiêu cuối cùng
        (file không còn tồn tại) đã đạt được.

        Args:
            image_url: Đường dẫn tương đối của ảnh cần xóa (VD:
                '/static/uploads/products/ray-ban-abc123.jpg').

        Returns:
            bool: True nếu file được xóa thành công, False nếu file
                không tồn tại trên đĩa từ trước.

        Raises:
            UploadServiceError: Khi có lỗi hệ thống trong quá trình
                xóa file (VD: không có quyền xóa).
        """

        if not image_url:
            return False

        filename = os.path.basename(image_url)
        upload_folder = UploadService._get_upload_folder()
        absolute_path = os.path.join(upload_folder, filename)

        if not os.path.exists(absolute_path):
            return False

        try:
            os.remove(absolute_path)
        except OSError as error:
            raise UploadServiceError(
                'Không thể xóa file ảnh do lỗi hệ thống.'
            ) from error

        return True