# pyrefly: ignore[missing-import]
from flask import session
# pyrefly: ignore[missing-import]
from dash import html, dcc, Input, Output, State, ctx, no_update
# pyrefly: ignore[missing-import]
import dash_bootstrap_components as dbc
from models import create_user, authenticate_user
from ui.helpers import make_toast


def _set_session(user):
    session.clear()
    session["user_id"] = user["user_id"]
    session["username"] = user["username"]
    session["full_name"] = user["full_name"]
    session["role"] = user.get("role", "manager")
    session.permanent = True


def _auth_shell(card_title, card_subtitle, form_children):
    return html.Div(
        className="auth-page-wrapper",
        children=[
            html.Div(
                className="auth-card",
                children=[
                    html.Div(
                        className="text-center mb-4",
                        children=[
                            html.Div(
                                html.I(className="bi bi-house-door-fill"),
                                className="brand-icon mx-auto mb-3",
                                style={"width": "54px", "height": "54px", "fontSize": "26px"},
                            ),
                            html.H2(card_title, className="h4 fw-bold mb-1"),
                            html.Div(card_subtitle, className="text-muted small"),
                        ],
                    ),
                    *form_children,
                ],
            )
        ],
    )


def login_layout():
    return _auth_shell(
        "Đăng nhập hệ thống",
        "Quản lý & phân tích chi phí sinh hoạt phòng trọ",
        [
            html.Div(id="login-alert-box"),
            html.Div(
                className="mb-3",
                children=[
                    dbc.Label(["Tên đăng nhập hoặc Email ", html.Span("*", className="text-danger")], className="form-label-custom"),
                    dbc.Input(
                        id="login-username",
                        placeholder="Ví dụ: admin",
                        className="form-control-custom",
                        n_submit=0,
                    ),
                ],
            ),
            html.Div(
                className="mb-3",
                children=[
                    dbc.Label(["Mật khẩu ", html.Span("*", className="text-danger")], className="form-label-custom"),
                    dbc.Input(
                        id="login-password",
                        type="password",
                        placeholder="Nhập mật khẩu",
                        className="form-control-custom",
                        n_submit=0,
                    ),
                ],
            ),
            dbc.Button(
                [html.I(className="bi bi-box-arrow-in-right me-2"), "Đăng nhập"],
                id="btn-login-submit",
                className="btn-primary-custom w-100 justify-content-center py-2 mb-3",
                n_clicks=0,
            ),
            html.Div(
                className="text-center small text-muted mb-3",
                children=[
                    "Chưa có tài khoản? ",
                    dcc.Link("Đăng ký ngay", href="/register", className="fw-bold text-primary text-decoration-none"),
                ],
            ),
            html.Div(
                className="p-2 rounded bg-light border text-center small text-muted",
                children=[
                    html.I(className="bi bi-info-circle me-1 text-primary"),
                    "Tài khoản mẫu (khi chạy seed_data.py): ",
                    html.Strong("admin"), " / ", html.Strong("123456"),
                ],
            ),
        ],
    )


def register_layout():
    return _auth_shell(
        "Đăng ký tài khoản",
        "Tạo tài khoản quản lý chi phí phòng trọ mới",
        [
            html.Div(id="reg-alert-box"),
            html.Div(
                className="mb-3",
                children=[
                    dbc.Label(["Họ và tên ", html.Span("*", className="text-danger")], className="form-label-custom"),
                    dbc.Input(
                        id="reg-fullname",
                        placeholder="Nguyễn Văn An",
                        className="form-control-custom",
                    ),
                ],
            ),
            html.Div(
                className="mb-3",
                children=[
                    dbc.Label(["Tên đăng nhập ", html.Span("*", className="text-danger")], className="form-label-custom"),
                    dbc.Input(
                        id="reg-username",
                        placeholder="Từ 3–50 ký tự (chữ, số, _, ., -)",
                        className="form-control-custom",
                    ),
                ],
            ),
            html.Div(
                className="mb-3",
                children=[
                    dbc.Label("Email (tùy chọn)", className="form-label-custom"),
                    dbc.Input(
                        id="reg-email",
                        type="email",
                        placeholder="email@example.com",
                        className="form-control-custom",
                    ),
                ],
            ),
            dbc.Row(
                className="g-2 mb-3",
                children=[
                    dbc.Col([
                        dbc.Label(["Mật khẩu ", html.Span("*", className="text-danger")], className="form-label-custom"),
                        dbc.Input(
                            id="reg-password",
                            type="password",
                            placeholder="Ít nhất 6 ký tự",
                            className="form-control-custom",
                            n_submit=0,
                        ),
                    ], xs=12, sm=6),
                    dbc.Col([
                        dbc.Label(["Xác nhận ", html.Span("*", className="text-danger")], className="form-label-custom"),
                        dbc.Input(
                            id="reg-confirm-password",
                            type="password",
                            placeholder="Nhập lại mật khẩu",
                            className="form-control-custom",
                            n_submit=0,
                        ),
                    ], xs=12, sm=6),
                ],
            ),
            dbc.Button(
                [html.I(className="bi bi-person-plus-fill me-2"), "Đăng ký tài khoản"],
                id="btn-register-submit",
                className="btn-primary-custom w-100 justify-content-center py-2 mb-3",
                n_clicks=0,
            ),
            html.Div(
                className="text-center small text-muted",
                children=[
                    "Đã có tài khoản? ",
                    dcc.Link("Đăng nhập ngay", href="/login", className="fw-bold text-primary text-decoration-none"),
                ],
            ),
        ],
    )


