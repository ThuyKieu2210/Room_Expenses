from datetime import datetime, date
from decimal import Decimal
# pyrefly: ignore[missing-import]
import numpy as np
from database import get_db_cursor
from models import VALID_CATEGORIES, format_currency_vnd

# Attempt to load pandas if not blocked by OS security policy
try:
    import pandas as pd
    HAS_PANDAS = True
except Exception:
    pd = None
    HAS_PANDAS = False

def get_statistics_data(year=None, from_month=None, to_month=None):
    """
    Compute statistical metrics using NumPy and Pandas (or high-performance NumPy pipeline)
    strictly following SRS Section 2.6 & UI-06.
    Only finalized bills are included for official statistics.
    """
    if not year and not from_month:
        year = date.today().year

    # 1. Fetch finalized bills
    bill_query = "SELECT bill_id, billing_month, total_amount, status FROM monthly_bills WHERE status = 'finalized'"
    bill_params = []

    if year:
        bill_query += " AND YEAR(billing_month) = %s"
        bill_params.append(year)
    elif from_month and to_month:
        bill_query += " AND billing_month >= %s AND billing_month <= %s"
        bill_params.extend([f"{from_month}-01", f"{to_month}-01"])

    bill_query += " ORDER BY billing_month ASC"

    with get_db_cursor() as cursor:
        cursor.execute(bill_query, tuple(bill_params))
        bills_data = cursor.fetchall()

    if not bills_data:
        return {
            "has_data": False,
            "message": "Chưa có hóa đơn đã chốt nào trong khoảng thời gian này.",
            "metrics": {
                "total_expense": 0,
                "avg_monthly_expense": 0,
                "avg_member_expense": 0,
                "max_expense": 0,
                "std_deviation": 0,
                "growth_rate_pct": None,
                "growth_amount": 0
            },
            "category_summary": [],
            "monthly_summary": [],
            "insights": ["Chưa có dữ liệu hóa đơn đã chốt để phân tích."]
        }

    bill_ids = [b['bill_id'] for b in bills_data]

    # 2. Fetch expenses for these bills
    format_strings = ','.join(['%s'] * len(bill_ids))
    with get_db_cursor() as cursor:
        cursor.execute(f"""
            SELECT expense_id, bill_id, category, amount, created_at 
            FROM expenses 
            WHERE bill_id IN ({format_strings})
        """, tuple(bill_ids))
        expenses_data = cursor.fetchall()

    # 3. Fetch allocations to get average per member
    with get_db_cursor() as cursor:
        cursor.execute(f"""
            SELECT allocation_id, bill_id, member_id, amount_due 
            FROM bill_allocations 
            WHERE bill_id IN ({format_strings})
        """, tuple(bill_ids))
        alloc_data = cursor.fetchall()

    # 4. Statistical calculations using NumPy
    monthly_amounts = np.array([float(b['total_amount']) for b in bills_data], dtype=np.float64)
    total_period = float(np.sum(monthly_amounts))
    avg_monthly = float(np.mean(monthly_amounts)) if len(monthly_amounts) > 0 else 0.0
    std_monthly = float(np.std(monthly_amounts)) if len(monthly_amounts) > 0 else 0.0
    max_expense = float(np.max(monthly_amounts)) if len(monthly_amounts) > 0 else 0.0

    alloc_amounts = np.array([float(a['amount_due']) for a in alloc_data], dtype=np.float64)
    avg_member = float(np.mean(alloc_amounts)) if len(alloc_amounts) > 0 else 0.0

    # 5. Month-over-month growth rate (SRS rule: no division by zero if previous month is 0)
    growth_rate = None
    growth_amount = 0.0
    if len(monthly_amounts) >= 2:
        last_month = monthly_amounts[-1]
        prev_month = monthly_amounts[-2]
        growth_amount = float(last_month - prev_month)
        if prev_month > 0:
            growth_rate = round(float((last_month - prev_month) / prev_month * 100), 2)
        else:
            growth_rate = None

    # 6. Aggregations by Category using Pandas or NumPy/Dict
    category_summary = []
    if expenses_data:
        if HAS_PANDAS:
            try:
                df_expenses = pd.DataFrame(expenses_data)
                df_expenses['amount'] = df_expenses['amount'].astype(float)
                cat_group = df_expenses.groupby('category').agg(
                    total_amount=('amount', 'sum'),
                    count=('expense_id', 'count')
                ).reset_index()
                cat_group['category_name'] = cat_group['category'].map(VALID_CATEGORIES).fillna(cat_group['category'])
                cat_group['percentage'] = (cat_group['total_amount'] / total_period * 100).round(2)
                cat_group = cat_group.sort_values(by='total_amount', ascending=False)

                for _, row in cat_group.iterrows():
                    category_summary.append({
                        "category": row['category'],
                        "category_name": row['category_name'],
                        "total_amount": float(row['total_amount']),
                        "total_formatted": format_currency_vnd(row['total_amount']),
                        "percentage": float(row['percentage']),
                        "count": int(row['count'])
                    })
            except Exception:
                pass

        if not category_summary:
            cat_totals = {}
            cat_counts = {}
            for e in expenses_data:
                c = e['category']
                amt = float(e['amount'])
                cat_totals[c] = cat_totals.get(c, 0.0) + amt
                cat_counts[c] = cat_counts.get(c, 0) + 1

            sorted_cats = sorted(cat_totals.items(), key=lambda x: x[1], reverse=True)
            for c, total_c in sorted_cats:
                pct = round(total_c / total_period * 100, 2) if total_period > 0 else 0.0
                category_summary.append({
                    "category": c,
                    "category_name": VALID_CATEGORIES.get(c, c),
                    "total_amount": float(total_c),
                    "total_formatted": format_currency_vnd(total_c),
                    "percentage": pct,
                    "count": cat_counts[c]
                })

    # 7. Monthly Summary
    monthly_summary = []
    for b in bills_data:
        m_str = b['billing_month'].strftime('%m/%Y')
        ym_str = b['billing_month'].strftime('%Y-%m')
        t_amt = float(b['total_amount'])
        monthly_summary.append({
            "bill_id": int(b['bill_id']),
            "year_month": ym_str,
            "month_display": m_str,
            "total_amount": t_amt,
            "total_formatted": format_currency_vnd(t_amt)
        })

    # 8. Quantitative Remarks / Insights (SRS Section 4.6 & UI-06)
    insights = []
    if category_summary:
        top_cat = category_summary[0]
        insights.append(f"Khoản chi chiếm tỷ trọng lớn nhất là {top_cat['category_name']} với {top_cat['total_formatted']} ({top_cat['percentage']}% tổng chi phí).")

    if len(monthly_summary) > 0:
        max_m = max(monthly_summary, key=lambda x: x['total_amount'])
        min_m = min(monthly_summary, key=lambda x: x['total_amount'])
        insights.append(f"Tháng có chi phí cao nhất là {max_m['month_display']} ({max_m['total_formatted']}), thấp nhất là {min_m['month_display']} ({min_m['total_formatted']}).")

    if growth_rate is not None:
        direction = "tăng" if growth_rate > 0 else "giảm"
        insights.append(f"So với tháng liền trước, chi phí tháng gần nhất {direction} {abs(growth_rate)}% ({format_currency_vnd(abs(growth_amount))}).")
    elif len(monthly_amounts) >= 2:
        insights.append(f"Chi phí thay đổi {format_currency_vnd(growth_amount)} so với tháng trước.")

    insights.append(f"Chi phí bình quân mỗi tháng trong kỳ là {format_currency_vnd(avg_monthly)}, mức dao động chuẩn (Std Dev) là {format_currency_vnd(std_monthly)}.")

    return {
        "has_data": True,
        "metrics": {
            "total_expense": total_period,
            "total_formatted": format_currency_vnd(total_period),
            "avg_monthly_expense": avg_monthly,
            "avg_monthly_formatted": format_currency_vnd(avg_monthly),
            "avg_member_expense": avg_member,
            "avg_member_formatted": format_currency_vnd(avg_member),
            "max_expense": max_expense,
            "max_formatted": format_currency_vnd(max_expense),
            "std_deviation": std_monthly,
            "std_formatted": format_currency_vnd(std_monthly),
            "growth_rate_pct": growth_rate,
            "growth_amount": growth_amount,
            "growth_formatted": format_currency_vnd(abs(growth_amount))
        },
        "category_summary": category_summary,
        "monthly_summary": monthly_summary,
        "insights": insights
    }
