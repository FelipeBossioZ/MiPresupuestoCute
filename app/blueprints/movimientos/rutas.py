from flask import render_template, redirect, url_for, flash, request, send_file
from flask_login import login_required
from datetime import datetime
from decimal import Decimal, InvalidOperation
from app.blueprints.movimientos import movimientos_bp
from app.blueprints.movimientos.formularios import FormMovimiento, FormImportar
from app.extensiones import db
from app.modelos import Rubro, Movimiento
from app.servicios.consultas import construir_query_movimientos
from app.servicios.importar_excel import importar_excel
from app.servicios.exportar_excel import exportar_movimientos_a_excel


@movimientos_bp.route('/')
@login_required
def listar():
    query = construir_query_movimientos(request.args)
    pagina = request.args.get('page', 1, type=int)
    paginacion = query.paginate(page=pagina, per_page=50)
    rubros = Rubro.query.order_by(Rubro.nombre).all()
    return render_template(
        'movimientos/lista.html',
        movimientos=paginacion,
        rubros=rubros,
        filtros=request.args,
    )


@movimientos_bp.route('/nuevo', methods=['GET', 'POST'])
@login_required
def nuevo():
    formulario = FormMovimiento()
    formulario.rubro.choices = [
        (r.id, f'{r.codigo_oficial} - {r.nombre}')
        for r in Rubro.query.order_by(Rubro.nombre).all()
    ]

    if formulario.validate_on_submit():
        rubro = db.session.get(Rubro, formulario.rubro.data)
        if not rubro:
            flash('Rubro no encontrado.', 'danger')
            return redirect(url_for('movimientos.nuevo'))

        movimiento = Movimiento(
            fecha=formulario.fecha.data,
            descripcion=formulario.descripcion.data,
            detalle=formulario.detalle.data or '',
            monto=formulario.monto.data,
            tipo=rubro.tipo,
            centro_costo=formulario.centro.data,
            rubro_id=rubro.id,
        )
        db.session.add(movimiento)
        db.session.commit()
        flash('Movimiento registrado.', 'success')
        return redirect(url_for('movimientos.listar'))

    return render_template(
        'movimientos/formulario.html',
        formulario=formulario,
        accion='Crear',
    )


@movimientos_bp.route('/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def editar(id: int):
    mov = Movimiento.query.get_or_404(id)
    formulario = FormMovimiento(obj=mov)
    formulario.rubro.choices = [
        (r.id, f'{r.codigo_oficial} - {r.nombre}')
        for r in Rubro.query.order_by(Rubro.nombre).all()
    ]

    if formulario.validate_on_submit():
        rubro = db.session.get(Rubro, formulario.rubro.data)
        if not rubro:
            flash('Rubro no encontrado.', 'danger')
            return redirect(url_for('movimientos.editar', id=id))

        mov.fecha = formulario.fecha.data
        mov.descripcion = formulario.descripcion.data
        mov.detalle = formulario.detalle.data or ''
        mov.monto = formulario.monto.data
        mov.centro_costo = formulario.centro.data
        mov.rubro_id = rubro.id
        mov.tipo = rubro.tipo
        db.session.commit()
        flash('Movimiento actualizado.', 'success')
        return redirect(url_for('movimientos.listar'))

    # Pre-llenar valores para GET
    if request.method == 'GET':
        formulario.fecha.data = mov.fecha
        formulario.descripcion.data = mov.descripcion
        formulario.detalle.data = mov.detalle
        formulario.monto.data = mov.monto
        formulario.centro.data = mov.centro_costo
        formulario.rubro.data = mov.rubro_id

    return render_template(
        'movimientos/formulario.html',
        formulario=formulario,
        accion='Editar',
        mov=mov,
    )


@movimientos_bp.route('/<int:id>/eliminar', methods=['POST'])
@login_required
def eliminar(id: int):
    mov = Movimiento.query.get_or_404(id)
    db.session.delete(mov)
    db.session.commit()
    flash('Movimiento eliminado.', 'success')
    return redirect(url_for('movimientos.listar'))


@movimientos_bp.route('/exportar')
@login_required
def exportar():
    query = construir_query_movimientos(request.args)
    movimientos = query.all()
    output = exportar_movimientos_a_excel(movimientos)
    nombre_archivo = f"Reporte_{datetime.now().strftime('%Y%m%d')}.xlsx"
    return send_file(output, download_name=nombre_archivo, as_attachment=True)


@movimientos_bp.route('/importar', methods=['GET', 'POST'])
@login_required
def importar():
    formulario = FormImportar()
    resultado = None

    if formulario.validate_on_submit():
        archivo = formulario.archivo.data
        resultado = importar_excel(archivo)
        flash(
            f'Importación completada: {resultado.rubros_creados} códigos nuevos, '
            f'{resultado.movimientos_creados} movimientos registrados.',
            'success',
        )
        if resultado.errores:
            for error in resultado.errores[:5]:
                flash(error, 'warning')

        return redirect(url_for('rubros.configurar'))

    return render_template(
        'movimientos/importar.html',
        formulario=formulario,
        resultado=resultado,
    )
