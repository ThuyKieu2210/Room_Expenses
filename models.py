from datetime import datetime, date
import calendar
import re
from decimal import Decimal
# pyrefly: ignore[missing-import]
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db_cursor, get_db_connection
import logging

logger = logging.getLogger(__name__)

# --- Helper Utilities ---

def parse_month_range(month_str):
    """
    Given 'YYYY-MM' or 'YYYY-MM-DD', returns (first_day_date, last_day_date).
    Example: '2026-10' -> (date(2026, 10, 1), date(2026, 10, 31))
    """
    parts = month_str.split("-")
    year = int(parts[0])
    month = int(parts[1])
    first_day = date(year, month, 1)
    last_day_num = calendar.monthrange(year, month)[1]
    last_day = date(year, month, last_day_num)
    return first_day, last_day

def format_currency_vnd(amount):
    """Format Decimal/float to '1.250.000 đ'."""
    if amount is None:
        return "0 đ"
    val = int(round(float(amount)))
    return f"{val:,.0f} đ".replace(",", ".")


# --- Member Operations ---

def get_members(search=None, status=None):
    """
    Get members list with optional search and status filter.
    status: 'active' (đang ở), 'left' (đã rời phòng), or None (all)
    """
    today = date.today()
    query = "SELECT * FROM members WHERE 1=1"
    params = []

    if search:
        query += " AND (full_name LIKE %s OR phone LIKE %s)"
        pattern = f"%{search.strip()}%"
        params.extend([pattern, pattern])

    if status == 'active':
        query += " AND (move_out_date IS NULL OR move_out_date >= %s)"
        params.append(today)
    elif status == 'left':
        query += " AND (move_out_date IS NOT NULL AND move_out_date < %s)"
        params.append(today)

    query += " ORDER BY member_id ASC"

    with get_db_cursor() as cursor:
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()

    for r in rows:
        if r['move_out_date'] and r['move_out_date'] < today:
            r['status_text'] = 'Đã rời phòng'
            r['is_active'] = False
        else:
            r['status_text'] = 'Đang ở'
            r['is_active'] = True
    return rows

def get_member_by_id(member_id):
    with get_db_cursor() as cursor:
        cursor.execute("SELECT * FROM members WHERE member_id = %s", (member_id,))
        return cursor.fetchone()

def create_member(full_name, phone, move_in_date, move_out_date=None):
    if not full_name or not full_name.strip():
        raise ValueError("Họ và tên không được để trống")
    if not move_in_date:
        raise ValueError("Ngày vào ở không được để trống")
    
    if isinstance(move_in_date, str):
        move_in = datetime.strptime(move_in_date, "%Y-%m-%d").date()
    else:
        move_in = move_in_date

    move_out = None
    if move_out_date:
        if isinstance(move_out_date, str):
            move_out = datetime.strptime(move_out_date, "%Y-%m-%d").date()
        else:
            move_out = move_out_date
        if move_out < move_in:
            raise ValueError("Ngày rời phòng không được trước ngày vào ở")

    with get_db_cursor(commit=True) as cursor:
        cursor.execute("""
            INSERT INTO members (full_name, phone, move_in_date, move_out_date, created_at)
            VALUES (%s, %s, %s, %s, NOW())
        """, (full_name.strip(), phone.strip() if phone else None, move_in, move_out))
        return cursor.lastrowid

def update_member(member_id, full_name, phone, move_in_date, move_out_date=None):
    member = get_member_by_id(member_id)
    if not member:
        raise KeyError(f"Không tìm thấy thành viên với ID {member_id}")

    if not full_name or not full_name.strip():
        raise ValueError("Họ và tên không được để trống")
    if not move_in_date:
        raise ValueError("Ngày vào ở không được để trống")

    if isinstance(move_in_date, str):
        move_in = datetime.strptime(move_in_date, "%Y-%m-%d").date()
    else:
        move_in = move_in_date

    move_out = None
    if move_out_date:
        if isinstance(move_out_date, str):
            move_out = datetime.strptime(move_out_date, "%Y-%m-%d").date()
        else:
            move_out = move_out_date
        if move_out < move_in:
            raise ValueError("Ngày rời phòng không được trước ngày vào ở")

    with get_db_cursor(commit=True) as cursor:
        cursor.execute("""
            UPDATE members 
            SET full_name = %s, phone = %s, move_in_date = %s, move_out_date = %s
            WHERE member_id = %s
        """, (full_name.strip(), phone.strip() if phone else None, move_in, move_out, member_id))
    return True

