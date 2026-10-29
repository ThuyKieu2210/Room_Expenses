import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import io
import numpy as np
from datetime import date
from database import get_db_cursor
from models import VALID_CATEGORIES, parse_month_range

# Modern color palette
PALETTE = {
    'primary': '#4f46e5',    # Indigo 600
    'secondary': '#8b5cf6',  # Violet 500
    'accent': '#06b6d4',     # Cyan 500
    'emerald': '#10b981',    # Emerald 500
    'amber': '#f59e0b',      # Amber 500
    'rose': '#f43f5e',       # Rose 500
    'background': '#ffffff',
    'text': '#1e293b',       # Slate 800
    'muted': '#64748b',      # Slate 500
    'grid': '#e2e8f0'        # Slate 200
}

CATEGORY_COLORS = {
    'room': '#4f46e5',       # Indigo
    'electricity': '#f59e0b',# Amber
    'water': '#06b6d4',      # Cyan
    'internet': '#10b981',   # Emerald
    'other': '#8b5cf6'       # Violet
}

def currency_formatter(x, pos):
    """Format tick labels into readable Vietnamese currency (tr đ / k đ)."""
    if x >= 1_000_000:
        val = x / 1_000_000
        return f"{val:g} tr"
    elif x >= 1_000:
        val = x / 1_000
        return f"{val:g} k"
    return f"{int(x)}"

def create_empty_chart(title="Chưa có dữ liệu thống kê"):
    """Render a clean placeholder image when no data is available."""
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=120)
    fig.patch.set_facecolor('#f8fafc')
    ax.set_facecolor('#f8fafc')
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.text(0.5, 0.55, "📊", fontsize=36, ha='center', va='center', transform=ax.transAxes)
    ax.text(0.5, 0.38, title, fontsize=14, color=PALETTE['muted'], ha='center', va='center', transform=ax.transAxes, weight='medium')
    ax.text(0.5, 0.28, "(Cần có hóa đơn đã chốt để lập biểu đồ)", fontsize=11, color='#94a3b8', ha='center', va='center', transform=ax.transAxes)
    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format='png', bbox_inches='tight')
    plt.close(fig)
    buf.seek(0)
    return buf

def generate_monthly_bar_chart(year=None):
    """
    Biểu đồ 1: Tổng chi phí theo tháng (Biểu đồ cột)
    SRS UI-06: Trục X: Tháng, Trục Y: Tổng chi phí (VND)
    """
    if not year:
        year = date.today().year

    with get_db_cursor() as cursor:
        cursor.execute("""
            SELECT billing_month, total_amount 
            FROM monthly_bills 
            WHERE status = 'finalized' AND YEAR(billing_month) = %s
            ORDER BY billing_month ASC
        """, (year,))
        rows = cursor.fetchall()

    if not rows:
        return create_empty_chart(f"Chưa có hóa đơn đã chốt trong năm {year}")

    months = [r['billing_month'].strftime('T%m/%Y') for r in rows]
    amounts = [float(r['total_amount']) for r in rows]

    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=120)
    fig.patch.set_facecolor('#ffffff')
    ax.set_facecolor('#ffffff')

    bars = ax.bar(months, amounts, color=PALETTE['primary'], width=0.55, edgecolor='none', zorder=3, alpha=0.9)
    
    # Grid and styling
    ax.grid(axis='y', linestyle='--', alpha=0.6, color=PALETTE['grid'], zorder=0)
    ax.set_axisbelow(True)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color(PALETTE['grid'])
    ax.spines['bottom'].set_color(PALETTE['grid'])
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(currency_formatter))

    ax.set_title(f"Tổng Chi Phí Sinh Hoạt Theo Tháng (Năm {year})", fontsize=14, weight='bold', color=PALETTE['text'], pad=16)
    ax.set_ylabel("Chi phí (VNĐ)", fontsize=11, color=PALETTE['muted'], labelpad=10)
    ax.tick_params(colors=PALETTE['muted'], labelsize=10)

    # Bar value labels on top
    for bar in bars:
        h = bar.get_height()
        if h > 0:
            formatted = f"{h/1_000_000:.2f} tr" if h >= 1_000_000 else f"{int(h):,} đ"
            ax.annotate(formatted,
                        xy=(bar.get_x() + bar.get_width() / 2, h),
                        xytext=(0, 4), textcoords="offset points",
                        ha='center', va='bottom', fontsize=9, weight='bold', color=PALETTE['text'])

    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=120, bbox_inches='tight')
    plt.close(fig)
    buf.seek(0)
    return buf

