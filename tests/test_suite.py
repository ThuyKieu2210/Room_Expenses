import pytest
import os
import sys
from decimal import Decimal
from datetime import date, datetime

# Ensure project root in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app
from database import get_db_cursor
from models import (
    create_member, get_members, update_member, delete_member,
    get_or_create_bill, create_expense, update_expense, delete_expense,
    calculate_equal_split, finalize_bill, unlock_bill,
    create_payment, list_payments, get_bill_allocations_with_payments
)
from analytics import get_statistics_data

@pytest.fixture(scope="session")
def client():
    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

# -------------------------------------------------------------
# NHÓM 1: KIỂM THỬ THÀNH VIÊN (SRS Section 9)
# -------------------------------------------------------------
def test_group1_member_crud():
    # 1. Thêm thành viên hợp lệ
    m_id = create_member("Nguyễn Thử Nghiệm", "0901112233", "2026-01-01")
    assert m_id > 0

    # 2. Bỏ trống họ tên -> ValueError
    with pytest.raises(ValueError, match="Họ và tên không được để trống"):
        create_member("", "0901112233", "2026-01-01")

    # 3. Ngày rời phòng trước ngày vào ở -> ValueError
    with pytest.raises(ValueError, match="Ngày rời phòng không được trước ngày vào ở"):
        create_member("Trần Lỗi", "0901112233", "2026-05-10", "2026-05-01")

    # 4. Sửa thành viên hợp lệ
    update_member(m_id, "Nguyễn Thử Nghiệm (Đã Sửa)", "0909998877", "2026-01-01")
    members = get_members(search="Đã Sửa")
    assert len(members) >= 1
    assert members[0]['full_name'] == "Nguyễn Thử Nghiệm (Đã Sửa)"

    # Xóa thành viên thử nghiệm (chưa có hóa đơn)
    delete_member(m_id)

# -------------------------------------------------------------
# NHÓM 2: KIỂM THỬ CHI PHÍ (SRS Section 9)
# -------------------------------------------------------------
def test_group2_expense_rules():
    # Tạo hóa đơn thử nghiệm
    bill = get_or_create_bill("2026-12")
    b_id = bill['bill_id']

    # 1. Thêm chi phí hợp lệ
    e_id = create_expense(b_id, 'room', 2500000, note="Tiền phòng tháng 12")
    assert e_id > 0

    # 2. Nhập số tiền âm -> ValueError
    with pytest.raises(ValueError, match="Số tiền không được âm"):
        create_expense(b_id, 'water', -50000)

    # 3. Nhập số tiền bằng 0 -> Cho phép (ví dụ miễn phí internet)
    e0_id = create_expense(b_id, 'internet', 0, note="Miễn phí internet")
    assert e0_id > 0

    # 4. Nhập chỉ số mới nhỏ hơn chỉ số cũ -> ValueError
    with pytest.raises(ValueError, match="Chỉ số mới phải lớn hơn hoặc bằng chỉ số cũ"):
        create_expense(b_id, 'electricity', 200000, old_reading=150, new_reading=140, unit_price=3500)

    # Dọn dẹp
    delete_expense(e_id)
    delete_expense(e0_id)

