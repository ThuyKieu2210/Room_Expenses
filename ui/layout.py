from datetime import date
from dash import html, dcc
import dash_bootstrap_components as dbc

NAV_ITEMS = [
    {"href": "/", "icon": "bi-grid-1x2-fill", "label": "Tổng quan", "id": "nav-dashboard"},
    {"href": "/members", "icon": "bi-people-fill", "label": "Thành viên", "id": "nav-members"},
    {"href": "/expenses", "icon": "bi-receipt-cutoff", "label": "Chi phí", "id": "nav-expenses"},
    {"href": "/bills", "icon": "bi-calculator-fill", "label": "Hóa đơn & Chia tiền", "id": "nav-bills"},
    {"href": "/payments", "icon": "bi-wallet2", "label": "Thanh toán", "id": "nav-payments"},
    {"href": "/statistics", "icon": "bi-bar-chart-fill", "label": "Thống kê & Biểu đồ", "id": "nav-statistics"},
    {"href": "/history", "icon": "bi-clock-history", "label": "Lịch sử & Xuất file", "id": "nav-history"},
    {"href": "/settings", "icon": "bi-gear-fill", "label": "Cài đặt", "id": "nav-settings"},
]


def build_layout():
    default_month = date.today().strftime("%Y-%m")

    sidebar = html.Aside(
        id="app-sidebar",
        className="sidebar",
        children=[
            html.Div(
                className="sidebar-header",
                children=[
                    html.Div(html.I(className="bi bi-house-door-fill"), className="brand-icon"),
                    html.Div([
                        html.Div("Phòng 302", id="sidebar-brand-title", className="brand-title"),
                        html.Div("Quản lý chi phí phòng trọ", className="brand-subtitle"),
                    ]),
                ],
            ),
            html.Nav(
                className="sidebar-nav",
                children=[
                    dcc.Link(
                        [html.I(className=f"bi {item['icon']}"), html.Span(item["label"])],
                        href=item["href"],
                        id=item["id"],
                        className="nav-link-custom",
                    )
                    for item in NAV_ITEMS
                ],
            ),
            html.Div(
                className="sidebar-footer",
                children=[
                    html.Div("Python Dash + Flask + MySQL"),
                    html.Span("v1.0", className="badge bg-primary"),
                ],
            ),
        ],
    )

    navbar = html.Header(
        id="app-navbar",
        className="top-navbar",
        children=[
            html.Div(
                className="d-flex align-items-center gap-3",
                children=[
                    dbc.Button(
                        html.I(className="bi bi-list"),
                        id="mobile-sidebar-toggle",
                        size="sm",
                        color="secondary",
                        outline=True,
                        className="d-lg-none",
                        n_clicks=0,
                    ),
                    html.Div(
                        html.H1("Hệ thống Quản lý Chi phí Sinh hoạt", id="navbar-page-title"),
                        className="page-title-box",
                    ),
                ],
            ),
            html.Div(
                className="top-actions",
                children=[
                    html.Div(
                        className="month-picker-wrap",
                        title="Chọn tháng làm việc",
                        children=[
                            html.I(className="bi bi-calendar-event text-primary"),
                            dbc.Input(
                                id="global-month-picker",
                                type="month",
                                value=default_month,
                                className="border-0 bg-transparent p-0",
                                style={"width": "140px", "fontWeight": "600", "fontSize": "14px", "boxShadow": "none"},
                            ),
                        ],
                    ),
                    html.Div(id="navbar-user-badge", className="user-pill"),
                    dbc.Button(
                        [html.I(className="bi bi-box-arrow-right"), html.Span("Đăng xuất", className="d-none d-md-inline ms-1")],
                        id="btn-logout",
                        className="btn-secondary-custom py-1 px-2",
                        title="Đăng xuất",
                        n_clicks=0,
                    ),
                    html.Button(
                        html.I(className="bi bi-moon-stars-fill", id="theme-icon"),
                        id="theme-toggle-btn",
                        className="theme-toggle-btn",
                        title="Chuyển chế độ sáng/tối",
                        n_clicks=0,
                    ),
                ],
            ),
        ],
    )

    main_wrapper = html.Div(
        id="app-main-wrapper",
        className="main-wrapper",
        children=[
            navbar,
            html.Main(id="page-content", className="page-content"),
        ],
    )

    return html.Div(
        className="app-container",
        children=[
            dcc.Location(id="url", refresh=False),
            dcc.Store(id="refresh-trigger", data=0),
            dcc.Store(id="theme-store", data="light", storage_type="local"),
            sidebar,
            main_wrapper,
            html.Div(id="toast-container", className="toast-container-custom"),
        ],
    )
