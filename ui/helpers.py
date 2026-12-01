from datetime import datetime, date
from flask import session
from dash import html
import dash_bootstrap_components as dbc


def is_authenticated():
    return bool(session.get("user_id"))

def format_currency(amount):
    if amount is None:
        return "0 đ"
    try:
        val = int(round(float(amount)))
        return f"{val:,.0f} đ".replace(",", ".")
    except Exception:
        return "0 đ"

def format_date(val):
    if not val:
        return "—"
    if isinstance(val, (datetime, date)):
        return val.strftime("%d/%m/%Y")
    try:
        d = datetime.strptime(str(val)[:10], "%Y-%m-%d")
        return d.strftime("%d/%m/%Y")
    except Exception:
        return str(val)

def format_datetime(val):
    if not val:
        return "—"
    if isinstance(val, datetime):
        return val.strftime("%d/%m/%Y %H:%M")
    try:
        d = datetime.strptime(str(val)[:19], "%Y-%m-%d %H:%M:%S")
        return d.strftime("%d/%m/%Y %H:%M")
    except Exception:
        return str(val)

def format_month(month_str):
    if not month_str:
        return "—"
    if isinstance(month_str, (datetime, date)):
        return month_str.strftime("%m/%Y")
    parts = str(month_str).split("-")
    if len(parts) >= 2:
        return f"{parts[1]}/{parts[0]}"
    return str(month_str)

def status_badge(status, kind="bill"):
    if kind == "bill":
        mapping = {
            "draft": ("badge-custom badge-draft", "bi-pencil-fill", "Nháp"),
            "finalized": ("badge-custom badge-finalized", "bi-lock-fill", "Đã chốt"),
            "cancelled": ("badge-custom badge-cancelled", "bi-x-circle-fill", "Đã hủy"),
        }
        cls, icon, label = mapping.get(status, ("badge-custom badge-draft", "bi-question-circle", status))
    elif kind == "payment":
        mapping = {
            "unpaid": ("badge-custom badge-unpaid", "bi-exclamation-circle", "Chưa thanh toán"),
            "partial": ("badge-custom badge-partial", "bi-clock-history", "Thanh toán một phần"),
            "paid": ("badge-custom badge-paid", "bi-check-circle-fill", "Đã thanh toán"),
        }
        cls, icon, label = mapping.get(status, ("badge-custom badge-unpaid", "bi-question-circle", status))
    else:  # member
        if status:
            cls, icon, label = "badge-custom badge-active", "bi-check-circle-fill", "Đang ở"
        else:
            cls, icon, label = "badge-custom badge-left", "bi-dash-circle", "Đã rời phòng"

    return html.Span([html.I(className=f"bi {icon} me-1"), label], className=cls)

def stat_card(label, value, sub="", icon="bi-cash-stack", tone="primary"):
    return html.Div(
        className="stat-card h-100",
        children=[
            html.Div(html.I(className=f"bi {icon}"), className=f"stat-icon {tone}"),
            html.Div(
                className="stat-info",
                children=[
                    html.Div(label, className="stat-label"),
                    html.Div(value, className="stat-value"),
                    html.Div(sub, className="stat-sub") if sub else None,
                ],
            ),
        ],
    )

def empty_state(icon_cls, message, action_btn=None):
    children = [
        html.Div(html.I(className=f"bi {icon_cls}"), className="empty-state-icon"),
        html.Div(message, className="empty-state-text"),
    ]
    if action_btn is not None:
        children.append(action_btn)
    return html.Div(children, className="empty-state")

def make_toast(message, tone="info"):
    icon_map = {
        "success": "bi-check-circle-fill text-success",
        "danger": "bi-exclamation-triangle-fill text-danger",
        "warning": "bi-exclamation-circle-fill text-warning",
        "info": "bi-info-circle-fill text-primary",
    }
    title_map = {
        "success": "Thành công",
        "danger": "Lỗi",
        "warning": "Cảnh báo",
        "info": "Thông báo",
    }
    return dbc.Toast(
        message,
        header=html.Span([html.I(className=f"bi {icon_map.get(tone, icon_map['info'])} me-2"), title_map.get(tone, "Thông báo")]),
        is_open=True,
        dismissable=True,
        duration=4000,
        className="mb-2 shadow",
    )

