from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required
from datetime import date
from app.blueprints.cuentas_cobrar import cuentas_cobrar_bp
from app.blueprints.cuentas_cobrar.formularios import FormCuentaPorCobrar
from app.extensiones import db
from app.modelos import Rubro, CuentaPorCobrar


def _cargar_rubros_choices(formulario: FormCuentaPorCobrar) -> None:
    """Carga las opciones de rubros en el formulario."""
    rubros = Rubro.query.order_by(Rubro.nombre).all()
    formulario.rubro.choices = [(0, '-- Sin rubro --')] + [
        (r.id, f'{r.codigo_oficial} - {r.nombre}') for r in rubros
    ]


@cuentas_cobrar_bp.route('/')
@login_required
def listar():
    filtro = request.args.get('estado', 'PENDIENTE')
    query = CuentaPorCobrar.query

    if filtro == 'PENDIENTE':
        query = query.filter_by(estado='PENDIENTE')
    elif filtro == 'COBRADA':
        query = query.filter_by(estado='COBRADA')
    elif filtro == 'VENCIDA':
        hoy = date.today()
        query = query.filter(
            CuentaPorCobrar.estado == 'PENDIENTE',
            CuentaPorCobrar.fecha_vencimiento < hoy,
        )

    cuentas = query.order_by(CuentaPorCobrar.fecha_vencimiento.asc()).all()
    hoy = date.today()

    return render_template(
        'cuentas_cobrar/lista.html',
        cuentas=cuentas,
        filtro_actual=filtro,
        hoy=hoy,
    )


@cuentas_cobrar_bp.route('/nueva', methods=['GET', 'POST'])
@login_required
def nueva():
    formulario = FormCuentaPorCobrar()
    _cargar_rubros_choices(formulario)

    if formulario.validate_on_submit():
        cuenta = CuentaPorCobrar(
            cliente=formulario.cliente.data,
            concepto=formulario.concepto.data,
            monto=formulario.monto.data,
            fecha_emision=formulario.fecha_emision.data,
            fecha_vencimiento=formulario.fecha_vencimiento.data,
            rubro_id=formulario.rubro.data if formulario.rubro.data != 0 else None,
            notas=formulario.notas.data or '',
        )
        db.session.add(cuenta)
        db.session.commit()
        flash('Cuenta por cobrar registrada.', 'success')
        return redirect(url_for('cuentas_cobrar.listar'))

    return render_template(
        'cuentas_cobrar/formulario.html',
        formulario=formulario,
        accion='Nueva',
    )


@cuentas_cobrar_bp.route('/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def editar(id: int):
    cuenta = CuentaPorCobrar.query.get_or_404(id)
    formulario = FormCuentaPorCobrar(obj=cuenta)
    _cargar_rubros_choices(formulario)

    if formulario.validate_on_submit():
        cuenta.cliente = formulario.cliente.data
        cuenta.concepto = formulario.concepto.data
        cuenta.monto = formulario.monto.data
        cuenta.fecha_emision = formulario.fecha_emision.data
        cuenta.fecha_vencimiento = formulario.fecha_vencimiento.data
        cuenta.rubro_id = formulario.rubro.data if formulario.rubro.data != 0 else None
        cuenta.notas = formulario.notas.data or ''
        db.session.commit()
        flash('Cuenta actualizada.', 'success')
        return redirect(url_for('cuentas_cobrar.listar'))

    if request.method == 'GET':
        formulario.cliente.data = cuenta.cliente
        formulario.concepto.data = cuenta.concepto
        formulario.monto.data = cuenta.monto
        formulario.fecha_emision.data = cuenta.fecha_emision
        formulario.fecha_vencimiento.data = cuenta.fecha_vencimiento
        formulario.rubro.data = cuenta.rubro_id or 0
        formulario.notas.data = cuenta.notas

    return render_template(
        'cuentas_cobrar/formulario.html',
        formulario=formulario,
        accion='Editar',
        cuenta=cuenta,
    )


@cuentas_cobrar_bp.route('/<int:id>/marcar-cobrada', methods=['POST'])
@login_required
def marcar_cobrada(id: int):
    cuenta = CuentaPorCobrar.query.get_or_404(id)
    cuenta.estado = 'COBRADA'
    db.session.commit()
    flash(f'Cuenta de {cuenta.cliente} marcada como COBRADA.', 'success')
    return redirect(url_for('cuentas_cobrar.listar'))


@cuentas_cobrar_bp.route('/<int:id>/eliminar', methods=['POST'])
@login_required
def eliminar(id: int):
    cuenta = CuentaPorCobrar.query.get_or_404(id)
    db.session.delete(cuenta)
    db.session.commit()
    flash('Cuenta eliminada.', 'success')
    return redirect(url_for('cuentas_cobrar.listar'))
