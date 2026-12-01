from dash import html, dcc, Input, Output, State, ALL, ctx, no_update
import dash_bootstrap_components as dbc
from models import list_bills
from ui.helpers import format_currency, format_date, status_badge, empty_state, is_authenticated


def layout():
    return html.Div([
        html.Div(
            className="d-flex align-items-center justify-content-between mb-4 flex-wrap gap-3",
            children=[
                html.Div([
                    html.H2("Lịch sử & Xuất báo cáo", className="h4 fw-bold mb-1"),
                    html.Div("Tra cứu lại các hóa đơn trước đây và tải về báo cáo định dạng CSV hoặc Excel", className="text-muted small"),
                ]),
                html.Div(
                    className="d-flex gap-2",
                    children=[
                        html.A([html.I(className="bi bi-filetype-csv me-2"), "Xuất CSV"], id="btn-export-csv", href="/api/export/csv", className="btn btn-outline-success fw-bold text-decoration-none", target="_blank"),
                        html.A([html.I(className="bi bi-file-earmark-excel-fill me-2"), "Xuất Excel (XLSX)"], id="btn-export-excel", href="/api/export/excel", className="btn btn-success fw-bold text-decoration-none", target="_blank"),
                    ],
                ),
            ],
        ),

        # Filter card
        html.Div(
            className="custom-card mb-4",
            style={"padding": "16px 20px"},
            children=dbc.Row(
                className="g-3 align-items-end",
                children=[
                    dbc.Col([
                        dbc.Label("Từ tháng:", className="form-label-custom"),
                        dbc.Input(id="hist-from-month", type="month", className="form-control-custom"),
                    ], xs=12, sm=6, md=3),
                    dbc.Col([
                        dbc.Label("Đến tháng:", className="form-label-custom"),
                        dbc.Input(id="hist-to-month", type="month", className="form-control-custom"),
                    ], xs=12, sm=6, md=3),
                    dbc.Col([
                        dbc.Label("Trạng thái:", className="form-label-custom"),
                        dbc.Select(
                            id="hist-status-filter",
                            options=[
                                {"label": "Tất cả trạng thái", "value": ""},
                                {"label": "Đã chốt", "value": "finalized"},
                                {"label": "Nháp", "value": "draft"},
                                {"label": "Đã hủy", "value": "cancelled"},
                            ],
                            value="",
                            className="form-select-custom",
                        ),
                    ], xs=12, sm=6, md=3),
                    dbc.Col([
                        dbc.Button([html.I(className="bi bi-funnel-fill me-2"), "Lọc dữ liệu"], id="btn-hist-filter", className="btn-primary-custom flex-grow-1", n_clicks=0),
                        dbc.Button(html.I(className="bi bi-arrow-counterclockwise"), id="btn-hist-reset", className="btn-secondary-custom", title="Đặt lại bộ lọc", n_clicks=0),
                    ], xs=12, sm=6, md=3, className="d-flex gap-2"),
                ],
            ),
        ),

        html.Div(id="history-table-container", className="custom-card"),
    ])


def register_callbacks(dash_app):
    @dash_app.callback(
        Output("history-table-container", "children"),
        Output("btn-export-csv", "href"),
        Output("btn-export-excel", "href"),
        Output("hist-from-month", "value"),
        Output("hist-to-month", "value"),
        Output("hist-status-filter", "value"),
        Input("btn-hist-filter", "n_clicks"),
        Input("btn-hist-reset", "n_clicks"),
        Input("refresh-trigger", "data"),
        Input("url", "pathname"),
        State("hist-from-month", "value"),
        State("hist-to-month", "value"),
        State("hist-status-filter", "value"),
    )
    def load_history(_f_clicks, _r_clicks, _refresh, pathname, from_m, to_m, status):
        if not is_authenticated() or pathname != "/history":
            return (no_update,) * 6

        trig = ctx.triggered_id
        if trig == "btn-hist-reset":
            from_m = ""
            to_m = ""
            status = ""

        bills = list_bills(
            from_month=from_m or None,
            to_month=to_m or None,
            status=status or None,
        )

        qs = []
        if from_m:
            qs.append(f"from={from_m}")
        if to_m:
            qs.append(f"to={to_m}")
        q_str = ("?" + "&".join(qs)) if qs else ""

        csv_href = f"/api/export/csv{q_str}"
        excel_href = f"/api/export/excel{q_str}"

        if not bills:
            content = empty_state("bi-clock-history", "Không tìm thấy hóa đơn nào trong khoảng thời gian đã chọn")
        else:
            rows = [
                html.Tr([
                    html.Td(html.Strong(f"#BILL-{b['bill_id']}")),
                    html.Td(html.Strong(b["month_display"])),
                    html.Td(html.Strong(format_currency(b["total_amount"]), className="text-primary")),
                    html.Td(status_badge(b["status"], "bill")),
                    html.Td(format_date(b.get("created_at"))),
                    html.Td(format_date(b.get("finalized_at")) if b.get("finalized_at") else html.Span("—", className="text-muted")),
                    html.Td(
                        dbc.Button(
                            [html.I(className="bi bi-eye me-1"), "Xem chi tiết"],
                            id={"type": "btn-hist-view-bill", "index": b["month_str"]},
                            className="btn-primary-custom py-1 px-2 small",
                            n_clicks=0,
                        )
                    ),
                ])
                for b in bills
            ]
            content = html.Div(
                className="table-responsive-custom",
                children=html.Table(
                    className="table-custom",
                    children=[
                        html.Thead(html.Tr([
                            html.Th("Mã HĐ"), html.Th("Tháng áp dụng"), html.Th("Tổng chi phí"),
                            html.Th("Trạng thái"), html.Th("Ngày lập"), html.Th("Ngày chốt"), html.Th("Thao tác")
                        ])),
                        html.Tbody(rows),
                    ],
                ),
            )

        if trig == "btn-hist-reset":
            return content, csv_href, excel_href, "", "", ""
        return content, csv_href, excel_href, no_update, no_update, no_update

    @dash_app.callback(
        Output("global-month-picker", "value", allow_duplicate=True),
        Output("url", "pathname", allow_duplicate=True),
        Input({"type": "btn-hist-view-bill", "index": ALL}, "n_clicks"),
        prevent_initial_call=True,
    )
    def jump_to_bill(clicks):
        if not clicks or not any(clicks):
            return no_update, no_update
        trig = ctx.triggered_id
        if isinstance(trig, dict) and trig.get("type") == "btn-hist-view-bill":
            return trig["index"], "/bills"
        return no_update, no_update

