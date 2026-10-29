# pyrefly: ignore[missing-import]
from flask import Blueprint, request, jsonify
from datetime import date
from models import (
    get_or_create_bill, get_bill_by_id, get_bill_by_month, list_bills,
    finalize_bill, unlock_bill, cancel_bill, preview_or_calculate_bill,
    get_bill_allocations_with_payments, get_expenses_by_bill,
    get_eligible_members_for_month, update_bill_total
)

bills_bp = Blueprint('bills', __name__, url_prefix='/api/bills')

@bills_bp.route('', methods=['GET'])
def get_bills():
    month = request.args.get('month')
    status = request.args.get('status')
    from_month = request.args.get('from')
    to_month = request.args.get('to')

    try:
        if month:
            bill = get_bill_by_month(month)
            if not bill:
                return jsonify({
                    "success": True,
                    "message": "Chưa có hóa đơn cho tháng này",
                    "data": None
                }), 200

            bill['total_amount'] = float(bill['total_amount'])
            bill['month_str'] = bill['billing_month'].strftime('%Y-%m')
            bill['month_display'] = bill['billing_month'].strftime('%m/%Y')
            bill['created_at'] = bill['created_at'].strftime('%Y-%m-%d %H:%M:%S') if bill['created_at'] else None
            bill['finalized_at'] = bill['finalized_at'].strftime('%Y-%m-%d %H:%M:%S') if bill['finalized_at'] else None

            # Attach expenses and allocations
            expenses = get_expenses_by_bill(bill['bill_id'])
            for e in expenses:
                e['amount'] = float(e['amount'])

            allocations = get_bill_allocations_with_payments(bill['bill_id'])
            for a in allocations:
                a['amount_due'] = float(a['amount_due'])
                a['amount_paid'] = float(a['amount_paid'])
                a['amount_remaining'] = float(a['amount_remaining'])

            eligible = get_eligible_members_for_month(bill['month_str'])

            return jsonify({
                "success": True,
                "data": {
                    "bill": bill,
                    "expenses": expenses,
                    "allocations": allocations,
                    "eligible_count": len(eligible)
                }
            }), 200

        # Listing bills
        bills = list_bills(from_month=from_month, to_month=to_month, status=status)
        for b in bills:
            b['total_amount'] = float(b['total_amount'])
            b['created_at'] = b['created_at'].strftime('%Y-%m-%d %H:%M:%S') if b['created_at'] else None
            b['finalized_at'] = b['finalized_at'].strftime('%Y-%m-%d %H:%M:%S') if b['finalized_at'] else None

        return jsonify({
            "success": True,
            "data": bills
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@bills_bp.route('/<int:bill_id>', methods=['GET'])
def get_single_bill(bill_id):
    try:
        bill = get_bill_by_id(bill_id)
        if not bill:
            return jsonify({"success": False, "message": f"Không tìm thấy hóa đơn ID {bill_id}"}), 404

        bill['total_amount'] = float(bill['total_amount'])
        bill['month_str'] = bill['billing_month'].strftime('%Y-%m')
        bill['month_display'] = bill['billing_month'].strftime('%m/%Y')
        bill['created_at'] = bill['created_at'].strftime('%Y-%m-%d %H:%M:%S') if bill['created_at'] else None
        bill['finalized_at'] = bill['finalized_at'].strftime('%Y-%m-%d %H:%M:%S') if bill['finalized_at'] else None

        expenses = get_expenses_by_bill(bill_id)
        for e in expenses:
            e['amount'] = float(e['amount'])

        allocations = get_bill_allocations_with_payments(bill_id)
        for a in allocations:
            a['amount_due'] = float(a['amount_due'])
            a['amount_paid'] = float(a['amount_paid'])
            a['amount_remaining'] = float(a['amount_remaining'])

        eligible = get_eligible_members_for_month(bill['month_str'])

        return jsonify({
            "success": True,
            "data": {
                "bill": bill,
                "expenses": expenses,
                "allocations": allocations,
                "eligible_count": len(eligible)
            }
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@bills_bp.route('', methods=['POST'])
def create_bill():
    data = request.get_json() or {}
    month = data.get('month')
    if not month:
        return jsonify({
            "success": False,
            "message": "Tháng hóa đơn không được để trống",
            "errors": {"month": "Vui lòng chọn tháng (YYYY-MM)"}
        }), 400

    try:
        bill = get_or_create_bill(month)
        bill['total_amount'] = float(bill['total_amount'])
        bill['month_str'] = bill['billing_month'].strftime('%Y-%m')
        return jsonify({
            "success": True,
            "message": f"Tạo hoặc lấy hóa đơn tháng {bill['month_str']} thành công",
            "data": bill
        }), 201
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@bills_bp.route('/<int:bill_id>/calculate', methods=['POST'])
def calculate_bill(bill_id):
    try:
        result = preview_or_calculate_bill(bill_id, save=True)
        # format output
        result['total_amount'] = float(result['total_amount'])
        result['bill']['total_amount'] = float(result['bill']['total_amount'])
        result['bill']['month_str'] = result['bill']['billing_month'].strftime('%Y-%m')
        for a in result['allocations']:
            a['amount_due'] = float(a['amount_due'])

        return jsonify({
            "success": True,
            "message": "Tính toán và phân bổ tiền phòng thành công",
            "data": result
        }), 200
    except (KeyError, ValueError) as e:
        return jsonify({"success": False, "message": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@bills_bp.route('/<int:bill_id>/finalize', methods=['POST'])
def finalize(bill_id):
    try:
        finalized = finalize_bill(bill_id)
        finalized['total_amount'] = float(finalized['total_amount'])
        finalized['month_str'] = finalized['billing_month'].strftime('%Y-%m')
        finalized['finalized_at'] = finalized['finalized_at'].strftime('%Y-%m-%d %H:%M:%S') if finalized['finalized_at'] else None
        return jsonify({
            "success": True,
            "message": f"Chốt hóa đơn tháng {finalized['billing_month'].strftime('%m/%Y')} thành công",
            "data": finalized
        }), 200
    except KeyError as ke:
        return jsonify({"success": False, "message": str(ke)}), 404
    except ValueError as ve:
        return jsonify({"success": False, "message": str(ve), "errors": {"conflict": str(ve)}}), 409
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@bills_bp.route('/<int:bill_id>/unlock', methods=['POST'])
def unlock(bill_id):
    try:
        res = unlock_bill(bill_id)
        return jsonify({
            "success": True,
            "message": "Mở khóa hóa đơn thành công (chuyển về trạng thái Nháp)",
            "data": res
        }), 200
    except (KeyError, ValueError) as e:
        return jsonify({"success": False, "message": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@bills_bp.route('/<int:bill_id>/cancel', methods=['POST'])
def cancel(bill_id):
    try:
        cancel_bill(bill_id)
        return jsonify({
            "success": True,
            "message": "Hủy hóa đơn thành công"
        }), 200
    except (KeyError, ValueError) as e:
        return jsonify({"success": False, "message": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@bills_bp.route('/<int:bill_id>/allocations', methods=['GET'])
def get_allocations(bill_id):
    try:
        allocations = get_bill_allocations_with_payments(bill_id)
        for a in allocations:
            a['amount_due'] = float(a['amount_due'])
            a['amount_paid'] = float(a['amount_paid'])
            a['amount_remaining'] = float(a['amount_remaining'])
        return jsonify({
            "success": True,
            "data": allocations
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
