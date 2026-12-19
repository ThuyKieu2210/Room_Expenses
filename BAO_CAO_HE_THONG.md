# Báo cáo mô tả hệ thống Room Expenses

**Đề tài:** Quản lý và phân tích chi phí sinh hoạt phòng trọ
**Nền tảng:** Ứng dụng web, viết hoàn toàn bằng Python
**Ngày lập:** 14/12/2026

---

## Mục lục

1. Giới thiệu
2. Công nghệ sử dụng
3. Kiến trúc hệ thống
4. Cơ sở dữ liệu
5. Nghiệp vụ và quy tắc xử lý
6. Thống kê và biểu đồ
7. Tra cứu lịch sử và xuất báo cáo
8. REST API
9. Giao diện người dùng
10. Xác thực và bảo mật
11. Kiểm thử
12. Cài đặt và vận hành
13. Hạn chế và hướng phát triển
14. Kết luận

---

## 1. Giới thiệu

### 1.1. Mục đích

Room Expenses là ứng dụng web giúp người quản lý phòng trọ ghi nhận các khoản chi phí sinh hoạt hằng tháng, chia tiền cho từng thành viên và theo dõi tình trạng đóng tiền. Ứng dụng thay thế việc ghi chép bằng sổ tay hoặc bảng tính rời rạc, giảm thao tác tính toán thủ công và hạn chế sai sót khi chia tiền.

Ngoài việc ghi chép, hệ thống còn phân tích dữ liệu chi phí theo thời gian: chi phí trung bình mỗi tháng, mức dao động, khoản chi chiếm tỷ trọng lớn nhất và mức tăng giảm so với tháng trước. Kết quả được thể hiện bằng số liệu, câu nhận xét tự động và biểu đồ.

### 1.2. Vấn đề cần giải quyết

Trong thực tế, việc quản lý chi phí phòng trọ ở chung thường gặp các vấn đề sau:

- Chi phí tiền phòng, điện, nước và Internet được ghi chép rời rạc, khó tra cứu lại các tháng trước.
- Việc chia tiền dễ sai khi tổng số tiền không chia hết cho số người, dẫn đến lệch vài đồng và tranh cãi.
- Thành viên vào ở hoặc rời phòng giữa chừng làm thay đổi số người phải chia trong tháng.
- Khó theo dõi ai đã đóng đủ, ai mới đóng một phần, ai chưa đóng.
- Khó nhận ra khoản chi chiếm tỷ trọng lớn hoặc tăng bất thường so với các tháng trước.

### 1.3. Đối tượng sử dụng

Người dùng chính là **người quản lý phòng trọ**: người trực tiếp thu tiền, ghi chi phí và theo dõi công nợ của các thành viên. Người quản lý có thể là chủ trọ hoặc một thành viên được cả phòng tin tưởng giao việc thu chi.

Các thành viên khác trong phòng không đăng nhập vào hệ thống. Họ nhận thông tin qua biên lai in ra hoặc file báo cáo do người quản lý xuất.

### 1.4. Phạm vi hệ thống

**Trong phạm vi phiên bản hiện tại:**

1. Đăng ký, đăng nhập và đổi mật khẩu tài khoản quản lý.
2. Quản lý thành viên, bao gồm ngày vào ở và ngày rời phòng.
3. Quản lý chi phí theo tháng, có hỗ trợ chỉ số công tơ điện, nước.
4. Lập hóa đơn tháng, tính và lưu số tiền mỗi thành viên phải đóng.
5. Theo dõi thanh toán và công nợ, cho phép đóng nhiều lần.
6. Thống kê, phân tích dữ liệu chi phí bằng NumPy và Pandas.
7. Vẽ biểu đồ bằng Matplotlib (ảnh tĩnh) và Plotly (tương tác).
8. Tra cứu lịch sử hóa đơn và xuất báo cáo CSV, Excel.
9. Cung cấp REST API trao đổi dữ liệu dạng JSON.
10. Lưu trữ toàn bộ dữ liệu trong MySQL.

**Ngoài phạm vi:**

- Thanh toán trực tuyến qua ngân hàng hoặc ví điện tử.
- Tự động đọc chỉ số công tơ điện, nước.
- Gửi SMS, email hoặc thông báo đẩy.
- Ứng dụng di động riêng.
- Quản lý nhiều phòng hoặc nhiều tòa nhà, phân quyền nhiều vai trò.
- Dự đoán chi phí bằng mô hình học máy.

---

## 2. Công nghệ sử dụng

Toàn bộ hệ thống, kể cả giao diện, được viết bằng Python. Giao diện được dựng bằng Dash nên không cần viết HTML hay JavaScript riêng.

| Thành phần | Công nghệ | Vai trò |
| --- | --- | --- |
| Ngôn ngữ | Python 3.14 | Viết toàn bộ backend và giao diện |
| Máy chủ web | Flask 3.1 | Phục vụ trang web, REST API, quản lý phiên đăng nhập |
| Giao diện | Dash 4.5, Dash Bootstrap Components 2.0 | Dựng các trang và xử lý tương tác bằng callback Python |
| Biểu đồ tương tác | Plotly 7.1 | Biểu đồ cột, tròn, đường trên trang Tổng quan và Thống kê |
| Biểu đồ ảnh | Matplotlib 3.11 | Sinh ảnh PNG ở máy chủ (chế độ không cần màn hình) |
| Xử lý số liệu | NumPy 2.5, Pandas 3.1 | Tính trung bình, độ lệch chuẩn, gom nhóm theo loại chi phí |
| Cơ sở dữ liệu | MySQL, PyMySQL 1.2 | Lưu trữ dữ liệu, bảng mã utf8mb4 hỗ trợ tiếng Việt |
| Xuất báo cáo | OpenPyXL 3.1, CSV | Xuất file Excel nhiều trang tính và CSV UTF-8 |
| Cấu hình | python-dotenv | Đọc thông số kết nối từ file `.env` |
| Mật khẩu | Werkzeug security | Băm và kiểm tra mật khẩu |
| Giao diện phụ trợ | Bootstrap 5, Bootstrap Icons, CSS tùy biến | Bố cục đáp ứng, biểu tượng, chế độ sáng/tối |
| Kiểm thử | pytest | Bộ kiểm thử tự động |

Lý do lựa chọn chính:

- **Flask** gọn nhẹ, dễ tổ chức thành các Blueprint theo nhóm chức năng.
- **Dash** chạy trực tiếp trên máy chủ Flask, cho phép viết giao diện tương tác chỉ bằng Python.
- **MySQL** với kiểu `DECIMAL` lưu tiền chính xác tuyệt đối, có khóa ngoại để giữ toàn vẹn dữ liệu.
- **NumPy, Pandas** đáp ứng yêu cầu phân tích định lượng của đề tài.

---

## 3. Kiến trúc hệ thống

### 3.1. Tổng quan

Hệ thống chạy trên **một máy chủ Flask duy nhất**. Giao diện Dash và REST API cùng chạy trong một tiến trình, cùng gọi xuống một tầng nghiệp vụ và cùng dùng một cơ sở dữ liệu MySQL.

```text
                ┌──────────────────────────────────┐
                │  Trình duyệt của người quản lý   │
                └──────────────────────────────────┘
       trang và callback Dash │        │ /api/: JSON, ảnh, file xuất
┌─────────────────────────────┼────────┼──────────────────────────────┐
│ Máy chủ Flask (app.py)      ▼        ▼                              │
│  ┌──────────────────────────────┐  ┌──────────────────────────────┐ │
│  │ Giao diện Dash               │  │ REST API (routes/)           │ │
│  │ ui_app.py, ui/ · 10 trang    │  │ 8 Blueprint dưới /api/       │ │
│  │ Callback gọi thẳng models.py │  │ Ảnh biểu đồ PNG, CSV, Excel  │ │
│  └──────────────┬───────────────┘  └───────────────┬──────────────┘ │
│                 ▼                                  ▼                │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │ Tầng nghiệp vụ                                               │   │
│  │ models.py: chia tiền, công nợ, ràng buộc                     │   │
│  │ analytics.py: thống kê NumPy · charts.py: Matplotlib         │   │
│  └──────────────────────────────┬───────────────────────────────┘   │
└─────────────────────────────────┼───────────────────────────────────┘
                                  │ SQL trong transaction
                ┌─────────────────▼────────────────┐
                │ MySQL · room_expenses            │
                │ 7 bảng, qua database.py (PyMySQL)│
                └──────────────────────────────────┘
```

Vì mọi quy tắc chia tiền, công nợ và kiểm tra dữ liệu đều nằm ở tầng nghiệp vụ, giao diện và API luôn cho cùng một kết quả. Thay đổi một quy tắc chỉ cần sửa ở một nơi.

### 3.2. Các lớp của hệ thống

**Lớp giao diện** (`ui_app.py`, thư mục `ui/`)

- `ui_app.py` tạo ứng dụng Dash gắn lên máy chủ Flask và định tuyến trang theo đường dẫn URL.
- `ui/layout.py` dựng bố cục chung: thanh bên điều hướng, thanh trên cùng, bộ chọn tháng toàn cục, nút chuyển chế độ sáng/tối.
- `ui/helpers.py` chứa các hàm dùng chung: định dạng tiền và ngày kiểu Việt Nam, nhãn trạng thái, thẻ số liệu, thông báo nổi.
- `ui/pages/` chứa 9 module trang. Mỗi module gồm hàm `layout()` dựng giao diện và các callback xử lý thao tác người dùng.

**Lớp REST API** (thư mục `routes/`)

Gồm 8 Blueprint: `auth`, `members`, `expenses`, `bills`, `payments`, `statistics`, `exports`, `settings`. Mỗi endpoint nhận và trả JSON, kiểm tra dữ liệu đầu vào rồi gọi hàm nghiệp vụ tương ứng. Giao diện dùng trực tiếp API ở hai chỗ: tải ảnh biểu đồ Matplotlib và tải file xuất CSV/Excel.

**Lớp nghiệp vụ**

- `models.py` (khoảng 740 dòng): toàn bộ quy tắc về thành viên, chi phí, hóa đơn, thuật toán chia tiền, thanh toán, công nợ, cài đặt và tài khoản người dùng.
- `analytics.py`: tính các chỉ số thống kê bằng NumPy, gom nhóm theo loại chi phí bằng Pandas và sinh câu nhận xét.
- `charts.py`: vẽ ba loại biểu đồ bằng Matplotlib và trả về ảnh PNG.

**Lớp dữ liệu**

- `config.py` đọc cấu hình từ file `.env`: máy chủ, cổng, tài khoản MySQL, khóa bí mật, cổng chạy web.
- `database.py` mở kết nối MySQL, cung cấp trình quản lý ngữ cảnh `get_db_cursor` tự động commit khi thành công và rollback khi có lỗi, và hàm `init_db` tạo cơ sở dữ liệu cùng các bảng nếu chưa có.

### 3.3. Cấu trúc thư mục

```text
Room_Expenses/
├── app.py              Khởi tạo Flask, đăng ký API, gắn Dash, kiểm tra đăng nhập
├── ui_app.py           Ứng dụng Dash và định tuyến trang
├── config.py           Đọc cấu hình từ .env
├── database.py         Kết nối MySQL, transaction, tạo bảng
├── models.py           Nghiệp vụ chính
├── analytics.py        Thống kê NumPy, Pandas
├── charts.py           Biểu đồ Matplotlib
├── routes/             8 nhóm REST API
├── ui/                 Bố cục, hàm tiện ích, các trang giao diện
├── static/css/         CSS tùy biến, chế độ sáng/tối
├── tests/              Bộ kiểm thử tự động
├── seed_data.py        Nạp dữ liệu mẫu
├── reset_db.py         Xóa sạch dữ liệu
└── requirements.txt    Danh sách thư viện
```

### 3.4. Luồng xử lý một yêu cầu

Ví dụ khi người quản lý bấm **Chốt hóa đơn** trên trang Hóa đơn:

1. Trình duyệt gửi sự kiện bấm nút tới máy chủ qua cơ chế callback của Dash.
2. Callback trong `ui/pages/bills.py` kiểm tra người dùng đã đăng nhập, rồi gọi hàm `finalize_bill` trong `models.py`.
3. `finalize_bill` kiểm tra trạng thái hóa đơn, danh sách khoản chi, tổng tiền và danh sách thành viên đủ điều kiện.
4. Hàm chia tiền tính số tiền từng người; kết quả được ghi vào bảng `bill_allocations` và trạng thái hóa đơn chuyển sang “đã chốt” trong **cùng một transaction**.
5. Nếu bất kỳ bước nào lỗi, transaction được hoàn tác và giao diện hiện thông báo lỗi tiếng Việt. Nếu thành công, trang được làm mới với bảng phân bổ mới.

