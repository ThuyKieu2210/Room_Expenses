# pyrefly: ignore[missing-import]
from flask import Blueprint, request, Response, send_file
import io
import csv
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from database import get_db_cursor
from models import parse_month_range, VALID_CATEGORIES

exports_bp = Blueprint('exports', __name__, url_prefix='/api/export')

@exports_bp.route('/csv', methods=['GET'])
def export_csv():
    from_month = request.args.get('from')
    to_month = request.args.get('to')
    category = request.args.get('category')

    query = """
        SELECT 
            b.billing_month,
            b.status AS bill_status,
            e.category,
            e.amount,
            e.old_reading,
            e.new_reading,
            e.unit_price,
            e.note,
            e.created_at
        FROM expenses e
        JOIN monthly_bills b ON e.bill_id = b.bill_id
        WHERE 1=1
    """
    params = []
    if from_month:
        first_day, _ = parse_month_range(from_month)
        query += " AND b.billing_month >= %s"
        params.append(first_day)
    if to_month:
        first_day, _ = parse_month_range(to_month)
        query += " AND b.billing_month <= %s"
        params.append(first_day)
    if category:
        query += " AND e.category = %s"
        params.append(category)

    query += " ORDER BY b.billing_month DESC, e.expense_id ASC"

    with get_db_cursor() as cursor:
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()

    output = io.StringIO()
    # Add UTF-8 BOM so Excel opens Vietnamese characters properly
    output.write('\ufeff')
    writer = csv.writer(output)
    writer.writerow([
        "Tháng áp dụng", "Trạng thái hóa đơn", "Loại chi phí", "Số tiền (VNĐ)",
        "Chỉ số cũ", "Chỉ số mới", "Đơn giá", "Ghi chú", "Ngày ghi nhận"
    ])

    status_map = {'draft': 'Nháp', 'finalized': 'Đã chốt', 'cancelled': 'Đã hủy'}

    for r in rows:
        writer.writerow([
            r['billing_month'].strftime('%m/%Y'),
            status_map.get(r['bill_status'], r['bill_status']),
            VALID_CATEGORIES.get(r['category'], r['category']),
            int(r['amount']),
            float(r['old_reading']) if r['old_reading'] is not None else '',
            float(r['new_reading']) if r['new_reading'] is not None else '',
            float(r['unit_price']) if r['unit_price'] is not None else '',
            r['note'] or '',
            r['created_at'].strftime('%d/%m/%Y %H:%M') if r['created_at'] else ''
        ])

    filename = f"chi_phi_phong_tro_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return Response(
        output.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment;filename={filename}"}
    )

@exports_bp.route('/excel', methods=['GET'])
def export_excel():
    from_month = request.args.get('from')
    to_month = request.args.get('to')

    query_expenses = """
        SELECT 
            b.billing_month,
            b.status AS bill_status,
            e.category,
            e.amount,
            e.old_reading,
            e.new_reading,
            e.unit_price,
            e.note
        FROM expenses e
        JOIN monthly_bills b ON e.bill_id = b.bill_id
        WHERE 1=1
    """
    params = []
    if from_month:
        first_day, _ = parse_month_range(from_month)
        query_expenses += " AND b.billing_month >= %s"
        params.append(first_day)
    if to_month:
        first_day, _ = parse_month_range(to_month)
        query_expenses += " AND b.billing_month <= %s"
        params.append(first_day)

    query_expenses += " ORDER BY b.billing_month DESC, e.expense_id ASC"

    with get_db_cursor() as cursor:
        cursor.execute(query_expenses, tuple(params))
        expense_rows = cursor.fetchall()

        cursor.execute("""
            SELECT 
                b.billing_month,
                m.full_name,
                a.amount_due,
                COALESCE(SUM(p.amount_paid), 0) AS amount_paid
            FROM bill_allocations a
            JOIN monthly_bills b ON a.bill_id = b.bill_id
            JOIN members m ON a.member_id = m.member_id
            LEFT JOIN payments p ON a.allocation_id = p.allocation_id
            GROUP BY a.allocation_id, b.billing_month, m.full_name, a.amount_due
            ORDER BY b.billing_month DESC, m.full_name ASC
        """)
        alloc_rows = cursor.fetchall()

    wb = Workbook()
    
    # Sheet 1: Khoản chi
    ws_exp = wb.active
    ws_exp.title = "Khoản chi"

    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid")

    headers1 = ["Tháng", "Trạng thái", "Loại chi phí", "Số tiền (VNĐ)", "Chỉ số cũ", "Chỉ số mới", "Đơn giá", "Ghi chú"]
    ws_exp.append(headers1)
    for col_num in range(1, len(headers1) + 1):
        cell = ws_exp.cell(row=1, column=col_num)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")

    status_map = {'draft': 'Nháp', 'finalized': 'Đã chốt', 'cancelled': 'Đã hủy'}

    for r in expense_rows:
        row = [
            r['billing_month'].strftime('%m/%Y'),
            status_map.get(r['bill_status'], r['bill_status']),
            VALID_CATEGORIES.get(r['category'], r['category']),
            float(r['amount']),
            float(r['old_reading']) if r['old_reading'] is not None else "",
            float(r['new_reading']) if r['new_reading'] is not None else "",
            float(r['unit_price']) if r['unit_price'] is not None else "",
            r['note'] or ""
        ]
        ws_exp.append(row)

    # Sheet 2: Phân bổ & Thanh toán
    ws_alloc = wb.create_sheet(title="Phân bổ & Thanh toán")
    headers2 = ["Tháng", "Thành viên", "Phải đóng (VNĐ)", "Đã đóng (VNĐ)", "Còn thiếu (VNĐ)", "Trạng thái"]
    ws_alloc.append(headers2)
    for col_num in range(1, len(headers2) + 1):
        cell = ws_alloc.cell(row=1, column=col_num)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for r in alloc_rows:
        due = float(r['amount_due'])
        paid = float(r['amount_paid'])
        rem = due - paid
        status_text = "Đã đóng" if paid >= due else ("Một phần" if paid > 0 else "Chưa đóng")
        ws_alloc.append([
            r['billing_month'].strftime('%m/%Y'),
            r['full_name'],
            due,
            paid,
            rem,
            status_text
        ])

    # Auto-adjust column widths
    for sheet in [ws_exp, ws_alloc]:
        for col in sheet.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = col[0].column_letter
            sheet.column_dimensions[col_letter].width = max(max_len + 4, 12)

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    filename = f"bao_cao_chi_phi_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    return send_file(
        output,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=filename
    )
