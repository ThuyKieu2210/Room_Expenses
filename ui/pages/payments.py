from datetime import datetime
from dash import html, dcc, Input, Output, State, ALL, ctx, no_update
import dash_bootstrap_components as dbc
from models import (
    get_bill_by_month, get_bill_allocations_with_payments,
    create_payment, list_payments, delete_payment
)
from ui.helpers import format_currency, format_datetime, format_month, status_badge, stat_card, empty_state, make_toast, is_authenticated


def layout():
    return html.Div([
        html.Div(
            className="d-flex align-items-center justify-content-between mb-4 flex-wrap gap-3",
            children=[
                html.Div([
                    html.H2("Theo dõi thanh toán & Công nợ", className="h4 fw-bold mb-1"),
                    html.Div("Ghi nhận từng lần thu tiền và theo dõi người đã đóng, chưa đóng hoặc mới đóng một phần", className="text-muted small"),
                ]),
            ],
        ),

        html.Div(id="pay-summary-cards"),

        # Filter bar
        html.Div(
            className="custom-card mb-4",
            style={"padding": "16px 20px"},
            children=dbc.Row(
                className="g-3",
                children=[
                    dbc.Col(
                        dbc.Select(
                            id="pay-status-filter",
                            options=[
                                {"label": "Tất cả trạng thái", "value": ""},
                                {"label": "Chưa đóng", "value": "unpaid"},
                                {"label": "Thanh toán một phần", "value": "partial"},
                                {"label": "Đã thanh toán đủ", "value": "paid"},
                            ],
                            value="",
                            className="form-select-custom",
                        ),
                        xs=12, md=4,
                    ),
                    dbc.Col(
                        dbc.Input(id="pay-search-input", placeholder="Tìm thành viên theo tên...", debounce=True, className="form-control-custom"),
                        xs=12, md=5,
                    ),
                ],
            ),
        ),

        # Allocations & History tables
        html.Div(id="pay-tables-container"),

        dcc.Store(id="pay-selected-alloc-store", data=None),
        dcc.Store(id="pay-del-id-store", data=None),

        # Payment Modal
        dbc.Modal(
            id="payment-modal",
            centered=True,
            is_open=False,
            children=[
                dbc.ModalHeader(dbc.ModalTitle("Ghi nhận thanh toán tiền phòng")),
                dbc.ModalBody([
                    html.Div(id="pay-modal-summary", className="p-3 mb-3 rounded bg-light border"),
                    html.Div([
                        html.Div([
                            dbc.Label(["Số tiền nộp lần này (VNĐ) ", html.Span("*", className="text-danger")], className="form-label-custom m-0"),
                            dbc.Button("Nộp đủ số còn thiếu", id="btn-pay-full", color="link", size="sm", className="text-decoration-none p-0", n_clicks=0),
                        ], className="d-flex justify-content-between align-items-center mb-1"),
                        dbc.Input(id="pay-amount-input", type="number", min=1, className="form-control-custom"),
                        html.Div(id="pay-amount-err", className="text-danger small mt-1"),
                    ], className="mb-3"),
                    html.Div([
                        dbc.Label(["Ngày thanh toán ", html.Span("*", className="text-danger")], className="form-label-custom"),
                        dbc.Input(id="pay-date-input", type="datetime-local", className="form-control-custom"),
                    ], className="mb-3"),
                    html.Div([
                        dbc.Label("Ghi chú giao dịch", className="form-label-custom"),
                        dbc.Input(id="pay-note-input", placeholder="Chuyển khoản Vietcombank...", className="form-control-custom"),
                    ]),
                ]),
                dbc.ModalFooter([
                    dbc.Button("Hủy", id="btn-cancel-payment", className="btn-secondary-custom", n_clicks=0),
                    dbc.Button("Xác nhận thanh toán", id="btn-submit-payment", className="btn-primary-custom", n_clicks=0),
                ]),
            ],
        ),

        # Delete Payment Modal
        dbc.Modal(
            id="del-payment-modal",
            centered=True,
            is_open=False,
            children=[
                dbc.ModalHeader(dbc.ModalTitle("Xác nhận hủy giao dịch")),
                dbc.ModalBody("Bạn có chắc chắn muốn hủy giao dịch thanh toán này? Số tiền công nợ của thành viên sẽ được cập nhật lại tương ứng."),
                dbc.ModalFooter([
                    dbc.Button("Hủy", id="btn-cancel-del-pay", className="btn-secondary-custom", n_clicks=0),
                    dbc.Button("Xóa giao dịch", id="btn-confirm-del-pay", color="danger", n_clicks=0),
                ]),
            ],
        ),
    ])


