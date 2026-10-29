from flask import Blueprint, request, jsonify, send_file
from datetime import date
from analytics import get_statistics_data
from charts import (
    generate_monthly_bar_chart,
    generate_structure_pie_chart,
    generate_trend_line_chart
)

stats_bp = Blueprint('statistics', __name__)

@stats_bp.route('/api/statistics', methods=['GET'])
def get_stats():
    year = request.args.get('year')
    from_month = request.args.get('from')
    to_month = request.args.get('to')

    try:
        y_int = int(year) if year else None
        data = get_statistics_data(year=y_int, from_month=from_month, to_month=to_month)
        return jsonify({
            "success": True,
            "message": "Lấy số liệu thống kê thành công",
            "data": data
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@stats_bp.route('/api/charts/monthly.png', methods=['GET'])
def chart_monthly():
    year = request.args.get('year')
    try:
        y_int = int(year) if year else date.today().year
        buf = generate_monthly_bar_chart(y_int)
        return send_file(buf, mimetype='image/png')
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@stats_bp.route('/api/charts/structure.png', methods=['GET'])
def chart_structure():
    month = request.args.get('month')
    year = request.args.get('year')
    try:
        y_int = int(year) if year else None
        buf = generate_structure_pie_chart(month_str=month, year=y_int)
        return send_file(buf, mimetype='image/png')
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@stats_bp.route('/api/charts/trend.png', methods=['GET'])
def chart_trend():
    year = request.args.get('year')
    try:
        y_int = int(year) if year else date.today().year
        buf = generate_trend_line_chart(y_int)
        return send_file(buf, mimetype='image/png')
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
