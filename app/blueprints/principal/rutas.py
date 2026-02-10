from flask import render_template
from flask_login import login_required
from app.blueprints.principal import principal_bp
from app.servicios.dashboard import (
    obtener_resumen_caja,
    obtener_gastos_operativos,
    obtener_gastos_gtff,
    obtener_puentes,
    obtener_alertas,
)
from datetime import date


@principal_bp.route('/')
@login_required
def dashboard():
    hoy = date.today()
    caja = obtener_resumen_caja()
    operativo = obtener_gastos_operativos()
    gtff = obtener_gastos_gtff()
    puentes = obtener_puentes()
    alertas = obtener_alertas()

    return render_template(
        'principal/dashboard.html',
        caja=caja,
        operativo=operativo,
        gtff=gtff,
        puentes=puentes,
        alertas=alertas,
        fecha=hoy,
    )
