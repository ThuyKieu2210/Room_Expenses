from flask import session
from dash import html, Input, Output, State, no_update
import dash_bootstrap_components as dbc
from models import get_all_settings, update_setting, change_user_password
from ui.helpers import make_toast, is_authenticated


def layout():
    return html.Div([
        html.Div(
            className="d-flex align-items-center justify-content-between mb-4 flex-wrap gap-3",
            children=[
                html.Div([
                    html.H2("Cài đặt phòng trọ", className="h4 fw-bold mb-1"),
                    html.Div("Quản lý các thông tin cơ bản và định mức chi phí sinh hoạt mặc định", className="text-muted small"),
                ]),
                dbc.Button(
                    [html.I(className="bi bi-floppy-fill me-2"), "Lưu cài đặt"],
                    id="btn-save-settings",
                    className="btn-primary-custom",
                    n_clicks=0,
                ),
            ],
        ),

        dbc.Row(
            className="g-4",
            children=[
                dbc.Col([
                    html.Div(
                        className="custom-card",
                        children=[
                            html.Div([html.I(className="bi bi-building text-primary me-2"), "Thông tin phòng trọ"], className="card-title-text mb-3"),
                            html.Div([
                                dbc.Label("Tên phòng trọ / Căn hộ", className="form-label-custom"),
                                dbc.Input(id="set-room-name", placeholder="Ví dụ: Phòng 302 - Nhà trọ Bình Minh", className="form-control-custom"),
                            ], className="mb-3"),
                            html.Div([
                                dbc.Label("Địa chỉ phòng trọ", className="form-label-custom"),
                                dbc.Input(id="set-room-address", placeholder="Ví dụ: 123 Đường Cầu Giấy, Hà Nội", className="form-control-custom"),
                            ], className="mb-2"),
                        ],
                    ),
                    html.Div(
                        className="custom-card",
                        children=[
                            html.Div([html.I(className="bi bi-tag-fill text-warning me-2"), "Định mức chi phí mặc định (VNĐ)"], className="card-title-text mb-3"),
                            dbc.Row(
                                className="g-3",
                                children=[
                                    dbc.Col([
                                        dbc.Label("Tiền phòng cố định / tháng", className="form-label-custom"),
                                        dbc.Input(id="set-default-rent", type="number", className="form-control-custom"),
                                    ], xs=12, sm=6),
                                    dbc.Col([
                                        dbc.Label("Đơn giá điện (VNĐ / kWh)", className="form-label-custom"),
                                        dbc.Input(id="set-elec-price", type="number", className="form-control-custom"),
                                    ], xs=12, sm=6),
                                    dbc.Col([
                                        dbc.Label("Đơn giá nước (VNĐ / m3)", className="form-label-custom"),
                                        dbc.Input(id="set-water-price", type="number", className="form-control-custom"),
                                    ], xs=12, sm=6),
                                    dbc.Col([
                                        dbc.Label("Tiền Internet (VNĐ / tháng)", className="form-label-custom"),
                                        dbc.Input(id="set-internet-fee", type="number", className="form-control-custom"),
                                    ], xs=12, sm=6),
                                ],
                            ),
                            html.Div([
                                html.I(className="bi bi-info-circle me-1"),
                                "Lưu ý: Thay đổi định mức chỉ áp dụng cho các khoản chi mới, không làm thay đổi các hóa đơn đã chốt trong quá khứ.",
                            ], className="small text-muted mt-3"),
                        ],
                    ),
                ], xs=12, lg=7),

                dbc.Col([
                    html.Div(
                        className="custom-card",
                        children=[
                            html.Div([html.I(className="bi bi-sliders text-info me-2"), "Quy tắc hệ thống"], className="card-title-text mb-3"),
                            html.Div([
                                dbc.Label("Quy tắc chia tiền", className="form-label-custom"),
                                dbc.Input(value="Chia theo số ngày ở trong tháng của từng thành viên", readonly=True, className="form-control-custom bg-light"),
                            ], className="mb-3"),
                            html.Div([
                                dbc.Label("Đơn vị tiền tệ", className="form-label-custom"),
                                dbc.Input(value="Đồng Việt Nam (VNĐ - đ)", readonly=True, className="form-control-custom bg-light"),
                            ], className="mb-3"),
                            html.Div([
                                dbc.Label("Định dạng ngày tháng", className="form-label-custom"),
                                dbc.Input(value="dd/MM/yyyy", readonly=True, className="form-control-custom bg-light"),
                            ]),
                        ],
                    ),
                    html.Div(
                        className="custom-card",
                        children=[
                            html.Div([html.I(className="bi bi-shield-lock-fill text-primary me-2"), "Đổi mật khẩu tài khoản"], className="card-title-text mb-3"),
                            html.Div(id="pwd-change-alert"),
                            html.Div([
                                dbc.Label("Mật khẩu hiện tại", className="form-label-custom"),
                                dbc.Input(id="set-cur-password", type="password", placeholder="Nhập mật khẩu hiện tại", className="form-control-custom"),
                            ], className="mb-3"),
                            html.Div([
                                dbc.Label("Mật khẩu mới", className="form-label-custom"),
                                dbc.Input(id="set-new-password", type="password", placeholder="Ít nhất 6 ký tự", className="form-control-custom"),
                            ], className="mb-3"),
                            html.Div([
                                dbc.Label("Xác nhận mật khẩu mới", className="form-label-custom"),
                                dbc.Input(id="set-confirm-password", type="password", placeholder="Nhập lại mật khẩu mới", className="form-control-custom"),
                            ], className="mb-3"),
                            dbc.Button(
                                [html.I(className="bi bi-key-fill me-2"), "Cập nhật mật khẩu"],
                                id="btn-change-password",
                                className="btn-secondary-custom w-100 justify-content-center",
                                n_clicks=0,
                            ),
                        ],
                    ),
                ], xs=12, lg=5),
            ],
        ),
    ])