### 3.5. Khởi động ứng dụng

Khi chạy `python app.py`, hàm `create_app` lần lượt:

1. Tạo ứng dụng Flask, nạp cấu hình, đặt thời hạn phiên đăng nhập 7 ngày.
2. Gọi `init_db` để tạo cơ sở dữ liệu và các bảng nếu chưa có. Nếu MySQL chưa chạy, ứng dụng ghi cảnh báo thay vì dừng hẳn.
3. Đăng ký 8 Blueprint của REST API.
4. Gắn ứng dụng Dash và khai báo các đường dẫn trang (`/login`, `/dashboard`, `/members`...).
5. Gắn bộ lọc trước mỗi yêu cầu (kiểm tra đăng nhập cho API), bộ xử lý lỗi 404, 500 và header chống lưu bộ nhớ đệm cho API.

---

## 4. Cơ sở dữ liệu

### 4.1. Tổng quan

Cơ sở dữ liệu `room_expenses` dùng MySQL với bộ máy lưu trữ InnoDB và bảng mã `utf8mb4`. Gồm 7 bảng, được tạo tự động khi ứng dụng khởi động. Mọi cột tiền dùng kiểu `DECIMAL(12,2)` để tránh sai số của số thực dấu phẩy động.

### 4.2. Sơ đồ quan hệ

```text
┌───────────┐       ┌────────────────┐       ┌──────────────┐
│  members  │       │ monthly_bills  │──────<│   expenses   │
└─────┬─────┘       └───────┬────────┘       └──────────────┘
      │                     │
      │ 1                   │ 1
      │        n ┌──────────┴───────┐
      └─────────<│ bill_allocations │
               n └────────┬─────────┘
                          │ 1
                          │
                        n ▼
                   ┌──────────────┐
                   │   payments   │
                   └──────────────┘

┌───────────┐   ┌───────────┐
│   users   │   │ settings  │      (hai bảng độc lập)
└───────────┘   └───────────┘
```

Đọc sơ đồ: một hóa đơn tháng có nhiều khoản chi; một hóa đơn được chia cho nhiều thành viên qua bảng phân bổ; mỗi dòng phân bổ có thể có nhiều lần thanh toán.

### 4.3. Chi tiết các bảng

**`members` — thành viên**

| Cột | Kiểu | Ý nghĩa |
| --- | --- | --- |
| `member_id` | INT, khóa chính | Mã thành viên, tự tăng |
| `full_name` | VARCHAR(100) | Họ và tên, bắt buộc |
| `phone` | VARCHAR(20) | Số điện thoại, không bắt buộc |
| `move_in_date` | DATE | Ngày vào ở, bắt buộc |
| `move_out_date` | DATE | Ngày rời phòng, để trống nếu còn ở |
| `created_at` | DATETIME | Thời điểm tạo |

**`monthly_bills` — hóa đơn tháng**

| Cột | Kiểu | Ý nghĩa |
| --- | --- | --- |
| `bill_id` | INT, khóa chính | Mã hóa đơn |
| `billing_month` | DATE, duy nhất | Ngày đầu tháng của hóa đơn; mỗi tháng chỉ có một hóa đơn |
| `total_amount` | DECIMAL(12,2) | Tổng chi phí của tháng |
| `status` | VARCHAR(20) | `draft` (nháp), `finalized` (đã chốt), `cancelled` (đã hủy) |
| `created_at`, `finalized_at` | DATETIME | Thời điểm tạo và thời điểm chốt |

**`expenses` — khoản chi**

| Cột | Kiểu | Ý nghĩa |
| --- | --- | --- |
| `expense_id` | INT, khóa chính | Mã khoản chi |
| `bill_id` | INT, khóa ngoại | Hóa đơn chứa khoản chi; xóa hóa đơn thì xóa theo |
| `category` | VARCHAR(30) | `room`, `electricity`, `water`, `internet`, `other` |
| `amount` | DECIMAL(12,2) | Số tiền |
| `old_reading`, `new_reading` | DECIMAL(12,2) | Chỉ số công tơ cũ và mới; chỉ có giá trị với điện, nước, các loại khác để trống |
| `unit_price` | DECIMAL(12,2) | Đơn giá theo kWh hoặc m³; chỉ có giá trị với điện, nước |
| `note` | VARCHAR(255) | Ghi chú; với loại `other` là tên khoản chi (bắt buộc) |

**`bill_allocations` — phân bổ tiền cho từng thành viên**

| Cột | Kiểu | Ý nghĩa |
| --- | --- | --- |
| `allocation_id` | INT, khóa chính | Mã phân bổ |
| `bill_id` | INT, khóa ngoại | Hóa đơn; xóa hóa đơn thì xóa theo |
| `member_id` | INT, khóa ngoại | Thành viên; **không cho xóa** thành viên đã có phân bổ |
| `amount_due` | DECIMAL(12,2) | Số tiền thành viên phải đóng |

Cặp (`bill_id`, `member_id`) là duy nhất: mỗi thành viên chỉ có một dòng phân bổ trong một hóa đơn.

**`payments` — các lần thanh toán**

| Cột | Kiểu | Ý nghĩa |
| --- | --- | --- |
| `payment_id` | INT, khóa chính | Mã giao dịch |
| `allocation_id` | INT, khóa ngoại | Dòng phân bổ được thanh toán |
| `amount_paid` | DECIMAL(12,2) | Số tiền nộp lần này |
| `payment_date` | DATETIME | Ngày thanh toán |
| `note` | VARCHAR(255) | Ghi chú, ví dụ hình thức chuyển khoản |

**`users` — tài khoản đăng nhập**

| Cột | Kiểu | Ý nghĩa |
| --- | --- | --- |
| `user_id` | INT, khóa chính | Mã tài khoản |
| `username` | VARCHAR(50), duy nhất | Tên đăng nhập |
| `full_name` | VARCHAR(100) | Họ tên người quản lý |
| `email` | VARCHAR(120), duy nhất | Email, không bắt buộc |
| `password_hash` | VARCHAR(255) | Mật khẩu đã băm, không lưu mật khẩu gốc |
| `role` | VARCHAR(20) | Vai trò, mặc định `manager` |
| `is_active` | TINYINT(1) | Tài khoản còn hoạt động hay không |

