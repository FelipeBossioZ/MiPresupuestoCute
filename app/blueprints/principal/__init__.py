from flask import Blueprint

principal_bp = Blueprint('principal', __name__)

from app.blueprints.principal import rutas  # noqa: E402, F401
