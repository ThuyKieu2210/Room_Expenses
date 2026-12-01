# pyrefly: ignore[missing-import]
from flask import Blueprint, request, jsonify, session
from models import (
    create_user,
    authenticate_user,
    get_user_by_id,
    change_user_password,
)

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


def _serialize_user(user):
    out = dict(user)
    if out.get('created_at'):
        out['created_at'] = out['created_at'].strftime('%Y-%m-%d %H:%M:%S')
    return out


def _set_user_session(user):
    session.clear()
    session['user_id'] = user['user_id']
    session['username'] = user['username']
    session['full_name'] = user['full_name']
    session['role'] = user.get('role', 'manager')
    session.permanent = True


@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json() or {}
    username = (data.get('username') or '').strip()
    full_name = (data.get('full_name') or '').strip()
    email = (data.get('email') or '').strip() or None
    password = data.get('password') or ''
    confirm_password = data.get('confirm_password')

    errors = {}
    if not username:
        errors['username'] = "Tên đăng nhập không được để trống"
    if not full_name:
        errors['full_name'] = "Họ và tên không được để trống"
    if not password or len(password) < 6:
        errors['password'] = "Mật khẩu phải có ít nhất 6 ký tự"
    if confirm_password is not None and password != confirm_password:
        errors['confirm_password'] = "Mật khẩu xác nhận không khớp"

    if errors:
        return jsonify({
            "success": False,
            "message": "Dữ liệu đăng ký không hợp lệ",
            "errors": errors,
        }), 400

    try:
        user = create_user(username, password, full_name, email=email)
        _set_user_session(user)
        return jsonify({
            "success": True,
            "message": "Đăng ký tài khoản thành công",
            "data": _serialize_user(user),
        }), 201
    except FileExistsError as fe:
        return jsonify({
            "success": False,
            "message": str(fe),
            "errors": {"conflict": str(fe)},
        }), 409
    except ValueError as ve:
        return jsonify({
            "success": False,
            "message": str(ve),
            "errors": {"validation": str(ve)},
        }), 400
    except Exception as e:
        return jsonify({
            "success": False,
            "message": "Lỗi hệ thống khi đăng ký tài khoản",
            "errors": {"server": str(e)},
        }), 500


@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    identifier = (data.get('username') or '').strip()
    password = data.get('password') or ''

    errors = {}
    if not identifier:
        errors['username'] = "Vui lòng nhập tên đăng nhập hoặc email"
    if not password:
        errors['password'] = "Vui lòng nhập mật khẩu"

    if errors:
        return jsonify({
            "success": False,
            "message": "Vui lòng nhập đầy đủ thông tin đăng nhập",
            "errors": errors,
        }), 400

    try:
        user = authenticate_user(identifier, password)
        if not user:
            return jsonify({
                "success": False,
                "message": "Tên đăng nhập hoặc mật khẩu không chính xác",
            }), 401

        _set_user_session(user)
        return jsonify({
            "success": True,
            "message": "Đăng nhập thành công",
            "data": _serialize_user(user),
        }), 200
    except Exception as e:
        return jsonify({
            "success": False,
            "message": "Lỗi hệ thống khi đăng nhập",
            "errors": {"server": str(e)},
        }), 500


@auth_bp.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({
        "success": True,
        "message": "Đã đăng xuất thành công",
    }), 200


@auth_bp.route('/me', methods=['GET'])
def me():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({
            "success": False,
            "message": "Chưa đăng nhập",
        }), 401

    user = get_user_by_id(user_id)
    if not user:
        session.clear()
        return jsonify({
            "success": False,
            "message": "Phiên đăng nhập không hợp lệ",
        }), 401

    return jsonify({
        "success": True,
        "data": _serialize_user(user),
    }), 200


@auth_bp.route('/change-password', methods=['POST'])
def change_password():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({
            "success": False,
            "message": "Vui lòng đăng nhập để thực hiện thao tác này",
        }), 401

    data = request.get_json() or {}
    current_password = data.get('current_password') or ''
    new_password = data.get('new_password') or ''
    confirm_password = data.get('confirm_password')

    if confirm_password is not None and new_password != confirm_password:
        return jsonify({
            "success": False,
            "message": "Mật khẩu xác nhận không khớp",
            "errors": {"confirm_password": "Mật khẩu xác nhận không khớp"},
        }), 400

    try:
        change_user_password(user_id, current_password, new_password)
        return jsonify({
            "success": True,
            "message": "Đổi mật khẩu thành công",
        }), 200
    except (ValueError, KeyError) as e:
        return jsonify({
            "success": False,
            "message": str(e),
        }), 400
    except Exception as e:
        return jsonify({
            "success": False,
            "message": "Lỗi hệ thống khi đổi mật khẩu",
            "errors": {"server": str(e)},
        }), 500
