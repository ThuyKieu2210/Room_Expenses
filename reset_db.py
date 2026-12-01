import sys
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

from database import init_db, get_db_cursor

def reset_db():
    print("Đang khởi tạo cấu trúc bảng...")
    init_db()

    print("Đang xóa toàn bộ dữ liệu (users, members, bills, expenses, payments)...")
    with get_db_cursor(commit=True) as cursor:
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")
        cursor.execute("TRUNCATE TABLE payments;")
        cursor.execute("TRUNCATE TABLE bill_allocations;")
        cursor.execute("TRUNCATE TABLE expenses;")
        cursor.execute("TRUNCATE TABLE monthly_bills;")
        cursor.execute("TRUNCATE TABLE members;")
        cursor.execute("TRUNCATE TABLE users;")
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")

    print("=> ĐÃ XÓA SẠCH HOÀN TOÀN DỮ LIỆU! Cơ sở dữ liệu hiện đã rỗng, bạn có thể tự nhập dữ liệu thực tế trên Web.")

if __name__ == "__main__":
    reset_db()
