from datetime import timedelta
# pyrefly: ignore[missing-import]
from flask import Flask, jsonify, request, session
from config import Config
from database import init_db
from models import get_user_by_id
from routes.auth import auth_bp
from routes.members import members_bp
from routes.expenses import expenses_bp
from routes.bills import bills_bp
from routes.payments import payments_bp
from routes.statistics import stats_bp
from routes.exports import exports_bp
from routes.settings import settings_bp
from ui_app import create_dash_app
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def create_app():
    app = Flask(__name__, static_folder='static')
    app.config.from_object(Config)
    app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)

    # Initialize DB on start
    with app.app_context():
        try:
            init_db()
        except Exception as e:
            logger.warning(f"Database init warning (may need MySQL running): {e}")

    # Register API Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(members_bp)
    app.register_blueprint(expenses_bp)
    app.register_blueprint(bills_bp)
    app.register_blueprint(payments_bp)
    app.register_blueprint(stats_bp)
    app.register_blueprint(exports_bp)
    app.register_blueprint(settings_bp)

    # Mount Pure-Python Dash Web UI onto Flask at '/'
    dash_app = create_dash_app(app)

    # Serve Dash SPA index for direct page URLs & browser refreshes
    for page_route in [
        '/login', '/register', '/dashboard', '/members', '/expenses', '/bills',
        '/payments', '/statistics', '/history', '/settings'
    ]:
        app.add_url_rule(page_route, endpoint=f"dash_page_{page_route}", view_func=dash_app.index)

    @app.before_request
    def guard_api_404_and_auth():
        if request.path.startswith('/api/'):
            api_prefixes = (
                'auth.', 'members.', 'expenses.', 'bills.', 'payments.',
                'statistics.', 'exports.', 'settings.'
            )
            if not request.endpoint or not request.endpoint.startswith(api_prefixes):
                return jsonify({
                    "success": False,
                    "message": "Endpoint không tồn tại (404 Not Found)"
                }), 404
            if not request.path.startswith('/api/auth/'):
                user_id = session.get('user_id')
                if not user_id or not get_user_by_id(user_id):
                    session.clear()
                    return jsonify({
                        "success": False,
                        "message": "Vui lòng đăng nhập để tiếp tục"
                    }), 401

    @app.after_request
    def add_header(response):
        # Prevent browser from caching API and dynamic responses
        if request.path.startswith('/api/'):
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
        return dash_app.index(), 404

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
