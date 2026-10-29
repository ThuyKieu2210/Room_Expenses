import os
# pyrefly: ignore[missing-import]
from flask import Flask, render_template, jsonify, request
from config import Config
from database import init_db
from routes.members import members_bp
from routes.expenses import expenses_bp
from routes.bills import bills_bp
from routes.payments import payments_bp
from routes.statistics import stats_bp
from routes.exports import exports_bp
from routes.settings import settings_bp
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

def create_app():
    app = Flask(__name__, static_folder='static', template_folder='templates')
    app.config.from_object(Config)

    # Initialize DB on start
    with app.app_context():
        try:
            init_db()
        except Exception as e:
            logger.warning(f"Database init warning (may need MySQL running): {e}")

    # Register Blueprints
    app.register_blueprint(members_bp)
    app.register_blueprint(expenses_bp)
    app.register_blueprint(bills_bp)
    app.register_blueprint(payments_bp)
    app.register_blueprint(stats_bp)
    app.register_blueprint(exports_bp)
    app.register_blueprint(settings_bp)

    @app.route('/')
    def index():
        return render_template('index.html')

    @app.after_request
    def add_header(response):
        # Prevent browser from caching API and dynamic HTML responses
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        return response

    @app.errorhandler(404)
    def handle_404(e):
        if request.path.startswith('/api/'):
            return jsonify({
                "success": False,
                "message": "Endpoint không tồn tại (404 Not Found)"
            }), 404
        return render_template('index.html'), 404

    @app.errorhandler(500)
    def handle_500(e):
        logger.error(f"Server 500: {e}")
        if request.path.startswith('/api/'):
            return jsonify({
                "success": False,
                "message": "Lỗi máy chủ nội bộ (500 Internal Server Error)"
            }), 500
        return "Internal Server Error", 500

    return app

app = create_app()

if __name__ == '__main__':
    logger.info(f"Starting Room Expenses Server on http://localhost:{Config.PORT}")
    app.run(host='0.0.0.0', port=Config.PORT, debug=Config.DEBUG)
