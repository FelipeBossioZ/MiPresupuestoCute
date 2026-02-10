from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from sqlalchemy import func
from app.extensiones import db
from app.modelos import CuentaPorPagar, CuentaPorCobrar


@dataclass
class ResumenCuentas:
    """Resumen general de cuentas por pagar y cobrar."""
    total_por_pagar: Decimal
    total_por_cobrar: Decimal
    cantidad_por_pagar: int
    cantidad_por_cobrar: int
    vencidas_pagar: int
    vencidas_cobrar: int
    por_vencer_semana_pagar: int
    por_vencer_semana_cobrar: int


@dataclass
class CuentaUrgente:
    """Una cuenta que requiere atención inmediata."""
    id: int
    tipo: str  # 'PAGAR' o 'COBRAR'
    contraparte: str  # proveedor o cliente
    concepto: str
    monto: Decimal
    fecha_vencimiento: date
    dias_restantes: int  # negativo = vencida hace X días
    estado: str


def obtener_resumen_cuentas() -> ResumenCuentas:
    """Obtiene un resumen de todas las cuentas pendientes."""
    hoy = date.today()
    en_una_semana = hoy + timedelta(days=7)

    # Cuentas por pagar
    total_pagar = db.session.query(
        func.coalesce(func.sum(CuentaPorPagar.monto), 0)
    ).filter(
        CuentaPorPagar.estado == 'PENDIENTE'
    ).scalar()

    cantidad_pagar = CuentaPorPagar.query.filter_by(estado='PENDIENTE').count()

    vencidas_pagar = CuentaPorPagar.query.filter(
        CuentaPorPagar.estado == 'PENDIENTE',
        CuentaPorPagar.fecha_vencimiento < hoy,
    ).count()

    por_vencer_semana_pagar = CuentaPorPagar.query.filter(
        CuentaPorPagar.estado == 'PENDIENTE',
        CuentaPorPagar.fecha_vencimiento >= hoy,
        CuentaPorPagar.fecha_vencimiento <= en_una_semana,
    ).count()

    # Cuentas por cobrar
    total_cobrar = db.session.query(
        func.coalesce(func.sum(CuentaPorCobrar.monto), 0)
    ).filter(
        CuentaPorCobrar.estado == 'PENDIENTE'
    ).scalar()

    cantidad_cobrar = CuentaPorCobrar.query.filter_by(estado='PENDIENTE').count()

    vencidas_cobrar = CuentaPorCobrar.query.filter(
        CuentaPorCobrar.estado == 'PENDIENTE',
        CuentaPorCobrar.fecha_vencimiento < hoy,
    ).count()

    por_vencer_semana_cobrar = CuentaPorCobrar.query.filter(
        CuentaPorCobrar.estado == 'PENDIENTE',
        CuentaPorCobrar.fecha_vencimiento >= hoy,
        CuentaPorCobrar.fecha_vencimiento <= en_una_semana,
    ).count()

    return ResumenCuentas(
        total_por_pagar=Decimal(str(total_pagar)),
        total_por_cobrar=Decimal(str(total_cobrar)),
        cantidad_por_pagar=cantidad_pagar,
        cantidad_por_cobrar=cantidad_cobrar,
        vencidas_pagar=vencidas_pagar,
        vencidas_cobrar=vencidas_cobrar,
        por_vencer_semana_pagar=por_vencer_semana_pagar,
        por_vencer_semana_cobrar=por_vencer_semana_cobrar,
    )


def obtener_cuentas_urgentes(limite: int = 10) -> list[CuentaUrgente]:
    """Obtiene las cuentas más urgentes (vencidas + por vencer pronto)."""
    hoy = date.today()
    urgentes = []

    # Cuentas por pagar pendientes, ordenadas por vencimiento
    cxp = CuentaPorPagar.query.filter(
        CuentaPorPagar.estado == 'PENDIENTE',
    ).order_by(CuentaPorPagar.fecha_vencimiento.asc()).limit(limite).all()

    for c in cxp:
        dias = (c.fecha_vencimiento - hoy).days
        urgentes.append(CuentaUrgente(
            id=c.id,
            tipo='PAGAR',
            contraparte=c.proveedor,
            concepto=c.concepto,
            monto=c.monto,
            fecha_vencimiento=c.fecha_vencimiento,
            dias_restantes=dias,
            estado='VENCIDA' if dias < 0 else 'URGENTE' if dias <= 7 else 'PENDIENTE',
        ))

    # Cuentas por cobrar pendientes
    cxc = CuentaPorCobrar.query.filter(
        CuentaPorCobrar.estado == 'PENDIENTE',
    ).order_by(CuentaPorCobrar.fecha_vencimiento.asc()).limit(limite).all()

    for c in cxc:
        dias = (c.fecha_vencimiento - hoy).days
        urgentes.append(CuentaUrgente(
            id=c.id,
            tipo='COBRAR',
            contraparte=c.cliente,
            concepto=c.concepto,
            monto=c.monto,
            fecha_vencimiento=c.fecha_vencimiento,
            dias_restantes=dias,
            estado='VENCIDA' if dias < 0 else 'URGENTE' if dias <= 7 else 'PENDIENTE',
        ))

    # Ordenar: vencidas primero, luego por días restantes
    urgentes.sort(key=lambda x: x.dias_restantes)
    return urgentes


def obtener_cartera_por_antiguedad() -> dict[str, Decimal]:
    """Clasifica la cartera por cobrar según su antigüedad."""
    hoy = date.today()

    rangos = {
        'vigente': Decimal('0'),
        '1_30_dias': Decimal('0'),
        '31_60_dias': Decimal('0'),
        '61_90_dias': Decimal('0'),
        'mas_90_dias': Decimal('0'),
    }

    cuentas = CuentaPorCobrar.query.filter_by(estado='PENDIENTE').all()

    for c in cuentas:
        dias_vencida = (hoy - c.fecha_vencimiento).days
        if dias_vencida <= 0:
            rangos['vigente'] += c.monto
        elif dias_vencida <= 30:
            rangos['1_30_dias'] += c.monto
        elif dias_vencida <= 60:
            rangos['31_60_dias'] += c.monto
        elif dias_vencida <= 90:
            rangos['61_90_dias'] += c.monto
        else:
            rangos['mas_90_dias'] += c.monto

    return rangos
