from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required
from datetime import date
from decimal import Decimal
from app.blueprints.cuentas_pagar import cuentas_pagar_bp
from app.blueprints.cuentas_pagar.formularios import FormCuentaPorPagar
from app.extensiones import db
from app.modelos import Rubro, Movimiento, CuentaPorPagar


def _cargar_rubros_choices(formulario: FormCuentaPorPagar) -> None:
    """Carga las opciones de rubros en el formulario."""
    rubros = Rubro.query.order_by(Rubro.nombre).all()
    formulario.rubro.choices = [(0, '-- Sin rubro --')] + [
        (r.id, f'{r.codigo_oficial} - {r.nombre}') for r in rubros
    ]


@cuentas_pagar_bp.route('/')
@login_required
def listar():
    filtro = request.args.get('estado', 'PENDIENTE')
    query = CuentaPorPagar.query

    if filtro == 'PENDIENTE':
        query = query.filter_by(estado='PENDIENTE')
    elif filtro == 'PAGADA':
        query = query.filter_by(estado='PAGADA')
    elif filtro == 'VENCIDA':
        hoy = date.today()
        query = query.filter(
            CuentaPorPagar.estado == 'PENDIENTE',
            CuentaPorPagar.fecha_vencimiento < hoy,
        )

    cuentas = query.order_by(CuentaPorPagar.fecha_vencimiento.asc()).all()
    hoy = date.today()

    return render_template(
        'cuentas_pagar/lista.html',
        cuentas=cuentas,
        filtro_actual=filtro,
        hoy=hoy,
    )


@cuentas_pagar_bp.route('/nueva', methods=['GET', 'POST'])
@login_required
def nueva():
    formulario = FormCuentaPorPagar()
    _cargar_rubros_choices(formulario)

    if formulario.validate_on_submit():
        cuenta = CuentaPorPagar(
            proveedor=formulario.proveedor.data,
            concepto=formulario.concepto.data,
            monto=formulario.monto.data,
            fecha_emision=formulario.fecha_emision.data,
            fecha_vencimiento=formulario.fecha_vencimiento.data,
            rubro_id=formulario.rubro.data if formulario.rubro.data != 0 else None,
            notas=formulario.notas.data or '',
        )
        db.session.add(cuenta)
        db.session.commit()
        flash('Cuenta por pagar registrada.', 'success')
        return redirect(url_for('cuentas_pagar.listar'))

    return render_template(
        'cuentas_pagar/formulario.html',
        formulario=formulario,
        accion='Nueva',
    )


@cuentas_pagar_bp.route('/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def editar(id: int):
    cuenta = CuentaPorPagar.query.get_or_404(id)
    formulario = FormCuentaPorPagar(obj=cuenta)
    _cargar_rubros_choices(formulario)

    if formulario.validate_on_submit():
        cuenta.proveedor = formulario.proveedor.data
        cuenta.concepto = formulario.concepto.data
        cuenta.monto = formulario.monto.data
        cuenta.fecha_emision = formulario.fecha_emision.data
        cuenta.fecha_vencimiento = formulario.fecha_vencimiento.data
        cuenta.rubro_id = formulario.rubro.data if formulario.rubro.data != 0 else None
        cuenta.notas = formulario.notas.data or ''
        db.session.commit()
        flash('Cuenta actualizada.', 'success')
        return redirect(url_for('cuentas_pagar.listar'))

    if request.method == 'GET':
        formulario.proveedor.data = cuenta.proveedor
        formulario.concepto.data = cuenta.concepto
        formulario.monto.data = cuenta.monto
        formulario.fecha_emision.data = cuenta.fecha_emision
        formulario.fecha_vencimiento.data = cuenta.fecha_vencimiento
        formulario.rubro.data = cuenta.rubro_id or 0
        formulario.notas.data = cuenta.notas

    return render_template(
        'cuentas_pagar/formulario.html',
        formulario=formulario,
        accion='Editar',
        cuenta=cuenta,
    )


@cuentas_pagar_bp.route('/<int:id>/marcar-pagada', methods=['POST'])
@login_required
def marcar_pagada(id: int):
    cuenta = CuentaPorPagar.query.get_or_404(id)
    cuenta.estado = 'PAGADA'
    db.session.commit()
    flash(f'Cuenta de {cuenta.proveedor} marcada como PAGADA.', 'success')
    return redirect(url_for('cuentas_pagar.listar'))


@cuentas_pagar_bp.route('/<int:id>/eliminar', methods=['POST'])
@login_required
def eliminar(id: int):
    cuenta = CuentaPorPagar.query.get_or_404(id)
    db.session.delete(cuenta)
    db.session.commit()
    flash('Cuenta eliminada.', 'success')
    return redirect(url_for('cuentas_pagar.listar'))