**`settings` — cấu hình phòng**

Lưu dạng cặp khóa–giá trị (`setting_key`, `setting_value`): tên phòng, địa chỉ, tiền phòng mặc định, đơn giá điện, đơn giá nước, tiền Internet.

### 4.4. Toàn vẹn dữ liệu

- **Xóa hóa đơn** sẽ xóa kèm các khoản chi, dòng phân bổ và thanh toán của nó (`ON DELETE CASCADE`).
- **Xóa thành viên** bị chặn nếu thành viên đã có trong một hóa đơn (`ON DELETE RESTRICT`). Khi đó người quản lý ghi nhận ngày rời phòng thay vì xóa, nhờ vậy lịch sử công nợ được giữ nguyên.
- Mọi thao tác ghi nhiều bảng cùng lúc, như chốt hóa đơn, được thực hiện trong một transaction: hoặc thành công toàn bộ, hoặc không thay đổi gì.

---

## 5. Nghiệp vụ và quy tắc xử lý

### 5.1. Quản lý thành viên

Người quản lý có thể thêm, sửa, tìm kiếm thành viên theo tên hoặc số điện thoại, lọc theo trạng thái “đang ở” hoặc “đã rời”, và ghi nhận ngày rời phòng.

Quy tắc kiểm tra:

- Họ tên và ngày vào ở không được để trống.
- Ngày rời phòng không được trước ngày vào ở.
- Không xóa được thành viên đã có dữ liệu hóa đơn; hệ thống gợi ý cập nhật ngày rời phòng.

**Điều kiện tính phí trong tháng.** Một thành viên được chia tiền trong tháng nếu thời gian ở giao với tháng đó, tức là có ở ít nhất một ngày trong tháng:

```text
ngày vào ở  <= ngày cuối tháng
VÀ (chưa có ngày rời phòng  HOẶC  ngày rời phòng >= ngày đầu tháng)
```

Ví dụ: thành viên vào ở ngày 25/09 vẫn được tính trong hóa đơn tháng 9 (đóng theo 6 ngày ở, xem mục 5.4); thành viên rời phòng ngày 31/08 không còn được tính từ tháng 9.

### 5.2. Quản lý chi phí

Mỗi khoản chi thuộc một hóa đơn tháng. Nếu tháng đó chưa có hóa đơn, hệ thống tự tạo hóa đơn ở trạng thái nháp khi thêm khoản chi đầu tiên.

Có 5 loại chi phí:

| Mã | Tên hiển thị | Thông tin thêm |
| --- | --- | --- |
| `room` | Tiền phòng | — |
| `electricity` | Tiền điện | Chỉ số cũ, chỉ số mới, đơn giá |
| `water` | Tiền nước | Chỉ số cũ, chỉ số mới, đơn giá |
| `internet` | Internet | — |
| `other` | Chi phí khác | Tên khoản chi, ví dụ tiền rác, gửi xe (bắt buộc) |

Form thêm/sửa khoản chi thay đổi theo loại được chọn:

- **Tiền điện, Tiền nước:** hiện ô “Tính theo chỉ số công tơ” gồm chỉ số cũ, chỉ số mới và đơn giá (kWh với điện, m³ với nước). Các loại khác không hiện ô này, và hệ thống không lưu chỉ số công tơ cho chúng.
- **Chi phí khác:** ô ghi chú đổi thành “Đây là khoản chi gì?” và bắt buộc nhập, để biết khoản chi đó là gì khi xem lại.
- **Tiền phòng, Internet:** chỉ có ô ghi chú bổ sung, không bắt buộc.

Với điện và nước, khi người dùng nhập chỉ số cũ, chỉ số mới và đơn giá, giao diện hiện gợi ý số tiền theo công thức:

```text
Số tiền gợi ý = (chỉ số mới − chỉ số cũ) × đơn giá
Ví dụ: (1220 − 1100) kWh × 3.500 đ = 420.000 đ
```

Quy tắc kiểm tra:

- Loại chi phí phải thuộc 5 loại trên.
- Số tiền không được âm; cho phép 0 đ.
- Chỉ số mới phải lớn hơn hoặc bằng chỉ số cũ.
- Với “Chi phí khác”, phải ghi rõ đây là khoản chi gì.
- Chỉ thêm, sửa, xóa được khoản chi khi hóa đơn còn ở trạng thái nháp.

Sau mỗi lần thêm, sửa hoặc xóa khoản chi, tổng tiền của hóa đơn được tính lại tự động.

### 5.3. Vòng đời hóa đơn

Hóa đơn tháng có ba trạng thái:

```text
            thêm khoản chi đầu tiên
                     │
                     ▼
              ┌─────────────┐      chốt hóa đơn      ┌─────────────┐
              │  Nháp       │ ─────────────────────> │  Đã chốt    │
              │  (draft)    │ <───────────────────── │ (finalized) │
              └──────┬──────┘       mở khóa          └─────────────┘
                     │ hủy
                     ▼
              ┌─────────────┐
              │  Đã hủy     │
              │ (cancelled) │
              └─────────────┘
```

| Trạng thái | Được phép | Không được phép |
| --- | --- | --- |
| Nháp | Thêm, sửa, xóa khoản chi; xem trước bảng chia tiền | — |
| Đã chốt | Ghi nhận thanh toán; mở khóa về nháp; in biên lai | Sửa khoản chi |
| Đã hủy | Xem lại lịch sử | Thêm khoản chi, chốt lại |

**Điều kiện để chốt hóa đơn:**

1. Hóa đơn chưa được chốt và chưa bị hủy.
2. Có ít nhất một khoản chi.
3. Tổng tiền lớn hơn 0.
4. Có ít nhất một thành viên đủ điều kiện tính phí trong tháng.

Khi chốt, hệ thống xóa bảng phân bổ cũ (nếu có), tính lại phân bổ theo danh sách thành viên hiện tại, ghi thời điểm chốt và chuyển trạng thái, tất cả trong một transaction.

