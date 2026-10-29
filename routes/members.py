from flask import Blueprint, request, jsonify
from models import (
    get_members, get_member_by_id, create_member, 
    update_member, record_member_move_out, delete_member
)

members_bp = Blueprint('members', __name__, url_prefix='/api/members')

@members_bp.route('', methods=['GET'])
def list_members():
    search = request.args.get('search')
    status = request.args.get('status')
    try:
        members = get_members(search=search, status=status)
        # Format dates for JSON
        for m in members:
            m['move_in_date'] = m['move_in_date'].strftime('%Y-%m-%d') if m['move_in_date'] else None
            m['move_out_date'] = m['move_out_date'].strftime('%Y-%m-%d') if m['move_out_date'] else None
            m['created_at'] = m['created_at'].strftime('%Y-%m-%d %H:%M:%S') if m.get('created_at') else None
        return jsonify({
            "success": True,
            "message": "Lấy danh sách thành viên thành công",
            "data": members
        }), 200
    except Exception as e:
        return jsonify({
            "success": False,
            "message": "Lỗi khi lấy danh sách thành viên",
            "errors": {"server": str(e)}
        }), 500

@members_bp.route('/<int:member_id>', methods=['GET'])
def get_member(member_id):
    try:
        m = get_member_by_id(member_id)
        if not m:
            return jsonify({
                "success": False,
                "message": f"Không tìm thấy thành viên với mã {member_id}"
            }), 404
        m['move_in_date'] = m['move_in_date'].strftime('%Y-%m-%d') if m['move_in_date'] else None
        m['move_out_date'] = m['move_out_date'].strftime('%Y-%m-%d') if m['move_out_date'] else None
        return jsonify({
            "success": True,
            "data": m
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@members_bp.route('', methods=['POST'])
def add_member():
    data = request.get_json() or {}
    full_name = data.get('full_name', '').strip()
    phone = data.get('phone', '').strip()
    move_in_date = data.get('move_in_date')
    move_out_date = data.get('move_out_date') or None

    errors = {}
    if not full_name:
        errors['full_name'] = "Họ và tên không được để trống"
    if not move_in_date:
        errors['move_in_date'] = "Ngày vào ở không được để trống"

    if errors:
        return jsonify({
            "success": False,
            "message": "Dữ liệu nhập vào không hợp lệ",
            "errors": errors
        }), 400

    try:
        member_id = create_member(full_name, phone, move_in_date, move_out_date)
        return jsonify({
            "success": True,
            "message": "Thêm thành viên mới thành công",
            "data": {"member_id": member_id, "full_name": full_name}
        }), 201
    except ValueError as ve:
        return jsonify({
            "success": False,
            "message": str(ve),
            "errors": {"validation": str(ve)}
        }), 400
    except Exception as e:
        return jsonify({
            "success": False,
            "message": "Lỗi hệ thống khi thêm thành viên",
            "errors": {"server": str(e)}
        }), 500

@members_bp.route('/<int:member_id>', methods=['PUT'])
def edit_member(member_id):
    data = request.get_json() or {}
    full_name = data.get('full_name', '').strip()
    phone = data.get('phone', '').strip()
    move_in_date = data.get('move_in_date')
    move_out_date = data.get('move_out_date') or None

    errors = {}
    if not full_name:
        errors['full_name'] = "Họ và tên không được để trống"
    if not move_in_date:
        errors['move_in_date'] = "Ngày vào ở không được để trống"

    if errors:
        return jsonify({
            "success": False,
            "message": "Dữ liệu không hợp lệ",
            "errors": errors
        }), 400

    try:
        update_member(member_id, full_name, phone, move_in_date, move_out_date)
        return jsonify({
            "success": True,
            "message": "Cập nhật thông tin thành viên thành công",
            "data": {"member_id": member_id}
        }), 200
    except KeyError as ke:
        return jsonify({"success": False, "message": str(ke)}), 404
    except ValueError as ve:
        return jsonify({"success": False, "message": str(ve), "errors": {"validation": str(ve)}}), 400
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@members_bp.route('/<int:member_id>/move-out', methods=['POST'])
def member_move_out(member_id):
    data = request.get_json() or {}
    move_out_date = data.get('move_out_date')
    if not move_out_date:
        return jsonify({
            "success": False,
            "message": "Ngày rời phòng không được để trống",
            "errors": {"move_out_date": "Vui lòng chọn ngày rời phòng"}
        }), 400
    try:
        record_member_move_out(member_id, move_out_date)
        return jsonify({
            "success": True,
            "message": "Ghi nhận thành viên rời phòng thành công",
            "data": {"member_id": member_id, "move_out_date": move_out_date}
        }), 200
    except (KeyError, ValueError) as e:
        return jsonify({"success": False, "message": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@members_bp.route('/<int:member_id>', methods=['DELETE'])
def remove_member(member_id):
    try:
        delete_member(member_id)
        return jsonify({
            "success": True,
            "message": "Xóa thành viên thành công"
        }), 200
    except KeyError as ke:
        return jsonify({"success": False, "message": str(ke)}), 404
    except ValueError as ve:
        return jsonify({"success": False, "message": str(ve), "errors": {"conflict": str(ve)}}), 409
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