# -------------------------------------------------------------
# NHÓM 3: KIỂM THỬ CHIA TIỀN (SRS Section 9)
# -------------------------------------------------------------
def test_group3_splitting_algorithm():
    # 1. Một thành viên: nhận đủ 100%
    m1 = [{'member_id': 10, 'full_name': 'A'}]
    alloc1 = calculate_equal_split(1000000, m1)
    assert len(alloc1) == 1
    assert alloc1[0]['amount_due'] == Decimal("1000000")

    # 2. Hai thành viên: chia đôi
    m2 = [{'member_id': 10, 'full_name': 'A'}, {'member_id': 20, 'full_name': 'B'}]
    alloc2 = calculate_equal_split(1000000, m2)
    assert alloc2[0]['amount_due'] == Decimal("500000")
    assert alloc2[1]['amount_due'] == Decimal("500000")

    # 3. Ba thành viên với số tiền không chia hết: ví dụ 1.000.000đ chia 3
    # Quy tắc: remainder = 1.000.000 % 3 = 1 -> thành viên có id nhỏ nhất nhận 333.334đ, 2 người sau 333.333đ
    m3 = [
        {'member_id': 3, 'full_name': 'C'},
        {'member_id': 1, 'full_name': 'A'},
        {'member_id': 2, 'full_name': 'B'}
    ]
    alloc3 = calculate_equal_split(1000000, m3)
    # Check sorted order by member_id
    assert alloc3[0]['member_id'] == 1
    assert alloc3[0]['amount_due'] == Decimal("333334")
    assert alloc3[1]['member_id'] == 2
    assert alloc3[1]['amount_due'] == Decimal("333333")
    assert alloc3[2]['member_id'] == 3
    assert alloc3[2]['amount_due'] == Decimal("333333")
    assert sum(a['amount_due'] for a in alloc3) == Decimal("1000000")

    # 4. Không có thành viên đủ điều kiện -> ValueError
    with pytest.raises(ValueError, match="Không có thành viên đủ điều kiện"):
        calculate_equal_split(1000000, [])

# -------------------------------------------------------------
# NHÓM 4: KIỂM THỬ THANH TOÁN (SRS Section 9)
# -------------------------------------------------------------
def test_group4_payment_rules():
    # Dùng hóa đơn tháng 2026-10 đã chốt trong seed data
    bill = get_or_create_bill("2026-10")
    allocs = get_bill_allocations_with_payments(bill['bill_id'])
    assert len(allocs) > 0

    # Tìm thành viên chưa đóng đủ (ví dụ Đức hoặc Bình)
    partial_alloc = None
    for a in allocs:
        if a['amount_remaining'] > 0:
            partial_alloc = a
            break

    if partial_alloc:
        alloc_id = partial_alloc['allocation_id']
        rem = partial_alloc['amount_remaining']

        # 1. Thanh toán âm hoặc 0 -> ValueError
        with pytest.raises(ValueError, match="Số tiền thanh toán phải lớn hơn 0"):
            create_payment(alloc_id, 0, "2026-10-20")

        with pytest.raises(ValueError, match="Số tiền thanh toán phải lớn hơn 0"):
            create_payment(alloc_id, -10000, "2026-10-20")

        # 2. Thanh toán vượt quá số tiền còn thiếu -> ValueError
        with pytest.raises(ValueError, match="vượt quá số tiền còn thiếu"):
            create_payment(alloc_id, rem + 50000, "2026-10-20")

        # 3. Thanh toán một phần hợp lệ
        if rem >= 50000:
            p_id = create_payment(alloc_id, 50000, "2026-10-20 12:00:00", "Trả góp một phần")
            assert p_id > 0

# -------------------------------------------------------------
# NHÓM 5: KIỂM THỬ THỐNG KÊ (SRS Section 9)
# -------------------------------------------------------------
def test_group5_statistics():
    stats = get_statistics_data(year=2026)
    assert stats['has_data'] is True
    assert stats['metrics']['total_expense'] > 0
    assert stats['metrics']['avg_monthly_expense'] > 0
    assert len(stats['category_summary']) > 0
    assert len(stats['insights']) > 0

    # Kiểm tra năm không có dữ liệu
    stats_empty = get_statistics_data(year=2015)
    assert stats_empty['has_data'] is False
    assert stats_empty['metrics']['total_expense'] == 0

