from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required
from decimal import Decimal, InvalidOperation
from app.blueprints.rubros import rubros_bp
from app.extensiones import db
from app.modelos import Rubro, Movimiento


@rubros_bp.route('/', methods=['GET', 'POST'])
@login_required
def configurar():
    if request.method == 'POST':
        accion = request.form.get('accion')

        if accion == 'actualizar':
            rubro = db.session.get(Rubro, request.form.get('id', type=int))
            if rubro:
                try:
                    monto_str = request.form.get('monto', '0')
                    rubro.presupuesto_mensual = Decimal(monto_str)
                except (InvalidOperation, ValueError):
                    rubro.presupuesto_mensual = Decimal('0')

                rubro.es_real = request.form.get('es_real') == 'on'
                db.session.commit()
                flash('Rubro actualizado.', 'success')

        elif accion == 'eliminar_todo':
            rubro = db.session.get(Rubro, request.form.get('id_borrar', type=int))
            if rubro:
                cantidad = Movimiento.query.filter_by(rubro_id=rubro.id).delete()
                db.session.commit()
                flash(
                    f'Se eliminaron {cantidad} movimientos de: {rubro.nombre}',
                    'success',
                )

        return redirect(url_for('rubros.configurar'))

    filtro = request.args.get('filtro', 'TODOS')
    query = Rubro.query.order_by(Rubro.nombre)
    if filtro == 'REALES':
        query = query.filter_by(es_real=True)
    elif filtro == 'PUENTES':
        query = query.filter_by(es_real=False)

    return render_template(
        'rubros/configurar.html',
        rubros=query.all(),
        filtro_actual=filtro,
    )