def register_callbacks(dash_app):
    @dash_app.callback(
        Output("set-room-name", "value"),
        Output("set-room-address", "value"),
        Output("set-default-rent", "value"),
        Output("set-elec-price", "value"),
        Output("set-water-price", "value"),
        Output("set-internet-fee", "value"),
        Input("url", "pathname"),
    )
    def load_settings(pathname):
        if not is_authenticated() or pathname != "/settings":
            return (no_update,) * 6
        s = get_all_settings()
        return (
            s.get("room_name", ""),
            s.get("room_address", ""),
            s.get("default_room_rent", "3000000"),
            s.get("default_electricity_price", "3500"),
            s.get("default_water_price", "25000"),
            s.get("default_internet_fee", "100000"),
        )

    @dash_app.callback(
        Output("sidebar-brand-title", "children"),
        Output("toast-container", "children", allow_duplicate=True),
        Input("btn-save-settings", "n_clicks"),
        State("set-room-name", "value"),
        State("set-room-address", "value"),
        State("set-default-rent", "value"),
        State("set-elec-price", "value"),
        State("set-water-price", "value"),
        State("set-internet-fee", "value"),
        prevent_initial_call=True,
    )
    def save_settings(n_clicks, room_name, address, rent, elec, water, internet):
        if not n_clicks or not is_authenticated():
            return no_update, no_update
        try:
            updates = {
                "room_name": (room_name or "").strip(),
                "room_address": (address or "").strip(),
                "default_room_rent": str(rent or "3000000"),
                "default_electricity_price": str(elec or "3500"),
                "default_water_price": str(water or "25000"),
                "default_internet_fee": str(internet or "100000"),
            }
            for k, v in updates.items():
                update_setting(k, v)
            brand = updates["room_name"] or "Phòng 302"
            return brand, make_toast("Đã lưu cấu hình phòng trọ thành công!", "success")
        except Exception as exc:
            return no_update, make_toast(f"Lỗi khi lưu cài đặt: {exc}", "danger")

    @dash_app.callback(
        Output("pwd-change-alert", "children"),
        Output("set-cur-password", "value"),
        Output("set-new-password", "value"),
        Output("set-confirm-password", "value"),
        Output("toast-container", "children", allow_duplicate=True),
        Input("btn-change-password", "n_clicks"),
        State("set-cur-password", "value"),
        State("set-new-password", "value"),
        State("set-confirm-password", "value"),
        prevent_initial_call=True,
    )
    def handle_change_password(n_clicks, cur_pw, new_pw, conf_pw):
        if not n_clicks or not is_authenticated():
            return no_update, no_update, no_update, no_update, no_update

        if not cur_pw or not new_pw:
            return dbc.Alert("Vui lòng nhập đầy đủ mật khẩu hiện tại và mật khẩu mới.", color="danger", className="py-2 small"), no_update, no_update, no_update, no_update
        if len(new_pw) < 6:
            return dbc.Alert("Mật khẩu mới phải có ít nhất 6 ký tự.", color="danger", className="py-2 small"), no_update, no_update, no_update, no_update
        if new_pw != (conf_pw or ""):
            return dbc.Alert("Mật khẩu xác nhận không khớp.", color="danger", className="py-2 small"), no_update, no_update, no_update, no_update

        try:
            change_user_password(session["user_id"], cur_pw, new_pw)
            return None, "", "", "", make_toast("Đổi mật khẩu thành công!", "success")
        except (ValueError, KeyError) as exc:
            return dbc.Alert(str(exc), color="danger", className="py-2 small"), no_update, no_update, no_update, no_update
        except Exception as exc:
            return dbc.Alert(f"Lỗi hệ thống: {exc}", color="danger", className="py-2 small"), no_update, no_update, no_update, no_update