**Số tiền hiển thị khi còn nháp.** Với hóa đơn nháp, bảng phân bổ đã lưu chỉ là bản xem trước và có thể đã cũ, ví dụ khi khoản chi hoặc ngày vào ở, ngày rời phòng thay đổi sau lần bấm “Tính & Xem trước”. Vì vậy trang hóa đơn và trang thanh toán luôn tính lại số tiền phải đóng theo dữ liệu hiện tại để hiển thị. Hóa đơn đã chốt thì luôn hiện đúng số tiền đã lưu lúc chốt.

**Mở khóa** đưa hóa đơn đã chốt về nháp để điều chỉnh. Hệ thống báo cho người dùng biết hóa đơn đã có bao nhiêu giao dịch thanh toán và tổng số tiền đã thu, để cân nhắc trước khi sửa.

### 5.4. Thuật toán chia tiền theo số ngày ở

Tổng tiền hóa đơn được chia cho các thành viên đủ điều kiện theo **số ngày ở thực tế trong tháng**. Người ở đủ tháng đóng phần đầy đủ; người vào ở hoặc rời phòng giữa tháng chỉ đóng phần tương ứng với số ngày đã ở. Nếu mọi người cùng ở đủ tháng, kết quả giống hệt chia đều.

**Số ngày ở** của một thành viên trong tháng được tính cả ngày vào và ngày rời:

```text
bắt đầu = max(ngày đầu tháng, ngày vào ở)
kết thúc = min(ngày cuối tháng, ngày rời phòng — nếu chưa rời thì lấy ngày cuối tháng)
số ngày ở = kết thúc − bắt đầu + 1
```

Vì tiền Việt Nam không có đơn vị lẻ dưới 1 đồng, hệ thống làm tròn theo phương pháp **phần dư lớn nhất**:

```text
1. Làm tròn tổng tiền về số nguyên đồng:            T
2. Tổng số ngày ở của mọi thành viên:               D
3. Phần nguyên của mỗi người (d_i ngày):            base_i = (T × d_i) // D
4. Số đồng còn dư:                                  T − Σ base_i
5. Cộng 1 đồng lần lượt cho người có phần lẻ (T × d_i) % D lớn nhất;
   phần lẻ bằng nhau thì ưu tiên mã thành viên nhỏ hơn.
6. Kiểm tra: tổng các phần chia phải bằng đúng T.
```

**Ví dụ 1 — có người rời phòng giữa tháng:** tháng 9/2026 (30 ngày), tổng 3.000.000 đ. A và B ở cả tháng, C rời phòng ngày 05/09. Tổng số ngày ở D = 30 + 30 + 5 = 65.

| Thành viên (theo mã) | Số ngày ở | Phần nguyên | Cộng dư | Phải đóng |
| --- | --- | --- | --- | --- |
| A | 30 | 1.384.615 đ | +1 đ | 1.384.616 đ |
| B | 30 | 1.384.615 đ | 0 đ | 1.384.615 đ |
| C | 5 | 230.769 đ | 0 đ | 230.769 đ |
| **Tổng** | **65** | | | **3.000.000 đ** |

A và B có phần lẻ bằng nhau và lớn hơn của C, nên đồng dư thuộc về A vì có mã nhỏ hơn.

**Ví dụ 2 — mọi người ở đủ tháng:** hóa đơn 1.000.001 đ, 3 người ở cả tháng. Kết quả giống chia đều: 333.334 đ, 333.334 đ và 333.333 đ.

Cách làm này bảo đảm ba điều: tổng các phần luôn khớp tuyệt đối với tổng hóa đơn, mỗi người đóng đúng theo thời gian ở (sai khác không quá 1 đồng), và kết quả luôn giống nhau mỗi lần tính lại.

Hóa đơn đã chốt trước khi đổi sang cách chia này giữ nguyên số tiền đã lưu; chỉ khi mở khóa và chốt lại thì hóa đơn mới được tính theo số ngày ở. Hóa đơn còn nháp thì hiện ngay số tiền theo số ngày ở (xem mục 5.3), kể cả khi trước đó đã lưu bản xem trước theo cách chia đều.

### 5.5. Thanh toán và công nợ

Sau khi hóa đơn được chốt, người quản lý ghi nhận từng lần thành viên đóng tiền. Một thành viên có thể đóng nhiều lần cho cùng một tháng.

Quy tắc kiểm tra:

- Số tiền nộp phải lớn hơn 0.
- Số tiền nộp không được vượt số tiền còn thiếu của thành viên đó.
- Ngày thanh toán không được để trống.

Với mỗi thành viên trong hóa đơn, hệ thống tính:

```text
Đã đóng   = tổng các lần thanh toán
Còn thiếu = Phải đóng − Đã đóng
```

và xếp trạng thái:

| Trạng thái | Điều kiện |
| --- | --- |
| Chưa đóng | Đã đóng = 0 |
| Thanh toán một phần | 0 < Đã đóng < Phải đóng |
| Đã thanh toán đủ | Đã đóng = Phải đóng |

Giao dịch ghi sai có thể hủy; khi đó số tiền còn thiếu và trạng thái được tính lại tự động.

### 5.6. Cài đặt phòng trọ

Trang cài đặt lưu thông tin chung của phòng: tên phòng trọ, địa chỉ, và các định mức mặc định gồm tiền phòng cố định mỗi tháng, đơn giá điện (đ/kWh), đơn giá nước (đ/m³) và tiền Internet mỗi tháng. Các giá trị này giúp nhập liệu hằng tháng nhanh hơn.

---

## 6. Thống kê và biểu đồ

### 6.1. Nguồn dữ liệu

Thống kê **chỉ tính trên các hóa đơn đã chốt**, vì hóa đơn nháp còn có thể thay đổi. Người dùng chọn kỳ phân tích theo năm hoặc theo khoảng tháng.

### 6.2. Các chỉ số

| Chỉ số | Cách tính | Thư viện |
| --- | --- | --- |
| Tổng chi phí trong kỳ | Tổng tiền các hóa đơn đã chốt | NumPy `sum` |
| Bình quân mỗi tháng | Trung bình tổng tiền các tháng | NumPy `mean` |
| Độ lệch chuẩn | Mức dao động của chi phí giữa các tháng | NumPy `std` |
| Tháng chi cao nhất | Giá trị lớn nhất | NumPy `max` |
| Bình quân mỗi người | Trung bình số tiền phải đóng trên các dòng phân bổ | NumPy `mean` |
| Mức tăng so với tháng trước | (tháng gần nhất − tháng liền trước) ÷ tháng liền trước × 100% | Python |
| Cơ cấu theo loại chi phí | Tổng và tỷ lệ % của từng loại, sắp giảm dần | Pandas `groupby` |

