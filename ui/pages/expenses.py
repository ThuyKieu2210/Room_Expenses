from dash import html, dcc, Input, Output, State, ALL, ctx, no_update
import dash_bootstrap_components as dbc
from database import get_db_cursor
from models import (
    get_bill_by_month, get_or_create_bill, get_expenses_by_month,
    create_expense, update_expense, delete_expense, VALID_CATEGORIES
)
from ui.helpers import format_currency, format_month, status_badge, stat_card, empty_state, make_toast, is_authenticated

METER_CATEGORIES = ("electricity", "water")

def layout():
    return html.Div([
        html.Div(
            className="d-flex align-items-center justify-content-between mb-4 flex-wrap gap-3",
            children=[
                html.Div([
                    html.Div([
                        html.H2("Quản lý chi phí", className="h4 fw-bold m-0"),
                        html.Span(id="exp-bill-badge-wrap"),
                    ], className="d-flex align-items-center gap-2 mb-1"),
                    html.Div("Nhập và theo dõi các khoản tiền phòng, điện, nước, Internet theo tháng", className="text-muted small"),
                ]),
                html.Div(
                    className="d-flex gap-2",
                    children=[
                        dcc.Link(
                            [html.I(className="bi bi-calculator me-2"), "Xem hóa đơn & Chia tiền"],
                            href="/bills",
                            className="btn-secondary-custom text-decoration-none",
                        ),
                        dbc.Button(
                            [html.I(className="bi bi-plus-lg me-2"), "Thêm khoản chi"],
                            id="btn-open-add-expense",
                            className="btn-primary-custom",
                            n_clicks=0,
                        ),
                    ],
                ),
            ],
        ),

        html.Div(id="exp-summary-cards"),

        html.Div(
            className="custom-card mb-4",
            style={"padding": "16px 20px"},
            children=dbc.Row(
                className="g-3",
                children=[
                    dbc.Col(
                        dbc.Select(
                            id="exp-cat-filter",
                            options=[{"label": "Tất cả loại chi phí", "value": ""}]
                            + [{"label": v, "value": k} for k, v in VALID_CATEGORIES.items()],
                            value="",
                            className="form-select-custom",
                        ),
                        xs=12, md=4,
                    ),
                    dbc.Col(
                        dbc.Input(id="exp-search-input", placeholder="Tìm theo ghi chú...", debounce=True, className="form-control-custom"),
                        xs=12, md=5,
                    ),
                ],
            ),
        ),

        html.Div(id="expenses-table-container", className="custom-card"),

        dcc.Store(id="exp-edit-id-store", data=None),
        dcc.Store(id="exp-del-id-store", data=None),
        dcc.Store(id="exp-proposed-store", data=None),

        dbc.Modal(
            id="expense-modal",
            centered=True,
            is_open=False,
            children=[
                dbc.ModalHeader(dbc.ModalTitle(id="expense-modal-title", children="Thêm khoản chi mới")),
                dbc.ModalBody([
                    html.Div([
                        dbc.Label(["Tháng áp dụng ", html.Span("*", className="text-danger")], className="form-label-custom"),
                        dbc.Input(id="exp-month-input", type="month", className="form-control-custom"),
                    ], className="mb-3"),
                    html.Div([
                        dbc.Label(["Loại chi phí ", html.Span("*", className="text-danger")], className="form-label-custom"),
                        dbc.Select(
                            id="exp-category-input",
                            options=[{"label": "-- Chọn loại chi phí --", "value": ""}]
                            + [{"label": v, "value": k} for k, v in VALID_CATEGORIES.items()],
                            value="",
                            className="form-select-custom",
                        ),
                        html.Div(id="exp-category-err", className="text-danger small mt-1"),
                    ], className="mb-3"),
                    html.Div([
                        dbc.Label(["Số tiền (VNĐ) ", html.Span("*", className="text-danger")], className="form-label-custom"),
                        dbc.Input(id="exp-amount-input", type="number", min=0, placeholder="Ví dụ: 450000", className="form-control-custom"),
                        html.Div(id="exp-amount-err", className="text-danger small mt-1"),
                    ], className="mb-3"),

                    html.Div(
                        id="exp-meter-section",
                        className="p-3 mb-3 rounded bg-light border",
                        style={"display": "none"},
                        children=[
                            html.Div(id="exp-meter-title", children="Tính theo chỉ số công tơ:", className="small fw-bold text-muted mb-2"),
                            dbc.Row(
                                className="g-2",
                                children=[
                                    dbc.Col([
                                        html.Label("Chỉ số cũ", className="small text-muted"),
                                        dbc.Input(id="exp-old-reading", type="number", step="any", placeholder="0", size="sm"),
                                    ], width=4),
                                    dbc.Col([
                                        html.Label("Chỉ số mới", className="small text-muted"),
                                        dbc.Input(id="exp-new-reading", type="number", step="any", placeholder="0", size="sm"),
                                        html.Div(id="exp-reading-err", className="text-danger small mt-1"),
                                    ], width=4),
                                    dbc.Col([
                                        html.Label("Đơn giá (đ)", className="small text-muted"),
                                        dbc.Input(id="exp-unit-price", type="number", step="any", placeholder="3500", size="sm"),
                                    ], width=4),
                                ],
                            ),
                            html.Div(id="exp-proposal-box", className="mt-2"),
                        ],
                    ),

                    html.Div([
                        dbc.Label(id="exp-note-label", children="Ghi chú bổ sung", className="form-label-custom"),
                        dbc.Input(id="exp-note-input", placeholder="Ví dụ: Thanh toán trước ngày 5...", className="form-control-custom"),
                        html.Div(id="exp-note-err", className="text-danger small mt-1"),
                    ]),
                ]),
                dbc.ModalFooter([
                    dbc.Button("Hủy", id="btn-cancel-expense", className="btn-secondary-custom", n_clicks=0),
                    dbc.Button("Lưu khoản chi", id="btn-save-expense", className="btn-primary-custom", n_clicks=0),
                ]),
            ],
        ),

        dbc.Modal(
            id="del-expense-modal",
            centered=True,
            is_open=False,
            children=[
                dbc.ModalHeader(dbc.ModalTitle("Xác nhận xóa khoản chi")),
                dbc.ModalBody("Bạn có chắc chắn muốn xóa khoản chi này?"),
                dbc.ModalFooter([
                    dbc.Button("Hủy", id="btn-cancel-del-exp", className="btn-secondary-custom", n_clicks=0),
                    dbc.Button("Xóa khoản chi", id="btn-confirm-del-exp", color="danger", n_clicks=0),
                ]),
            ],
        ),
    ])