def generate_structure_pie_chart(month_str=None, year=None):
    """
    Biểu đồ 2: Cơ cấu chi phí (Biểu đồ tròn/donut)
    SRS UI-06: Tỷ trọng tiền phòng, điện, nước, internet, khác.
    """
    if month_str:
        first_day, _ = parse_month_range(month_str)
        title_suffix = f"Tháng {first_day.strftime('%m/%Y')}"
        query = """
            SELECT e.category, SUM(e.amount) AS total
            FROM expenses e
            JOIN monthly_bills b ON e.bill_id = b.bill_id
            WHERE b.status = 'finalized' AND b.billing_month = %s
            GROUP BY e.category
        """
        params = [first_day]
    else:
        if not year:
            year = date.today().year
        title_suffix = f"Năm {year}"
        query = """
            SELECT e.category, SUM(e.amount) AS total
            FROM expenses e
            JOIN monthly_bills b ON e.bill_id = b.bill_id
            WHERE b.status = 'finalized' AND YEAR(b.billing_month) = %s
            GROUP BY e.category
        """
        params = [year]

    with get_db_cursor() as cursor:
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()

    if not rows or sum(float(r['total']) for r in rows) == 0:
        return create_empty_chart(f"Chưa có dữ liệu cơ cấu chi phí ({title_suffix})")

    totals = [float(r['total']) for r in rows]
    labels = [VALID_CATEGORIES.get(r['category'], r['category']) for r in rows]
    colors = [CATEGORY_COLORS.get(r['category'], '#94a3b8') for r in rows]

    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=120)
    fig.patch.set_facecolor('#ffffff')

    wedges, texts, autotexts = ax.pie(
        totals,
        labels=labels,
        autopct='%1.1f%%',
        startangle=140,
        colors=colors,
        pctdistance=0.75,
        wedgeprops=dict(width=0.45, edgecolor='white', linewidth=2)  # Donut chart
    )

    for text in texts:
        text.set_color(PALETTE['text'])
        text.set_fontsize(10)
    for autotext in autotexts:
        autotext.set_color('white')
        autotext.set_weight('bold')
        autotext.set_fontsize(9)

    ax.set_title(f"Cơ Cấu Chi Phí Sinh Hoạt ({title_suffix})", fontsize=14, weight='bold', color=PALETTE['text'], pad=16)

    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=120, bbox_inches='tight')
    plt.close(fig)
    buf.seek(0)
    return buf

def generate_trend_line_chart(year=None):
    """
    Biểu đồ 3: Xu hướng chi phí (Biểu đồ đường)
    SRS UI-06: Trục X: Tháng, Trục Y: Tổng chi phí
    """
    if not year:
        year = date.today().year

    with get_db_cursor() as cursor:
        cursor.execute("""
            SELECT billing_month, total_amount 
            FROM monthly_bills 
            WHERE status = 'finalized' AND YEAR(billing_month) = %s
            ORDER BY billing_month ASC
        """, (year,))
        rows = cursor.fetchall()

    if not rows or len(rows) < 1:
        return create_empty_chart(f"Chưa có dữ liệu xu hướng cho năm {year}")

    months = [r['billing_month'].strftime('T%m/%Y') for r in rows]
    amounts = [float(r['total_amount']) for r in rows]

    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=120)
    fig.patch.set_facecolor('#ffffff')
    ax.set_facecolor('#ffffff')

    # Plot line & filled area
    ax.plot(months, amounts, color=PALETTE['secondary'], marker='o', linewidth=2.5, markersize=7, zorder=4)
    ax.fill_between(months, amounts, color=PALETTE['secondary'], alpha=0.15, zorder=2)

    ax.grid(axis='both', linestyle='--', alpha=0.5, color=PALETTE['grid'], zorder=0)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color(PALETTE['grid'])
    ax.spines['bottom'].set_color(PALETTE['grid'])
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(currency_formatter))

    ax.set_title(f"Xu Hướng Chi Phí Sinh Hoạt Qua Các Tháng (Năm {year})", fontsize=14, weight='bold', color=PALETTE['text'], pad=16)
    ax.set_ylabel("Tổng chi phí (VNĐ)", fontsize=11, color=PALETTE['muted'], labelpad=10)
    ax.tick_params(colors=PALETTE['muted'], labelsize=10)

    for m, val in zip(months, amounts):
        formatted = f"{val/1_000_000:.2f} tr" if val >= 1_000_000 else f"{int(val):,} đ"
        ax.annotate(formatted,
                    xy=(m, val),
                    xytext=(0, 7), textcoords="offset points",
                    ha='center', va='bottom', fontsize=9, weight='bold', color=PALETTE['text'])

    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=120, bbox_inches='tight')
    plt.close(fig)
    buf.seek(0)
    return buf
