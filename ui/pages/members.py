from datetime import date
from dash import html, dcc, Input, Output, State, ALL, ctx, no_update
import dash_bootstrap_components as dbc
from models import (
    get_members, get_member_by_id, create_member,
    update_member, record_member_move_out, delete_member
)
from ui.helpers import format_date, status_badge, empty_state, make_toast, is_authenticated


def layout():
    today_str = date.today().strftime("%Y-%m-%d")
    return html.Div([
        html.Div(
            className="d-flex align-items-center justify-content-between mb-4 flex-wrap gap-3",
            children=[
                html.Div([
                    html.H2("Quản lý thành viên", className="h4 fw-bold mb-1"),
                    html.Div("Danh sách người ở trọ và thời gian lưu trú dùng để phân bổ tiền phòng", className="text-muted small"),
                ]),
                dbc.Button(
                    [html.I(className="bi bi-person-plus-fill me-2"), "Thêm thành viên"],
                    id="btn-open-add-member",
                    className="btn-primary-custom",
                    n_clicks=0,
                ),
            ],
        ),

        # Filter card
        html.Div(
            className="custom-card mb-4",
            style={"padding": "16px 20px"},
            children=dbc.Row(
                className="g-3 align-items-center",
                children=[
                    dbc.Col(
                        dbc.InputGroup([
                            dbc.InputGroupText(html.I(className="bi bi-search text-muted"), className="bg-transparent border-end-0"),
                            dbc.Input(id="member-search-input", placeholder="Tìm theo tên hoặc số điện thoại...", debounce=True, className="form-control-custom border-start-0"),
                        ]),
                        xs=12, md=6, lg=4,
                    ),
                    dbc.Col(
                        dbc.Select(
                            id="member-status-filter",
                            options=[
                                {"label": "Tất cả trạng thái", "value": ""},
                                {"label": "Đang ở trọ", "value": "active"},
                                {"label": "Đã rời phòng", "value": "left"},
                            ],
                            value="",
                            className="form-select-custom",
                        ),
                        xs=12, md=4, lg=3,
                    ),
                ],
            ),
        ),

        # Table container
        html.Div(id="members-table-container", className="custom-card"),

        # Store for editing / moveout / delete IDs
        dcc.Store(id="member-edit-id-store", data=None),
        dcc.Store(id="member-action-id-store", data=None),

        # Modal Add / Edit Member
        dbc.Modal(
            id="member-modal",
            centered=True,
            is_open=False,
            children=[
                dbc.ModalHeader(dbc.ModalTitle(id="member-modal-title", children="Thêm thành viên mới")),
                dbc.ModalBody([
                    html.Div([
                        dbc.Label(["Họ và tên ", html.Span("*", className="text-danger")], className="form-label-custom"),
                        dbc.Input(id="member-name-input", placeholder="Nguyễn Văn A", className="form-control-custom"),
                        html.Div(id="member-name-err", className="text-danger small mt-1"),
                    ], className="mb-3"),
                    html.Div([
                        dbc.Label("Số điện thoại", className="form-label-custom"),
                        dbc.Input(id="member-phone-input", type="tel", placeholder="0912345678", className="form-control-custom"),
                    ], className="mb-3"),
                    html.Div([
                        dbc.Label(["Ngày vào ở ", html.Span("*", className="text-danger")], className="form-label-custom"),
                        dbc.Input(id="member-movein-input", type="date", value=today_str, className="form-control-custom"),
                        html.Div(id="member-movein-err", className="text-danger small mt-1"),
                    ], className="mb-3"),
                    html.Div([
                        dbc.Label("Ngày rời phòng (nếu có)", className="form-label-custom"),
                        dbc.Input(id="member-moveout-input", type="date", className="form-control-custom"),
                        html.Div(id="member-moveout-err", className="text-danger small mt-1"),
                    ], className="mb-2"),
                ]),
                dbc.ModalFooter([
                    dbc.Button("Hủy", id="btn-cancel-member", className="btn-secondary-custom", n_clicks=0),
                    dbc.Button("Lưu thành viên", id="btn-save-member", className="btn-primary-custom", n_clicks=0),
                ]),
            ],
        ),

        # Modal Move Out
        dbc.Modal(
            id="moveout-modal",
            centered=True,
            is_open=False,
            children=[
                dbc.ModalHeader(dbc.ModalTitle("Ghi nhận rời phòng")),
                dbc.ModalBody([
                    html.P(id="moveout-confirm-text"),
                    dbc.Label(["Ngày rời phòng ", html.Span("*", className="text-danger")], className="form-label-custom"),
                    dbc.Input(id="moveout-date-input", type="date", value=today_str, className="form-control-custom"),
                ]),
                dbc.ModalFooter([
                    dbc.Button("Hủy", id="btn-cancel-moveout", className="btn-secondary-custom", n_clicks=0),
                    dbc.Button("Xác nhận", id="btn-confirm-moveout", className="btn-primary-custom", n_clicks=0),
                ]),
            ],
        ),

        # Modal Delete Confirm
        dbc.Modal(
            id="del-member-modal",
            centered=True,
            is_open=False,
            children=[
                dbc.ModalHeader(dbc.ModalTitle("Xác nhận xóa thành viên")),
                dbc.ModalBody(html.P(id="del-member-confirm-text")),
                dbc.ModalFooter([
                    dbc.Button("Hủy", id="btn-cancel-del-member", className="btn-secondary-custom", n_clicks=0),
                    dbc.Button("Xóa thành viên", id="btn-confirm-del-member", color="danger", n_clicks=0),
                ]),
            ],
        ),
    ])