Nếu Pandas không nạp được (ví dụ bị chính sách bảo mật của hệ điều hành chặn), hệ thống tự chuyển sang cách gom nhóm bằng Python thuần và vẫn cho cùng kết quả.

### 6.3. Nhận xét tự động

Từ các chỉ số trên, hệ thống sinh các câu nhận xét bằng tiếng Việt, ví dụ:

- “Khoản chi chiếm tỷ trọng lớn nhất là Tiền phòng với … (…% tổng chi phí).”
- “Tháng có chi phí cao nhất là …, thấp nhất là ….”
- “So với tháng liền trước, chi phí tháng gần nhất tăng …% (… đ).”
- “Chi phí bình quân mỗi tháng trong kỳ là …, mức dao động chuẩn là ….”

Khi chưa có hóa đơn nào được chốt, hệ thống thông báo chưa có dữ liệu thay vì báo lỗi.

### 6.4. Biểu đồ

Hệ thống có hai bộ biểu đồ cho cùng một dữ liệu:

| Biểu đồ | Plotly (tương tác, trên trang) | Matplotlib (ảnh PNG từ máy chủ) |
| --- | --- | --- |
| Cột theo tháng | Có | `/api/charts/monthly.png` |
| Tròn cơ cấu chi phí | Có | `/api/charts/structure.png` |
| Đường xu hướng | Có | `/api/charts/trend.png` |

Biểu đồ Plotly cho phép rê chuột xem giá trị. Ảnh Matplotlib dùng định dạng tiền rút gọn trên trục (ví dụ “3,7 tr đ”), có màu riêng cho từng loại chi phí, và hiển thị thông báo “Chưa có dữ liệu” khi kỳ được chọn trống.

---

## 7. Tra cứu lịch sử và xuất báo cáo

Trang Lịch sử cho phép lọc hóa đơn theo khoảng tháng (từ tháng, đến tháng) và trạng thái (nháp, đã chốt, đã hủy), sau đó xem chi tiết từng hóa đơn.

Từ kết quả lọc, người quản lý xuất báo cáo theo hai định dạng:

| Định dạng | Nội dung | Ghi chú |
| --- | --- | --- |
| CSV | Danh sách khoản chi: tháng, trạng thái hóa đơn, loại, số tiền, chỉ số cũ/mới, đơn giá, ghi chú, thời điểm tạo | Mã hóa UTF-8 có BOM để Excel đọc đúng tiếng Việt |
| Excel (XLSX) | Trang tính **“Khoản chi”** và trang tính **“Phân bổ & Thanh toán”** | Độ rộng cột tự điều chỉnh theo nội dung |

Bộ lọc khoảng tháng trên giao diện được truyền thẳng vào đường dẫn xuất file, nên file tải về khớp với dữ liệu đang xem.

Ngoài ra, trang Hóa đơn có nút **In biên lai** dùng chức năng in của trình duyệt; các nút thao tác được ẩn khi in.

---

## 8. REST API

### 8.1. Quy ước chung

- Mọi endpoint nằm dưới tiền tố `/api/`, nhận và trả JSON.
- Phản hồi có dạng thống nhất: `success` (đúng/sai), `message` (thông báo tiếng Việt), `data` (dữ liệu) và `errors` (lỗi theo từng trường khi dữ liệu không hợp lệ).
- Mọi endpoint, trừ nhóm `/api/auth/`, yêu cầu đã đăng nhập.
- Phản hồi API luôn kèm header chống lưu bộ nhớ đệm để dữ liệu hiển thị luôn mới.

| Mã trạng thái | Ý nghĩa |
| --- | --- |
| 200 | Thành công |
| 201 | Tạo mới thành công |
| 400 | Dữ liệu không hợp lệ hoặc vi phạm quy tắc nghiệp vụ |
| 401 | Chưa đăng nhập hoặc sai thông tin đăng nhập |
| 404 | Không tìm thấy đối tượng hoặc endpoint |
| 409 | Trùng dữ liệu (ví dụ tên đăng nhập đã tồn tại) |
| 500 | Lỗi máy chủ |

### 8.2. Danh sách endpoint

| Nhóm | Phương thức và đường dẫn | Chức năng |
| --- | --- | --- |
| Tài khoản | `POST /api/auth/register` | Đăng ký |
| | `POST /api/auth/login` | Đăng nhập, tạo phiên |
| | `POST /api/auth/logout` | Đăng xuất |
| | `GET /api/auth/me` | Thông tin người đang đăng nhập |
| | `POST /api/auth/change-password` | Đổi mật khẩu |
| Thành viên | `GET /api/members` | Danh sách, lọc trạng thái, tìm kiếm |
| | `GET /api/members/<id>` | Chi tiết một thành viên |
| | `POST /api/members` | Thêm |
| | `PUT /api/members/<id>` | Sửa |
| | `POST /api/members/<id>/move-out` | Ghi nhận rời phòng |
| | `DELETE /api/members/<id>` | Xóa (khi chưa có hóa đơn) |
| Chi phí | `GET /api/expenses?month=YYYY-MM` | Khoản chi theo tháng |
| | `POST /api/expenses` | Thêm |
| | `PUT /api/expenses/<id>` | Sửa |
| | `DELETE /api/expenses/<id>` | Xóa |
| Hóa đơn | `GET /api/bills` | Danh sách hoặc hóa đơn theo tháng |
| | `GET /api/bills/<id>` | Chi tiết hóa đơn |
| | `POST /api/bills` | Tạo hóa đơn tháng |
| | `POST /api/bills/<id>/calculate` | Tính và lưu phân bổ |
| | `POST /api/bills/<id>/finalize` | Chốt |
| | `POST /api/bills/<id>/unlock` | Mở khóa |
| | `POST /api/bills/<id>/cancel` | Hủy |
| | `GET /api/bills/<id>/allocations` | Phân bổ kèm thanh toán |
| Thanh toán | `GET /api/payments` | Danh sách giao dịch |
| | `POST /api/payments` | Ghi nhận thanh toán |
| | `DELETE /api/payments/<id>` | Hủy giao dịch |
| Thống kê | `GET /api/statistics` | Chỉ số và nhận xét |
| | `GET /api/charts/monthly.png` · `structure.png` · `trend.png` | Ảnh biểu đồ |
| Xuất file | `GET /api/export/csv` · `/api/export/excel` | Tải báo cáo |
| Cài đặt | `GET`, `PUT /api/settings` | Đọc và lưu cấu hình |

