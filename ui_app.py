import dash
from flask import session
from dash import html, Input, Output, State, no_update
import dash_bootstrap_components as dbc
from models import get_user_by_id
from ui.layout import build_layout, NAV_ITEMS
from ui.helpers import make_toast
from ui.styles import CSS
from ui.pages import (
    auth,
    dashboard,
    members,
    expenses,
    bills,
    payments,
    statistics,
    history,
    settings,
    ALL_PAGES,
)

def create_dash_app(flask_app):
    external_stylesheets = [
        "https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap",
        dbc.themes.BOOTSTRAP,
        "https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css",
    ]

    dash_app = dash.Dash(
        __name__,
        server=flask_app,
        url_base_pathname="/",
        external_stylesheets=external_stylesheets,
        suppress_callback_exceptions=True,
        title="Quản lý & Phân tích chi phí sinh hoạt phòng trọ",
    )

    dash_app.index_string = (
        "<!DOCTYPE html>\n<html>\n<head>\n"
        "{%metas%}\n<title>{%title%}</title>\n{%favicon%}\n{%css%}\n"
        f"<style>{CSS}</style>\n"
        "</head>\n<body>\n{%app_entry%}\n<footer>\n{%config%}\n{%scripts%}\n{%renderer%}\n</footer>\n</body>\n</html>"
    )

    dash_app.layout = build_layout()

    nav_outputs = [Output(item["id"], "className") for item in NAV_ITEMS]

    @dash_app.callback(
        Output("page-content", "children"),
        Output("app-sidebar", "className", allow_duplicate=True),
        Output("app-sidebar", "style"),
        Output("app-navbar", "style"),
        Output("app-main-wrapper", "className"),
        Output("navbar-user-badge", "children"),
        *nav_outputs,
        Input("url", "pathname"),
        Input("refresh-trigger", "data"),
        prevent_initial_call="initial_duplicate",
    )
    def route_page(pathname, _refresh):
        path = pathname or "/"
        user_id = session.get("user_id")
        user = get_user_by_id(user_id) if user_id else None

        if not user:
            if user_id:
                session.clear()
            page_fn = auth.register_layout if path == "/register" else auth.login_layout
            nav_classes = ["nav-link-custom" for _ in NAV_ITEMS]
            return (
                page_fn(),
                "sidebar",
                {"display": "none"},
                {"display": "none"},
                "main-wrapper auth-mode",
                "",
                *nav_classes,
            )

        route_map = {
            "/": dashboard.layout,
            "/dashboard": dashboard.layout,
            "/login": dashboard.layout,
            "/register": dashboard.layout,
            "/members": members.layout,
            "/expenses": expenses.layout,
            "/bills": bills.layout,
            "/payments": payments.layout,
            "/statistics": statistics.layout,
            "/history": history.layout,
            "/settings": settings.layout,
        }
        page_fn = route_map.get(path, dashboard.layout)
        active_href = "/" if path in ("/", "/dashboard", "/login", "/register") else path

        nav_classes = [
            "nav-link-custom active" if item["href"] == active_href else "nav-link-custom"
            for item in NAV_ITEMS
        ]
        user_badge = [
            html.Div(
                user["full_name"][0].upper(),
                className="user-avatar-dot",
            ),
            html.Span(user["full_name"], className="fw-semibold small d-none d-sm-inline"),
        ]
        return (
            page_fn(),
            "sidebar",
            {},
            {},
            "main-wrapper",
            user_badge,
            *nav_classes,
        )

    @dash_app.callback(
        Output("url", "pathname", allow_duplicate=True),
        Output("refresh-trigger", "data", allow_duplicate=True),
        Output("toast-container", "children", allow_duplicate=True),
        Input("btn-logout", "n_clicks"),
        State("refresh-trigger", "data"),
        prevent_initial_call=True,
    )
    def handle_logout(n_clicks, refresh_val):
        if not n_clicks:
            return no_update, no_update, no_update
        session.clear()
        return "/login", (refresh_val or 0) + 1, make_toast("Đã đăng xuất tài khoản.", "info")

    @dash_app.callback(
        Output("theme-store", "data"),
        Input("theme-toggle-btn", "n_clicks"),
        State("theme-store", "data"),
        prevent_initial_call=True,
    )
    def toggle_theme(n_clicks, current_theme):
        if not n_clicks:
            return current_theme or "light"
        return "dark" if current_theme != "dark" else "light"

    dash_app.clientside_callback(
        """
        function(theme) {
            const t = theme || 'light';
            document.documentElement.setAttribute('data-theme', t);
            return t === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-stars-fill';
        }
        """,
        Output("theme-icon", "className"),
        Input("theme-store", "data"),
    )

    @dash_app.callback(
        Output("app-sidebar", "className"),
        Input("mobile-sidebar-toggle", "n_clicks"),
        State("app-sidebar", "className"),
        prevent_initial_call=True,
    )
    def toggle_mobile_sidebar(n_clicks, cur_cls):
        if not n_clicks:
            return cur_cls or "sidebar"
        return "sidebar" if "mobile-open" in (cur_cls or "") else "sidebar mobile-open"

    for page_mod in ALL_PAGES:
        page_mod.register_callbacks(dash_app)

    return dash_app