def register_callbacks(dash_app):
    @dash_app.callback(
        Output("exp-bill-badge-wrap", "children"),
        Output("exp-summary-cards", "children"),
        Output("expenses-table-container", "children"),
        Input("global-month-picker", "value"),
        Input("exp-cat-filter", "value"),
        Input("exp-search-input", "value"),
        Input("refresh-trigger", "data"),
        Input("url", "pathname"),
    )
    def load_expenses_view(month, cat_filter, search_kw, _refresh, pathname):
        if not is_authenticated() or pathname != "/expenses":
            return no_update, no_update, no_update

        if not month:
            from datetime import date
            month = date.today().strftime("%Y-%m")

        bill = get_bill_by_month(month)
        if not bill:
            badge = html.Span("Chưa tạo hóa đơn", className="badge-custom badge-draft")
        else:
            badge = status_badge(bill["status"], "bill")

        items = get_expenses_by_month(month, category=cat_filter or None)
        if search_kw:
            kw = search_kw.lower().strip()
            items = [e for e in items if (e.get("note") and kw in e["note"].lower()) or kw in e["category_name"].lower()]

        total = sum(float(e["amount"] or 0) for e in items)
        count = len(items)
        max_val = max((float(e["amount"] or 0) for e in items), default=0)

        cards = dbc.Row(
            className="g-3 mb-4",
            children=[
                dbc.Col(stat_card("Tổng chi phí tháng", format_currency(total), icon="bi-cash-stack", tone="primary"), xs=12, sm=4),
                dbc.Col(stat_card("Số khoản chi", f"{count} khoản", icon="bi-list-check", tone="success"), xs=12, sm=4),
                dbc.Col(stat_card("Khoản chi lớn nhất", format_currency(max_val), icon="bi-award-fill", tone="warning"), xs=12, sm=4),
            ],
        )

        if not items:
            table_area = empty_state("bi-receipt", f"Chưa có khoản chi nào trong tháng {format_month(month)}")
        else:
            is_locked = bill and bill["status"] == "finalized"
            rows = []
            for e in items:
                eid = e["expense_id"]
                if is_locked:
                    action_cell = html.Span([html.I(className="bi bi-lock-fill me-1"), "Đã khóa"], className="text-muted small")
                else:
                    action_cell = [
                        dbc.Button(html.I(className="bi bi-pencil-square"), id={"type": "btn-edit-exp", "index": eid}, className="btn-action-icon", title="Chỉnh sửa", n_clicks=0),
                        dbc.Button(html.I(className="bi bi-trash"), id={"type": "btn-del-exp", "index": eid}, className="btn-action-icon danger", title="Xóa", n_clicks=0),
                    ]

                rows.append(html.Tr([
                    html.Td(html.Strong(format_month(e.get("billing_month") or month))),
                    html.Td(html.Span([html.I(className="bi bi-tag-fill text-primary me-2"), html.Strong(e["category_name"])])),
                    html.Td(html.Strong(format_currency(e["amount"]), className="text-primary")),
                    html.Td(str(float(e["old_reading"])) if e.get("old_reading") is not None else html.Span("—", className="text-muted")),
                    html.Td(str(float(e["new_reading"])) if e.get("new_reading") is not None else html.Span("—", className="text-muted")),
                    html.Td(format_currency(e["unit_price"]) if e.get("unit_price") is not None else html.Span("—", className="text-muted")),
                    html.Td(e.get("note") or html.Span("—", className="text-muted")),
                    html.Td(action_cell),
                ]))

            table_area = html.Div(
                className="table-responsive-custom",
                children=html.Table(
                    className="table-custom",
                    children=[
                        html.Thead(html.Tr([
                            html.Th("Tháng"), html.Th("Loại chi phí"), html.Th("Số tiền"),
                            html.Th("Chỉ số cũ"), html.Th("Chỉ số mới"), html.Th("Đơn giá"),
                            html.Th("Ghi chú"), html.Th("Thao tác"),
                        ])),
                        html.Tbody(rows),
                    ],
                ),
            )

        return badge, cards, table_area

    @dash_app.callback(
        Output("exp-meter-section", "style"),
        Output("exp-meter-title", "children"),
        Output("exp-unit-price", "placeholder"),
        Output("exp-note-label", "children"),
        Output("exp-note-input", "placeholder"),
        Input("exp-category-input", "value"),
    )
    def toggle_category_fields(cat):
        meter_style = {"display": "block"} if cat in METER_CATEGORIES else {"display": "none"}
        if cat == "electricity":
            meter_title = "Tính theo chỉ số công tơ điện (kWh):"
            price_ph = "3500"
        elif cat == "water":
            meter_title = "Tính theo chỉ số công tơ nước (m³):"
            price_ph = "15000"
        else:
            meter_title = "Tính theo chỉ số công tơ:"
            price_ph = "0"

        if cat == "other":
            note_label = ["Đây là khoản chi gì? ", html.Span("*", className="text-danger")]
            note_ph = "Ví dụ: Tiền rác, Gửi xe, Mua nước uống, Sửa vòi nước..."
        elif cat in METER_CATEGORIES:
            note_label = "Ghi chú bổ sung"
            note_ph = "Ví dụ: Tiền điện 120 kWh..." if cat == "electricity" else "Ví dụ: Tiền nước 8 m³..."
        else:
            note_label = "Ghi chú bổ sung"
            note_ph = "Ví dụ: Thanh toán trước ngày 5..."
        return meter_style, meter_title, price_ph, note_label, note_ph

    @dash_app.callback(
        Output("exp-proposal-box", "children"),
        Output("exp-proposed-store", "data"),
        Output("exp-reading-err", "children"),
        Input("exp-old-reading", "value"),
        Input("exp-new-reading", "value"),
        Input("exp-unit-price", "value"),
    )
    def compute_reading_suggestion(old_r, new_r, unit_p):
        if old_r is None or new_r is None or old_r == "" or new_r == "":
            return None, None, ""
        try:
            o = float(old_r)
            n = float(new_r)
            if n < o:
                return None, None, "Chỉ số mới phải >= chỉ số cũ"
            if unit_p is not None and unit_p != "" and float(unit_p) > 0:
                u = float(unit_p)
                diff = n - o
                proposed = int(round(diff * u))
                box = dbc.Alert(
                    className="py-2 px-3 mb-0 d-flex align-items-center justify-content-between",
                    color="info",
                    children=[
                        html.Span(["Gợi ý: ", html.Strong(f"{diff:g}"), " × ", html.Strong(format_currency(u)), " = ", html.Strong(format_currency(proposed))], className="small"),
                        dbc.Button("Áp dụng", id="btn-apply-proposed-exp", size="sm", color="primary", n_clicks=0),
                    ],
                )
                return box, proposed, ""
            return None, None, ""
        except Exception:
            return None, None, ""

    @dash_app.callback(
        Output("exp-amount-input", "value", allow_duplicate=True),
        Input("btn-apply-proposed-exp", "n_clicks"),
        State("exp-proposed-store", "data"),
        prevent_initial_call=True,
    )
    def apply_proposed(n_clicks, proposed):
        if n_clicks and proposed is not None:
            return proposed
        return no_update

    @dash_app.callback(
        Output("expense-modal", "is_open"),
        Output("expense-modal-title", "children"),
        Output("exp-edit-id-store", "data"),
        Output("exp-month-input", "value"),
        Output("exp-category-input", "value"),
        Output("exp-amount-input", "value"),
        Output("exp-old-reading", "value"),
        Output("exp-new-reading", "value"),
        Output("exp-unit-price", "value"),
        Output("exp-note-input", "value"),
        Output("exp-category-err", "children"),
        Output("exp-amount-err", "children"),
        Output("exp-note-err", "children"),
        Output("refresh-trigger", "data", allow_duplicate=True),
        Output("toast-container", "children", allow_duplicate=True),
        Input("btn-open-add-expense", "n_clicks"),
        Input({"type": "btn-edit-exp", "index": ALL}, "n_clicks"),
        Input("btn-cancel-expense", "n_clicks"),
        Input("btn-save-expense", "n_clicks"),
        State("global-month-picker", "value"),
        State("exp-edit-id-store", "data"),
        State("exp-month-input", "value"),
        State("exp-category-input", "value"),
        State("exp-amount-input", "value"),
        State("exp-old-reading", "value"),
        State("exp-new-reading", "value"),
        State("exp-unit-price", "value"),
        State("exp-note-input", "value"),
        State("refresh-trigger", "data"),
        prevent_initial_call=True,
    )
    def handle_expense_modal(
        add_clicks, edit_clicks, _cancel, save_clicks,
        global_month, edit_id, month_val, cat, amount, old_r, new_r, unit_p, note, refresh_val
    ):
        nu = no_update
        if not is_authenticated():
            return (nu,) * 15
        trig = ctx.triggered_id

        if trig == "btn-open-add-expense" and add_clicks:
            bill = get_bill_by_month(global_month)
            if bill and bill["status"] == "finalized":
                return (
                    False, nu, None, nu, nu, nu, nu, nu, nu, nu, "", "", "", nu,
                    make_toast('Hóa đơn tháng này đã chốt. Vui lòng mở khóa tại trang "Hóa đơn & Chia tiền" trước.', "warning"),
                )
            return True, "Thêm khoản chi mới", None, global_month, "", None, None, None, None, "", "", "", "", nu, nu

        if isinstance(trig, dict) and trig.get("type") == "btn-edit-exp":
            if not any(edit_clicks):
                return (nu,) * 15
            eid = trig["index"]
            with get_db_cursor() as cursor:
                cursor.execute("SELECT * FROM expenses WHERE expense_id = %s", (eid,))
                exp = cursor.fetchone()
            if not exp:
                return (nu,) * 15
            return (
                True, "Sửa khoản chi", eid, global_month,
                exp["category"], int(round(float(exp["amount"]))),
                float(exp["old_reading"]) if exp["old_reading"] is not None else None,
                float(exp["new_reading"]) if exp["new_reading"] is not None else None,
                int(round(float(exp["unit_price"]))) if exp["unit_price"] is not None else None,
                exp["note"] or "", "", "", "", nu, nu,
            )

        if trig == "btn-cancel-expense":
            return False, nu, None, nu, nu, nu, nu, nu, nu, nu, "", "", "", nu, nu

        if trig == "btn-save-expense" and save_clicks:
            note = (note or "").strip()
            err_cat = "" if cat else "Vui lòng chọn loại chi phí"
            err_amt = ""
            if amount is None or amount == "" or float(amount) < 0:
                err_amt = "Số tiền không được để trống hoặc âm"
            err_note = ""
            if cat == "other" and not note:
                err_note = "Vui lòng ghi rõ đây là khoản chi gì"
            if err_cat or err_amt or err_note:
                return True, nu, edit_id, nu, nu, nu, nu, nu, nu, nu, err_cat, err_amt, err_note, nu, nu

            # Chỉ điện / nước mới lưu chỉ số công tơ
            if cat not in METER_CATEGORIES:
                old_r = new_r = unit_p = None

            try:
                if edit_id:
                    update_expense(edit_id, cat, amount, old_r, new_r, unit_p, note)
                    msg = "Cập nhật khoản chi thành công!"
                else:
                    bill = get_or_create_bill(month_val or global_month)
                    create_expense(bill["bill_id"], cat, amount, old_r, new_r, unit_p, note)
                    msg = "Thêm khoản chi mới thành công!"
                return False, nu, None, global_month, "", None, None, None, None, "", "", "", "", (refresh_val or 0) + 1, make_toast(msg, "success")
            except Exception as exc:
                return True, nu, edit_id, nu, nu, nu, nu, nu, nu, nu, "", str(exc), "", nu, make_toast(str(exc), "danger")

        return (nu,) * 15

    @dash_app.callback(
        Output("del-expense-modal", "is_open"),
        Output("exp-del-id-store", "data"),
        Output("refresh-trigger", "data", allow_duplicate=True),
        Output("toast-container", "children", allow_duplicate=True),
        Input({"type": "btn-del-exp", "index": ALL}, "n_clicks"),
        Input("btn-cancel-del-exp", "n_clicks"),
        Input("btn-confirm-del-exp", "n_clicks"),
        State("exp-del-id-store", "data"),
        State("refresh-trigger", "data"),
        prevent_initial_call=True,
    )
    def handle_delete_expense(del_clicks, _cancel, confirm_clicks, del_id, refresh_val):
        if not is_authenticated():
            return no_update, no_update, no_update, no_update
        trig = ctx.triggered_id
        if isinstance(trig, dict) and trig.get("type") == "btn-del-exp":
            if not any(del_clicks):
                return no_update, no_update, no_update, no_update
            return True, trig["index"], no_update, no_update

        if trig == "btn-cancel-del-exp":
            return False, None, no_update, no_update

        if trig == "btn-confirm-del-exp" and confirm_clicks and del_id:
            try:
                delete_expense(del_id)
                return False, None, (refresh_val or 0) + 1, make_toast("Đã xóa khoản chi thành công!", "success")
            except Exception as exc:
                return False, None, no_update, make_toast(f"Không thể xóa: {exc}", "danger")

        return no_update, no_update, no_update, no_update

