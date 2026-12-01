from dash import html, dcc, Input, Output, no_update
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
from models import (
    get_bill_by_month, get_expenses_by_month,
    get_bill_allocations_with_payments, get_eligible_members_for_month
)
from analytics import get_statistics_data
from ui.helpers import format_currency, format_date, format_month, status_badge, stat_card, empty_state, is_authenticated


def layout():
    return html.Div([
        html.Div(
            className="d-flex align-items-center justify-content-between mb-4 flex-wrap gap-3",
            children=[
                html.Div([
                    html.H2("Tổng quan chi phí", className="h4 fw-bold mb-1"),
                    html.Div("Nắm bắt nhanh tình hình chi tiêu, công nợ và hóa đơn của tháng hiện tại", className="text-muted small"),
                ]),
                html.Div(
                    className="d-flex gap-2",
                    children=[
                        dcc.Link(
                            [html.I(className="bi bi-receipt me-2"), "Xem hóa đơn"],
                            href="/bills",
                            className="btn-secondary-custom text-decoration-none",
                        ),
                        dcc.Link(
                            [html.I(className="bi bi-plus-lg me-2"), "Thêm khoản chi"],
                            href="/expenses",
                            className="btn-primary-custom text-decoration-none",
                        ),
                    ],
                ),
            ],
        ),
        html.Div(id="dash-dynamic-content"),
    ])


