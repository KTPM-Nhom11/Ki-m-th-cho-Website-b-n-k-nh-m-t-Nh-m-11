# Eyewear Shop — Website Thương Mại Điện Tử Bán Kính Mắt

Website thương mại điện tử bán kính mắt xây dựng theo kiến trúc MVC mở rộng (Model – Repository – Service – Controller), sử dụng Flask (Python) cho Backend và HTML5/CSS3/JavaScript ES6 thuần cho Frontend.

## Mục lục

- [Công nghệ sử dụng](#công-nghệ-sử-dụng)
- [Kiến trúc hệ thống](#kiến-trúc-hệ-thống)
- [Cấu trúc thư mục](#cấu-trúc-thư-mục)
- [Yêu cầu hệ thống](#yêu-cầu-hệ-thống)
- [Hướng dẫn cài đặt](#hướng-dẫn-cài-đặt)
- [Tài khoản mặc định](#tài-khoản-mặc-định)
- [Các lệnh thường dùng](#các-lệnh-thường-dùng)
- [Xử lý sự cố thường gặp](#xử-lý-sự-cố-thường-gặp)
- [Giấy phép](#giấy-phép)

---

## Công nghệ sử dụng

**Backend**
- Python 3.10+
- Flask 3.x
- Flask-SQLAlchemy (ORM)
- Flask-Login (xác thực, phân quyền)
- Flask-Session (quản lý phiên đăng nhập)
- Flask-Migrate (Alembic — quản lý migration)
- Flask-Mail (gửi email)

**Database**
- Microsoft SQL Server (2019 trở lên khuyến nghị)
- pyodbc + ODBC Driver 17/18 for SQL Server

**Frontend**
- HTML5, CSS3 thuần (không dùng framework CSS)
- JavaScript ES6 thuần (ES Modules), không dùng React/Vue/Angular
- Giao tiếp Backend hoàn toàn qua Fetch API (RESTful JSON)

## Kiến trúc hệ thống

```
Request
   → Controller   (nhận Request, gọi Service, trả Response — không chứa business logic)
   → Service      (toàn bộ business logic của hệ thống)
   → Repository   (truy vấn dữ liệu thuần túy, không chứa business logic)
   → Model        (ánh xạ ORM, định nghĩa cấu trúc bảng và quan hệ)
   → Database (SQL Server)
```

Frontend là các trang HTML tĩnh (render bởi Page Controller), toàn bộ dữ liệu động được nạp bằng JavaScript gọi API (`/api/...`) trả về JSON.

## Cấu trúc thư mục

```
eyewear_shop/
├── app/
│   ├── app.py                  # Application Factory
│   ├── config.py                # Cấu hình ứng dụng (đọc từ .env)
│   ├── extensions.py            # Khởi tạo db, login_manager, mail, migrate...
│   ├── models/                  # 15 Model (SQLAlchemy ORM)
│   ├── repositories/            # 15 Repository (truy vấn dữ liệu thuần túy)
│   ├── services/                # 13 Service (business logic)
│   ├── controllers/             # Controller API (trả JSON) + Page Controller (trả HTML)
│   ├── forms/                   # Validator dữ liệu đầu vào
│   ├── utils/                   # response_helper, decorators dùng chung
│   ├── static/
│   │   ├── css/                 # 10 file CSS
│   │   ├── js/                  # 22+ file JavaScript ES6
│   │   ├── images/              # Ảnh giữ chỗ (placeholder)
│   │   └── uploads/             # Ảnh sản phẩm/thương hiệu/bài viết/banner
│   └── templates/               # 27+ file HTML (Jinja2)
├── migrations/                  # Alembic migration (Flask-Migrate)
├── scripts/
│   └── generate_admin_hashes.py # Script sinh mật khẩu thật cho tài khoản Admin
├── database.sql                 # Script tạo Database + 15 bảng (SQL Server)
├── seed_data.sql                # Script chèn dữ liệu mẫu
├── requirements.txt
├── run.py                       # Điểm khởi chạy ứng dụng
├── .env.example                 # Mẫu biến môi trường
└── README.md
```

## Yêu cầu hệ thống

Trước khi cài đặt, đảm bảo máy đã có:

| Phần mềm | Phiên bản khuyến nghị | Ghi chú |
|---|---|---|
| Python | 3.10 trở lên | Kiểm tra: `python --version` |
| Microsoft SQL Server | 2019 trở lên (Express là đủ) | Đang chạy và cho phép kết nối |
| ODBC Driver for SQL Server | 17 hoặc 18 | [Tải tại đây](https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server) |
| SQL Server Management Studio (SSMS) | Bản mới nhất | Dùng để quản trị database trực quan |
| Git | Bất kỳ | Để clone repository |

## Hướng dẫn cài đặt

### Bước 1 — Clone repository

```powershell
git clone https://github.com/KTPM-Nhom11/Ki-m-th-cho-Website-b-n-k-nh-m-t-Nh-m-11.git
cd Ki-m-th-cho-Website-b-n-k-nh-m-t-Nh-m-11
```

### Bước 2 — Tạo và kích hoạt môi trường ảo Python

```powershell
python -m venv env
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\env\Scripts\Activate.ps1
```

Terminal sẽ hiển thị `(env)` ở đầu dòng lệnh khi kích hoạt thành công.

### Bước 3 — Cài đặt thư viện Python

```powershell
pip install -r requirements.txt
```

### Bước 4 — Cấu hình biến môi trường

```powershell
copy .env.example .env
```

Mở file `.env` bằng VS Code, chỉnh các giá trị sau cho khớp với SQL Server trên máy bạn:

```dotenv
SECRET_KEY=doi-thanh-mot-chuoi-bi-mat-bat-ky

DB_DRIVER=ODBC Driver 17 for SQL Server
DB_SERVER=localhost
DB_PORT=1433
DB_NAME=eyewear_shop
DB_USERNAME=sa
DB_PASSWORD=mat-khau-sql-server-cua-ban
```

> **Lưu ý về `DB_SERVER`:**
> - Nếu SQL Server dùng **instance mặc định**: chỉ cần điền `localhost` (hoặc tên máy, VD: `QT`).
> - Nếu SQL Server dùng **instance có tên riêng** (VD: cài qua SQL Server Express mặc định): điền dạng `localhost\SQLEXPRESS`.
> - Nếu mật khẩu SQL Server của bạn chứa ký tự đặc biệt như `@`, `#`, `:`, hệ thống đã tự động mã hóa (URL-encode) trong `config.py` nên không cần lo lắng, chỉ cần điền mật khẩu gốc bình thường vào `.env`.

### Bước 5 — Tạo Database và chèn dữ liệu mẫu

**Quan trọng:** Vì dữ liệu mẫu chứa tiếng Việt có dấu, **bắt buộc chạy bằng `sqlcmd`** (không dùng nút Execute/F5 trong SSMS, vì SSMS có thể đọc sai encoding của file `.sql` khi mở trực tiếp, làm hỏng dữ liệu tiếng Việt thành dấu `?`).

```powershell
sqlcmd -S localhost -i database.sql -f 65001
sqlcmd -S localhost -i seed_data.sql -f 65001
```

Nếu dùng SQL Server Authentication (không phải Windows Authentication), thêm tham số đăng nhập:

```powershell
sqlcmd -S localhost -U sa -P mat-khau-cua-ban -i database.sql -f 65001
sqlcmd -S localhost -U sa -P mat-khau-cua-ban -i seed_data.sql -f 65001
```

Sau bước này, database `eyewear_shop` sẽ có đầy đủ:
- 10 danh mục, 10 thương hiệu, 50 sản phẩm
- 30 tài khoản khách hàng, 3 tài khoản Admin
- 100 đơn hàng, 100 đánh giá, 5 banner, 10 bài viết

### Bước 6 — Kiểm tra kết nối Database

```powershell
python -c "from app.config import Config; from sqlalchemy import create_engine; engine=create_engine(Config.SQLALCHEMY_DATABASE_URI); conn=engine.connect(); print('Ket noi thanh cong'); conn.close()"
```

Nếu in ra `Ket noi thanh cong` → chuyển bước tiếp theo. Nếu lỗi, kiểm tra lại `DB_SERVER`, `DB_USERNAME`, `DB_PASSWORD` trong `.env`, và đảm bảo SQL Server đang chạy, cho phép kết nối TCP/IP (bật trong SQL Server Configuration Manager).

### Bước 7 — Đồng bộ Flask-Migrate với Database

```powershell
flask --app run db init
flask --app run db stamp head
```

> Dự án dùng `database.sql` làm nguồn chân lý cho cấu trúc Database (không dùng `flask db upgrade` để tự sinh bảng), nên chỉ cần `stamp head` để đánh dấu Alembic đã đồng bộ, không cần chạy `migrate`/`upgrade`.

### Bước 8 — Sinh mật khẩu thật cho 3 tài khoản Admin

Dữ liệu mẫu trong `seed_data.sql` chỉ chứa mật khẩu giả (không dùng đăng nhập được), cần sinh mật khẩu thật:

```powershell
python scripts\generate_admin_hashes.py
```

Copy 3 câu lệnh `UPDATE users SET password_hash = ...` được in ra, dán trực tiếp vào **SSMS Query Editor** (gõ/paste trực tiếp, không mở bằng Execute file) và chạy (F5).

### Bước 9 — Tạo thư mục ảnh giữ chỗ (placeholder)

Tạo thư mục nếu chưa có, rồi đặt các ảnh giữ chỗ (kích thước tùy ý, chỉ cần đúng tên file) vào:

```
app/static/images/placeholder-product.png
app/static/images/placeholder-news.png
app/static/images/placeholder-brand.png
app/static/images/favicon.png
```

### Bước 10 — Chạy ứng dụng

```powershell
python run.py
```

Ứng dụng chạy tại: **http://127.0.0.1:5000**

## Tài khoản mặc định

Sau khi hoàn tất Bước 8, đăng nhập bằng một trong các tài khoản Admin sau tại `http://127.0.0.1:5000/login`:

| Email | Mật khẩu | Vai trò |
|---|---|---|
| `admin@eyewearshop.vn` | `Admin@123` | Admin Hệ Thống |
| `quantri@eyewearshop.vn` | `QuanTri@123` | Quản trị viên |
| `vanhanh@eyewearshop.vn` | `VanHanh@123` | Vận hành |

Trang quản trị: `http://127.0.0.1:5000/admin/dashboard`

Tài khoản khách hàng mẫu (30 tài khoản, email dạng `nguyenvanan@gmail.com`...) trong `seed_data.sql` **không có mật khẩu hợp lệ**; để test luồng khách hàng, tự đăng ký tài khoản mới tại `http://127.0.0.1:5000/register`.

## Các lệnh thường dùng

| Lệnh | Mục đích |
|---|---|
| `python run.py` | Chạy server phát triển |
| `flask --app run routes` | Liệt kê toàn bộ route đã đăng ký |
| `flask --app run db current` | Xem trạng thái migration hiện tại |
| `python scripts\generate_admin_hashes.py` | Sinh lại mật khẩu Admin (khi cần đổi mật khẩu demo) |

## Xử lý sự cố thường gặp

**Tiếng Việt hiển thị thành dấu `?`**
Nguyên nhân do chạy file `.sql` bằng SSMS Execute thay vì `sqlcmd -f 65001`, hoặc mở file bằng editor không đúng UTF-8. Xóa database, tạo lại đúng theo Bước 5.

**Lỗi kết nối `Login timeout expired` / `Server is not found`**
Kiểm tra `DB_SERVER` trong `.env` có đúng không, mật khẩu chứa ký tự đặc biệt có được mã hóa đúng không (đã tự động xử lý trong `config.py`), và SQL Server có đang chạy, cho phép kết nối từ xa hay không.

**`sqlalchemy.exc.ProgrammingError: Incorrect syntax near 'EXISTS'`**
Đây là lỗi phương ngữ SQL Server không hỗ trợ `SELECT EXISTS(...)`. Đảm bảo đang dùng đúng phiên bản code mới nhất của repository (đã sửa toàn bộ thành `.first() is not None`).

**Ảnh sản phẩm/thương hiệu/bài viết/banner không hiển thị**
- Với sản phẩm: dùng nút "Ảnh" trong trang quản trị (`/admin/products`) để upload.
- Với thương hiệu/bài viết/banner: cần tự đặt file ảnh vào đúng thư mục `app/static/uploads/{brands|news|banners}/` với tên file khớp đường dẫn đã khai trong Admin (xem `logo_url`/`thumbnail_url`/`image_url` của từng bản ghi).

**Trang trả về lỗi 404 khi bấm menu**
Kiểm tra file JavaScript tương ứng có đúng tên và đúng đường dẫn `{% block extra_js %}` trong template hay không.

## Giấy phép

Dự án phục vụ mục đích học tập (bài tập lớn đại học), không sử dụng cho mục đích thương mại.