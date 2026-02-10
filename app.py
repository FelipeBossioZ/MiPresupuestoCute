import os
import io
import csv
from flask import Flask, render_template, request, redirect, url_for, flash, send_file
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func
from datetime import datetime, date
import pandas as pd

app = Flask(__name__)
app.secret_key = 'tu_clave_secreta_super_cute'

# --- CONFIGURACIÓN ---
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///finanzas_inteligentes.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# --- MODELOS ---
class Rubro(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    codigo_oficial = db.Column(db.String(20), unique=True)
    nombre = db.Column(db.String(150))
    tipo = db.Column(db.String(20)) 
    es_real = db.Column(db.Boolean, default=True)
    presupuesto_mensual = db.Column(db.Float, default=0) 
    movimientos = db.relationship('Movimiento', backref='rubro', lazy=True)

class Movimiento(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    fecha = db.Column(db.Date, nullable=False)
    descripcion = db.Column(db.String(255)) # El Concepto General
    detalle = db.Column(db.String(255))      # <--- NUEVO: El detalle específico (Col H/I)
    monto = db.Column(db.Float, nullable=False)
    tipo = db.Column(db.String(20)) 
    centro_costo = db.Column(db.String(20)) 
    rubro_id = db.Column(db.Integer, db.ForeignKey('rubro.id'))

# --- FUNCIONES AUXILIARES ---
def procesar_fecha(fecha_raw):
    try:
        if isinstance(fecha_raw, datetime): return fecha_raw.date()
        return pd.to_datetime(fecha_raw).date()
    except: return date.today()

def limpiar_columna(texto):
    if not texto: return ""
    return str(texto).upper().strip().replace('Á','A').replace('É','E').replace('Í','I').replace('Ó','O').replace('Ú','U')

# --- CONSTRUCTOR DE CONSULTAS (FILTROS) ---
def construir_query_movimientos(args):
    query = Movimiento.query.join(Rubro)

    # 1. Filtros básicos
    rubro_id = args.get('rubro')
    centro = args.get('centro')
    tipo = args.get('tipo')
    buscar = args.get('buscar')
    
    if rubro_id and rubro_id != 'TODOS': query = query.filter(Movimiento.rubro_id == rubro_id)
    if centro and centro != 'TODOS': query = query.filter(Movimiento.centro_costo == centro)
    
    # NUEVO FILTRO DE TIPO
    if tipo and tipo != 'TODOS': query = query.filter(Movimiento.tipo == tipo)

    if buscar: 
        # Busca tanto en la descripción general como en el detalle nuevo
        query = query.filter((Movimiento.descripcion.ilike(f'%{buscar}%')) | (Movimiento.detalle.ilike(f'%{buscar}%')))

    # 2. Filtros de Fecha y Monto
    fecha_ini = args.get('fecha_ini')
    fecha_fin = args.get('fecha_fin')
    if fecha_ini: query = query.filter(Movimiento.fecha >= datetime.strptime(fecha_ini, '%Y-%m-%d').date())
    if fecha_fin: query = query.filter(Movimiento.fecha <= datetime.strptime(fecha_fin, '%Y-%m-%d').date())

    try:
        min_monto = float(args.get('min_monto')) if args.get('min_monto') else None
        max_monto = float(args.get('max_monto')) if args.get('max_monto') else None
        if min_monto is not None: query = query.filter(Movimiento.monto >= min_monto)
        if max_monto is not None: query = query.filter(Movimiento.monto <= max_monto)
    except: pass

    # 3. Ordenamiento
    orden = args.get('orden', 'fecha_desc')
    if orden == 'fecha_desc': query = query.order_by(Movimiento.fecha.desc())
    elif orden == 'fecha_asc': query = query.order_by(Movimiento.fecha.asc())
    elif orden == 'desc_asc': query = query.order_by(Movimiento.descripcion.asc())
    elif orden == 'rubro_asc': query = query.order_by(Rubro.nombre.asc())
    elif orden == 'monto_desc': query = query.order_by(Movimiento.monto.desc())
    
    return query

# --- RUTAS PRINCIPALES ---

@app.route('/')
def dashboard():
    hoy = date.today()
    dia_actual = hoy.day
    progreso_mes = min(dia_actual / 30, 1.0) 

    total_entradas = db.session.query(func.sum(Movimiento.monto)).filter(Movimiento.tipo == 'INGRESO').scalar() or 0
    total_salidas = db.session.query(func.sum(Movimiento.monto)).filter(Movimiento.tipo == 'EGRESO').scalar() or 0
    saldo_banco = total_entradas - total_salidas

    gastos_operativos = db.session.query(func.sum(Movimiento.monto)).join(Rubro).filter(Movimiento.tipo == 'EGRESO', Rubro.es_real == True).scalar() or 0
    gtff_personal = db.session.query(func.sum(Movimiento.monto)).filter(Movimiento.centro_costo == 'GTFF', Movimiento.tipo == 'EGRESO').scalar() or 0

    puentes = db.session.query(Rubro.nombre, func.sum(Movimiento.monto).label('total')).join(Movimiento).filter(Rubro.es_real == False, Movimiento.tipo == 'EGRESO').group_by(Rubro.nombre).order_by(func.sum(Movimiento.monto).desc()).all()

    alertas = []
    rubros_monitoreados = Rubro.query.filter(Rubro.presupuesto_mensual > 0, Rubro.es_real == True).all()
    for r in rubros_monitoreados:
        gastado = db.session.query(func.sum(Movimiento.monto)).filter(Movimiento.rubro_id == r.id).scalar() or 0
        porcentaje = gastado / r.presupuesto_mensual
        estado = 'verde'; mensaje = 'Vas muy bien 🌸'
        if porcentaje > 1.0: estado = 'rojo'; mensaje = '¡Te pasaste!'
        elif porcentaje > (progreso_mes + 0.1): estado = 'amarillo'; mensaje = 'Cuidado'
        alertas.append({'nombre': r.nombre, 'meta': r.presupuesto_mensual, 'gastado': gastado, 'porcentaje': round(porcentaje * 100), 'estado': estado, 'mensaje': mensaje})

    return render_template('index.html', caja={'entradas': total_entradas, 'salidas': total_salidas, 'saldo': saldo_banco}, operativo=gastos_operativos, gtff=gtff_personal, puentes=puentes, alertas=alertas, fecha=hoy)

@app.route('/importar', methods=['GET', 'POST'])
def importar():
    if request.method == 'POST':
        archivo = request.files.get('archivo')
        if not archivo: return redirect(request.url)
        try:
            df_raw = pd.read_excel(archivo, header=None)
            fila_encabezado = 0
            for i, row in df_raw.iterrows():
                if "FECHA" in str(row.values).upper() and "CODIGO" in str(row.values).upper():
                    fila_encabezado = i; break
            
            df = pd.read_excel(archivo, header=fila_encabezado)
            df.columns = [limpiar_columna(c) for c in df.columns]
            
            cont = 0
            nuevos_rubros = 0
            for _, row in df.iterrows():
                # 1. Datos básicos
                cod_egreso = row.get('CODIGO DEL EGRESO'); cod_ingreso = row.get('CODIGO DEL INGRESO')
                etiqueta = str(row.get('ETIQUETA', row.get('CENTRO DE COSTO', ''))).upper()
                fecha_raw = row.get('FECHA'); debito = row.get('DEBITOS', 0); credito = row.get('CREDITOS', 0)
                
                # 2. Concepto General vs Detalle Específico
                concepto = str(row.get('CONCEPTO DEL EGRESO', row.get('CONCEPTO DEL INGRESO', 'Varios')))
                
                # Aquí capturamos el DETALLE ESPECÍFICO (Col H o I)
                detalle_especifico = ""
                # Si es Egreso, solemos buscar en OBSERVACIONES (Col I usualmente)
                if pd.notna(debito) and float(debito) > 0:
                    detalle_especifico = str(row.get('OBSERVACIONES', row.get('DETALLE', '')))
                # Si es Ingreso, solemos buscar en DETALLE (Col H usualmente)
                elif pd.notna(credito) and float(credito) > 0:
                    detalle_especifico = str(row.get('DETALLE', row.get('OBSERVACIONES', '')))
                
                # Limpieza de nans
                if detalle_especifico == 'nan': detalle_especifico = ""

                monto = 0; tipo = ''; codigo_usar = ''
                if pd.notna(debito) and float(debito) > 0: monto = float(debito); tipo = 'EGRESO'; codigo_usar = str(int(cod_egreso)) if pd.notna(cod_egreso) else ''
                elif pd.notna(credito) and float(credito) > 0: monto = float(credito); tipo = 'INGRESO'; codigo_usar = str(cod_ingreso).strip() if pd.notna(cod_ingreso) else ''
                
                if monto > 0 and codigo_usar:
                    rubro = Rubro.query.filter_by(codigo_oficial=codigo_usar).first()
                    if not rubro:
                        nuevo_rubro = Rubro(codigo_oficial=codigo_usar, nombre=concepto[:140], tipo=tipo, es_real=True)
                        db.session.add(nuevo_rubro); db.session.commit(); rubro = nuevo_rubro; nuevos_rubros += 1
                    
                    # Lógica de etiqueta vacía = OFICINA
                    centro = 'GTFF' if ('GTFF' in etiqueta or 'GTFF' in concepto.upper()) else 'OFICINA'
                    
                    existe = Movimiento.query.filter_by(fecha=procesar_fecha(fecha_raw), monto=monto, rubro_id=rubro.id, descripcion=concepto[:100]).first()
                    if not existe:
                        db.session.add(Movimiento(
                            fecha=procesar_fecha(fecha_raw), 
                            descripcion=concepto[:100], # Concepto Genérico
                            detalle=detalle_especifico[:200], # Detalle Específico (Nuevo)
                            monto=monto, 
                            tipo=tipo, 
                            centro_costo=centro, 
                            rubro_id=rubro.id
                        ))
                        db.session.commit(); cont += 1
            
            flash(f'¡Listo! Aprendí {nuevos_rubros} códigos y registré {cont} movimientos con sus detalles. 🌸')
            return redirect(url_for('configurar_rubros')) 
        except Exception as e: flash(f'Error: {e}')
    return render_template('importar.html')

@app.route('/movimientos')
def listar_movimientos():
    query = construir_query_movimientos(request.args)
    page = request.args.get('page', 1, type=int)
    pagination = query.paginate(page=page, per_page=50)
    rubros = Rubro.query.order_by(Rubro.nombre).all()
    return render_template('movimientos.html', movimientos=pagination, rubros=rubros, filtros=request.args)

@app.route('/exportar_excel')
def exportar_excel():
    query = construir_query_movimientos(request.args)
    movimientos = query.all()
    
    data = []
    for m in movimientos:
        data.append({
            'Fecha': m.fecha,
            'Centro Costo': m.centro_costo,
            'Tipo': m.tipo,
            'Código Rubro': m.rubro.codigo_oficial,
            'Concepto General': m.rubro.nombre,
            'Descripción Detallada': f"{m.descripcion} - {m.detalle or ''}", # Unimos para el reporte
            'Es Real': 'SÍ' if m.rubro.es_real else 'NO (Puente)',
            'Monto': m.monto
        })
    
    df = pd.DataFrame(data)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Reporte Filtrado')
        worksheet = writer.sheets['Reporte Filtrado']
        for column in df:
            column_width = max(df[column].astype(str).map(len).max(), len(column))
            col_idx = df.columns.get_loc(column)
            worksheet.column_dimensions[chr(65 + col_idx)].width = column_width + 2
            
    output.seek(0)
    return send_file(output, download_name=f"Reporte_{datetime.now().strftime('%Y%m%d')}.xlsx", as_attachment=True)

# ... Rutas de configuración y edición (Iguales a la versión anterior) ...
@app.route('/configurar_rubros', methods=['GET', 'POST'])
def configurar_rubros():
    if request.method == 'POST':
        accion = request.form.get('accion')
        if accion == 'actualizar':
            rubro = Rubro.query.get(request.form.get('id'))
            if rubro:
                rubro.presupuesto_mensual = float(request.form.get('monto', 0))
                rubro.es_real = request.form.get('es_real') == 'on'
                db.session.commit()
        elif accion == 'eliminar_todo':
            rubro = Rubro.query.get(request.form.get('id_borrar'))
            if rubro:
                Movimiento.query.filter_by(rubro_id=rubro.id).delete()
                db.session.commit()
                flash(f'🗑️ Se eliminaron movimientos de: {rubro.nombre}')
        return redirect(url_for('configurar_rubros'))
    
    filtro = request.args.get('filtro', 'TODOS')
    query = Rubro.query.order_by(Rubro.nombre)
    if filtro == 'REALES': query = query.filter_by(es_real=True)
    elif filtro == 'PUENTES': query = query.filter_by(es_real=False)
    return render_template('rubros.html', rubros=query.all(), filtro_actual=filtro)

@app.route('/nuevo', methods=['GET', 'POST'])
def nuevo_movimiento():
    if request.method == 'POST':
        rubro = Rubro.query.get(request.form.get('rubro'))
        # En manual, usamos la descripción como detalle también si se quiere
        nuevo = Movimiento(fecha=datetime.strptime(request.form['fecha'], '%Y-%m-%d').date(), descripcion=request.form['descripcion'], detalle=request.form.get('detalle', ''), monto=float(request.form['monto']), tipo=rubro.tipo, centro_costo=request.form['centro'], rubro_id=rubro.id)
        db.session.add(nuevo); db.session.commit(); flash('¡Gasto registrado!')
        return redirect(url_for('listar_movimientos'))
    return render_template('formulario.html', rubros=Rubro.query.order_by(Rubro.nombre).all(), accion="Crear")

@app.route('/editar/<int:id>', methods=['GET', 'POST'])
def editar_movimiento(id):
    mov = Movimiento.query.get_or_404(id)
    if request.method == 'POST':
        mov.fecha = datetime.strptime(request.form['fecha'], '%Y-%m-%d').date()
        mov.descripcion = request.form['descripcion']
        mov.detalle = request.form['detalle'] # Actualizar detalle
        mov.monto = float(request.form['monto'])
        mov.centro_costo = request.form['centro']
        mov.rubro_id = request.form.get('rubro'); mov.tipo = Rubro.query.get(mov.rubro_id).tipo
        db.session.commit(); flash('Actualizado ✏️')
        return redirect(url_for('listar_movimientos'))
    return render_template('formulario.html', rubros=Rubro.query.order_by(Rubro.nombre).all(), mov=mov, accion="Editar")

@app.route('/eliminar/<int:id>')
def eliminar_movimiento(id):
    db.session.delete(Movimiento.query.get_or_404(id)); db.session.commit(); flash('Eliminado 🗑️')
    return redirect(url_for('listar_movimientos'))

if __name__ == '__main__':
    with app.app_context(): db.create_all()
    app.run(debug=True)