def register_callbacks(dash_app):
    @dash_app.callback(
        Output("login-alert-box", "children"),
        Output("url", "pathname", allow_duplicate=True),
        Output("refresh-trigger", "data", allow_duplicate=True),
        Output("toast-container", "children", allow_duplicate=True),
        Input("btn-login-submit", "n_clicks"),
        Input("login-username", "n_submit"),
        Input("login-password", "n_submit"),
        State("login-username", "value"),
        State("login-password", "value"),
        State("refresh-trigger", "data"),
        prevent_initial_call=True,
    )
    def handle_login(btn_clicks, u_sub, p_sub, username, password, refresh_val):
        if not (btn_clicks or u_sub or p_sub):
            return no_update, no_update, no_update, no_update

        if not (username and username.strip()) or not password:
            alert = dbc.Alert("Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu.", color="danger", className="py-2 small")
            return alert, no_update, no_update, no_update

        user = authenticate_user(username, password)
        if not user:
            alert = dbc.Alert("Tên đăng nhập hoặc mật khẩu không chính xác.", color="danger", className="py-2 small")
            return alert, no_update, no_update, no_update

        _set_session(user)
        return (
            None,
            "/",
            (refresh_val or 0) + 1,
            make_toast(f"Chào mừng {user['full_name']} đăng nhập thành công!", "success"),
        )

    @dash_app.callback(
        Output("reg-alert-box", "children"),
        Output("url", "pathname", allow_duplicate=True),
        Output("refresh-trigger", "data", allow_duplicate=True),
        Output("toast-container", "children", allow_duplicate=True),
        Input("btn-register-submit", "n_clicks"),
        Input("reg-password", "n_submit"),
        Input("reg-confirm-password", "n_submit"),
        State("reg-fullname", "value"),
        State("reg-username", "value"),
        State("reg-email", "value"),
        State("reg-password", "value"),
        State("reg-confirm-password", "value"),
        State("refresh-trigger", "data"),
        prevent_initial_call=True,
    )
    def handle_register(
        btn_clicks, p_sub, cp_sub,
        fullname, username, email, password, confirm_password, refresh_val
    ):
        if not (btn_clicks or p_sub or cp_sub):
            return no_update, no_update, no_update, no_update

        if not (fullname and fullname.strip()):
            return dbc.Alert("Họ và tên không được để trống.", color="danger", className="py-2 small"), no_update, no_update, no_update
        if not (username and username.strip()):
            return dbc.Alert("Tên đăng nhập không được để trống.", color="danger", className="py-2 small"), no_update, no_update, no_update
        if not password or len(password) < 6:
            return dbc.Alert("Mật khẩu phải có ít nhất 6 ký tự.", color="danger", className="py-2 small"), no_update, no_update, no_update
        if password != (confirm_password or ""):
            return dbc.Alert("Mật khẩu xác nhận không khớp.", color="danger", className="py-2 small"), no_update, no_update, no_update

        try:
            user = create_user(username, password, fullname, email=email)
            _set_session(user)
            return (
                None,
                "/",
                (refresh_val or 0) + 1,
                make_toast(f"Đăng ký thành công! Chào mừng {user['full_name']}.", "success"),
            )
        except (ValueError, FileExistsError) as exc:
            return dbc.Alert(str(exc), color="danger", className="py-2 small"), no_update, no_update, no_update
        except Exception as exc:
            return dbc.Alert(f"Lỗi hệ thống: {exc}", color="danger", className="py-2 small"), no_update, no_update, no_update
