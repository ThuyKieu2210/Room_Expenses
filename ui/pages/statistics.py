from datetime import date
import time
from dash import html, dcc, Input, Output, no_update
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
from analytics import get_statistics_data
from ui.helpers import format_currency, is_authenticated


def layout():
    cur_year = date.today().year
    years = [cur_year, cur_year - 1, cur_year - 2]
    return html.Div([
        html.Div(
            className="d-flex align-items-center justify-content-between mb-4 flex-wrap gap-3",
            children=[
                html.Div([
                    html.H2("Thống kê & Phân tích chi phí", className="h4 fw-bold mb-1"),
                    html.Div("Phân tích chuyên sâu bằng Pandas, NumPy và trực quan hóa dữ liệu qua biểu đồ Matplotlib", className="text-muted small"),
                ]),
                html.Div(
                    className="d-flex align-items-center gap-2",
                    children=[
                        html.Label("Chọn năm:", className="form-label-custom m-0 text-muted"),
                        dbc.Select(
                            id="stats-year-select",
                            options=[{"label": str(y), "value": str(y)} for y in years],
                            value=str(cur_year),
                            style={"width": "120px"},
                            className="form-select-custom",
                        ),
                        dbc.Button(
                            [html.I(className="bi bi-file-earmark-image me-2"), "Xem biểu đồ Matplotlib gốc"],
                            id="btn-open-mpl-modal",
                            className="btn-primary-custom",
                            n_clicks=0,
                        ),
                    ],
                ),
            ],
        ),

        html.Div(id="stats-main-content"),

        # Matplotlib Modal
        dbc.Modal(
            id="mpl-charts-modal",
            size="lg",
            centered=True,
            is_open=False,
            children=[
                dbc.ModalHeader(dbc.ModalTitle([html.I(className="bi bi-file-earmark-image me-2 text-primary"), "Biểu đồ Matplotlib chính thức từ máy chủ Python"])),
                dbc.ModalBody(id="mpl-modal-body"),
                dbc.ModalFooter(dbc.Button("Đóng", id="btn-close-mpl-modal", className="btn-secondary-custom", n_clicks=0)),
            ],
        ),
    ])