def register_callbacks(dash_app):
    @dash_app.callback(
        Output("members-table-container", "children"),
        Input("member-search-input", "value"),
        Input("member-status-filter", "value"),
        Input("refresh-trigger", "data"),
        Input("url", "pathname"),
    )
    def load_members_table(search, status, _refresh, pathname):
        if not is_authenticated() or pathname != "/members":
            return no_update

        members = get_members(search=search or None, status=status or None)
        if not members:
            return empty_state("bi-people", "Không tìm thấy thành viên nào phù hợp")

        rows = []
        for m in members:
            mid = m["member_id"]
            actions = [
                dbc.Button(
                    html.I(className="bi bi-pencil-square"),
                    id={"type": "btn-edit-member", "index": mid},
                    className="btn-action-icon",
                    title="Chỉnh sửa",
                    n_clicks=0,
                )
            ]
            if m["is_active"]:
                actions.append(
                    dbc.Button(
                        html.I(className="bi bi-box-arrow-right"),
                        id={"type": "btn-moveout-member", "index": mid},
                        className="btn-action-icon",
                        title="Ghi nhận rời phòng",
                        n_clicks=0,
                    )
                )
            actions.append(
                dbc.Button(
                    html.I(className="bi bi-trash"),
                    id={"type": "btn-del-member", "index": mid},
                    className="btn-action-icon danger",
                    title="Xóa thành viên",
                    n_clicks=0,
                )
            )

            rows.append(html.Tr([
                html.Td(html.Strong(f"#{mid}")),
                html.Td(html.Div([
                    html.Div(m["full_name"][0].upper(), className="rounded-circle bg-light d-flex align-items-center justify-content-center text-primary fw-bold", style={"width": "32px", "height": "32px", "fontSize": "13px"}),
                    html.Strong(m["full_name"]),
                ], className="d-flex align-items-center gap-2")),
                html.Td(
                    html.A([html.I(className="bi bi-telephone me-1"), m["phone"]], href=f"tel:{m['phone']}", className="text-decoration-none")
                    if m.get("phone") else html.Span("—", className="text-muted")
                ),
                html.Td(format_date(m["move_in_date"])),
                html.Td(format_date(m["move_out_date"])),
                html.Td(status_badge(m["is_active"], "member")),
                html.Td(actions),
            ]))

        return html.Div(
            className="table-responsive-custom",
            children=html.Table(
                className="table-custom",
                children=[
                    html.Thead(html.Tr([
                        html.Th("Mã TV"), html.Th("Họ và tên"), html.Th("Số điện thoại"),
                        html.Th("Ngày vào ở"), html.Th("Ngày rời phòng"), html.Th("Trạng thái"), html.Th("Thao tác")
                    ])),
                    html.Tbody(rows),
                ],
            ),
        )

    @dash_app.callback(
        Output("member-modal", "is_open"),
        Output("member-modal-title", "children"),
        Output("member-edit-id-store", "data"),
        Output("member-name-input", "value"),
        Output("member-phone-input", "value"),
        Output("member-movein-input", "value"),
        Output("member-moveout-input", "value"),
        Output("member-name-err", "children"),
        Output("member-movein-err", "children"),
        Output("member-moveout-err", "children"),
        Output("refresh-trigger", "data", allow_duplicate=True),
        Output("toast-container", "children", allow_duplicate=True),
        Input("btn-open-add-member", "n_clicks"),
        Input({"type": "btn-edit-member", "index": ALL}, "n_clicks"),
        Input("btn-cancel-member", "n_clicks"),
        Input("btn-save-member", "n_clicks"),
        State("member-edit-id-store", "data"),
        State("member-name-input", "value"),
        State("member-phone-input", "value"),
        State("member-movein-input", "value"),
        State("member-moveout-input", "value"),
        State("refresh-trigger", "data"),
        prevent_initial_call=True,
    )
    def handle_member_modal(
        add_clicks, edit_clicks, cancel_clicks, save_clicks,
        edit_id, name, phone, move_in, move_out, refresh_val
    ):
        if not is_authenticated():
            return (no_update,) * 12
        trig = ctx.triggered_id
        today_str = date.today().strftime("%Y-%m-%d")

        if trig == "btn-open-add-member" and add_clicks:
            return True, "Thêm thành viên mới", None, "", "", today_str, "", "", "", "", no_update, no_update

        if isinstance(trig, dict) and trig.get("type") == "btn-edit-member":
            if not any(edit_clicks):
                return (no_update,) * 12
            mid = trig["index"]
            m = get_member_by_id(mid)
            if not m:
                return (no_update,) * 12
            return (
                True, "Sửa thông tin thành viên", mid,
                m["full_name"], m["phone"] or "",
                m["move_in_date"].strftime("%Y-%m-%d") if m["move_in_date"] else "",
                m["move_out_date"].strftime("%Y-%m-%d") if m["move_out_date"] else "",
                "", "", "", no_update, no_update,
            )

        if trig == "btn-cancel-member":
            return False, no_update, None, no_update, no_update, no_update, no_update, "", "", "", no_update, no_update

        if trig == "btn-save-member" and save_clicks:
            err_name = "" if (name and name.strip()) else "Họ và tên không được để trống"
            err_in = "" if move_in else "Ngày vào ở không được để trống"
            err_out = "Ngày rời phòng không được trước ngày vào ở" if (move_in and move_out and move_out < move_in) else ""

            if err_name or err_in or err_out:
                return True, no_update, edit_id, no_update, no_update, no_update, no_update, err_name, err_in, err_out, no_update, no_update

            try:
                if edit_id:
                    update_member(edit_id, name.strip(), phone, move_in, move_out or None)
                    msg = "Cập nhật thông tin thành viên thành công!"
                else:
                    create_member(name.strip(), phone, move_in, move_out or None)
                    msg = "Thêm thành viên mới thành công!"
                return False, no_update, None, "", "", today_str, "", "", "", "", (refresh_val or 0) + 1, make_toast(msg, "success")
            except Exception as exc:
                return True, no_update, edit_id, no_update, no_update, no_update, no_update, "", "", str(exc), no_update, make_toast(str(exc), "danger")

        return (no_update,) * 12

    @dash_app.callback(
        Output("moveout-modal", "is_open"),
        Output("moveout-confirm-text", "children"),
        Output("member-action-id-store", "data", allow_duplicate=True),
        Output("refresh-trigger", "data", allow_duplicate=True),
        Output("toast-container", "children", allow_duplicate=True),
        Input({"type": "btn-moveout-member", "index": ALL}, "n_clicks"),
        Input("btn-cancel-moveout", "n_clicks"),
        Input("btn-confirm-moveout", "n_clicks"),
        State("member-action-id-store", "data"),
        State("moveout-date-input", "value"),
        State("refresh-trigger", "data"),
        prevent_initial_call=True,
    )
    def handle_moveout(moveout_clicks, _cancel, confirm_clicks, action_id, moveout_date, refresh_val):
        if not is_authenticated():
            return (no_update,) * 5
        trig = ctx.triggered_id
        if isinstance(trig, dict) and trig.get("type") == "btn-moveout-member":
            if not any(moveout_clicks):
                return (no_update,) * 5
            mid = trig["index"]
            m = get_member_by_id(mid)
            if not m:
                return (no_update,) * 5
            return True, html.Span(["Xác nhận thành viên ", html.Strong(m["full_name"]), " rời phòng trọ?"]), mid, no_update, no_update

        if trig == "btn-cancel-moveout":
            return False, no_update, None, no_update, no_update

        if trig == "btn-confirm-moveout" and confirm_clicks and action_id:
            try:
                record_member_move_out(action_id, moveout_date)
                return False, no_update, None, (refresh_val or 0) + 1, make_toast("Đã ghi nhận ngày rời phòng thành công!", "success")
            except Exception as exc:
                return True, no_update, action_id, no_update, make_toast(str(exc), "danger")

        return (no_update,) * 5

    @dash_app.callback(
        Output("del-member-modal", "is_open"),
        Output("del-member-confirm-text", "children"),
        Output("member-action-id-store", "data", allow_duplicate=True),
        Output("refresh-trigger", "data", allow_duplicate=True),
        Output("toast-container", "children", allow_duplicate=True),
        Input({"type": "btn-del-member", "index": ALL}, "n_clicks"),
        Input("btn-cancel-del-member", "n_clicks"),
        Input("btn-confirm-del-member", "n_clicks"),
        State("member-action-id-store", "data"),
        State("refresh-trigger", "data"),
        prevent_initial_call=True,
    )
    def handle_delete_member(del_clicks, _cancel, confirm_clicks, action_id, refresh_val):
        if not is_authenticated():
            return (no_update,) * 5
        trig = ctx.triggered_id
        if isinstance(trig, dict) and trig.get("type") == "btn-del-member":
            if not any(del_clicks):
                return (no_update,) * 5
            mid = trig["index"]
            m = get_member_by_id(mid)
            if not m:
                return (no_update,) * 5
            return True, f'Bạn có chắc chắn muốn xóa thành viên "{m["full_name"]}" (#{mid})? Thao tác này không thể hoàn tác!', mid, no_update, no_update

        if trig == "btn-cancel-del-member":
            return False, no_update, None, no_update, no_update

        if trig == "btn-confirm-del-member" and confirm_clicks and action_id:
            try:
                delete_member(action_id)
                return False, no_update, None, (refresh_val or 0) + 1, make_toast("Đã xóa thành viên thành công!", "success")
            except Exception as exc:
                return False, no_update, None, no_update, make_toast(f"Không thể xóa: {exc}", "danger")

        return (no_update,) * 5

