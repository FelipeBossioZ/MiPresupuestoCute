from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from sqlalchemy import func
from app.extensiones import db
from app.modelos import Rubro, Movimiento
from app.constantes import TipoMovimiento, CentroCosto, EstadoAlerta


@dataclass
class ResumenCaja:
    entradas: Decimal
    salidas: Decimal
    saldo: Decimal


@dataclass
class Alerta:
    nombre: str
    meta: Decimal
    gastado: Decimal
    porcentaje: int
    estado: str
    mensaje: str


def obtener_resumen_caja() -> ResumenCaja:
    """Calcula entradas, salidas y saldo total."""
    entradas = db.session.query(
        func.coalesce(func.sum(Movimiento.monto), 0)
    ).filter(
        Movimiento.tipo == TipoMovimiento.INGRESO.value
    ).scalar()

    salidas = db.session.query(
        func.coalesce(func.sum(Movimiento.monto), 0)
    ).filter(
        Movimiento.tipo == TipoMovimiento.EGRESO.value
    ).scalar()

    # Convertir a Decimal si viene como int (cuando es 0)
    entradas = Decimal(str(entradas))
    salidas = Decimal(str(salidas))

    return ResumenCaja(
        entradas=entradas,
        salidas=salidas,
        saldo=entradas - salidas,
    )


def obtener_gastos_operativos() -> Decimal:
    """Suma de egresos de rubros marcados como 'reales'."""
    resultado = db.session.query(
        func.coalesce(func.sum(Movimiento.monto), 0)
    ).join(Rubro).filter(
        Movimiento.tipo == TipoMovimiento.EGRESO.value,
        Rubro.es_real == True,  # noqa: E712
    ).scalar()
    return Decimal(str(resultado))


def obtener_gastos_gtff() -> Decimal:
    """Suma de egresos del centro de costo GTFF."""
    resultado = db.session.query(
        func.coalesce(func.sum(Movimiento.monto), 0)
    ).filter(
        Movimiento.centro_costo == CentroCosto.GTFF.value,
        Movimiento.tipo == TipoMovimiento.EGRESO.value,
    ).scalar()
    return Decimal(str(resultado))


def obtener_puentes() -> list[tuple]:
    """Lista de rubros 'puente' con su total de egresos."""
    return db.session.query(
        Rubro.nombre,
        func.sum(Movimiento.monto).label('total'),
    ).join(Movimiento).filter(
        Rubro.es_real == False,  # noqa: E712
        Movimiento.tipo == TipoMovimiento.EGRESO.value,
    ).group_by(Rubro.nombre).order_by(
        func.sum(Movimiento.monto).desc()
    ).all()


def obtener_alertas() -> list[Alerta]:
    """Genera alertas semáforo para rubros con presupuesto mensual."""
    hoy = date.today()
    # Usar el número real de días del mes
    import calendar
    dias_en_mes = calendar.monthrange(hoy.year, hoy.month)[1]
    progreso_mes = min(hoy.day / dias_en_mes, 1.0)

    alertas = []
    rubros = Rubro.query.filter(
        Rubro.presupuesto_mensual > 0,
        Rubro.es_real == True,  # noqa: E712
    ).all()

    for r in rubros:
        gastado = db.session.query(
            func.coalesce(func.sum(Movimiento.monto), 0)
        ).filter(
            Movimiento.rubro_id == r.id,
        ).scalar()
        gastado = Decimal(str(gastado))

        if r.presupuesto_mensual > 0:
            porcentaje = float(gastado / r.presupuesto_mensual)
        else:
            porcentaje = 0.0

        if porcentaje > 1.0:
            estado = EstadoAlerta.ROJO.value
            mensaje = 'Te pasaste del presupuesto'
        elif porcentaje > (progreso_mes + 0.1):
            estado = EstadoAlerta.AMARILLO.value
            mensaje = 'Cuidado, vas adelantado'
        else:
            estado = EstadoAlerta.VERDE.value
            mensaje = 'Vas muy bien'

        alertas.append(Alerta(
            nombre=r.nombre,
            meta=r.presupuesto_mensual,
            gastado=gastado,
            porcentaje=round(porcentaje * 100),
            estado=estado,
            mensaje=mensaje,
        ))

    return alertas