def record_member_move_out(member_id, move_out_date):
    """Mark a member as having moved out on a specified date."""
    member = get_member_by_id(member_id)
    if not member:
        raise KeyError(f"Không tìm thấy thành viên với ID {member_id}")
    
    if isinstance(move_out_date, str):
        move_out = datetime.strptime(move_out_date, "%Y-%m-%d").date()
    else:
        move_out = move_out_date
        
    if move_out < member['move_in_date']:
        raise ValueError("Ngày rời phòng không được trước ngày vào ở")

    with get_db_cursor(commit=True) as cursor:
        cursor.execute("UPDATE members SET move_out_date = %s WHERE member_id = %s", (move_out, member_id))
    return True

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


# --- Monthly Bills Operations ---

def get_or_create_bill(month_str):
    """
    Fetch existing monthly bill or create a draft bill.
    month_str: 'YYYY-MM' or 'YYYY-MM-01'
    """
    first_day, _ = parse_month_range(month_str)
    with get_db_cursor() as cursor:
        cursor.execute("SELECT * FROM monthly_bills WHERE billing_month = %s", (first_day,))
        bill = cursor.fetchone()
        if bill:
            return bill

    # Create new draft bill
    with get_db_cursor(commit=True) as cursor:
        cursor.execute("""
            INSERT INTO monthly_bills (billing_month, total_amount, status, created_at)
            VALUES (%s, 0.00, 'draft', NOW())
        """, (first_day,))
        bill_id = cursor.lastrowid
        cursor.execute("SELECT * FROM monthly_bills WHERE bill_id = %s", (bill_id,))
        return cursor.fetchone()

def get_bill_by_id(bill_id):
    with get_db_cursor() as cursor:
        cursor.execute("SELECT * FROM monthly_bills WHERE bill_id = %s", (bill_id,))
        return cursor.fetchone()

def get_bill_by_month(month_str):
    first_day, _ = parse_month_range(month_str)
    with get_db_cursor() as cursor:
        cursor.execute("SELECT * FROM monthly_bills WHERE billing_month = %s", (first_day,))
        return cursor.fetchone()

def list_bills(from_month=None, to_month=None, status=None):
    query = "SELECT * FROM monthly_bills WHERE 1=1"
    params = []
    if from_month:
        first_day, _ = parse_month_range(from_month)
        query += " AND billing_month >= %s"
        params.append(first_day)
    if to_month:
        first_day, _ = parse_month_range(to_month)
        query += " AND billing_month <= %s"
        params.append(first_day)
    if status:
        query += " AND status = %s"
        params.append(status)
    query += " ORDER BY billing_month DESC"

    with get_db_cursor() as cursor:
        cursor.execute(query, tuple(params))
        bills = cursor.fetchall()

    for b in bills:
        # compute summary stats for each bill
        b['month_str'] = b['billing_month'].strftime("%Y-%m")
        b['month_display'] = b['billing_month'].strftime("%m/%Y")
    return bills

def update_bill_total(bill_id):
    """Recalculate total_amount of a bill from its expenses."""
    with get_db_cursor(commit=True) as cursor:
        cursor.execute("SELECT COALESCE(SUM(amount), 0.00) AS total FROM expenses WHERE bill_id = %s", (bill_id,))
        total = cursor.fetchone()['total']
        cursor.execute("UPDATE monthly_bills SET total_amount = %s WHERE bill_id = %s", (total, bill_id))
    return total


# --- Expense Operations ---

