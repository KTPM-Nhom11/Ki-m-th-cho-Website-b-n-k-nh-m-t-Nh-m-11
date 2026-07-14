"""Script sinh password_hash thật cho các tài khoản Admin đã seed sẵn.

Vấn đề: Trong file seed_data.sql, cột password_hash của 3 tài khoản Admin
(admin@eyewearshop.vn, quantri@eyewearshop.vn, vanhanh@eyewearshop.vn)
được điền bằng chuỗi giả (VD: 'pbkdf2:sha256:600000$a1b2c3d4e5$...'),
không phải hash thật của bất kỳ mật khẩu nào. Vì vậy không thể đăng
nhập được bằng các tài khoản này cho đến khi chạy script này.

Cách sử dụng:
    1. Đảm bảo đã kích hoạt virtual environment của dự án Flask
       (vì cần thư viện werkzeug, vốn đã có sẵn do là dependency của Flask).
    2. Chạy: python generate_admin_hashes.py
    3. Copy các câu lệnh UPDATE được in ra, dán vào SQL Server Management
       Studio (hoặc công cụ quản trị SQL Server bạn đang dùng) và thực thi.
    4. Sau khi chạy UPDATE, đăng nhập bằng email và mật khẩu tương ứng
       được in ra trong phần "THÔNG TIN ĐĂNG NHẬP".

Lưu ý bảo mật: Đây là mật khẩu demo dùng cho môi trường phát triển/bài
tập lớn. Không sử dụng các mật khẩu này trong môi trường production.
"""

from werkzeug.security import generate_password_hash

# Danh sách tài khoản Admin cần sinh mật khẩu thật, khớp với email đã
# có sẵn trong seed_data.sql (bảng users, role_id = 1)
ADMIN_ACCOUNTS = [
    {
        'email': 'admin@eyewearshop.vn',
        'full_name': 'Admin Hệ Thống',
        'password': 'Admin@123',
    },
    {
        'email': 'quantri@eyewearshop.vn',
        'full_name': 'Nguyễn Quản Trị',
        'password': 'QuanTri@123',
    },
    {
        'email': 'vanhanh@eyewearshop.vn',
        'full_name': 'Trần Thị Vận Hành',
        'password': 'VanHanh@123',
    },
]


def generate_sql_updates(accounts):
    """Sinh danh sách câu lệnh UPDATE cho từng tài khoản Admin.

    Args:
        accounts: Danh sách dict chứa email, full_name, password cần
            sinh hash.

    Returns:
        list[str]: Danh sách câu lệnh SQL UPDATE hoàn chỉnh.
    """

    sql_statements = []

    for account in accounts:
        password_hash = generate_password_hash(account['password'])
        escaped_hash = password_hash.replace("'", "''")

        statement = (
            f"UPDATE users SET password_hash = '{escaped_hash}' "
            f"WHERE email = '{account['email']}';"
        )
        sql_statements.append(statement)

    return sql_statements


def print_login_credentials(accounts):
    """In ra thông tin đăng nhập dạng bảng dễ đọc.

    Args:
        accounts: Danh sách dict chứa email, full_name, password.
    """

    print('=' * 70)
    print('THÔNG TIN ĐĂNG NHẬP (dùng sau khi đã chạy UPDATE vào database)')
    print('=' * 70)

    for account in accounts:
        print(f"  Họ tên   : {account['full_name']}")
        print(f"  Email    : {account['email']}")
        print(f"  Mật khẩu : {account['password']}")
        print('-' * 70)


def main():
    """Điểm chạy chính của script."""

    print('Đang sinh password_hash thật cho các tài khoản Admin...\n')

    sql_statements = generate_sql_updates(ADMIN_ACCOUNTS)

    print('=' * 70)
    print('CÂU LỆNH SQL - COPY TOÀN BỘ PHẦN DƯỚI ĐÂY VÀ CHẠY VÀO DATABASE')
    print('=' * 70)

    for statement in sql_statements:
        print(statement)
        print()

    print_login_credentials(ADMIN_ACCOUNTS)


if __name__ == '__main__':
    main()