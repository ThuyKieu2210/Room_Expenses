# Hệ Thống Quản Lý & Phân Tích Chi Phí Sinh Hoạt Phòng Trọ

> Ứng dụng Website hỗ trợ quản lý chi phí sinh hoạt phòng trọ, phân chia chi phí chính xác theo thuật toán dồn số dư, theo dõi công nợ - thanh toán, thống kê định lượng với **NumPy** và trực quan hóa biểu đồ với **Matplotlib** & **Plotly (Dash)**.

---

## 1. Công Nghệ Sử Dụng

- **Backend:** Python 3.14, Flask REST API
- **Cơ sở dữ liệu:** MySQL Server (Port 3306, utf8mb4)
- **Thư viện xử lý dữ liệu & thống kê:** NumPy, Pandas
- **Thư viện vẽ biểu đồ máy chủ:** Matplotlib (Headless Agg engine)
- **Thư viện xuất báo cáo:** OpenPyXL (Excel), CSV UTF-8 BOM
- **Frontend (100% Python):** Dash, Dash Bootstrap Components, Plotly, CSS3 (Dark/Light Mode, Glassmorphism), Bootstrap 5, Bootstrap Icons

---

## 2. Cấu Trúc Dự Án

```
d:/Room_Expenses/
├── .env.example              # Mẫu cấu hình môi trường
├── .env                      # File cấu hình kết nối MySQL và Flask
├── requirements.txt          # Danh sách thư viện Python
├── config.py                 # Nạp cấu hình từ .env
├── database.py               # Kết nối MySQL, Transaction context manager, DDL khởi tạo bảng
├── models.py                 # Toàn bộ nghiệp vụ (chia tiền, làm tròn số dư, ràng buộc, công nợ)
├── analytics.py              # Xử lý thống kê (NumPy Mean, Std Dev, tăng trưởng, nhận xét định lượng)
├── charts.py                 # Bộ sinh ảnh biểu đồ Matplotlib (/api/charts/*.png)
├── routes/
│   ├── __init__.py           # Khởi tạo API Blueprints
│   ├── auth.py               # API Đăng ký, Đăng nhập, Đăng xuất, Đổi mật khẩu (/api/auth)
│   ├── members.py            # API Quản lý thành viên (/api/members)
│   ├── expenses.py           # API Khoản chi (/api/expenses)
│   ├── bills.py              # API Hóa đơn & Chia tiền (/api/bills)
│   ├── payments.py           # API Thanh toán & Công nợ (/api/payments)
│   ├── statistics.py         # API Thống kê & Biểu đồ (/api/statistics, /api/charts/*)
│   ├── exports.py            # API Xuất báo cáo CSV & Excel (/api/export/*)
│   └── settings.py           # API Cài đặt phòng trọ (/api/settings)
├── static/
│   └── css/
│       └── style.css         # Toàn bộ giao diện tùy biến, responsive, dark/light theme
├── ui/
│   ├── __init__.py
│   ├── helpers.py            # Định dạng tiền/ngày tiếng Việt, badges, stat cards, toast
│   ├── layout.py             # Sidebar, Top Navbar, Global Month Picker, Theme Toggle
│   └── pages/                # Các màn hình giao diện thuần Python
│       ├── auth.py           # Đăng nhập (/login) & Đăng ký (/register)
│       ├── dashboard.py      # UI-01: Tổng quan
│       ├── members.py        # UI-02: Quản lý thành viên
│       ├── expenses.py       # UI-03: Quản lý chi phí & Gợi ý chỉ số điện nước
│       ├── bills.py          # UI-04: Hóa đơn & Chia tiền & In biên lai
│       ├── payments.py       # UI-05: Thanh toán & Quản lý nợ
│       ├── statistics.py     # UI-06: Thống kê & Biểu đồ tương tác + Matplotlib
│       ├── history.py        # UI-07: Lịch sử & Xuất file CSV/Excel
│       └── settings.py       # UI-08: Cài đặt phòng trọ
├── ui_app.py                 # Khởi tạo Dash Web App gắn lên Flask
├── tests/
│   └── test_suite.py         # Bộ kiểm thử tự động toàn diện 6 nhóm theo SRS Section 9
├── seed_data.py              # Script tạo dữ liệu mẫu thực tế cho các tháng 8, 9, 10, 11
├── reset_db.py               # Script xóa sạch dữ liệu để nhập mới hoàn toàn
├── app.py                    # File khởi chạy ứng dụng Flask
├── spec.md                   # Tài liệu đặc tả yêu cầu kỹ thuật (SRS)
└── README.md                 # Hướng dẫn cài đặt và sử dụng
```