def register_callbacks(dash_app):
    @dash_app.callback(
        Output("stats-main-content", "children"),
        Input("stats-year-select", "value"),
        Input("refresh-trigger", "data"),
        Input("url", "pathname"),
    )
    def render_statistics(year_str, _refresh, pathname):
        if not is_authenticated() or pathname != "/statistics":
            return no_update

        year = int(year_str) if year_str else date.today().year
        stats = get_statistics_data(year=year)
        has_data = stats.get("has_data", False)
        m = stats.get("metrics", {})

        # 5 Metric cards
        if not has_data:
            total_s = avg_m_s = avg_p_s = max_s = "0 đ"
            growth_el = "—"
        else:
            total_s = m["total_formatted"]
            avg_m_s = m["avg_monthly_formatted"]
            avg_p_s = m["avg_member_formatted"]
            max_s = m["max_formatted"]
            g = m.get("growth_rate_pct")
            if g is not None:
                sign = "+" if g > 0 else ""
                cls = "text-danger" if g > 0 else "text-success"
                growth_el = html.Div([
                    html.Span(f"{sign}{g}%", className=f"{cls} fw-bold"),
                    html.Div(f"({m['growth_formatted']})", className="small text-muted mt-1"),
                ])
            else:
                growth_el = html.Span("Chưa đủ dữ liệu so sánh", className="small text-muted")

        def mini_card(label, value, sub, val_cls=""):
            return dbc.Col(
                html.Div(
                    className="stat-card h-100",
                    children=html.Div(
                        className="stat-info",
                        children=[
                            html.Div(label, className="stat-label"),
                            html.Div(value, className=f"stat-value {val_cls}"),
                            html.Div(sub, className="stat-sub"),
                        ],
                    ),
                ),
                xs=12, sm=6, lg=True,
            )

        metrics_row = dbc.Row(
            className="g-3 mb-4",
            children=[
                mini_card("Tổng chi phí trong kỳ", total_s, "Các hóa đơn đã chốt", "text-primary"),
                mini_card("Bình quân / tháng", avg_m_s, "NumPy Mean"),
                mini_card("Bình quân / người", avg_p_s, "Mỗi thành viên / tháng", "text-success"),
                mini_card("Khoản chi lớn nhất", max_s, "Tháng chi tiêu cao điểm", "text-warning"),
                mini_card("Tăng/giảm kỳ gần nhất", growth_el, "So với tháng trước"),
            ],
        )

        # Insights box
        insights = stats.get("insights", [])
        insights_children = [
            html.Div([
                html.I(className="bi bi-lightbulb-fill text-warning mt-1", style={"fontSize": "16px"}),
                html.Div(item, style={"fontSize": "14px", "lineHeight": "1.5"}),
            ], className="d-flex align-items-start gap-3 mb-2")
            for item in insights
        ]
        insights_card = html.Div(
            className="custom-card mb-4",
            style={"background": "linear-gradient(135deg, rgba(79,70,229,0.04), rgba(6,182,212,0.04))", "borderLeft": "4px solid var(--primary)"},
            children=[
                html.Div([html.I(className="bi bi-stars text-primary me-2"), "Nhận xét định lượng từ dữ liệu thực tế"], className="card-title-text mb-3"),
                html.Div(insights_children or "Chưa có đủ số liệu hóa đơn đã chốt."),
            ],
        )

        # Charts
        monthly = stats.get("monthly_summary", [])
        cats = stats.get("category_summary", [])

        fig_bar = go.Figure()
        if monthly:
            fig_bar.add_trace(go.Bar(
                x=[x["month_display"] for x in monthly],
                y=[x["total_amount"] for x in monthly],
                marker_color="#4f46e5",
                text=[format_currency(x["total_amount"]) for x in monthly],
                textposition="outside",
                hovertemplate="Tháng %{x}<br>Chi phí: %{y:,.0f} đ<extra></extra>",
            ))
        else:
            fig_bar.add_annotation(text="Chưa có dữ liệu", showarrow=False)
        fig_bar.update_layout(margin=dict(l=20, r=20, t=20, b=30), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=300)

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
            fig_pie.add_annotation(text="Chưa có dữ liệu", showarrow=False)
        fig_pie.update_layout(margin=dict(l=10, r=10, t=10, b=10), paper_bgcolor="rgba(0,0,0,0)", height=300, legend=dict(orientation="h", yanchor="bottom", y=-0.15, xanchor="center", x=0.5))

        fig_line = go.Figure()
        if monthly:
            fig_line.add_trace(go.Scatter(
                x=[x["month_display"] for x in monthly],
                y=[x["total_amount"] for x in monthly],
                mode="lines+markers",
                line=dict(color="#8b5cf6", width=3),
                marker=dict(size=8),
                fill="tozeroy",
                fillcolor="rgba(139, 92, 246, 0.12)",
                hovertemplate="Tháng %{x}<br>Tổng chi: %{y:,.0f} đ<extra></extra>",
            ))
        else:
            fig_line.add_annotation(text="Chưa có dữ liệu", showarrow=False)
        fig_line.update_layout(margin=dict(l=20, r=20, t=20, b=30), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=280)

        charts_row = dbc.Row(
            className="g-4 mb-4",
            children=[
                dbc.Col(html.Div([
                    html.Div(html.Div([html.I(className="bi bi-bar-chart-line-fill text-primary me-2"), "Biểu đồ 1: Tổng chi phí theo tháng (Cột)"], className="card-title-text"), className="card-header-flex"),
                    dcc.Graph(figure=fig_bar, config={"displayModeBar": False}),
                ], className="custom-card h-100"), xs=12, lg=7),
                dbc.Col(html.Div([
                    html.Div(html.Div([html.I(className="bi bi-pie-chart-fill text-warning me-2"), "Biểu đồ 2: Cơ cấu chi phí (Tròn/Donut)"], className="card-title-text"), className="card-header-flex"),
                    dcc.Graph(figure=fig_pie, config={"displayModeBar": False}),
                ], className="custom-card h-100"), xs=12, lg=5),
            ],
        )

        trend_card = html.Div([
            html.Div(html.Div([html.I(className="bi bi-graph-up text-secondary me-2"), "Biểu đồ 3: Xu hướng biến động chi phí qua thời gian (Đường)"], className="card-title-text"), className="card-header-flex"),
            dcc.Graph(figure=fig_line, config={"displayModeBar": False}),
        ], className="custom-card mb-4")

        # Category Breakdown Table
        if not cats:
            cat_body = [html.Tr(html.Td("Chưa có dữ liệu chi phí", colSpan=4, className="text-center py-3 text-muted"))]
        else:
            cat_body = [
                html.Tr([
                    html.Td(html.Strong(c["category_name"])),
                    html.Td(html.Strong(c["total_formatted"])),
                    html.Td(html.Div([
                        dbc.Progress(value=c["percentage"], color="primary", className="flex-grow-1", style={"height": "6px"}),
                        html.Span(f"{c['percentage']}%", className="small fw-bold"),
                    ], className="d-flex align-items-center gap-2")),
                    html.Td(f"{c['count']} khoản"),
                ])
                for c in cats
            ]

        cat_card = html.Div(
            className="custom-card",
            children=[
                html.Div(html.Div([html.I(className="bi bi-table text-primary me-2"), "Bảng tổng hợp chi phí theo từng danh mục"], className="card-title-text"), className="card-header-flex"),
                html.Div(
                    className="table-responsive-custom",
                    children=html.Table(
                        className="table-custom",
                        children=[
                            html.Thead(html.Tr([html.Th("Loại chi phí"), html.Th("Tổng chi phí"), html.Th("Tỷ lệ %", style={"width": "35%"}), html.Th("Số khoản chi")])),
                            html.Tbody(cat_body),
                        ],
                    ),
                ),
            ],
        )

        return html.Div([metrics_row, insights_card, charts_row, trend_card, cat_card])

    @dash_app.callback(
        Output("mpl-charts-modal", "is_open"),
        Output("mpl-modal-body", "children"),
        Input("btn-open-mpl-modal", "n_clicks"),
        Input("btn-close-mpl-modal", "n_clicks"),
        Input("stats-year-select", "value"),
        prevent_initial_call=True,
    )
    def handle_mpl_modal(open_clicks, _close, year):
        from dash import ctx
        trig = ctx.triggered_id
        if trig == "btn-close-mpl-modal":
            return False, no_update
        if trig == "btn-open-mpl-modal" and open_clicks:
            ts = int(time.time())
            y = year or date.today().year
            body = [
                html.Div([
                    html.H6("1. Biểu đồ chi phí theo tháng (Bar Chart)", className="fw-bold mb-2"),
                    html.Img(src=f"/api/charts/monthly.png?year={y}&t={ts}", className="img-fluid rounded border shadow-sm"),
                ], className="mb-4 text-center"),
                html.Div([
                    html.H6("2. Biểu đồ cơ cấu chi phí (Donut / Pie Chart)", className="fw-bold mb-2"),
                    html.Img(src=f"/api/charts/structure.png?year={y}&t={ts}", className="img-fluid rounded border shadow-sm"),
                ], className="mb-4 text-center"),
                html.Div([
                    html.H6("3. Biểu đồ xu hướng biến động chi phí (Trend Line Chart)", className="fw-bold mb-2"),
                    html.Img(src=f"/api/charts/trend.png?year={y}&t={ts}", className="img-fluid rounded border shadow-sm"),
                ], className="text-center"),
            ]
            return True, body
        return no_update, no_update