def register_callbacks(dash_app):
    @dash_app.callback(
        Output("pay-summary-cards", "children"),
        Output("pay-tables-container", "children"),
        Input("global-month-picker", "value"),
        Input("pay-status-filter", "value"),
        Input("pay-search-input", "value"),
        Input("refresh-trigger", "data"),
        Input("url", "pathname"),
    )
    def load_payments_view(month, status_filter, search_kw, _refresh, pathname):
        if not is_authenticated() or pathname != "/payments":
            return no_update, no_update

        if not month:
            from datetime import date
            month = date.today().strftime("%Y-%m")

        bill = get_bill_by_month(month)
        all_allocs = get_bill_allocations_with_payments(bill["bill_id"]) if bill else []

        total_due = sum(float(a["amount_due"] or 0) for a in all_allocs)
        total_paid = sum(float(a["amount_paid"] or 0) for a in all_allocs)
        total_rem = sum(float(a["amount_remaining"] or 0) for a in all_allocs)

        cards = dbc.Row(
            className="g-3 mb-4",
            children=[
                dbc.Col(stat_card("Tổng số phải thu", format_currency(total_due), icon="bi-cash-stack", tone="primary"), xs=12, sm=4),
                dbc.Col(stat_card("Tổng số đã thu", format_currency(total_paid), icon="bi-check-circle-fill", tone="success"), xs=12, sm=4),
                dbc.Col(stat_card("Tổng số còn thiếu", format_currency(total_rem), icon="bi-exclamation-triangle-fill", tone="danger"), xs=12, sm=4),
            ],
        )

        filtered = all_allocs
        if status_filter:
            filtered = [a for a in filtered if a.get("payment_status") == status_filter]
        if search_kw:
            kw = search_kw.lower().strip()
            filtered = [a for a in filtered if kw in a["full_name"].lower() or (a.get("phone") and kw in a["phone"])]

        m_disp = format_month(month)

        if not filtered:
            alloc_content = empty_state(
                "bi-wallet2",
                f"Không có dữ liệu phân bổ thanh toán trong tháng {m_disp}",
                dcc.Link([html.I(className="bi bi-receipt me-1"), "Đến trang Hóa đơn để phân bổ"], href="/bills", className="btn-primary-custom text-decoration-none"),
            )
        else:
            alloc_rows = []
            for a in filtered:
                rem = float(a["amount_remaining"] or 0)
                aid = a.get("allocation_id")
                if rem > 0 and aid:
                    action_el = dbc.Button(
                        [html.I(className="bi bi-cash-coin me-1"), "Thu tiền"],
                        id={"type": "btn-open-pay", "index": aid},
                        className="btn-primary-custom py-1 px-2 small",
                        n_clicks=0,
                    )
                elif rem <= 0:
                    action_el = html.Span([html.I(className="bi bi-check-circle-fill me-1"), "Đã đủ"], className="text-success small fw-bold")
                else:
                    action_el = html.Span("Cần chốt hóa đơn", className="text-muted small")

                alloc_rows.append(html.Tr([
                    html.Td(html.Div([
                        html.Div(a["full_name"][0].upper(), className="rounded-circle bg-light d-flex align-items-center justify-content-center text-primary fw-bold", style={"width": "32px", "height": "32px", "fontSize": "13px"}),
                        html.Strong(a["full_name"]),
                    ], className="d-flex align-items-center gap-2")),
                    html.Td(html.Strong(m_disp)),
                    html.Td(html.Strong(format_currency(a["amount_due"]))),
                    html.Td(format_currency(a["amount_paid"]), className="text-success"),
                    html.Td(html.Strong(format_currency(rem)), className="text-danger"),
                    html.Td(status_badge(a.get("payment_status", "unpaid"), "payment")),
                    html.Td(action_el),
                ]))

            alloc_content = html.Div(
                className="table-responsive-custom",
                children=html.Table(
                    className="table-custom",
                    children=[
                        html.Thead(html.Tr([
                            html.Th("Thành viên"), html.Th("Tháng"), html.Th("Phải đóng"),
                            html.Th("Đã đóng"), html.Th("Còn thiếu"), html.Th("Trạng thái"), html.Th("Thao tác")
                        ])),
                        html.Tbody(alloc_rows),
                    ],
                ),
            )

        alloc_card = html.Div(
            className="custom-card mb-4",
            children=[
                html.Div(
                    className="card-header-flex",
                    children=[html.Div([html.I(className="bi bi-card-checklist text-primary me-2"), "Tình trạng đóng tiền theo từng thành viên"], className="card-title-text")],
                ),
                alloc_content,
            ],
        )

        # History table
        history = list_payments(month_str=month)
        if not history:
            hist_content = html.Div("Chưa có giao dịch thanh toán nào được ghi nhận trong tháng này", className="text-center py-4 text-muted")
        else:
            hist_rows = [
                html.Tr([
                    html.Td(html.Strong(f"#TX-{p['payment_id']}")),
                    html.Td(html.Strong(p["full_name"])),
                    html.Td(format_month(p["billing_month"])),
                    html.Td(html.Strong(f"+{format_currency(p['amount_paid'])}", className="text-success")),
                    html.Td(format_datetime(p["payment_date"])),
                    html.Td(p.get("note") or html.Span("—", className="text-muted")),
                    html.Td(dbc.Button(html.I(className="bi bi-trash"), id={"type": "btn-del-pay", "index": p["payment_id"]}, className="btn-action-icon danger", title="Xóa giao dịch", n_clicks=0)),
                ])
                for p in history
            ]
            hist_content = html.Div(
                className="table-responsive-custom",
                children=html.Table(
                    className="table-custom",
                    children=[
                        html.Thead(html.Tr([
                            html.Th("Mã GD"), html.Th("Người nộp"), html.Th("Tháng"),
                            html.Th("Số tiền đã nộp"), html.Th("Thời gian"), html.Th("Ghi chú"), html.Th("Thao tác")
                        ])),
                        html.Tbody(hist_rows),
                    ],
                ),
            )

        hist_card = html.Div(
            className="custom-card",
            children=[
                html.Div(
                    className="card-header-flex",
                    children=[html.Div([html.I(className="bi bi-journal-text text-success me-2"), "Lịch sử các lần thu tiền trong tháng"], className="card-title-text")],
                ),
                hist_content,
            ],
        )

        return cards, html.Div([alloc_card, hist_card])

    @dash_app.callback(
        Output("payment-modal", "is_open"),
        Output("pay-selected-alloc-store", "data"),
        Output("pay-modal-summary", "children"),
        Output("pay-amount-input", "value"),
        Output("pay-date-input", "value"),
        Output("pay-note-input", "value"),
        Output("pay-amount-err", "children"),
        Output("refresh-trigger", "data", allow_duplicate=True),
        Output("toast-container", "children", allow_duplicate=True),
        Input({"type": "btn-open-pay", "index": ALL}, "n_clicks"),
        Input("btn-pay-full", "n_clicks"),
        Input("btn-cancel-payment", "n_clicks"),
        Input("btn-submit-payment", "n_clicks"),
        State("global-month-picker", "value"),
        State("pay-selected-alloc-store", "data"),
        State("pay-amount-input", "value"),
        State("pay-date-input", "value"),
        State("pay-note-input", "value"),
        State("refresh-trigger", "data"),
        prevent_initial_call=True,
    )
    def handle_payment_modal(
        open_clicks, full_clicks, _cancel, submit_clicks,
        month, alloc_data, amount_val, date_val, note_val, refresh_val
    ):
        if not is_authenticated():
            return (no_update,) * 9
        trig = ctx.triggered_id

        if isinstance(trig, dict) and trig.get("type") == "btn-open-pay":
            if not any(open_clicks):
                return (no_update,) * 9
            aid = trig["index"]
            bill = get_bill_by_month(month)
            allocs = get_bill_allocations_with_payments(bill["bill_id"]) if bill else []
            alloc = next((a for a in allocs if a.get("allocation_id") == aid), None)
            if not alloc:
                return (no_update,) * 9

            due = float(alloc["amount_due"])
            paid = float(alloc["amount_paid"])
            rem = float(alloc["amount_remaining"])
            summary = [
                html.Div([html.Span("Người nộp:", className="text-muted"), html.Strong(alloc["full_name"])], className="d-flex justify-content-between mb-1"),
                html.Div([html.Span("Số tiền phải đóng:", className="text-muted"), html.Span(format_currency(due))], className="d-flex justify-content-between mb-1"),
                html.Div([html.Span("Đã đóng trước đó:", className="text-muted"), html.Span(format_currency(paid), className="text-success")], className="d-flex justify-content-between mb-1"),
                html.Div([html.Span("Còn thiếu:", className="fw-bold text-danger"), html.Strong(format_currency(rem), className="text-danger")], className="d-flex justify-content-between pt-1 border-top"),
            ]
            store_obj = {"allocation_id": aid, "remaining": rem}
            now_dt = datetime.now().strftime("%Y-%m-%dT%H:%M")
            return True, store_obj, summary, int(round(rem)), now_dt, f"Thanh toán tiền phòng tháng {format_month(month)}", "", no_update, no_update

        if trig == "btn-pay-full" and full_clicks and alloc_data:
            return no_update, no_update, no_update, int(round(alloc_data["remaining"])), no_update, no_update, "", no_update, no_update

        if trig == "btn-cancel-payment":
            return False, None, no_update, no_update, no_update, no_update, "", no_update, no_update

        if trig == "btn-submit-payment" and submit_clicks and alloc_data:
            if amount_val is None or amount_val == "" or float(amount_val) <= 0:
                return True, no_update, no_update, no_update, no_update, no_update, "Số tiền thanh toán phải lớn hơn 0", no_update, no_update
            if float(amount_val) > alloc_data["remaining"]:
                return True, no_update, no_update, no_update, no_update, no_update, f"Không được vượt quá số còn thiếu ({format_currency(alloc_data['remaining'])})", no_update, no_update

            try:
                pdate = date_val.replace("T", " ") + ":00" if date_val and "T" in date_val and len(date_val) == 16 else (date_val or datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
                create_payment(alloc_data["allocation_id"], amount_val, pdate, note_val)
                return False, None, no_update, None, None, "", "", (refresh_val or 0) + 1, make_toast("Ghi nhận thanh toán thành công!", "success")
            except Exception as exc:
                return True, no_update, no_update, no_update, no_update, no_update, str(exc), no_update, make_toast(str(exc), "danger")

        return (no_update,) * 9

    @dash_app.callback(
        Output("del-payment-modal", "is_open"),
        Output("pay-del-id-store", "data"),
        Output("refresh-trigger", "data", allow_duplicate=True),
        Output("toast-container", "children", allow_duplicate=True),
        Input({"type": "btn-del-pay", "index": ALL}, "n_clicks"),
        Input("btn-cancel-del-pay", "n_clicks"),
        Input("btn-confirm-del-pay", "n_clicks"),
        State("pay-del-id-store", "data"),
        State("refresh-trigger", "data"),
        prevent_initial_call=True,
    )
    def handle_del_payment(del_clicks, _cancel, confirm_clicks, del_id, refresh_val):
        if not is_authenticated():
            return no_update, no_update, no_update, no_update
        trig = ctx.triggered_id
        if isinstance(trig, dict) and trig.get("type") == "btn-del-pay":
            if not any(del_clicks):
                return no_update, no_update, no_update, no_update
            return True, trig["index"], no_update, no_update
        if trig == "btn-cancel-del-pay":
            return False, None, no_update, no_update
        if trig == "btn-confirm-del-pay" and confirm_clicks and del_id:
            try:
                delete_payment(del_id)
                return False, None, (refresh_val or 0) + 1, make_toast("Đã xóa giao dịch thanh toán thành công!", "success")
            except Exception as exc:
                return False, None, no_update, make_toast(str(exc), "danger")
        return no_update, no_update, no_update, no_update

