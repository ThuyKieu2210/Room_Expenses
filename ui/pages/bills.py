import calendar
from dash import html, dcc, Input, Output, State, ctx, no_update
import dash_bootstrap_components as dbc
from models import (
    get_bill_by_month, get_or_create_bill, get_expenses_by_bill,
    get_bill_allocations_with_payments, get_eligible_members_for_month,
    preview_or_calculate_bill, finalize_bill, unlock_bill, days_stayed_in_month
)
from ui.helpers import format_currency, format_month, status_badge, empty_state, make_toast, is_authenticated

def layout():
    return html.Div([
        html.Div(
            className="d-flex align-items-center justify-content-between mb-4 flex-wrap gap-3",
            children=[
                html.Div([
                    html.H2(id="bill-month-heading", children="Hóa đơn tháng", className="h4 fw-bold mb-1"),
                    html.Div("Tổng hợp toàn bộ chi phí trong tháng và phân bổ số tiền mỗi người phải đóng", className="text-muted small"),
                ]),
                html.Div(
                    className="d-flex gap-2 flex-wrap no-print",
                    children=[
                        dbc.Button([html.I(className="bi bi-printer me-2"), "In biên lai"], id="btn-bill-print", className="btn-secondary-custom", n_clicks=0),
                        dbc.Button([html.I(className="bi bi-calculator me-2"), "Tính & Xem trước chia tiền"], id="btn-bill-calc", className="btn-primary-custom", n_clicks=0),
                        dbc.Button([html.I(className="bi bi-lock-fill me-2"), "Chốt hóa đơn"], id="btn-bill-finalize", color="success", className="fw-bold", style={"borderRadius": "12px", "padding": "9px 18px"}, n_clicks=0),
                        dbc.Button([html.I(className="bi bi-unlock-fill me-2"), "Mở khóa hóa đơn"], id="btn-bill-unlock", color="warning", className="fw-bold", style={"borderRadius": "12px", "padding": "9px 18px"}, n_clicks=0),
                    ],
                ),
            ],
        ),

        html.Div(id="bill-main-content"),
        html.Div(id="print-dummy-output", style={"display": "none"}),

        dbc.Modal(
            id="finalize-bill-modal",
            centered=True,
            is_open=False,
            children=[
                dbc.ModalHeader(dbc.ModalTitle("Xác nhận chốt hóa đơn")),
                dbc.ModalBody(id="finalize-bill-confirm-body"),
                dbc.ModalFooter([
                    dbc.Button("Hủy", id="btn-cancel-finalize", className="btn-secondary-custom", n_clicks=0),
                    dbc.Button("Chốt hóa đơn ngay", id="btn-confirm-finalize", color="success", n_clicks=0),
                ]),
            ],
        ),

        dbc.Modal(
            id="unlock-bill-modal",
            centered=True,
            is_open=False,
            children=[
                dbc.ModalHeader(dbc.ModalTitle("Xác nhận mở khóa hóa đơn")),
                dbc.ModalBody("Mở khóa hóa đơn sẽ đưa hóa đơn trở về trạng thái Nháp để bạn có thể thêm/sửa chi phí. Tiếp tục?"),
                dbc.ModalFooter([
                    dbc.Button("Hủy", id="btn-cancel-unlock", className="btn-secondary-custom", n_clicks=0),
                    dbc.Button("Mở khóa", id="btn-confirm-unlock", color="warning", n_clicks=0),
                ]),
            ],
        ),
    ])

