from flask import Blueprint

cuentas_cobrar_bp = Blueprint('cuentas_cobrar', __name__, url_prefix='/cuentas-por-cobrar')

from app.blueprints.cuentas_cobrar import rutas  # noqa: E402, F401