def register_callbacks(dash_app):
    @dash_app.callback(
        Output("dash-dynamic-content", "children"),
        Input("global-month-picker", "value"),
        Input("refresh-trigger", "data"),
        Input("url", "pathname"),
    )
    def render_dashboard(month, _refresh, pathname):
        if not is_authenticated() or pathname not in ("/", "/dashboard", "/login", "/register", None, ""):
            return no_update

        if not month:
            from datetime import date
            month = date.today().strftime("%Y-%m")

        year = int(month.split("-")[0])
        bill = get_bill_by_month(month)
        expenses = get_expenses_by_month(month)
        stats = get_statistics_data(year=year)

        allocations = get_bill_allocations_with_payments(bill["bill_id"]) if bill else []
        eligible = get_eligible_members_for_month(month)

        # 1. Stat cards
        if not bill:
            total_str, members_str, avg_str, debt_str = "—", f"{len(eligible)} người", "—", "—"
        else:
            total_amt = float(bill["total_amount"] or 0)
            m_count = len(eligible) if eligible else len(allocations)
            avg_amt = round(total_amt / m_count) if m_count > 0 else 0
            rem_amt = sum(float(a["amount_remaining"] or 0) for a in allocations)
            total_str = format_currency(total_amt)
            members_str = f"{m_count} người"
            avg_str = format_currency(avg_amt)
            debt_str = format_currency(rem_amt)

        cards = dbc.Row(
            className="g-3 mb-4",
            children=[
                dbc.Col(stat_card("Tổng chi phí tháng", total_str, "Hóa đơn tháng đang chọn", "bi-cash-stack", "primary"), xs=12, sm=6, xl=3),
                dbc.Col(stat_card("Số thành viên tính phí", members_str, "Đang ở trong phòng", "bi-people-fill", "success"), xs=12, sm=6, xl=3),
                dbc.Col(stat_card("Bình quân / người", avg_str, "Chia đều theo quy tắc", "bi-calculator", "warning"), xs=12, sm=6, xl=3),
                dbc.Col(stat_card("Còn phải thu", debt_str, "Tổng công nợ chưa đóng", "bi-exclamation-diamond-fill", "danger"), xs=12, sm=6, xl=3),
            ],
        )

        # 2. Alerts
        alerts = []
        m_disp = format_month(month)
        if not bill:
            alerts.append(html.Div(
                [html.I(className="bi bi-exclamation-circle-fill fs-5"),
                 html.Div(["Tháng ", html.Strong(m_disp), " chưa có hóa đơn. Nhấn ", html.Em('"Thêm khoản chi"'), " hoặc ", html.Em('"Xem hóa đơn"'), " để bắt đầu ghi chép."])],
                className="alert-banner warning",
            ))
        else:
            if bill["status"] == "draft":
                alerts.append(html.Div(
                    [html.I(className="bi bi-info-circle-fill fs-5"),
                     html.Div(["Hóa đơn tháng ", html.Strong(m_disp), " đang ở trạng thái ", html.Strong("Nháp"), ". Bạn có thể kiểm tra chi phí và nhấn Chốt hóa đơn khi hoàn tất."])],
                    className="alert-banner info",
                ))
            unpaid = [a for a in allocations if float(a["amount_remaining"] or 0) > 0]
            if unpaid:
                debt_sum = sum(float(a["amount_remaining"]) for a in unpaid)
                alerts.append(html.Div(
                    [html.I(className="bi bi-wallet2 fs-5"),
                     html.Div(["Còn ", html.Strong(f"{len(unpaid)} thành viên"), " chưa thanh toán đủ với tổng số tiền còn thiếu là ", html.Strong(format_currency(debt_sum)), "."])],
                    className="alert-banner warning",
                ))

        if stats.get("has_data") and stats["metrics"].get("growth_rate_pct") is not None:
            g = stats["metrics"]["growth_rate_pct"]
            if g > 0:
                alerts.append(html.Div(
                    [html.I(className="bi bi-graph-up-arrow fs-5"),
                     html.Div(["Chi phí tháng gần nhất đã ", html.Strong(f"tăng {g}%"), f" ({stats['metrics']['growth_formatted']}) so với tháng liền trước."])],
                    className="alert-banner danger",
                ))

        if not alerts:
            alerts.append(html.Div(
                [html.I(className="bi bi-check-circle-fill fs-5"),
                 html.Div(["Tất cả các khoản chi phí và tình trạng thanh toán của tháng ", html.Strong(m_disp), " đều đang ổn định!"])],
                className="alert-banner success",
            ))

        # 3. Charts (Plotly)
        monthly = stats.get("monthly_summary", [])
        cats = stats.get("category_summary", [])

        fig_bar = go.Figure()
        if monthly:
            fig_bar.add_trace(go.Bar(
                x=[m["month_display"] for m in monthly],
                y=[m["total_amount"] for m in monthly],
                marker_color="#4f46e5",
                text=[format_currency(m["total_amount"]) for m in monthly],
                textposition="outside",
                hovertemplate="Tháng %{x}<br>Chi phí: %{y:,.0f} đ<extra></extra>",
            ))
        else:
            fig_bar.add_annotation(text="Chưa có hóa đơn đã chốt để vẽ biểu đồ", showarrow=False, font=dict(size=14, color="#64748b"))

        fig_bar.update_layout(
            margin=dict(l=20, r=20, t=20, b=30),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=280,
            yaxis=dict(gridcolor="rgba(148,163,184,0.2)"),
        )

        fig_pie = go.Figure()
        if cats:
            colors = ["#4f46e5", "#f59e0b", "#06b6d4", "#10b981", "#8b5cf6"]
            fig_pie.add_trace(go.Pie(
                labels=[c["category_name"] for c in cats],
                values=[c["total_amount"] for c in cats],
                hole=0.6,
                marker=dict(colors=colors[:len(cats)]),
                hovertemplate="%{label}<br>%{value:,.0f} đ (%{percent})<extra></extra>",
            ))
        else:
            fig_pie.add_annotation(text="Chưa có dữ liệu", showarrow=False, font=dict(size=14, color="#64748b"))

        fig_pie.update_layout(
            margin=dict(l=10, r=10, t=10, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            height=280,
            legend=dict(orientation="h", yanchor="bottom", y=-0.15, xanchor="center", x=0.5),
        )

        charts_row = dbc.Row(
            className="g-4 mb-4",
            children=[
                dbc.Col(
                    html.Div(
                        className="custom-card h-100",
                        children=[
                            html.Div(
                                className="card-header-flex",
                                children=[
                                    html.Div([html.I(className="bi bi-bar-chart-fill text-primary me-2"), "Tổng chi phí theo các tháng"], className="card-title-text"),
                                    dcc.Link("Chi tiết →", href="/statistics", className="btn btn-sm btn-link text-decoration-none p-0"),
                                ],
                            ),
                            dcc.Graph(figure=fig_bar, config={"displayModeBar": False}),
                        ],
                    ),
                    xs=12, lg=8,
                ),
                dbc.Col(
                    html.Div(
                        className="custom-card h-100",
                        children=[
                            html.Div(
                                className="card-header-flex",
                                children=[html.Div([html.I(className="bi bi-pie-chart-fill text-warning me-2"), "Cơ cấu chi phí"], className="card-title-text")],
                            ),
                            dcc.Graph(figure=fig_pie, config={"displayModeBar": False}),
                        ],
                    ),
                    xs=12, lg=4,
                ),
            ],
        )

        # 4. Recent expenses table
        if not expenses:
            exp_content = empty_state(
                "bi-inbox",
                f"Chưa có khoản chi nào trong tháng {m_disp}",
                dcc.Link([html.I(className="bi bi-plus-lg me-1"), "Thêm khoản chi đầu tiên"], href="/expenses", className="btn-primary-custom text-decoration-none"),
            )
        else:
            rows = [
                html.Tr([
                    html.Td(format_date(e.get("created_at"))),
                    html.Td(html.Strong(format_month(e.get("billing_month") or month))),
                    html.Td(html.Span([html.I(className="bi bi-tag-fill text-primary me-2"), e["category_name"]])),
                    html.Td(html.Strong(format_currency(e["amount"]))),
                    html.Td(status_badge(e.get("bill_status", "draft"), "bill")),
                    html.Td(dcc.Link("Xem chi tiết", href="/expenses", className="btn-secondary-custom text-decoration-none py-1 px-2 small")),
                ])
                for e in expenses
            ]
            exp_content = html.Div(
                className="table-responsive-custom",
                children=html.Table(
                    className="table-custom",
                    children=[
                        html.Thead(html.Tr([
                            html.Th("Ngày cập nhật"),
                            html.Th("Tháng áp dụng"),
                            html.Th("Loại chi phí"),
                            html.Th("Số tiền"),
                            html.Th("Trạng thái"),
                            html.Th("Thao tác"),
                        ])),
                        html.Tbody(rows),
                    ],
                ),
            )

        recent_card = html.Div(
            className="custom-card",
            children=[
                html.Div(
                    className="card-header-flex",
                    children=[
                        html.Div([html.I(className="bi bi-clock-history text-primary me-2"), "Các khoản chi trong tháng"], className="card-title-text"),
                        dcc.Link("Xem tất cả khoản chi", href="/expenses", className="btn-secondary-custom text-decoration-none py-1 px-3 small"),
                    ],
                ),
                exp_content,
            ],
        )

        return html.Div([cards, html.Div(alerts), charts_row, recent_card])