Tổng cộng 34 endpoint thuộc 8 nhóm.

---

## 9. Giao diện người dùng

### 9.1. Bố cục chung

Mọi trang chức năng dùng chung một bố cục:

- **Thanh bên trái** gồm 8 mục điều hướng có biểu tượng; mục đang mở được tô sáng.
- **Thanh trên cùng** gồm bộ chọn tháng toàn cục, tên người đang đăng nhập và nút chuyển chế độ sáng/tối. Lựa chọn giao diện được lưu trong trình duyệt cho lần mở sau.
- **Vùng nội dung** hiển thị trang đang chọn.
- **Thông báo nổi** (toast) ở góc màn hình báo kết quả mỗi thao tác bằng tiếng Việt.

Bộ chọn tháng toàn cục giúp người quản lý chọn tháng một lần và xem dữ liệu tháng đó trên các trang Tổng quan, Chi phí, Hóa đơn, Thanh toán và Lịch sử. Người chưa đăng nhập luôn được chuyển về trang đăng nhập; trang đăng nhập và đăng ký không hiện thanh bên.

### 9.2. Các trang

**Đăng nhập, Đăng ký** (`/login`, `/register`). Form nhập tên đăng nhập hoặc email và mật khẩu. Trang đăng ký kiểm tra độ dài tên đăng nhập, độ dài mật khẩu và định dạng email ngay trên form.

**Tổng quan** (`/`). Bốn thẻ số liệu của tháng đang chọn: tổng chi phí, số thành viên tính phí, bình quân mỗi người và số tiền còn phải thu. Bên dưới là biểu đồ cột chi phí các tháng, biểu đồ tròn cơ cấu chi phí và lối tắt “Thêm khoản chi”, “Xem hóa đơn”.

**Thành viên** (`/members`). Bảng thành viên có ô tìm theo tên hoặc số điện thoại, bộ lọc “đang ở trọ” / “đã rời phòng”. Hộp thoại thêm và sửa thành viên; nút ghi nhận ngày rời phòng.

**Chi phí** (`/expenses`). Bảng khoản chi của tháng, lọc theo loại và tìm theo ghi chú. Form thêm/sửa chỉ hiện ô chỉ số cũ, chỉ số mới và đơn giá khi chọn Tiền điện hoặc Tiền nước, kèm dòng gợi ý số tiền tính sẵn. Khi chọn Chi phí khác, form yêu cầu ghi rõ đây là khoản chi gì.

**Hóa đơn & Chia tiền** (`/bills`). Thông tin hóa đơn tháng và trạng thái. Nút “Tính & Xem trước chia tiền” hiện bảng phân bổ trước khi chốt, có cột “Số ngày ở” (ví dụ 5/30) cạnh số tiền phải đóng của từng người. Nút “Chốt hóa đơn” và “Mở khóa hóa đơn” đều có hộp thoại xác nhận. Nút “In biên lai”.

**Thanh toán** (`/payments`). Thẻ tổng hợp đã thu, còn thiếu; bảng công nợ từng thành viên với nhãn trạng thái màu. Lọc theo trạng thái, tìm theo tên. Hộp thoại ghi nhận thanh toán có nút “Nộp đủ số còn thiếu” để điền nhanh.

**Thống kê & Biểu đồ** (`/statistics`). Chọn năm; thẻ chỉ số (tổng chi phí, bình quân tháng, bình quân người, khoản chi lớn nhất, tăng/giảm so với tháng trước); bảng cơ cấu theo loại chi phí; danh sách nhận xét tự động; biểu đồ Plotly và khu vực xem ảnh Matplotlib gốc từ máy chủ.

**Lịch sử & Xuất file** (`/history`). Bộ lọc khoảng tháng và trạng thái, bảng hóa đơn với nút “Xem chi tiết”, hai nút “Xuất CSV” và “Xuất Excel (XLSX)”.

**Cài đặt** (`/settings`). Form thông tin phòng trọ và định mức chi phí mặc định, nút “Lưu cài đặt”.

---

## 10. Xác thực và bảo mật

**Tài khoản.** Tên đăng nhập dài 3–50 ký tự, chỉ gồm chữ, số và các ký tự `_ . -`. Mật khẩu tối thiểu 6 ký tự. Email không bắt buộc nhưng nếu nhập phải đúng định dạng và không trùng.

**Mật khẩu.** Được băm bằng hàm `generate_password_hash` của Werkzeug trước khi lưu và kiểm tra bằng `check_password_hash`. Thông tin trả về cho giao diện và API không bao giờ chứa mật khẩu đã băm.

**Phiên đăng nhập.** Sau khi đăng nhập, mã người dùng, tên và vai trò được lưu trong phiên (session) Flask có ký bằng `SECRET_KEY`. Phiên có hiệu lực 7 ngày.

**Kiểm soát truy cập.**

- Với API: trước mỗi yêu cầu tới `/api/` (trừ `/api/auth/`), máy chủ kiểm tra phiên và tài khoản còn tồn tại; nếu không, trả mã 401 và xóa phiên.
- Với giao diện: bộ định tuyến trang của Dash kiểm tra đăng nhập và chuyển người chưa đăng nhập về `/login`.
- Endpoint không tồn tại dưới `/api/` luôn trả 404 dạng JSON thay vì trang lỗi HTML.

**Truy vấn cơ sở dữ liệu.** Mọi câu SQL dùng tham số truyền riêng (`%s`) thay vì ghép chuỗi, giúp chống tấn công SQL injection.

---

## 11. Kiểm thử

Bộ kiểm thử tự động nằm ở `tests/test_suite.py`, chạy bằng pytest và dùng cơ sở dữ liệu MySQL thật. Lần chạy ngày 14/12/2026 cho kết quả **7/7 nhóm đạt** trong khoảng 6 giây.

