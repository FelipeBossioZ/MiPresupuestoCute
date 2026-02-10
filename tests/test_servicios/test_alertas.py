from decimal import Decimal
from datetime import date, timedelta
from app.modelos import CuentaPorPagar, CuentaPorCobrar
from app.servicios.alertas import (
    obtener_resumen_cuentas,
    obtener_cuentas_urgentes,
    obtener_cartera_por_antiguedad,
)


class TestResumenCuentas:
    def test_sin_cuentas(self, app):
        with app.app_context():
            resumen = obtener_resumen_cuentas()
            assert resumen.total_por_pagar == Decimal('0')
            assert resumen.total_por_cobrar == Decimal('0')
            assert resumen.cantidad_por_pagar == 0
            assert resumen.cantidad_por_cobrar == 0

    def test_con_cuentas_pendientes(self, app, db_session):
        hoy = date.today()
        cxp = CuentaPorPagar(
            proveedor='EPM', concepto='Factura Energia',
            monto=Decimal('150000'), fecha_emision=hoy,
            fecha_vencimiento=hoy + timedelta(days=10), estado='PENDIENTE',
        )
        cxc = CuentaPorCobrar(
            cliente='Cliente A', concepto='Factura Venta',
            monto=Decimal('300000'), fecha_emision=hoy,
            fecha_vencimiento=hoy + timedelta(days=15), estado='PENDIENTE',
        )
        db_session.add_all([cxp, cxc])
        db_session.commit()

        with app.app_context():
            resumen = obtener_resumen_cuentas()
            assert resumen.total_por_pagar == Decimal('150000')
            assert resumen.total_por_cobrar == Decimal('300000')
            assert resumen.cantidad_por_pagar == 1
            assert resumen.cantidad_por_cobrar == 1

    def test_cuenta_vencida(self, app, db_session):
        hoy = date.today()
        cxp = CuentaPorPagar(
            proveedor='Tigo', concepto='Internet',
            monto=Decimal('80000'), fecha_emision=hoy - timedelta(days=40),
            fecha_vencimiento=hoy - timedelta(days=10), estado='PENDIENTE',
        )
        db_session.add(cxp)
        db_session.commit()

        with app.app_context():
            resumen = obtener_resumen_cuentas()
            assert resumen.vencidas_pagar == 1

    def test_cuenta_pagada_no_cuenta(self, app, db_session):
        hoy = date.today()
        cxp = CuentaPorPagar(
            proveedor='EPM', concepto='Factura vieja',
            monto=Decimal('200000'), fecha_emision=hoy,
            fecha_vencimiento=hoy, estado='PAGADA',
        )
        db_session.add(cxp)
        db_session.commit()

        with app.app_context():
            resumen = obtener_resumen_cuentas()
            assert resumen.cantidad_por_pagar == 0
            assert resumen.total_por_pagar == Decimal('0')

    def test_por_vencer_esta_semana(self, app, db_session):
        hoy = date.today()
        cxp = CuentaPorPagar(
            proveedor='Imprenta', concepto='Volantes',
            monto=Decimal('50000'), fecha_emision=hoy,
            fecha_vencimiento=hoy + timedelta(days=3), estado='PENDIENTE',
        )
        db_session.add(cxp)
        db_session.commit()

        with app.app_context():
            resumen = obtener_resumen_cuentas()
            assert resumen.por_vencer_semana_pagar == 1


class TestCuentasUrgentes:
    def test_sin_cuentas(self, app):
        with app.app_context():
            urgentes = obtener_cuentas_urgentes()
            assert len(urgentes) == 0

    def test_ordena_vencidas_primero(self, app, db_session):
        hoy = date.today()
        # Cuenta vencida
        cxp1 = CuentaPorPagar(
            proveedor='Vencida SA', concepto='Factura vieja',
            monto=Decimal('100000'), fecha_emision=hoy - timedelta(days=60),
            fecha_vencimiento=hoy - timedelta(days=30), estado='PENDIENTE',
        )
        # Cuenta futura
        cxp2 = CuentaPorPagar(
            proveedor='Futura SA', concepto='Factura nueva',
            monto=Decimal('50000'), fecha_emision=hoy,
            fecha_vencimiento=hoy + timedelta(days=20), estado='PENDIENTE',
        )
        db_session.add_all([cxp1, cxp2])
        db_session.commit()

        with app.app_context():
            urgentes = obtener_cuentas_urgentes()
            assert len(urgentes) == 2
            assert urgentes[0].contraparte == 'Vencida SA'
            assert urgentes[0].estado == 'VENCIDA'
            assert urgentes[0].dias_restantes < 0

    def test_detecta_tipo_pagar_cobrar(self, app, db_session):
        hoy = date.today()
        cxp = CuentaPorPagar(
            proveedor='Proveedor X', concepto='Material',
            monto=Decimal('100000'), fecha_emision=hoy,
            fecha_vencimiento=hoy + timedelta(days=5), estado='PENDIENTE',
        )
        cxc = CuentaPorCobrar(
            cliente='Cliente Y', concepto='Servicio',
            monto=Decimal('200000'), fecha_emision=hoy,
            fecha_vencimiento=hoy + timedelta(days=3), estado='PENDIENTE',
        )
        db_session.add_all([cxp, cxc])
        db_session.commit()

        with app.app_context():
            urgentes = obtener_cuentas_urgentes()
            tipos = {u.tipo for u in urgentes}
            assert 'PAGAR' in tipos
            assert 'COBRAR' in tipos


class TestCarteraPorAntiguedad:
    def test_sin_cartera(self, app):
        with app.app_context():
            cartera = obtener_cartera_por_antiguedad()
            assert cartera['vigente'] == Decimal('0')
            assert cartera['mas_90_dias'] == Decimal('0')

    def test_cartera_vigente(self, app, db_session):
        hoy = date.today()
        cxc = CuentaPorCobrar(
            cliente='Cliente OK', concepto='Venta reciente',
            monto=Decimal('500000'), fecha_emision=hoy,
            fecha_vencimiento=hoy + timedelta(days=15), estado='PENDIENTE',
        )
        db_session.add(cxc)
        db_session.commit()

        with app.app_context():
            cartera = obtener_cartera_por_antiguedad()
            assert cartera['vigente'] == Decimal('500000')

    def test_cartera_vencida_90_dias(self, app, db_session):
        hoy = date.today()
        cxc = CuentaPorCobrar(
            cliente='Cliente Moroso', concepto='Deuda vieja',
            monto=Decimal('1000000'), fecha_emision=hoy - timedelta(days=150),
            fecha_vencimiento=hoy - timedelta(days=100), estado='PENDIENTE',
        )
        db_session.add(cxc)
        db_session.commit()

        with app.app_context():
            cartera = obtener_cartera_por_antiguedad()
            assert cartera['mas_90_dias'] == Decimal('1000000')
