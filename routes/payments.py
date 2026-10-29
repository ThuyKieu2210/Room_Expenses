# pyrefly: ignore[missing-import]
from flask import Blueprint, request, jsonify
from datetime import datetime, date
from models import create_payment, list_payments, delete_payment

payments_bp = Blueprint('payments', __name__, url_prefix='/api/payments')

@payments_bp.route('', methods=['GET'])
def get_payments():
    month = request.args.get('month')
    member_id = request.args.get('member_id')
    try:
        payments = list_payments(month_str=month, member_id=int(member_id) if member_id else None)
        for p in payments:
            p['amount_paid'] = float(p['amount_paid'])
            p['amount_due'] = float(p['amount_due'])
            p['payment_date'] = p['payment_date'].strftime('%Y-%m-%d %H:%M:%S') if p['payment_date'] else None
            p['billing_month'] = p['billing_month'].strftime('%Y-%m') if p.get('billing_month') else None
        return jsonify({
            "success": True,
            "message": "Lấy lịch sử thanh toán thành công",
            "data": payments
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@payments_bp.route('', methods=['POST'])
def add_payment():
    data = request.get_json() or {}
    allocation_id = data.get('allocation_id')
    amount_paid = data.get('amount_paid')
    payment_date = data.get('payment_date') or datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    note = data.get('note')

    errors = {}
    if not allocation_id:
        errors['allocation_id'] = "Mã phân bổ không được để trống"
    if amount_paid is None or amount_paid == "":
        errors['amount_paid'] = "Số tiền thanh toán không được để trống"

    if errors:
        return jsonify({
            "success": False,
            "message": "Dữ liệu thanh toán không hợp lệ",
            "errors": errors
        }), 400

    try:
        payment_id = create_payment(
            allocation_id=allocation_id,
            amount_paid=amount_paid,
            payment_date=payment_date,
            note=note
        )
        return jsonify({
            "success": True,
            "message": "Ghi nhận thanh toán thành công",
            "data": {
                "payment_id": payment_id,
                "amount_paid": float(amount_paid),
                "payment_date": str(payment_date)
            }
        }), 201
    except KeyError as ke:
        return jsonify({"success": False, "message": str(ke)}), 404
    except ValueError as ve:
        return jsonify({"success": False, "message": str(ve), "errors": {"validation": str(ve)}}), 400
    except Exception as e:
        return jsonify({"success": False, "message": "Lỗi hệ thống khi ghi nhận thanh toán", "errors": {"server": str(e)}}), 500

@payments_bp.route('/<int:payment_id>', methods=['DELETE'])
def remove_payment(payment_id):
    try:
        delete_payment(payment_id)
        return jsonify({
            "success": True,
            "message": "Xóa giao dịch thanh toán thành công"
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