| Nhóm | Nội dung kiểm tra | Kết quả |
| --- | --- | --- |
| 1. Thành viên | Thêm hợp lệ; chặn họ tên trống; chặn ngày rời trước ngày vào; sửa; xóa | Đạt |
| 2. Chi phí | Thêm từng loại; chặn số tiền âm; cho phép 0 đ; chặn chỉ số mới nhỏ hơn chỉ số cũ | Đạt |
| 3. Chia tiền | Chia 1 người, 2 người, 3 người với phần dư; tổng khớp tổng hóa đơn | Đạt |
| 4. Thanh toán | Chặn số tiền âm hoặc 0; chặn nộp vượt số còn thiếu; nộp nhiều lần | Đạt |
| 5. Thống kê | Trung bình, độ lệch chuẩn, nhận xét; năm chưa có dữ liệu | Đạt |
| 6. HTTP API | Trả 200, 201, 400, 404 đúng tình huống | Đạt |
| 7. Xác thực | Đăng ký sai (400), đúng (201), trùng (409); xem thông tin, đăng xuất, sai mật khẩu (401), đăng nhập, đổi mật khẩu | Đạt |

Lệnh chạy:

```text
pytest tests/test_suite.py -v
```

---

## 12. Cài đặt và vận hành

### 12.1. Yêu cầu môi trường

- Python 3.14 và pip.
- MySQL Server đang chạy, mặc định ở cổng 3306.
- Trình duyệt web hiện đại (Chrome, Edge, Firefox).

### 12.2. Các bước cài đặt

1. Khai báo thông số trong file `.env` (tham khảo `.env.example`): `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `SECRET_KEY`, `PORT`, `FLASK_DEBUG`.
2. Cài thư viện:

   ```text
   pip install -r requirements.txt
   ```

3. Nạp dữ liệu mẫu (tùy chọn, khuyên dùng khi chạy thử):

   ```text
   python seed_data.py
   ```

   Lệnh này tạo cơ sở dữ liệu, các bảng, một tài khoản quản lý mặc định, 4 thành viên mẫu và hóa đơn các tháng 8–11/2026.

4. Khởi động máy chủ:

   ```text
   python app.py
   ```

5. Mở trình duyệt tại `http://localhost:5000` và đăng nhập.

### 12.3. Công cụ hỗ trợ

| Lệnh | Tác dụng |
| --- | --- |
| `python seed_data.py` | Xóa dữ liệu cũ và nạp dữ liệu mẫu |
| `python reset_db.py` | Xóa sạch dữ liệu để nhập mới hoàn toàn |
| `pytest tests/test_suite.py -v` | Chạy bộ kiểm thử |

Lưu ý: nếu dùng môi trường ảo (virtualenv), cần cài thư viện vào đúng môi trường mà IDE và lệnh chạy đang dùng, tránh lỗi “không tìm thấy module”.

---

## 13. Hạn chế và hướng phát triển

### 13.1. Hạn chế hiện tại

**Về nghiệp vụ**

- Chỉ có một cách chia là chia theo số ngày ở, áp dụng chung cho mọi khoản chi. Chưa tách riêng tiền điện, nước theo mức sử dụng của từng người, và chưa cho chọn cách chia khác cho từng loại chi phí.
- Chỉ quản lý một phòng. Mọi tài khoản đăng nhập đều thấy cùng một bộ dữ liệu, chưa có phân quyền giữa người quản lý và thành viên.
- Mở khóa hóa đơn đã có thanh toán rồi chốt lại có thể làm số tiền phải đóng thay đổi so với số đã thu; hệ thống chỉ cảnh báo, chưa tự đối soát.

**Về bảo mật và vận hành**

- File `.env` (chứa mật khẩu MySQL và `SECRET_KEY`) cùng các file `.pyc` đang được Git theo dõi dù đã khai báo trong `.gitignore`.
- Dữ liệu mẫu tạo sẵn tài khoản quản lý với mật khẩu yếu; cấu hình mặc định bật chế độ debug của Flask và lắng nghe trên mọi địa chỉ mạng. Cần đổi trước khi dùng thật.
- Mỗi truy vấn mở một kết nối MySQL mới, chưa dùng connection pool; đủ cho một phòng nhưng sẽ chậm nếu mở rộng.

**Về tính năng**

- Chưa có thanh toán trực tuyến, nhắc nợ qua email/SMS hay ứng dụng di động.

### 13.2. Hướng phát triển

1. **Chia tiền linh hoạt:** cho chọn cách chia riêng cho từng loại chi phí, hoặc tách tiền điện, nước theo mức dùng của từng người.
2. **Làm sạch cấu hình:** gỡ `.env` và `__pycache__` khỏi Git, đổi `SECRET_KEY` và mật khẩu cơ sở dữ liệu, tắt debug khi triển khai.
3. **Nhiều phòng và phân quyền:** cho phép quản lý nhiều phòng; tài khoản thành viên chỉ xem được công nợ của chính mình.
4. **Nhắc nợ và thanh toán:** gửi nhắc nợ tự động qua email hoặc Zalo; sinh mã QR chuyển khoản theo đúng số tiền còn thiếu.
5. **Triển khai thực tế:** chạy sau máy chủ WSGI (như Gunicorn hoặc Waitress), dùng connection pool và sao lưu cơ sở dữ liệu định kỳ.

---

## 14. Kết luận

Room Expenses đáp ứng đầy đủ các yêu cầu cốt lõi của đề tài: quản lý thành viên, ghi nhận chi phí theo tháng, chia tiền chính xác đến từng đồng, theo dõi thanh toán và công nợ, thống kê bằng NumPy, Pandas và trực quan hóa bằng Matplotlib, Plotly.

Kiến trúc một máy chủ với tầng nghiệp vụ dùng chung giúp giao diện và REST API luôn nhất quán. Thuật toán chia theo số ngày ở với làm tròn phần dư lớn nhất giúp chia tiền công bằng và không lệch đồng nào, và bộ kiểm thử tự động bao phủ 7 nhóm chức năng chính đều đạt.

Hệ thống phù hợp cho một phòng trọ do một người quản lý. Để dùng rộng hơn, các bước ưu tiên là làm sạch cấu hình bảo mật, cho chọn cách chia riêng theo loại chi phí và hỗ trợ nhiều phòng với phân quyền.
