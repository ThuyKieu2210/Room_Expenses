import pymysql
from pymysql.cursors import DictCursor
from contextlib import contextmanager
from config import Config
import logging

logger = logging.getLogger(__name__)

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

def init_db():
    """Initialize database and tables according to SRS specification."""
    # Step 1: Ensure database exists
    conn = get_db_connection(database=False)
    try:
        with conn.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{Config.DB_NAME}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        conn.commit()
    finally:
        conn.close()

    # Step 2: Create required tables
    with get_db_cursor(commit=True) as cursor:
        # Table 1: members
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS members (
            member_id INT AUTO_INCREMENT PRIMARY KEY,
            full_name VARCHAR(100) NOT NULL,
            phone VARCHAR(20) NULL,
            move_in_date DATE NOT NULL,
            move_out_date DATE NULL,
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        """)

        # Table 2: monthly_bills
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS monthly_bills (
            bill_id INT AUTO_INCREMENT PRIMARY KEY,
            billing_month DATE NOT NULL UNIQUE,
            total_amount DECIMAL(12,2) NOT NULL DEFAULT 0.00,
            status VARCHAR(20) NOT NULL DEFAULT 'draft',
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            finalized_at DATETIME NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        """)

        # Table 3: expenses
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            expense_id INT AUTO_INCREMENT PRIMARY KEY,
            bill_id INT NOT NULL,
            category VARCHAR(30) NOT NULL,
            amount DECIMAL(12,2) NOT NULL DEFAULT 0.00,
            old_reading DECIMAL(12,2) NULL,
            new_reading DECIMAL(12,2) NULL,
            unit_price DECIMAL(12,2) NULL,
            note VARCHAR(255) NULL,
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (bill_id) REFERENCES monthly_bills(bill_id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        """)

        # Table 4: bill_allocations
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS bill_allocations (
            allocation_id INT AUTO_INCREMENT PRIMARY KEY,
            bill_id INT NOT NULL,
            member_id INT NOT NULL,
            amount_due DECIMAL(12,2) NOT NULL,
            UNIQUE KEY unique_bill_member (bill_id, member_id),
            FOREIGN KEY (bill_id) REFERENCES monthly_bills(bill_id) ON DELETE CASCADE,
            FOREIGN KEY (member_id) REFERENCES members(member_id) ON DELETE RESTRICT
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        """)

        # Table 5: payments
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS payments (
            payment_id INT AUTO_INCREMENT PRIMARY KEY,
            allocation_id INT NOT NULL,
            amount_paid DECIMAL(12,2) NOT NULL,
            payment_date DATETIME NOT NULL,
            note VARCHAR(255) NULL,
            FOREIGN KEY (allocation_id) REFERENCES bill_allocations(allocation_id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        """)

        # Table 6: settings (for UI-08 Settings)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            setting_key VARCHAR(50) PRIMARY KEY,
            setting_value TEXT NOT NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        """)

        # Table 7: users (Authentication)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(50) NOT NULL UNIQUE,
            full_name VARCHAR(100) NOT NULL,
            email VARCHAR(120) NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            role VARCHAR(20) NOT NULL DEFAULT 'manager',
            is_active TINYINT(1) NOT NULL DEFAULT 1,
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        """)

        # Insert default settings if empty
        default_settings = [
            ("room_name", "Phòng 302 - Nhà trọ Bình Minh"),
            ("room_address", "123 Đường Cầu Giấy, Quận Cầu Giấy, Hà Nội"),
            ("default_room_rent", "3000000"),
            ("default_electricity_price", "3500"),
            ("default_water_price", "25000"),
            ("default_internet_fee", "100000"),
            ("split_method", "equal"),
            ("currency", "VND"),
            ("date_format", "dd/MM/yyyy")
        ]
        for key, val in default_settings:
            cursor.execute("INSERT IGNORE INTO settings (setting_key, setting_value) VALUES (%s, %s)", (key, val))

    logger.info("Database and tables initialized successfully.")
