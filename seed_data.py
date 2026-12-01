import sys
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')
from datetime import datetime, date
from decimal import Decimal
from database import init_db, get_db_cursor, get_db_connection
from models import (
    create_member, get_or_create_bill, create_expense, 
    finalize_bill, create_payment, get_bill_allocations_with_payments,
    create_user
)

def seed():
    print("Initializing database...")
    init_db()

    with get_db_cursor(commit=True) as cursor:
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")
        cursor.execute("TRUNCATE TABLE payments;")
        cursor.execute("TRUNCATE TABLE bill_allocations;")
        cursor.execute("TRUNCATE TABLE expenses;")
        cursor.execute("TRUNCATE TABLE monthly_bills;")
        cursor.execute("TRUNCATE TABLE members;")
        cursor.execute("TRUNCATE TABLE users;")
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")

    print("Creating default manager account (admin / 123456)...")
    create_user("admin", "123456", "Quản lý phòng trọ", email="admin@roomexpenses.local")

    print("Populating members...")
    m1 = create_member("Nguyễn Văn An", "0912345678", "2026-08-01")
    m2 = create_member("Trần Thị Bình", "0987654321", "2026-08-01")
    m3 = create_member("Lê Văn Cường", "0905123456", "2026-09-01")
    m4 = create_member("Phạm Minh Đức", "0933456789", "2026-10-01")

    print("Populating month 2026-08...")
    b1 = get_or_create_bill("2026-08")
    create_expense(b1['bill_id'], 'room', 3000000, note="Tiền phòng tháng 8")
    create_expense(b1['bill_id'], 'electricity', 420000, old_reading=1100, new_reading=1220, unit_price=3500, note="Điện 120 kWh")
    create_expense(b1['bill_id'], 'water', 150000, old_reading=45, new_reading=51, unit_price=25000, note="Nước 6 m3")
    create_expense(b1['bill_id'], 'internet', 100000, note="Cáp quang Viettel")
    create_expense(b1['bill_id'], 'other', 50000, note="Mua bóng đèn mới thay phòng khách")
    finalize_bill(b1['bill_id'])

    # Payments for month 8 (all paid)
    allocs1 = get_bill_allocations_with_payments(b1['bill_id'])
    for a in allocs1:
        create_payment(a['allocation_id'], a['amount_due'], "2026-08-05 10:00:00", "Chuyển khoản thanh toán đủ")

    print("Populating month 2026-09...")
    b2 = get_or_create_bill("2026-09")
    create_expense(b2['bill_id'], 'room', 3000000, note="Tiền phòng tháng 9")
    create_expense(b2['bill_id'], 'electricity', 490000, old_reading=1220, new_reading=1360, unit_price=3500, note="Điện 140 kWh")
    create_expense(b2['bill_id'], 'water', 175000, old_reading=51, new_reading=58, unit_price=25000, note="Nước 7 m3")
    create_expense(b2['bill_id'], 'internet', 100000, note="Cáp quang Viettel")
    create_expense(b2['bill_id'], 'other', 80000, note="Vệ sinh và bảo dưỡng điều hòa")
    finalize_bill(b2['bill_id'])

    # Payments for month 9 (all paid)
    allocs2 = get_bill_allocations_with_payments(b2['bill_id'])
    for a in allocs2:
        create_payment(a['allocation_id'], a['amount_due'], "2026-09-06 14:30:00", "Đã thanh toán qua ngân hàng")

    print("Populating month 2026-10 (Current month)...")
    b3 = get_or_create_bill("2026-10")
    create_expense(b3['bill_id'], 'room', 3000000, note="Tiền phòng tháng 10")
    create_expense(b3['bill_id'], 'electricity', 560000, old_reading=1360, new_reading=1520, unit_price=3500, note="Điện 160 kWh")
    create_expense(b3['bill_id'], 'water', 200000, old_reading=58, new_reading=66, unit_price=25000, note="Nước 8 m3")
    create_expense(b3['bill_id'], 'internet', 100000, note="Cáp quang Viettel")
    finalize_bill(b3['bill_id'])

    # Payments for month 10 (partial & unpaid demo)
    allocs3 = get_bill_allocations_with_payments(b3['bill_id'])
    # An paid full
    create_payment(allocs3[0]['allocation_id'], allocs3[0]['amount_due'], "2026-10-05 09:15:00", "Thanh toán đầy đủ")
    # Bình paid partial (500k)
    create_payment(allocs3[1]['allocation_id'], 500000, "2026-10-06 11:20:00", "Đóng trước 500.000 đ")
    # Cường paid full
    create_payment(allocs3[2]['allocation_id'], allocs3[2]['amount_due'], "2026-10-07 16:45:00", "Thanh toán tiền phòng")
    # Đức unpaid (newly joined, hasn't paid yet)

    print("Populating month 2026-11 (Draft bill)...")
    b4 = get_or_create_bill("2026-11")
    create_expense(b4['bill_id'], 'room', 3000000, note="Tiền phòng tháng 11 dự kiến")
    create_expense(b4['bill_id'], 'internet', 100000, note="Cáp quang Viettel")

    print("Seed data populated successfully!")

if __name__ == "__main__":
    seed()
