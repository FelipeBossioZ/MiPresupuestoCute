from datetime import datetime
from decimal import Decimal, InvalidOperation
from app.modelos import Movimiento, Rubro


def construir_query_movimientos(args: dict):
    """Construye un query de movimientos con filtros y ordenamiento."""
    query = Movimiento.query.join(Rubro)

    # Filtros básicos
    rubro_id = args.get('rubro')
    centro = args.get('centro')
    tipo = args.get('tipo')
    buscar = args.get('buscar')

    if rubro_id and rubro_id != 'TODOS':
        query = query.filter(Movimiento.rubro_id == int(rubro_id))
    if centro and centro != 'TODOS':
        query = query.filter(Movimiento.centro_costo == centro)
    if tipo and tipo != 'TODOS':
        query = query.filter(Movimiento.tipo == tipo)
    if buscar:
        termino = f'%{buscar}%'
        query = query.filter(
            Movimiento.descripcion.ilike(termino)
            | Movimiento.detalle.ilike(termino)
        )

    # Filtros de fecha
    fecha_ini = args.get('fecha_ini')
    fecha_fin = args.get('fecha_fin')
    if fecha_ini:
        query = query.filter(
            Movimiento.fecha >= datetime.strptime(fecha_ini, '%Y-%m-%d').date()
        )
    if fecha_fin:
        query = query.filter(
            Movimiento.fecha <= datetime.strptime(fecha_fin, '%Y-%m-%d').date()
        )

    # Filtros de monto
    try:
        min_monto = args.get('min_monto')
        max_monto = args.get('max_monto')
        if min_monto:
            query = query.filter(Movimiento.monto >= Decimal(min_monto))
        if max_monto:
            query = query.filter(Movimiento.monto <= Decimal(max_monto))
    except (InvalidOperation, ValueError):
        pass  # Ignorar montos malformados

    # Ordenamiento
    orden = args.get('orden', 'fecha_desc')
    mapa_orden = {
        'fecha_desc': Movimiento.fecha.desc(),
        'fecha_asc': Movimiento.fecha.asc(),
        'desc_asc': Movimiento.descripcion.asc(),
        'rubro_asc': Rubro.nombre.asc(),
        'monto_desc': Movimiento.monto.desc(),
    }
    query = query.order_by(mapa_orden.get(orden, Movimiento.fecha.desc()))

    return query