VALID_CATEGORIES = {
    'room': 'Tiền phòng',
    'electricity': 'Tiền điện',
    'water': 'Tiền nước',
    'internet': 'Internet',
    'other': 'Chi phí khác'
}

def get_expenses_by_bill(bill_id):
    with get_db_cursor() as cursor:
        cursor.execute("SELECT * FROM expenses WHERE bill_id = %s ORDER BY expense_id ASC", (bill_id,))
        rows = cursor.fetchall()
        for r in rows:
            r['category_name'] = VALID_CATEGORIES.get(r['category'], r['category'])
        return rows

def get_expenses_by_month(month_str, category=None):
    first_day, _ = parse_month_range(month_str)
    query = """
        SELECT e.*, b.billing_month, b.status AS bill_status
        FROM expenses e
        JOIN monthly_bills b ON e.bill_id = b.bill_id
        WHERE b.billing_month = %s
    """
    params = [first_day]
    if category:
        query += " AND e.category = %s"
        params.append(category)
    query += " ORDER BY e.expense_id ASC"

    with get_db_cursor() as cursor:
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        for r in rows:
            r['category_name'] = VALID_CATEGORIES.get(r['category'], r['category'])
        return rows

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

def update_expense(expense_id, category, amount, old_reading=None, new_reading=None, unit_price=None, note=None):
    with get_db_cursor() as cursor:
        cursor.execute("SELECT * FROM expenses WHERE expense_id = %s", (expense_id,))
        expense = cursor.fetchone()
    if not expense:
        raise KeyError(f"Không tìm thấy khoản chi ID {expense_id}")

    bill = get_bill_by_id(expense['bill_id'])
    if bill['status'] == 'finalized':
        raise ValueError("Không thể sửa khoản chi thuộc hóa đơn đã chốt. Vui lòng mở khóa hóa đơn trước.")
    if bill['status'] == 'cancelled':
        raise ValueError("Không thể sửa khoản chi thuộc hóa đơn đã hủy.")

    if category not in VALID_CATEGORIES:
        raise ValueError(f"Loại chi phí không hợp lệ: {category}")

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
            UPDATE expenses
            SET category = %s, amount = %s, old_reading = %s, new_reading = %s, unit_price = %s, note = %s
            WHERE expense_id = %s
        """, (category, amount_dec, old_r, new_r, u_price, note.strip() if note else None, expense_id))

    update_bill_total(expense['bill_id'])
    return True

def delete_expense(expense_id):
    with get_db_cursor() as cursor:
        cursor.execute("SELECT * FROM expenses WHERE expense_id = %s", (expense_id,))
        expense = cursor.fetchone()
    if not expense:
        raise KeyError(f"Không tìm thấy khoản chi ID {expense_id}")

    bill = get_bill_by_id(expense['bill_id'])
    if bill['status'] == 'finalized':
        raise ValueError("Không thể xóa khoản chi thuộc hóa đơn đã chốt. Vui lòng mở khóa hóa đơn trước.")

    with get_db_cursor(commit=True) as cursor:
        cursor.execute("DELETE FROM expenses WHERE expense_id = %s", (expense_id,))

    update_bill_total(expense['bill_id'])
    return True


# --- Splitting Algorithm & Bill Allocations ---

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

def preview_or_calculate_bill(bill_id, save=False):
    """
    Calculate allocation preview. If save=True (only when draft), updates bill_allocations table.
    """
    bill = get_bill_by_id(bill_id)
    if not bill:
        raise KeyError(f"Không tìm thấy hóa đơn ID {bill_id}")

    month_str = bill['billing_month'].strftime("%Y-%m")
    eligible_members = get_eligible_members_for_month(month_str)
    if not eligible_members:
        raise ValueError(f"Không có thành viên đủ điều kiện ở trong tháng {bill['billing_month'].strftime('%m/%Y')}")

    total = update_bill_total(bill_id)
    allocations = calculate_equal_split(total, eligible_members)

    if save and bill['status'] == 'draft':
        with get_db_cursor(commit=True) as cursor:
            # Upsert allocations
            for alloc in allocations:
                cursor.execute("""
                    INSERT INTO bill_allocations (bill_id, member_id, amount_due)
                    VALUES (%s, %s, %s)
                    ON DUPLICATE KEY UPDATE amount_due = VALUES(amount_due)
                """, (bill_id, alloc['member_id'], alloc['amount_due']))

    return {
        "bill": bill,
        "eligible_members_count": len(eligible_members),
        "total_amount": total,
        "allocations": allocations
    }

def finalize_bill(bill_id):
    """
    Finalize bill (SRS 2.1 & 4.4):
    - Lock bill, set status = 'finalized', finalized_at = NOW()
    - Lock and persist allocations
    - Cannot modify expenses after finalized
    """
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

def unlock_bill(bill_id):
    """
    Allows controlled unlocking of a finalized bill back to draft.
    Warns if payments have already been made against it.
    """
    bill = get_bill_by_id(bill_id)
    if not bill:
        raise KeyError(f"Không tìm thấy hóa đơn ID {bill_id}")
    if bill['status'] != 'finalized':
        raise ValueError("Chỉ có thể mở khóa hóa đơn đang ở trạng thái Đã chốt")

    # Check payments
    with get_db_cursor() as cursor:
        cursor.execute("""
            SELECT COUNT(*) AS cnt, COALESCE(SUM(p.amount_paid), 0) AS total_paid
            FROM payments p
            JOIN bill_allocations a ON p.allocation_id = a.allocation_id
            WHERE a.bill_id = %s
        """, (bill_id,))
        payment_info = cursor.fetchone()

    with get_db_cursor(commit=True) as cursor:
        cursor.execute("UPDATE monthly_bills SET status = 'draft', finalized_at = NULL WHERE bill_id = %s", (bill_id,))

    return {
        "success": True,
        "payment_count": payment_info['cnt'],
        "total_paid": payment_info['total_paid']
    }

def cancel_bill(bill_id):
    bill = get_bill_by_id(bill_id)
    if not bill:
        raise KeyError(f"Không tìm thấy hóa đơn ID {bill_id}")

    with get_db_cursor(commit=True) as cursor:
        cursor.execute("UPDATE monthly_bills SET status = 'cancelled' WHERE bill_id = %s", (bill_id,))
    return True

def get_bill_allocations_with_payments(bill_id):
    """
    Get allocations for a bill along with payments and debt status.
    """
    bill = get_bill_by_id(bill_id)
    if not bill:
        return []

    # If bill is draft and no allocations saved yet, compute preview
    with get_db_cursor() as cursor:
        cursor.execute("""
            SELECT 
                a.allocation_id,
                a.bill_id,
                a.member_id,
                a.amount_due,
                m.full_name,
                m.phone,
                COALESCE(SUM(p.amount_paid), 0.00) AS amount_paid
            FROM bill_allocations a
            JOIN members m ON a.member_id = m.member_id
            LEFT JOIN payments p ON a.allocation_id = p.allocation_id
            WHERE a.bill_id = %s
            GROUP BY a.allocation_id, a.bill_id, a.member_id, a.amount_due, m.full_name, m.phone
            ORDER BY a.member_id ASC
        """, (bill_id,))
        rows = cursor.fetchall()

    if not rows and bill['status'] == 'draft':
        # Provide calculated preview
        try:
            preview = preview_or_calculate_bill(bill_id, save=False)
            rows = []
            for item in preview['allocations']:
                rows.append({
                    "allocation_id": None,
                    "bill_id": bill_id,
                    "member_id": item['member_id'],
                    "amount_due": item['amount_due'],
                    "full_name": item['full_name'],
                    "phone": item['phone'],
                    "amount_paid": Decimal("0.00")
                })
        except Exception:
            return []

    for r in rows:
        amount_due = r['amount_due']
        amount_paid = r['amount_paid']
        remaining = amount_due - amount_paid
        r['amount_remaining'] = remaining

        if amount_paid == 0:
            r['payment_status'] = 'unpaid'
            r['payment_status_text'] = 'Chưa thanh toán'
        elif amount_paid < amount_due:
            r['payment_status'] = 'partial'
            r['payment_status_text'] = 'Thanh toán một phần'
        else:
            r['payment_status'] = 'paid'
            r['payment_status_text'] = 'Đã thanh toán'

    return rows


# --- Payment Operations ---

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

def list_payments(month_str=None, member_id=None, status=None):
    query = """
        SELECT 
            p.payment_id,
            p.allocation_id,
            p.amount_paid,
            p.payment_date,
            p.note,
            a.amount_due,
            m.member_id,
            m.full_name,
            m.phone,
            b.bill_id,
            b.billing_month,
            b.status AS bill_status
        FROM payments p
        JOIN bill_allocations a ON p.allocation_id = a.allocation_id
        JOIN members m ON a.member_id = m.member_id
        JOIN monthly_bills b ON a.bill_id = b.bill_id
        WHERE 1=1
    """
    params = []
    if month_str:
        first_day, _ = parse_month_range(month_str)
        query += " AND b.billing_month = %s"
        params.append(first_day)
    if member_id:
        query += " AND m.member_id = %s"
        params.append(member_id)

    query += " ORDER BY p.payment_date DESC, p.payment_id DESC"

    with get_db_cursor() as cursor:
        cursor.execute(query, tuple(params))
        return cursor.fetchall()

def delete_payment(payment_id):
    with get_db_cursor(commit=True) as cursor:
        cursor.execute("DELETE FROM payments WHERE payment_id = %s", (payment_id,))
    return True


# --- Settings Operations ---

def get_all_settings():
    with get_db_cursor() as cursor:
        cursor.execute("SELECT setting_key, setting_value FROM settings")
        rows = cursor.fetchall()
        return {r['setting_key']: r['setting_value'] for r in rows}

def update_setting(key, value):
    with get_db_cursor(commit=True) as cursor:
        cursor.execute("""
            INSERT INTO settings (setting_key, setting_value)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE setting_value = VALUES(setting_value)
        """, (key, str(value)))
    return True


# --- User & Authentication Operations ---

USERNAME_PATTERN = re.compile(r"^[a-zA-Z0-9_.-]{3,50}$")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _sanitize_user(user_row):
    """Strip password_hash and normalize user fields for safe consumption."""
    if not user_row:
        return None
    return {
        "user_id": user_row["user_id"],
        "username": user_row["username"],
        "full_name": user_row["full_name"],
        "email": user_row.get("email"),
        "role": user_row.get("role", "manager"),
        "is_active": bool(user_row.get("is_active", 1)),
        "created_at": user_row.get("created_at"),
    }


def get_user_by_id(user_id):
    with get_db_cursor() as cursor:
        cursor.execute("SELECT * FROM users WHERE user_id = %s", (user_id,))
        return _sanitize_user(cursor.fetchone())


def get_user_by_username(username):
    if not username:
        return None
    with get_db_cursor() as cursor:
        cursor.execute("SELECT * FROM users WHERE username = %s", (username.strip().lower(),))
        return _sanitize_user(cursor.fetchone())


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


def change_user_password(user_id, current_password, new_password):
    """Verify current password and update to a new hashed password."""
    if not new_password or len(new_password) < 6:
        raise ValueError("Mật khẩu mới phải có ít nhất 6 ký tự")

    with get_db_cursor() as cursor:
        cursor.execute("SELECT * FROM users WHERE user_id = %s", (user_id,))
        row = cursor.fetchone()

    if not row:
        raise KeyError("Không tìm thấy tài khoản người dùng")
    if not check_password_hash(row["password_hash"], current_password or ""):
        raise ValueError("Mật khẩu hiện tại không chính xác")

    new_hash = generate_password_hash(new_password)
    with get_db_cursor(commit=True) as cursor:
        cursor.execute("UPDATE users SET password_hash = %s WHERE user_id = %s", (new_hash, user_id))
    return True
