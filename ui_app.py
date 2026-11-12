import dash
from dash import Input, Output, State
import dash_bootstrap_components as dbc
from ui.layout import build_layout, NAV_ITEMS
from ui.pages import (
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
        "/static/css/style.css",
    ]

    dash_app = dash.Dash(
        __name__,
        server=flask_app,
        url_base_pathname="/",
        external_stylesheets=external_stylesheets,
        suppress_callback_exceptions=True,
        title="Quản lý & Phân tích chi phí sinh hoạt phòng trọ",
    )

    dash_app.layout = build_layout()

    # Router callback: render page layout and highlight active sidebar item
    nav_outputs = [Output(item["id"], "className") for item in NAV_ITEMS]

    @dash_app.callback(
        Output("page-content", "children"),
        Output("app-sidebar", "className", allow_duplicate=True),
        *nav_outputs,
        Input("url", "pathname"),
        prevent_initial_call="initial_duplicate",
    )
    def route_page(pathname):
        path = pathname or "/"
        route_map = {
            "/": dashboard.layout,
            "/dashboard": dashboard.layout,
            "/members": members.layout,
            "/expenses": expenses.layout,
            "/bills": bills.layout,
            "/payments": payments.layout,
            "/statistics": statistics.layout,
            "/history": history.layout,
            "/settings": settings.layout,
        }
        page_fn = route_map.get(path, dashboard.layout)
        active_href = "/" if path in ("/", "/dashboard") else path

        nav_classes = [
            "nav-link-custom active" if item["href"] == active_href else "nav-link-custom"
            for item in NAV_ITEMS
        ]
        return page_fn(), "sidebar", *nav_classes

    # Theme toggle callback (updates store)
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

    # Apply theme to document.documentElement via clientside callback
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

    # Mobile sidebar toggle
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

    # Register callbacks for all 8 pages
    for page_mod in ALL_PAGES:
        page_mod.register_callbacks(dash_app)

    return dash_app

