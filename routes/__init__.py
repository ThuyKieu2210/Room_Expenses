# API Blueprints package
# pyrefly: ignore[missing-import]
from flask import Blueprint

api_bp = Blueprint('api', __name__, url_prefix='/api')
