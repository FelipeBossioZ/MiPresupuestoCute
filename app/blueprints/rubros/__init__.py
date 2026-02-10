from flask import Blueprint

rubros_bp = Blueprint('rubros', __name__, url_prefix='/rubros')

from app.blueprints.rubros import rutas  # noqa: E402, F401
