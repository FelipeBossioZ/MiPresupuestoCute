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
from app.servicios.alertas import (
    obtener_resumen_cuentas,
    obtener_cuentas_urgentes,
    obtener_cartera_por_antiguedad,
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
    resumen_cuentas = obtener_resumen_cuentas()

    return render_template(
        'principal/dashboard.html',
        caja=caja,
        operativo=operativo,
        gtff=gtff,
        puentes=puentes,
        alertas=alertas,
        resumen_cuentas=resumen_cuentas,
        fecha=hoy,
    )


@principal_bp.route('/alertas')
@login_required
def panel_alertas():
    resumen = obtener_resumen_cuentas()
    urgentes = obtener_cuentas_urgentes(limite=15)
    cartera = obtener_cartera_por_antiguedad()

    return render_template(
        'alertas/panel.html',
        resumen=resumen,
        urgentes=urgentes,
        cartera=cartera,
    )
