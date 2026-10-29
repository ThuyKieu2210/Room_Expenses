# pyrefly: ignore[missing-import]
from flask import Blueprint, request, jsonify
from models import get_all_settings, update_setting

settings_bp = Blueprint('settings', __name__, url_prefix='/api/settings')

@settings_bp.route('', methods=['GET'])
def get_settings():
    try:
        data = get_all_settings()
        return jsonify({
            "success": True,
            "data": data
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@settings_bp.route('', methods=['PUT'])
def save_settings():
    data = request.get_json() or {}
    try:
        for k, v in data.items():
            update_setting(k, v)
        return jsonify({
            "success": True,
            "message": "Cập nhật cài đặt thành công",
            "data": get_all_settings()
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
