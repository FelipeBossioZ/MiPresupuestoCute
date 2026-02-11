from flask import Blueprint

cuentas_pagar_bp = Blueprint('cuentas_pagar', __name__, url_prefix='/cuentas-por-pagar')

from app.blueprints.cuentas_pagar import rutas  # noqa: E402, F401
