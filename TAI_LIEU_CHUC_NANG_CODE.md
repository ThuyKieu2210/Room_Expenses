# Tài Liệu Tổng Hợp Chức Năng & Giải Thích Chi Tiết Mã Nguồn

> **Dự án:** Hệ thống Quản lý và Phân tích Chi phí Sinh hoạt Phòng trọ  
> **Công nghệ:** Python 3.14, Flask REST API, Dash + Dash Bootstrap Components + Plotly (Frontend thuần Python), MySQL (`PyMySQL`), NumPy, Pandas, Matplotlib, OpenPyXL.

---

## Mục Lục

1. [Kiến trúc & Kết nối Cơ sở dữ liệu (Transaction & DDL)](#1-kiến-trúc--kết-nối-cơ-sở-dữ-liệu)
2. [Đăng ký, Đăng nhập, Đổi mật khẩu & Bảo vệ Phiên làm việc](#2-đăng-ký-đăng-nhập-đổi-mật-khẩu--bảo-vệ-phiên-làm-việc)
3. [Quản lý Thành viên & Điều kiện Tính phí theo Tháng](#3-quản-lý-thành-viên--điều-kiện-tính-phí-theo-tháng)
4. [Quản lý Chi phí Sinh hoạt & Gợi ý Tính tiền Điện/Nước](#4-quản-lý-chi-phí-sinh-hoạt--gợi-ý-tính-tiền-điệnnước)
5. [Hóa đơn Tháng, Thuật toán Chia đều Dồn số dư & Chốt/Mở khóa](#5-hóa-đơn-tháng-thuật-toán-chia-đều-dồn-số-dư--chốtmở-khóa)
6. [Theo dõi Thanh toán & Công nợ Nhiều lần](#6-theo-dõi-thanh-toán--công-nợ-nhiều-lần)
7. [Thống kê Định lượng bằng NumPy & Pandas](#7-thống-kê-định-lượng-bằng-numpy--pandas)
8. [Vẽ Biểu đồ Cột, Tròn, Đường bằng Matplotlib](#8-vẽ-biểu-đồ-cột-tròn-đường-bằng-matplotlib)
9. [Tra cứu Lịch sử & Xuất Báo cáo CSV / Excel](#9-tra-cứu-lịch-sử--xuất-báo-cáo-csv--excel)
10. [Điều hướng Giao diện Dash thuần Python, Cài đặt & Dark/Light Mode](#10-điều-hướng-giao-diện-dash-thuần-python-cài-đặt--darklight-mode)

---

## 1. Kiến trúc & Kết nối Cơ sở dữ liệu

### Mô tả chức năng
- Quản lý kết nối MySQL bằng `PyMySQL` với `DictCursor` (kết quả truy vấn trả về dạng `dict` theo tên cột, dễ đọc và chuyển JSON).
- Cung cấp Context Manager `get_db_cursor(commit=...)` để tự động `commit` khi thành công, tự động `rollback` khi có lỗi và luôn đóng kết nối an toàn.
- Tự động khởi tạo cơ sở dữ liệu `room_expenses` cùng 7 bảng (`members`, `monthly_bills`, `expenses`, `bill_allocations`, `payments`, `settings`, `users`) thông qua hàm `init_db()`.

### Đoạn code tiêu biểu — [database.py](file:///d:/Room_Expenses/database.py#L9-L36)
```python
def get_db_connection(database=True):
    """Establish a direct connection to MySQL database."""
    return pymysql.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME if database else None,
        charset='utf8mb4',
        cursorclass=DictCursor,
        autocommit=False
    )

@contextmanager
def get_db_cursor(commit=False):
    """Context manager for database cursor with automatic rollback/commit."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            yield cursor
        if commit:
            conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error(f"Database error: {e}")
        raise
    finally:
        conn.close()
```

### Giải thích chi tiết
- `autocommit=False` giúp các thao tác ghi dữ liệu chỉ thực sự lưu xuống MySQL khi `conn.commit()` được gọi; nếu có bất kỳ ngoại lệ nào xảy ra ở giữa quá trình, `conn.rollback()` sẽ hoàn tác toàn bộ thay đổi để giữ dữ liệu nhất quán.
- `charset='utf8mb4'` đảm bảo lưu trữ đầy đủ tiếng Việt có dấu và ký tự đặc biệt.
- Khi gọi `init_db()`, kết nối bước đầu truyền `database=False` để thực hiện `CREATE DATABASE IF NOT EXISTS` trước khi tạo từng bảng bằng khóa ngoại (`FOREIGN KEY`) và kiểu `DECIMAL(12,2)` cho toàn bộ cột tiền tệ.

---

## 2. Đăng ký, Đăng nhập, Đổi mật khẩu & Bảo vệ Phiên làm việc

### Mô tả chức năng
- **Đăng ký (`create_user`):** Kiểm tra hợp lệ `username` (3–50 ký tự theo regex `^[a-zA-Z0-9_.-]{3,50}$`), `full_name` không rỗng, `password` tối thiểu 6 ký tự, `email` hợp lệ (nếu có); kiểm tra trùng `username`/`email` (trả lỗi xung đột `409 Conflict`); băm mật khẩu bằng `generate_password_hash`.
- **Đăng nhập (`authenticate_user`):** Hỗ trợ đăng nhập bằng **tên đăng nhập hoặc email**, đối chiếu mật khẩu qua `check_password_hash`, lưu thông tin vào Flask `session` (cookie phía máy chủ).
- **Bảo vệ API & UI:** Chặn toàn bộ endpoint `/api/*` (trừ `/api/auth/*`) khi chưa đăng nhập (`401 Unauthorized`), đồng thời ẩn Sidebar/Navbar và chuyển hướng về màn hình `/login` trên Dash UI.
- **Đổi mật khẩu (`change_user_password`):** Kiểm tra mật khẩu hiện tại trước khi băm và cập nhật mật khẩu mới.

### Đoạn code xử lý nghiệp vụ — [models.py](file:///d:/Room_Expenses/models.py#L732-L819)
```python
USERNAME_PATTERN = re.compile(r"^[a-zA-Z0-9_.-]{3,50}$")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def create_user(username, password, full_name, email=None, role="manager"):
    """Register a new user account with hashed password and field validation."""
    uname = (username or "").strip().lower()
    fname = (full_name or "").strip()
    mail = (email or "").strip().lower() or None

    if not uname:
        raise ValueError("Tên đăng nhập không được để trống")
    if not USERNAME_PATTERN.match(uname):
        raise ValueError("Tên đăng nhập phải từ 3–50 ký tự, chỉ gồm chữ, số và ký tự _, ., -")
    if not fname:
        raise ValueError("Họ và tên không được để trống")
    if not password or len(password) < 6:
        raise ValueError("Mật khẩu phải có ít nhất 6 ký tự")
    if mail and not EMAIL_PATTERN.match(mail):
        raise ValueError("Địa chỉ email không hợp lệ")

    with get_db_cursor() as cursor:
        cursor.execute("SELECT user_id FROM users WHERE username = %s", (uname,))
        if cursor.fetchone():
            raise FileExistsError("Tên đăng nhập đã tồn tại")
        if mail:
            cursor.execute("SELECT user_id FROM users WHERE email = %s", (mail,))
            if cursor.fetchone():
                raise FileExistsError("Email này đã được đăng ký")

    pw_hash = generate_password_hash(password)
    with get_db_cursor(commit=True) as cursor:
        cursor.execute("""
            INSERT INTO users (username, full_name, email, password_hash, role, is_active, created_at)
            VALUES (%s, %s, %s, %s, %s, 1, NOW())
        """, (uname, fname, mail, pw_hash, role))
        user_id = cursor.lastrowid

    return get_user_by_id(user_id)


def authenticate_user(identifier, password):
    """Verify username/email and password; return sanitized user dict or None."""
    ident = (identifier or "").strip().lower()
    if not ident or not password:
        return None

    with get_db_cursor() as cursor:
        cursor.execute(
            "SELECT * FROM users WHERE username = %s OR email = %s LIMIT 1",
            (ident, ident),
        )
        row = cursor.fetchone()

    if not row or not row.get("is_active", 1):
        return None
    if not check_password_hash(row["password_hash"], password):
        return None
    return _sanitize_user(row)
```

### Đoạn code bảo vệ API trước mọi request — [app.py](file:///d:/Room_Expenses/app.py#L54-L72)
```python
    @app.before_request
    def guard_api_404_and_auth():
        if request.path.startswith('/api/'):
            api_prefixes = (
                'auth.', 'members.', 'expenses.', 'bills.', 'payments.',
                'statistics.', 'exports.', 'settings.'
            )
            if not request.endpoint or not request.endpoint.startswith(api_prefixes):
                return jsonify({
                    "success": False,
                    "message": "Endpoint không tồn tại (404 Not Found)"
                }), 404
            if not request.path.startswith('/api/auth/'):
                user_id = session.get('user_id')
                if not user_id or not get_user_by_id(user_id):
                    session.clear()
                    return jsonify({
                        "success": False,
                        "message": "Vui lòng đăng nhập để tiếp tục"
                    }), 401
```

### Giải thích chi tiết
- Mật khẩu **không bao giờ được lưu dạng văn bản thô (plaintext)** mà được băm qua `werkzeug.security.generate_password_hash`. Khi trả thông tin người dùng ra API/UI, hàm `_sanitize_user` loại bỏ trường `password_hash`.
- Hàm `guard_api_404_and_auth` chạy tự động trước mọi HTTP request:
  1. Nếu URL `/api/...` không khớp endpoint hợp lệ nào, trả về JSON `404` thay vì trang HTML.
  2. Nếu URL không nằm trong `/api/auth/` mà `session['user_id']` rỗng hoặc không tồn tại trong DB, hệ thống xóa session và trả `401 Unauthorized`.
- Ở giao diện Dash ([ui/pages/auth.py](file:///d:/Room_Expenses/ui/pages/auth.py#L184-L263) và [ui_app.py](file:///d:/Room_Expenses/ui_app.py#L43-L109)), mọi callback hiển thị và thao tác dữ liệu đều kiểm tra `is_authenticated()`.

---

## 3. Quản lý Thành viên & Điều kiện Tính phí theo Tháng

### Mô tả chức năng
- Thêm, sửa, tìm kiếm (theo tên hoặc số điện thoại), lọc trạng thái (`Đang ở` / `Đã rời phòng`), ghi nhận ngày rời phòng và xóa an toàn.
- **Bảo toàn lịch sử:** Không cho phép xóa vật lý thành viên đã từng có phân bổ hóa đơn (`bill_allocations`), buộc người dùng dùng chức năng cập nhật `move_out_date`.
- **Xác định thành viên đủ điều kiện chia tiền trong tháng:** Chỉ những thành viên có khoảng thời gian lưu trú giao với tháng lập hóa đơn mới được tính phí.

### Đoạn code tiêu biểu — [models.py](file:///d:/Room_Expenses/models.py#L155-L181)
```python
def delete_member(member_id):
    """Check if member has allocations or payments before allowing deletion."""
    with get_db_cursor() as cursor:
        cursor.execute("SELECT COUNT(*) AS cnt FROM bill_allocations WHERE member_id = %s", (member_id,))
        if cursor.fetchone()['cnt'] > 0:
            raise ValueError("Không thể xóa thành viên đã có dữ liệu hóa đơn hoặc phân bổ chi phí. Bạn có thể cập nhật Ngày rời phòng.")
        
    with get_db_cursor(commit=True) as cursor:
        cursor.execute("DELETE FROM members WHERE member_id = %s", (member_id,))
    return True

def get_eligible_members_for_month(month_str):
    """
    Get members eligible for cost sharing in the given month.
    Rule (SRS 2.4): member stays within the billing month:
    move_in_date <= month_end AND (move_out_date IS NULL OR move_out_date >= month_start)
    Order by member_id ASC.
    """
    first_day, last_day = parse_month_range(month_str)
    with get_db_cursor() as cursor:
        cursor.execute("""
            SELECT * FROM members
            WHERE move_in_date <= %s
              AND (move_out_date IS NULL OR move_out_date >= %s)
            ORDER BY member_id ASC
        """, (last_day, first_day))
        return cursor.fetchall()
```

### Giải thích chi tiết
- `parse_month_range(month_str)` chuyển chuỗi `'2026-10'` thành cặp `(date(2026, 10, 1), date(2026, 10, 31))`.
- Điều kiện giao khoảng thời gian: thành viên vào trước hoặc trong tháng (`move_in_date <= last_day`) **và** chưa rời phòng hoặc rời phòng từ đầu tháng trở đi (`move_out_date IS NULL OR move_out_date >= first_day`).
- Sắp xếp `ORDER BY member_id ASC` để phục vụ quy tắc chia phần dư làm tròn ở chức năng chia tiền.

---

## 4. Quản lý Chi phí Sinh hoạt & Gợi ý Tính tiền Điện/Nước

### Mô tả chức năng
- Quản lý 5 loại chi phí chuẩn (`room`: Tiền phòng, `electricity`: Tiền điện, `water`: Tiền nước, `internet`: Internet, `other`: Chi phí khác).
- Kiểm tra ràng buộc: Không cho phép số tiền âm, chỉ số công tơ mới phải $\ge$ chỉ số cũ, không được thêm/sửa/xóa khoản chi nếu hóa đơn của tháng đó đã ở trạng thái `finalized` (Đã chốt) hoặc `cancelled` (Đã hủy).
- Tự động tính lại `total_amount` của bảng `monthly_bills` mỗi khi thêm/sửa/xóa khoản chi.
- Trên giao diện Dash, khi nhập đủ chỉ số cũ, chỉ số mới và đơn giá, hệ thống hiển thị hộp gợi ý `(chỉ số mới - chỉ số cũ) × đơn giá` để bấm **Áp dụng**.

### Đoạn code Backend — [models.py](file:///d:/Room_Expenses/models.py#L293-L328)
```python
def create_expense(bill_id, category, amount, old_reading=None, new_reading=None, unit_price=None, note=None):
    bill = get_bill_by_id(bill_id)
    if not bill:
        raise KeyError(f"Không tìm thấy hóa đơn ID {bill_id}")
    if bill['status'] == 'finalized':
        raise ValueError("Không thể thêm khoản chi vào hóa đơn đã chốt. Vui lòng mở khóa hóa đơn trước nếu cần sửa đổi.")
    if bill['status'] == 'cancelled':
        raise ValueError("Không thể thêm khoản chi vào hóa đơn đã hủy.")

    if category not in VALID_CATEGORIES:
        raise ValueError(f"Loại chi phí không hợp lệ: {category}. Các loại hợp lệ: {', '.join(VALID_CATEGORIES.keys())}")

    try:
        amount_dec = Decimal(str(amount))
    except Exception:
        raise ValueError("Số tiền không hợp lệ")

    if amount_dec < 0:
        raise ValueError("Số tiền không được âm")

    old_r = Decimal(str(old_reading)) if old_reading is not None and old_reading != "" else None
    new_r = Decimal(str(new_reading)) if new_reading is not None and new_reading != "" else None
    u_price = Decimal(str(unit_price)) if unit_price is not None and unit_price != "" else None

    if old_r is not None and new_r is not None and new_r < old_r:
        raise ValueError("Chỉ số mới phải lớn hơn hoặc bằng chỉ số cũ")

    with get_db_cursor(commit=True) as cursor:
        cursor.execute("""
            INSERT INTO expenses (bill_id, category, amount, old_reading, new_reading, unit_price, note, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
        """, (bill_id, category, amount_dec, old_r, new_r, u_price, note.strip() if note else None))
        expense_id = cursor.lastrowid

    update_bill_total(bill_id)
    return expense_id
```

### Đoạn code gợi ý tính tiền công tơ trên giao diện — [ui/pages/expenses.py](file:///d:/Room_Expenses/ui/pages/expenses.py#L256-L286)
```python
    @dash_app.callback(
        Output("exp-proposal-box", "children"),
        Output("exp-proposed-store", "data"),
        Output("exp-reading-err", "children"),
        Input("exp-old-reading", "value"),
        Input("exp-new-reading", "value"),
        Input("exp-unit-price", "value"),
    )
    def compute_reading_suggestion(old_r, new_r, unit_p):
        if old_r is None or new_r is None or old_r == "" or new_r == "":
            return None, None, ""
        try:
            o = float(old_r)
            n = float(new_r)
            if n < o:
                return None, None, "Chỉ số mới phải >= chỉ số cũ"
            if unit_p is not None and unit_p != "" and float(unit_p) > 0:
                u = float(unit_p)
                diff = n - o
                proposed = int(round(diff * u))
                box = dbc.Alert(
                    className="py-2 px-3 mb-0 d-flex align-items-center justify-content-between",
                    color="info",
                    children=[
                        html.Span(["Gợi ý: ", html.Strong(f"{diff:g}"), " × ", html.Strong(format_currency(u)), " = ", html.Strong(format_currency(proposed))], className="small"),
                        dbc.Button("Áp dụng", id="btn-apply-proposed-exp", size="sm", color="primary", n_clicks=0),
                    ],
                )
                return box, proposed, ""
            return None, None, ""
        except Exception:
            return None, None, ""
```

### Giải thích chi tiết
- Sử dụng `Decimal(str(...))` thay cho `float` ở tầng Backend để tránh sai số dấu phẩy động khi lưu vào cột `DECIMAL(12,2)`.
- Hàm `update_bill_total(bill_id)` tính `SUM(amount)` trực tiếp từ bảng `expenses` nên tổng tiền trên hóa đơn luôn đồng bộ với từng khoản chi.

---

## 5. Hóa đơn Tháng, Thuật toán Chia đều Dồn số dư & Chốt/Mở khóa

### Mô tả chức năng
- **Chia đều chính xác 100% (`calculate_equal_split`):** Chia tổng chi phí cho $N$ thành viên đủ điều kiện. Nếu chia không hết, phần dư `remainder = total_int % N` được phân bổ mỗi người `+1 đ` lần lượt theo thứ tự `member_id` tăng dần. Ví dụ: `1.000.000 đ` chia `3` người $\rightarrow$ `333.334 đ`, `333.333 đ`, `333.333 đ` (tổng bằng đúng `1.000.000 đ`).
- **Chốt hóa đơn (`finalize_bill`):** Thực hiện trong **một transaction thủ công** (`conn.commit()` / `conn.rollback()`) để xóa phân bổ nháp cũ, ghi cố định `bill_allocations` và đổi `status = 'finalized'`, `finalized_at = NOW()`.
- **Mở khóa có kiểm soát (`unlock_bill`):** Chuyển hóa đơn từ `finalized` về `draft` đồng thời trả về số giao dịch/số tiền đã thanh toán trước đó để cảnh báo.

### Đoạn code tiêu biểu — [models.py](file:///d:/Room_Expenses/models.py#L391-L513)
```python
def calculate_equal_split(total_amount, eligible_members):
    """
    SRS 2.3 & 4.4 Rounding & Splitting Rule:
    - total_amount divided equally among N eligible members.
    - base = floor(total_amount / N)
    - remainder = total_amount - (base * N)
    - Distribute +1 to the first 'remainder' members sorted by member_id ASC.
    - Sum of allocations == total_amount EXACTLY.
    """
    n = len(eligible_members)
    if n == 0:
        raise ValueError("Không có thành viên đủ điều kiện để chia tiền trong tháng này")

    # Work with integer VND
    total_int = int(round(float(total_amount)))
    base = total_int // n
    remainder = total_int % n

    # Sort members by member_id ascending
    sorted_members = sorted(eligible_members, key=lambda m: m['member_id'])
    allocations = []
    running_sum = 0

    for idx, member in enumerate(sorted_members):
        amount = base + 1 if idx < remainder else base
        running_sum += amount
        allocations.append({
            "member_id": member['member_id'],
            "full_name": member['full_name'],
            "phone": member.get('phone', ''),
            "amount_due": Decimal(str(amount))
        })

    assert running_sum == total_int, f"Allocation sum {running_sum} != total {total_int}"
    return allocations
```

```python
def finalize_bill(bill_id):
    bill = get_bill_by_id(bill_id)
    if not bill:
        raise KeyError(f"Không tìm thấy hóa đơn ID {bill_id}")
    if bill['status'] == 'finalized':
        raise ValueError("Hóa đơn này đã được chốt trước đó")
    if bill['status'] == 'cancelled':
        raise ValueError("Không thể chốt hóa đơn đã hủy")

    expenses = get_expenses_by_bill(bill_id)
    if not expenses:
        raise ValueError("Hóa đơn chưa có khoản chi nào, không thể chốt")

    total = update_bill_total(bill_id)
    if total <= 0:
        raise ValueError("Tổng chi phí hóa đơn phải lớn hơn 0 để chốt")

    month_str = bill['billing_month'].strftime("%Y-%m")
    eligible_members = get_eligible_members_for_month(month_str)
    if not eligible_members:
        raise ValueError(f"Không có thành viên đủ điều kiện để chốt hóa đơn tháng {bill['billing_month'].strftime('%m/%Y')}")

    allocations = calculate_equal_split(total, eligible_members)

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            # Delete any previous draft allocations for this bill
            cursor.execute("DELETE FROM bill_allocations WHERE bill_id = %s", (bill_id,))
            for alloc in allocations:
                cursor.execute("""
                    INSERT INTO bill_allocations (bill_id, member_id, amount_due)
                    VALUES (%s, %s, %s)
                """, (bill_id, alloc['member_id'], alloc['amount_due']))

            cursor.execute("""
                UPDATE monthly_bills
                SET status = 'finalized', finalized_at = NOW(), total_amount = %s
                WHERE bill_id = %s
            """, (total, bill_id))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

    return get_bill_by_id(bill_id)
```

### Giải thích chi tiết
- Phép chia nguyên `//` và chia lấy dư `%` trên đơn vị đồng (`total_int`) kết hợp `assert running_sum == total_int` đảm bảo không bị thất thoát hoặc dư 1–2 đồng khi cộng lại.
- Việc gói `DELETE` $\rightarrow$ `INSERT` $\rightarrow$ `UPDATE` trong một transaction ở `finalize_bill` đảm bảo không xảy ra tình trạng hóa đơn đã đổi sang `finalized` nhưng thiếu dữ liệu trong `bill_allocations`.

---

## 6. Theo dõi Thanh toán & Công nợ Nhiều lần

### Mô tả chức năng
- Tổng hợp số tiền **Phải đóng** (`amount_due`), **Đã đóng** (`SUM(amount_paid)`), **Còn thiếu** (`amount_due - amount_paid`) cho từng thành viên theo tháng.
- Tự động phân loại 3 trạng thái: `unpaid` (Chưa thanh toán), `partial` (Thanh toán một phần), `paid` (Đã thanh toán).
- Cho phép một thành viên thanh toán nhiều lần, nhưng chặn số tiền $\le 0$ và chặn thanh toán vượt số tiền còn thiếu.

### Đoạn code tiêu biểu — [models.py](file:///d:/Room_Expenses/models.py#L618-L666)
```python
def create_payment(allocation_id, amount_paid, payment_date, note=None):
    """
    Record payment transaction.
    Validation:
    - amount_paid > 0
    - amount_paid <= amount_remaining (cannot overpay in version 1)
    - payment_date required
    """
    with get_db_cursor() as cursor:
        cursor.execute("""
            SELECT a.*, COALESCE(SUM(p.amount_paid), 0.00) AS total_paid
            FROM bill_allocations a
            LEFT JOIN payments p ON a.allocation_id = p.allocation_id
            WHERE a.allocation_id = %s
            GROUP BY a.allocation_id
        """, (allocation_id,))
        alloc = cursor.fetchone()

    if not alloc:
        raise KeyError(f"Không tìm thấy khoản phân bổ ID {allocation_id}")

    try:
        paid_dec = Decimal(str(amount_paid))
    except Exception:
        raise ValueError("Số tiền thanh toán không hợp lệ")

    if paid_dec <= 0:
        raise ValueError("Số tiền thanh toán phải lớn hơn 0")

    remaining = alloc['amount_due'] - alloc['total_paid']
    if paid_dec > remaining:
        raise ValueError(f"Số tiền thanh toán ({format_currency_vnd(paid_dec)}) vượt quá số tiền còn thiếu ({format_currency_vnd(remaining)})")

    if not payment_date:
        raise ValueError("Ngày thanh toán không được để trống")

    if isinstance(payment_date, str):
        p_date = datetime.strptime(payment_date, "%Y-%m-%d") if len(payment_date) == 10 else datetime.strptime(payment_date, "%Y-%m-%d %H:%M:%S")
    else:
        p_date = payment_date

    with get_db_cursor(commit=True) as cursor:
        cursor.execute("""
            INSERT INTO payments (allocation_id, amount_paid, payment_date, note)
            VALUES (%s, %s, %s, %s)
        """, (allocation_id, paid_dec, p_date, note.strip() if note else None))
        payment_id = cursor.lastrowid

    return payment_id
```

### Giải thích chi tiết
- Truy vấn `LEFT JOIN payments` tính tổng số tiền đã nộp trước đó (`total_paid`), từ đó tính chính xác số dư còn thiếu `remaining` ngay tại thời điểm ghi nhận giao dịch.
- Quy tắc `paid_dec <= 0` và `paid_dec > remaining` được kiểm tra cả ở phía Frontend Dash ([ui/pages/payments.py](file:///d:/Room_Expenses/ui/pages/payments.py#L315-L320)) lẫn Backend (`models.py`), đảm bảo dữ liệu công nợ không bao giờ bị âm.

---

## 7. Thống kê Định lượng bằng NumPy & Pandas

### Mô tả chức năng
- Chỉ thống kê trên các hóa đơn có `status = 'finalized'` (hóa đơn Nháp và Đã hủy không đưa vào báo cáo chính thức).
- Dùng **NumPy** tính tổng chi kỳ (`np.sum`), trung bình tháng (`np.mean`), độ lệch chuẩn (`np.std`), giá trị lớn nhất (`np.max`), và trung bình mỗi thành viên.
- Tính tỷ lệ tăng/giảm so với tháng trước (chống lỗi chia cho `0` khi `prev_month == 0`).
- Dùng **Pandas** (`groupby('category')`, kèm fallback dict thuần Python nếu môi trường Windows chặn DLL của Pandas) để tổng hợp tỷ trọng `%` từng danh mục và sinh các nhận xét định lượng (`insights`).

### Đoạn code tiêu biểu — [analytics.py](file:///d:/Room_Expenses/analytics.py#L81-L183)
```python
    # 4. Statistical calculations using NumPy
    monthly_amounts = np.array([float(b['total_amount']) for b in bills_data], dtype=np.float64)
    total_period = float(np.sum(monthly_amounts))
    avg_monthly = float(np.mean(monthly_amounts)) if len(monthly_amounts) > 0 else 0.0
    std_monthly = float(np.std(monthly_amounts)) if len(monthly_amounts) > 0 else 0.0
    max_expense = float(np.max(monthly_amounts)) if len(monthly_amounts) > 0 else 0.0

    alloc_amounts = np.array([float(a['amount_due']) for a in alloc_data], dtype=np.float64)
    avg_member = float(np.mean(alloc_amounts)) if len(alloc_amounts) > 0 else 0.0

    # 5. Month-over-month growth rate (SRS rule: no division by zero if previous month is 0)
    growth_rate = None
    growth_amount = 0.0
    if len(monthly_amounts) >= 2:
        last_month = monthly_amounts[-1]
        prev_month = monthly_amounts[-2]
        growth_amount = float(last_month - prev_month)
        if prev_month > 0:
            growth_rate = round(float((last_month - prev_month) / prev_month * 100), 2)
        else:
            growth_rate = None
```

```python
    # 8. Quantitative Remarks / Insights (SRS Section 4.6 & UI-06)
    insights = []
    if category_summary:
        top_cat = category_summary[0]
        insights.append(f"Khoản chi chiếm tỷ trọng lớn nhất là {top_cat['category_name']} với {top_cat['total_formatted']} ({top_cat['percentage']}% tổng chi phí).")

    if len(monthly_summary) > 0:
        max_m = max(monthly_summary, key=lambda x: x['total_amount'])
        min_m = min(monthly_summary, key=lambda x: x['total_amount'])
        insights.append(f"Tháng có chi phí cao nhất là {max_m['month_display']} ({max_m['total_formatted']}), thấp nhất là {min_m['month_display']} ({min_m['total_formatted']}).")

    if growth_rate is not None:
        direction = "tăng" if growth_rate > 0 else "giảm"
        insights.append(f"So với tháng liền trước, chi phí tháng gần nhất {direction} {abs(growth_rate)}% ({format_currency_vnd(abs(growth_amount))}).")
    elif len(monthly_amounts) >= 2:
        insights.append(f"Chi phí thay đổi {format_currency_vnd(growth_amount)} so với tháng trước.")

    insights.append(f"Chi phí bình quân mỗi tháng trong kỳ là {format_currency_vnd(avg_monthly)}, mức dao động chuẩn (Std Dev) là {format_currency_vnd(std_monthly)}.")
```

### Giải thích chi tiết
- Nếu không có hóa đơn nào đã chốt (`not bills_data`), hàm trả về `has_data: False` và thông báo trạng thái trống, không bao giờ tự bịa số liệu giả.
- Mọi nhận xét đều tính từ số liệu thật (tỷ trọng cao nhất, tháng cao nhất/thấp nhất, phần trăm tăng/giảm, độ lệch chuẩn).

---

## 8. Vẽ Biểu đồ Cột, Tròn, Đường bằng Matplotlib

### Mô tả chức năng
- Sinh 3 loại ảnh biểu đồ PNG trực tiếp từ dữ liệu thực tế trong MySQL bằng Matplotlib chế độ `Agg` (không cần màn hình GUI):
  1. `generate_monthly_bar_chart(year)` $\rightarrow$ `/api/charts/monthly.png` (Biểu đồ cột theo tháng)
  2. `generate_structure_pie_chart(month_str, year)` $\rightarrow$ `/api/charts/structure.png` (Biểu đồ tròn/donut cơ cấu danh mục)
  3. `generate_trend_line_chart(year)` $\rightarrow$ `/api/charts/trend.png` (Biểu đồ đường xu hướng biến động)
- Nếu chưa có dữ liệu, hàm `create_empty_chart()` vẽ ảnh thông báo rõ ràng thay vì biểu đồ rỗng/giả.

### Đoạn code tiêu biểu — [charts.py](file:///d:/Room_Expenses/charts.py#L62-L119) & [routes/statistics.py](file:///d:/Room_Expenses/routes/statistics.py#L29-L37)
```python
def generate_monthly_bar_chart(year=None):
    if not year:
        year = date.today().year

    with get_db_cursor() as cursor:
        cursor.execute("""
            SELECT billing_month, total_amount 
            FROM monthly_bills 
            WHERE status = 'finalized' AND YEAR(billing_month) = %s
            ORDER BY billing_month ASC
        """, (year,))
        rows = cursor.fetchall()

    if not rows:
        return create_empty_chart(f"Chưa có hóa đơn đã chốt trong năm {year}")

    months = [r['billing_month'].strftime('T%m/%Y') for r in rows]
    amounts = [float(r['total_amount']) for r in rows]

    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=120)
    fig.patch.set_facecolor('#ffffff')
    ax.set_facecolor('#ffffff')

    bars = ax.bar(months, amounts, color=PALETTE['primary'], width=0.55, edgecolor='none', zorder=3, alpha=0.9)
    ax.grid(axis='y', linestyle='--', alpha=0.6, color=PALETTE['grid'], zorder=0)
    ax.set_axisbelow(True)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(currency_formatter))

    ax.set_title(f"Tổng Chi Phí Sinh Hoạt Theo Tháng (Năm {year})", fontsize=14, weight='bold', color=PALETTE['text'], pad=16)
    ax.set_ylabel("Chi phí (VNĐ)", fontsize=11, color=PALETTE['muted'], labelpad=10)

    for bar in bars:
        h = bar.get_height()
        if h > 0:
            formatted = f"{h/1_000_000:.2f} tr" if h >= 1_000_000 else f"{int(h):,} đ"
            ax.annotate(formatted,
                        xy=(bar.get_x() + bar.get_width() / 2, h),
                        xytext=(0, 4), textcoords="offset points",
                        ha='center', va='bottom', fontsize=9, weight='bold', color=PALETTE['text'])

    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=120, bbox_inches='tight')
    plt.close(fig)
    buf.seek(0)
    return buf
```

```python
@stats_bp.route('/api/charts/monthly.png', methods=['GET'])
def chart_monthly():
    year = request.args.get('year')
    try:
        y_int = int(year) if year else date.today().year
        buf = generate_monthly_bar_chart(y_int)
        return send_file(buf, mimetype='image/png')
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
```

### Giải thích chi tiết
- Ảnh được render vào vùng nhớ RAM (`io.BytesIO()`) và trả thẳng qua Flask `send_file(..., mimetype='image/png')` mà không cần ghi file tạm ra ổ đĩa.
- Gọi `plt.close(fig)` sau khi lưu vào buffer để giải phóng bộ nhớ Matplotlib khi phục vụ nhiều request liên tiếp.

---

## 9. Tra cứu Lịch sử & Xuất Báo cáo CSV / Excel

### Mô tả chức năng
- Tra cứu danh sách hóa đơn theo khoảng thời gian (`from`, `to`) và trạng thái (`finalized`, `draft`, `cancelled`).
- **Xuất CSV (`/api/export/csv`):** Chèn ký tự UTF-8 BOM (`\ufeff`) ở đầu file để Microsoft Excel mở tiếng Việt không bị lỗi font.
- **Xuất Excel (`/api/export/excel`):** Dùng `openpyxl` tạo workbook gồm 2 sheet được định dạng màu tiêu đề và tự căn độ rộng cột:
  - Sheet 1: `Khoản chi`
  - Sheet 2: `Phân bổ & Thanh toán`

### Đoạn code tiêu biểu — [routes/exports.py](file:///d:/Room_Expenses/routes/exports.py#L53-L82) & [routes/exports.py](file:///d:/Room_Expenses/routes/exports.py#L134-L207)
```python
    output = io.StringIO()
    # Add UTF-8 BOM so Excel opens Vietnamese characters properly
    output.write('\ufeff')
    writer = csv.writer(output)
    writer.writerow([
        "Tháng áp dụng", "Trạng thái hóa đơn", "Loại chi phí", "Số tiền (VNĐ)",
        "Chỉ số cũ", "Chỉ số mới", "Đơn giá", "Ghi chú", "Ngày ghi nhận"
    ])
    ...
    filename = f"chi_phi_phong_tro_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return Response(
        output.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment;filename={filename}"}
    )
```

```python
    wb = Workbook()
    ws_exp = wb.active
    ws_exp.title = "Khoản chi"
    ...
    ws_alloc = wb.create_sheet(title="Phân bổ & Thanh toán")
    ...
    for sheet in [ws_exp, ws_alloc]:
        for col in sheet.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = col[0].column_letter
            sheet.column_dimensions[col_letter].width = max(max_len + 4, 12)

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    filename = f"bao_cao_chi_phi_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    return send_file(
        output,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=filename
    )
```

### Giải thích chi tiết
- Dữ liệu xuất ra lọc theo đúng tham số `from`, `to`, `category` đang hiển thị trên màn hình Lịch sử (`UI-07`).
- Đính kèm `Content-Disposition: attachment` (hoặc `as_attachment=True`) để trình duyệt tự tải file về máy người dùng.

---

## 10. Điều hướng Giao diện Dash thuần Python, Cài đặt & Dark/Light Mode

### Mô tả chức năng
- Toàn bộ giao diện web SPA được viết 100% bằng Python (`dash`, `dash_bootstrap_components`, `plotly`) trong gói [ui/](file:///d:/Room_Expenses/ui/) và gắn trực tiếp lên máy chủ Flask tại `/`.
- Điều hướng mượt giữa 8 màn hình chính + 2 trang xác thực (`/login`, `/register`) không cần tải lại trang.
- Hỗ trợ chuyển đổi chế độ **Sáng / Tối (Light / Dark Mode)** lưu vào `localStorage` của trình duyệt thông qua `dcc.Store(storage_type="local")` và clientside callback.

### Đoạn code tiêu biểu — [ui_app.py](file:///d:/Room_Expenses/ui_app.py#L43-L148)
```python
    @dash_app.callback(
        Output("page-content", "children"),
        Output("app-sidebar", "className", allow_duplicate=True),
        Output("app-sidebar", "style"),
        Output("app-navbar", "style"),
        Output("app-main-wrapper", "className"),
        Output("navbar-user-badge", "children"),
        *nav_outputs,
        Input("url", "pathname"),
        Input("refresh-trigger", "data"),
        prevent_initial_call="initial_duplicate",
    )
    def route_page(pathname, _refresh):
        path = pathname or "/"
        user_id = session.get("user_id")
        user = get_user_by_id(user_id) if user_id else None

        if not user:
            if user_id:
                session.clear()
            page_fn = auth.register_layout if path == "/register" else auth.login_layout
            nav_classes = ["nav-link-custom" for _ in NAV_ITEMS]
            return (
                page_fn(),
                "sidebar",
                {"display": "none"},
                {"display": "none"},
                "main-wrapper auth-mode",
                "",
                *nav_classes,
            )

        route_map = {
            "/": dashboard.layout,
            "/dashboard": dashboard.layout,
            "/login": dashboard.layout,
            "/register": dashboard.layout,
            "/members": members.layout,
            "/expenses": expenses.layout,
            "/bills": bills.layout,
            "/payments": payments.layout,
            "/statistics": statistics.layout,
            "/history": history.layout,
            "/settings": settings.layout,
        }
        page_fn = route_map.get(path, dashboard.layout)
        active_href = "/" if path in ("/", "/dashboard", "/login", "/register") else path
        ...
```

```python
    # Apply theme to document.documentElement via clientside callback
    dash_app.clientside_callback(
        """
        function(theme) {
            const t = theme || 'light';
            document.documentElement.setAttribute('data-theme', t);
            return t === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-stars-fill';
        }
        """,
        Output("theme-icon", "className"),
        Input("theme-store", "data"),
    )
```

### Giải thích chi tiết
- `route_page` lắng nghe cả `url.pathname` lẫn `refresh-trigger`: khi người dùng đăng nhập, đăng ký hoặc đăng xuất thành công, hệ thống chỉ cần cập nhật session và tăng `refresh-trigger`, giao diện sẽ tự động chuyển đổi tức thì giữa màn hình Auth (ẩn Sidebar/Navbar) và Dashboard (hiện đầy đủ Sidebar, Navbar và tên người quản lý).
- Việc đổi theme Sáng/Tối chạy bằng `clientside_callback` trực tiếp trên trình duyệt nên phản hồi tức thì không cần gửi request lên server.
