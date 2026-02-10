from flask import Blueprint

movimientos_bp = Blueprint('movimientos', __name__, url_prefix='/movimientos')

from app.blueprints.movimientos import rutas  # noqa: E402, F401