# -------------------------------------------------------------
# NHÓM 6: KIỂM THỬ HTTP API (SRS Section 9)
# -------------------------------------------------------------
def test_group6_http_api(client):
    # Đảm bảo trạng thái chưa đăng nhập trả 401
    client.post('/api/auth/logout')
    res_unauth = client.get('/api/members')
    assert res_unauth.status_code == 401

    # Đăng ký tạm tài khoản test để lấy session hợp lệ
    reg_res = client.post('/api/auth/register', json={
        "username": "api_tester_user",
        "full_name": "API Tester User",
        "email": "api_tester@example.com",
        "password": "password123",
        "confirm_password": "password123"
    })
    assert reg_res.status_code == 201
    user_id = reg_res.get_json()['data']['user_id']

    try:
        # 1. GET /api/members -> 200 OK
        res = client.get('/api/members')
        assert res.status_code == 200
        json_data = res.get_json()
        assert json_data['success'] is True
        assert isinstance(json_data['data'], list)

        # 2. POST /api/members hợp lệ -> 201 Created
        res = client.post('/api/members', json={
            "full_name": "API Tester",
            "phone": "0988776655",
            "move_in_date": "2026-01-01"
        })
        assert res.status_code == 201
        member_id = res.get_json()['data']['member_id']

        # 3. POST /api/members thiếu tên -> 400 Bad Request
        res_bad = client.post('/api/members', json={
            "full_name": "",
            "move_in_date": "2026-01-01"
        })
        assert res_bad.status_code == 400
        assert res_bad.get_json()['success'] is False

        # 4. GET 404 Not Found
        res_404 = client.get('/api/non-existent-endpoint')
        assert res_404.status_code == 404

        # 5. Dọn dẹp thành viên test
        client.delete(f'/api/members/{member_id}')
    finally:
        client.post('/api/auth/logout')
        with get_db_cursor(commit=True) as cursor:
            cursor.execute("DELETE FROM users WHERE user_id = %s", (user_id,))


# -------------------------------------------------------------
# NHÓM 7: KIỂM THỬ ĐĂNG KÝ, ĐĂNG NHẬP & BẢO VỆ PHIÊN
# -------------------------------------------------------------
def test_group7_authentication(client):
    client.post('/api/auth/logout')

    # 1. Đăng ký thiếu hoặc mật khẩu ngắn -> 400
    r_bad = client.post('/api/auth/register', json={
        "username": "ab",
        "full_name": "Short Name",
        "password": "123",
        "confirm_password": "123"
    })
    assert r_bad.status_code == 400

    # 2. Đăng ký hợp lệ -> 201
    r_ok = client.post('/api/auth/register', json={
        "username": "auth_tester",
        "full_name": "Auth Tester",
        "email": "auth_tester@example.com",
        "password": "secret123",
        "confirm_password": "secret123"
    })
    assert r_ok.status_code == 201
    user_data = r_ok.get_json()['data']
    assert 'password_hash' not in user_data
    user_id = user_data['user_id']

    try:
        # 3. Trùng tên đăng nhập -> 409
        r_dup = client.post('/api/auth/register', json={
            "username": "auth_tester",
            "full_name": "Duplicate",
            "password": "secret123",
            "confirm_password": "secret123"
        })
        assert r_dup.status_code == 409

        # 4. Kiểm tra /api/auth/me -> 200
        r_me = client.get('/api/auth/me')
        assert r_me.status_code == 200
        assert r_me.get_json()['data']['username'] == 'auth_tester'

        # 5. Đăng xuất -> /api/auth/me trả 401
        assert client.post('/api/auth/logout').status_code == 200
        assert client.get('/api/auth/me').status_code == 401

        # 6. Sai mật khẩu -> 401
        r_wrong = client.post('/api/auth/login', json={
            "username": "auth_tester",
            "password": "wrongpassword"
        })
        assert r_wrong.status_code == 401

        # 7. Đăng nhập bằng email -> 200
        r_login = client.post('/api/auth/login', json={
            "username": "auth_tester@example.com",
            "password": "secret123"
        })
        assert r_login.status_code == 200

        # 8. Đổi mật khẩu & đăng nhập lại
        r_cpw = client.post('/api/auth/change-password', json={
            "current_password": "secret123",
            "new_password": "newsecret456",
            "confirm_password": "newsecret456"
        })
        assert r_cpw.status_code == 200
        client.post('/api/auth/logout')
        assert client.post('/api/auth/login', json={
            "username": "auth_tester",
            "password": "newsecret456"
        }).status_code == 200
    finally:
        client.post('/api/auth/logout')
        with get_db_cursor(commit=True) as cursor:
            cursor.execute("DELETE FROM users WHERE user_id = %s", (user_id,))
