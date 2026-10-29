# pyrefly: ignore[missing-import]
from flask import Blueprint, request, jsonify
from datetime import date
from models import (
    get_expenses_by_month, get_expenses_by_bill, create_expense, 
    update_expense, delete_expense, get_or_create_bill, get_bill_by_id,
    VALID_CATEGORIES
)

expenses_bp = Blueprint('expenses', __name__, url_prefix='/api/expenses')

@expenses_bp.route('', methods=['GET'])
def list_expenses():
    month = request.args.get('month')
    category = request.args.get('category')
    bill_id = request.args.get('bill_id')

    if not month and not bill_id:
        month = date.today().strftime('%Y-%m')

    try:
        if bill_id:
            expenses = get_expenses_by_bill(int(bill_id))
        else:
            expenses = get_expenses_by_month(month, category=category)

        for e in expenses:
            e['amount'] = float(e['amount'])
            e['old_reading'] = float(e['old_reading']) if e.get('old_reading') is not None else None
            e['new_reading'] = float(e['new_reading']) if e.get('new_reading') is not None else None
            e['unit_price'] = float(e['unit_price']) if e.get('unit_price') is not None else None
            if 'created_at' in e and e['created_at']:
                e['created_at'] = e['created_at'].strftime('%Y-%m-%d %H:%M:%S')

        return jsonify({
            "success": True,
            "message": "Lấy danh sách khoản chi thành công",
            "data": expenses
        }), 200
    except Exception as e:
        return jsonify({
            "success": False,
            "message": "Lỗi khi lấy danh sách khoản chi",
            "errors": {"server": str(e)}
        }), 500

@expenses_bp.route('', methods=['POST'])
def add_expense():
    data = request.get_json() or {}
    bill_id = data.get('bill_id')
    month = data.get('month')
    category = data.get('category')
    amount = data.get('amount')
    old_reading = data.get('old_reading')
    new_reading = data.get('new_reading')
    unit_price = data.get('unit_price')
    note = data.get('note')

    errors = {}
    if not bill_id and not month:
        errors['month'] = "Tháng áp dụng hoặc mã hóa đơn không được để trống"
    if not category:
        errors['category'] = "Loại chi phí không được để trống"
    elif category not in VALID_CATEGORIES:
        errors['category'] = f"Loại chi phí không hợp lệ. Cho phép: {', '.join(VALID_CATEGORIES.keys())}"
    if amount is None or amount == "":
        errors['amount'] = "Số tiền không được để trống"

    if errors:
        return jsonify({
            "success": False,
            "message": "Dữ liệu không hợp lệ",
            "errors": errors
        }), 400

    try:
        # If bill_id was not provided directly, find or create draft bill for the month
        if not bill_id:
            bill = get_or_create_bill(month)
            bill_id = bill['bill_id']

        expense_id = create_expense(
            bill_id=bill_id,
            category=category,
            amount=amount,
            old_reading=old_reading,
            new_reading=new_reading,
            unit_price=unit_price,
            note=note
        )

        return jsonify({
            "success": True,
            "message": "Thêm khoản chi thành công",
            "data": {
                "expense_id": expense_id,
                "bill_id": bill_id,
                "amount": float(amount)
            }
        }), 201
    except KeyError as ke:
        return jsonify({"success": False, "message": str(ke)}), 404
    except ValueError as ve:
        return jsonify({"success": False, "message": str(ve), "errors": {"validation": str(ve)}}), 400
    except Exception as e:
        return jsonify({"success": False, "message": "Lỗi hệ thống", "errors": {"server": str(e)}}), 500

@expenses_bp.route('/<int:expense_id>', methods=['PUT'])
def edit_expense(expense_id):
    data = request.get_json() or {}
    category = data.get('category')
    amount = data.get('amount')
    old_reading = data.get('old_reading')
    new_reading = data.get('new_reading')
    unit_price = data.get('unit_price')
    note = data.get('note')

    errors = {}
    if not category:
        errors['category'] = "Loại chi phí không được để trống"
    if amount is None or amount == "":
        errors['amount'] = "Số tiền không được để trống"

    if errors:
        return jsonify({
            "success": False,
            "message": "Dữ liệu không hợp lệ",
            "errors": errors
        }), 400

    try:
        update_expense(
            expense_id=expense_id,
            category=category,
            amount=amount,
            old_reading=old_reading,
            new_reading=new_reading,
            unit_price=unit_price,
            note=note
        )
        return jsonify({
            "success": True,
            "message": "Cập nhật khoản chi thành công",
            "data": {"expense_id": expense_id}
        }), 200
    except KeyError as ke:
        return jsonify({"success": False, "message": str(ke)}), 404
    except ValueError as ve:
        return jsonify({"success": False, "message": str(ve), "errors": {"validation": str(ve)}}), 400
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@expenses_bp.route('/<int:expense_id>', methods=['DELETE'])
def remove_expense(expense_id):
    try:
        delete_expense(expense_id)
        return jsonify({
            "success": True,
            "message": "Xóa khoản chi thành công"
        }), 200
    except KeyError as ke:
        return jsonify({"success": False, "message": str(ke)}), 404
    except ValueError as ve:
        return jsonify({"success": False, "message": str(ve), "errors": {"conflict": str(ve)}}), 409
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