---

## 3. Hướng Dẫn Cài Đặt & Chạy Ứng Dụng

### Bước 1: Khởi động dịch vụ MySQL
Đảm bảo dịch vụ MySQL đang chạy trên máy tính (Cổng mặc định: `3306`).
Cấu hình tài khoản và mật khẩu trong file `.env`:
```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=123456
DB_NAME=room_expenses
FLASK_ENV=development
FLASK_DEBUG=1
SECRET_KEY=room-expenses-secret-key-2026
PORT=5000
```

### Bước 2: Cài đặt thư viện Python
Mở terminal và cài đặt các gói cần thiết:
```powershell
pip install -r requirements.txt
```

### Bước 3: Nạp dữ liệu mẫu thực tế (Khuyên dùng)
Chạy script để tự động tạo cơ sở dữ liệu `room_expenses`, các bảng dữ liệu, và nạp dữ liệu mẫu các tháng 8, 9, 10, 11:
```powershell
python seed_data.py
```

### Bước 4: Khởi chạy máy chủ Web
```powershell
python app.py
```
Truy cập trình duyệt tại địa chỉ: **[http://localhost:5000](http://localhost:5000)**

---

## 4. Chạy Bộ Kiểm Thử Tự Động (Test Suite)

Dự án đi kèm bộ kiểm thử tự động toàn diện kiểm tra đầy đủ **6 nhóm yêu cầu** theo mục 9 của SRS:
```powershell
pytest tests/test_suite.py -v
```

Kết quả:
- **Nhóm 1 — Thành viên:** Thêm hợp lệ, chặn họ tên trống, chặn ngày rời trước ngày vào, sửa và xóa an toàn.
- **Nhóm 2 — Chi phí:** Thêm từng loại, chặn số tiền âm, hỗ trợ tiền = 0, chặn chỉ số mới nhỏ hơn chỉ số cũ.
- **Nhóm 3 — Chia tiền:** Chia 1 người, chia 2 người, thuật toán dồn số dư chia 3 người (ví dụ: 1.000.000đ chia 3 -> 333.334đ, 333.333đ, 333.333đ, tổng khớp 100%).
- **Nhóm 4 — Thanh toán:** Chặn thanh toán âm/0, chặn thanh toán vượt mức còn thiếu, thanh toán nhiều lần hợp lệ.
- **Nhóm 5 — Thống kê:** Thống kê NumPy (mean, std), nhận xét định lượng, xử lý năm chưa có dữ liệu.
- **Nhóm 6 — HTTP API:** GET 200, POST 201, 400 Bad Request, 404 Not Found.

---

## 5. Danh Sách REST API Endpoints

| Method | Endpoint | Mô Tả |
|---|---|---|
| `POST` | `/api/auth/register` | Đăng ký tài khoản mới |
| `POST` | `/api/auth/login` | Đăng nhập và tạo phiên làm việc (session) |
| `POST` | `/api/auth/logout` | Đăng xuất khỏi hệ thống |
| `GET` | `/api/auth/me` | Lấy thông tin người dùng đang đăng nhập |
| `POST` | `/api/auth/change-password` | Đổi mật khẩu tài khoản hiện tại |
| `GET` | `/api/members` | Danh sách thành viên (lọc theo trạng thái, tìm kiếm tên/SĐT) |
| `POST` | `/api/members` | Thêm thành viên mới |
| `PUT` | `/api/members/<id>` | Cập nhật thông tin thành viên |
| `POST` | `/api/members/<id>/move-out` | Ghi nhận ngày rời phòng |
| `DELETE` | `/api/members/<id>` | Xóa thành viên (chỉ cho phép nếu chưa có hóa đơn) |
| `GET` | `/api/expenses?month=YYYY-MM` | Danh sách khoản chi theo tháng |
| `POST` | `/api/expenses` | Thêm khoản chi mới (hỗ trợ nhập chỉ số điện nước) |
| `PUT` | `/api/expenses/<id>` | Sửa khoản chi (chỉ khi hóa đơn còn ở trạng thái Nháp) |
| `DELETE` | `/api/expenses/<id>` | Xóa khoản chi |
| `GET` | `/api/bills?month=YYYY-MM` | Chi tiết hóa đơn tháng, phân bổ và công nợ |
| `POST` | `/api/bills` | Tạo hóa đơn tháng mới |
| `POST` | `/api/bills/<id>/calculate` | Tính toán và lưu phân bổ chia đều |
| `POST` | `/api/bills/<id>/finalize` | Chốt hóa đơn (khóa dữ liệu chi phí và phân bổ) |
| `POST` | `/api/bills/<id>/unlock` | Mở khóa hóa đơn về trạng thái Nháp |
| `GET` | `/api/payments?month=YYYY-MM` | Danh sách giao dịch thanh toán |
| `POST` | `/api/payments` | Ghi nhận lần nộp tiền của thành viên |
| `DELETE` | `/api/payments/<id>` | Hủy giao dịch thanh toán |
| `GET` | `/api/statistics?year=YYYY` | Số liệu thống kê, chỉ số NumPy và nhận xét định lượng |
| `GET` | `/api/charts/monthly.png?year=YYYY` | Ảnh biểu đồ cột Matplotlib chính thức |
| `GET` | `/api/charts/structure.png?year=YYYY`| Ảnh biểu đồ cơ cấu tròn Matplotlib |
| `GET` | `/api/charts/trend.png?year=YYYY` | Ảnh biểu đồ xu hướng đường Matplotlib |
| `GET` | `/api/export/csv?from=...&to=...` | Xuất dữ liệu báo cáo dạng CSV (UTF-8 BOM) |
| `GET` | `/api/export/excel?from=...&to=...` | Xuất báo cáo Excel đa trang tính (XLSX) |
| `GET` / `PUT` | `/api/settings` | Đọc và lưu cấu hình phòng trọ, định mức mặc định |

---

## 6. Quy Tắc Nghiệp Vụ Chính

1. **Điều kiện tính phí thành viên (SRS 2.4):**
   Thành viên được tính phí chia tiền trong tháng nếu khoảng thời gian ở giao với tháng lập hóa đơn:
   `move_in_date <= month_end` VÀ (`move_out_date IS NULL` HOẶC `move_out_date >= month_start`).
2. **Thuật toán chia tiền & dồn số dư (SRS 2.3 & 4.4):**
   - $\text{base} = \lfloor \text{Tổng tiền} / N \rfloor$
   - $\text{remainder} = \text{Tổng tiền} \pmod N$
   - Các thành viên có `member_id` nhỏ nhất theo thứ tự tăng dần sẽ nhận thêm 1đ cho đến khi hết `remainder`.
   - Bảo đảm $\sum \text{tiền phân bổ} \equiv \text{Tổng hóa đơn}$ chính xác 100%.
3. **Trạng thái hóa đơn:**
   - `draft` (Nháp): Cho phép tự do thêm, sửa, xóa khoản chi; tính thử phân bổ.
   - `finalized` (Đã chốt): Khóa cố định các khoản chi và bảng phân bổ; chuyển sang quy trình theo dõi thanh toán. Hỗ trợ mở khóa khi cần điều chỉnh có kiểm soát.
   - `cancelled` (Đã hủy): Lưu vết lịch sử, không xóa vật lý.
4. **Kiểm soát thanh toán:**
   - Không cho phép số tiền $\le 0$.
   - Không cho phép thanh toán vượt số tiền còn thiếu.
   - Hỗ trợ thanh toán nhiều lần cho một hóa đơn.