def register_callbacks(dash_app):
    dash_app.clientside_callback(
        """
        function(n_clicks) {
            if (n_clicks > 0) { window.print(); }
            return "";
        }
        """,
        Output("print-dummy-output", "children"),
        Input("btn-bill-print", "n_clicks"),
        prevent_initial_call=True,
    )

    @dash_app.callback(
        Output("bill-month-heading", "children"),
        Output("bill-main-content", "children"),
        Output("btn-bill-calc", "style"),
        Output("btn-bill-finalize", "style"),
        Output("btn-bill-unlock", "style"),
        Input("global-month-picker", "value"),
        Input("refresh-trigger", "data"),
        Input("url", "pathname"),
    )
    def render_bill_page(month, _refresh, pathname):
        if not is_authenticated() or pathname != "/bills":
            return no_update, no_update, no_update, no_update, no_update

        if not month:
            from datetime import date
            month = date.today().strftime("%Y-%m")

        m_disp = format_month(month)
        heading = f"Hóa đơn tháng {m_disp}"
        bill = get_bill_by_month(month)
        eligible = get_eligible_members_for_month(month)

        show_inline = {"display": "inline-flex", "borderRadius": "12px", "padding": "9px 18px"}
        hide_style = {"display": "none"}

        if not bill:
            total_str = "0 đ"
            badge = html.Span("Chưa tạo", className="badge-custom badge-draft")
            expenses = []
            allocations = []
            calc_st, fin_st, unl_st = show_inline, show_inline, hide_style
        else:
            total_str = format_currency(bill["total_amount"])
            badge = status_badge(bill["status"], "bill")
            expenses = get_expenses_by_bill(bill["bill_id"])
            allocations = get_bill_allocations_with_payments(bill["bill_id"])
            if bill["status"] == "finalized":
                calc_st, fin_st, unl_st = hide_style, hide_style, show_inline
            else:
                calc_st, fin_st, unl_st = show_inline, show_inline, hide_style

        overview = html.Div(
            className="custom-card mb-4",
            style={"background": "linear-gradient(135deg, rgba(79,70,229,0.05), rgba(139,92,246,0.05))"},
            children=dbc.Row(
                className="g-4 align-items-center",
                children=[
                    dbc.Col([
                        html.Div("Tổng chi phí hóa đơn", className="text-muted small mb-1"),
                        html.Div(total_str, className="h2 fw-bold text-primary m-0"),
                    ], xs=12, md=4),
                    dbc.Col([
                        html.Div("Trạng thái hóa đơn", className="text-muted small mb-1"),
                        badge,
                    ], xs=12, md=4),
                    dbc.Col([
                        html.Div("Số thành viên được tính phí", className="text-muted small mb-1"),
                        html.Div(f"{len(eligible)} người", className="h5 fw-bold m-0"),
                        html.Div(["Phương pháp: ", html.Strong("Chia theo số ngày ở trong tháng")], className="small text-muted mt-1"),
                    ], xs=12, md=4),
                ],
            ),
        )

        if not expenses:
            breakdown_body = [html.Tr(html.Td("Chưa có khoản chi nào trong hóa đơn này", colSpan=3, className="text-center py-3 text-muted"))]
            grand_total = 0
        else:
            grouped = {}
            grand_total = 0
            for e in expenses:
                cname = e["category_name"]
                amt = float(e["amount"] or 0)
                grouped[cname] = grouped.get(cname, 0) + amt
                grand_total += amt
            breakdown_body = [
                html.Tr([
                    html.Td(html.Strong(cname, className="text-primary")),
                    html.Td(html.Strong(format_currency(amt)), className="text-end"),
                    html.Td(f"{(amt / grand_total * 100):.1f}%" if grand_total > 0 else "0%", className="text-end text-muted"),
                ])
                for cname, amt in grouped.items()
            ]

        breakdown_card = html.Div(
            className="custom-card h-100",
            children=[
                html.Div(
                    className="card-header-flex",
                    children=[
                        html.Div([html.I(className="bi bi-pie-chart text-primary me-2"), "Chi tiết các khoản chi"], className="card-title-text"),
                        dcc.Link("Thêm/Sửa khoản chi", href="/expenses", className="btn btn-sm btn-link text-decoration-none p-0 no-print"),
                    ],
                ),
                html.Div(
                    className="table-responsive-custom",
                    children=html.Table(
                        className="table-custom",
                        children=[
                            html.Thead(html.Tr([html.Th("Loại chi phí"), html.Th("Số tiền", className="text-end"), html.Th("Tỷ trọng", className="text-end")])),
                            html.Tbody(breakdown_body),
                            html.Tfoot(html.Tr([
                                html.Td("TỔNG CỘNG"),
                                html.Td(format_currency(grand_total), className="text-end text-primary"),
                                html.Td("100%", className="text-end"),
                            ], className="fw-bold bg-light")),
                        ],
                    ),
                ),
            ],
        )

        if not allocations:
            alloc_table = empty_state("bi-people", "Chưa có dữ liệu phân bổ chia tiền")
        else:
            days_map = {m["member_id"]: days_stayed_in_month(m, month) for m in eligible}
            _, days_in_month = calendar.monthrange(int(month[:4]), int(month[5:7]))
            alloc_rows = [
                html.Tr([
                    html.Td(html.Div([
                        html.Div(a["full_name"][0].upper(), className="rounded-circle bg-light d-flex align-items-center justify-content-center text-primary fw-bold", style={"width": "32px", "height": "32px", "fontSize": "13px"}),
                        html.Div([
                            html.Strong(a["full_name"]),
                            html.Div(a["phone"], className="small text-muted") if a.get("phone") else None,
                        ]),
                    ], className="d-flex align-items-center gap-2")),
                    html.Td(
                        f"{days_map[a['member_id']]}/{days_in_month}" if a["member_id"] in days_map else "—",
                        className="text-end text-muted",
                    ),
                    html.Td(html.Strong(format_currency(a["amount_due"])), className="text-end"),
                    html.Td(format_currency(a["amount_paid"]), className="text-end text-success"),
                    html.Td(html.Strong(format_currency(a["amount_remaining"])), className="text-end text-danger"),
                    html.Td(status_badge(a.get("payment_status", "unpaid"), "payment")),
                ])
                for a in allocations
            ]
            alloc_table = html.Div(
                className="table-responsive-custom",
                children=html.Table(
                    className="table-custom",
                    children=[
                        html.Thead(html.Tr([
                            html.Th("Thành viên"), html.Th("Số ngày ở", className="text-end"),
                            html.Th("Phải đóng", className="text-end"),
                            html.Th("Đã đóng", className="text-end"), html.Th("Còn thiếu", className="text-end"),
                            html.Th("Trạng thái")
                        ])),
                        html.Tbody(alloc_rows),
                    ],
                ),
            )

        alloc_card = html.Div(
            className="custom-card h-100",
            children=[
                html.Div(
                    className="card-header-flex",
                    children=[html.Div([html.I(className="bi bi-people-fill text-success me-2"), "Bảng phân bổ số tiền mỗi thành viên"], className="card-title-text")],
                ),
                alloc_table,
                html.Div([
                    html.I(className="bi bi-info-circle me-1"),
                    "Quy tắc làm tròn: Phần dư khi chia không hết được cộng lần lượt cho các thành viên có mã nhỏ nhất, bảo đảm tổng phân bổ khớp chính xác 100% với hóa đơn.",
                ], className="small text-muted mt-3"),
            ],
        )

        details_row = dbc.Row(
            className="g-4",
            children=[
                dbc.Col(breakdown_card, xs=12, lg=5),
                dbc.Col(alloc_card, xs=12, lg=7),
            ],
        )

        return heading, html.Div([overview, details_row]), calc_st, fin_st, unl_st

    @dash_app.callback(
        Output("refresh-trigger", "data", allow_duplicate=True),
        Output("toast-container", "children", allow_duplicate=True),
        Input("btn-bill-calc", "n_clicks"),
        State("global-month-picker", "value"),
        State("refresh-trigger", "data"),
        prevent_initial_call=True,
    )
    def handle_calculate(n_clicks, month, refresh_val):
        if not n_clicks or not is_authenticated():
            return no_update, no_update
        try:
            bill = get_or_create_bill(month)
            preview_or_calculate_bill(bill["bill_id"], save=True)
            return (refresh_val or 0) + 1, make_toast("Đã tính toán phân bổ tiền theo số ngày ở thành công!", "success")
        except Exception as exc:
            return no_update, make_toast(str(exc), "danger")

    @dash_app.callback(
        Output("finalize-bill-modal", "is_open"),
        Output("finalize-bill-confirm-body", "children"),
        Output("refresh-trigger", "data", allow_duplicate=True),
        Output("toast-container", "children", allow_duplicate=True),
        Input("btn-bill-finalize", "n_clicks"),
        Input("btn-cancel-finalize", "n_clicks"),
        Input("btn-confirm-finalize", "n_clicks"),
        State("global-month-picker", "value"),
        State("refresh-trigger", "data"),
        prevent_initial_call=True,
    )
    def handle_finalize(open_clicks, _cancel, confirm_clicks, month, refresh_val):
        if not is_authenticated():
            return no_update, no_update, no_update, no_update
        trig = ctx.triggered_id
        if trig == "btn-bill-finalize" and open_clicks:
            bill = get_bill_by_month(month)
            if not bill:
                return False, no_update, no_update, make_toast("Chưa có hóa đơn hoặc khoản chi nào để chốt", "warning")
            return True, f"Bạn có chắc chắn muốn CHỐT HÓA ĐƠN tháng {format_month(month)}? Sau khi chốt, các khoản chi phí và tiền phân bổ sẽ được khóa cố định.", no_update, no_update

        if trig == "btn-cancel-finalize":
            return False, no_update, no_update, no_update

        if trig == "btn-confirm-finalize" and confirm_clicks:
            try:
                bill = get_bill_by_month(month)
                if not bill:
                    return False, no_update, no_update, make_toast("Không tìm thấy hóa đơn", "danger")
                finalize_bill(bill["bill_id"])
                return False, no_update, (refresh_val or 0) + 1, make_toast(f"Chốt hóa đơn tháng {format_month(month)} thành công!", "success")
            except Exception as exc:
                return False, no_update, no_update, make_toast(str(exc), "danger")

        return no_update, no_update, no_update, no_update

    @dash_app.callback(
        Output("unlock-bill-modal", "is_open"),
        Output("refresh-trigger", "data", allow_duplicate=True),
        Output("toast-container", "children", allow_duplicate=True),
        Input("btn-bill-unlock", "n_clicks"),
        Input("btn-cancel-unlock", "n_clicks"),
        Input("btn-confirm-unlock", "n_clicks"),
        State("global-month-picker", "value"),
        State("refresh-trigger", "data"),
        prevent_initial_call=True,
    )
    def handle_unlock(open_clicks, _cancel, confirm_clicks, month, refresh_val):
        if not is_authenticated():
            return no_update, no_update, no_update
        trig = ctx.triggered_id
        if trig == "btn-bill-unlock" and open_clicks:
            return True, no_update, no_update
        if trig == "btn-cancel-unlock":
            return False, no_update, no_update
        if trig == "btn-confirm-unlock" and confirm_clicks:
            try:
                bill = get_bill_by_month(month)
                if not bill:
                    return False, no_update, make_toast("Không tìm thấy hóa đơn", "danger")
                unlock_bill(bill["bill_id"])
                return False, (refresh_val or 0) + 1, make_toast("Đã mở khóa hóa đơn về trạng thái Nháp!", "info")
            except Exception as exc:
                return False, no_update, make_toast(str(exc), "danger")
        return no_update, no_update, no_update

