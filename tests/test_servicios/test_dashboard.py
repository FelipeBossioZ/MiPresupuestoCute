from decimal import Decimal
from app.servicios.dashboard import (
    obtener_resumen_caja,
    obtener_gastos_operativos,
    obtener_gastos_gtff,
    obtener_puentes,
    obtener_alertas,
)


class TestResumenCaja:
    def test_sin_movimientos(self, app):
        with app.app_context():
            resumen = obtener_resumen_caja()
            assert resumen.entradas == Decimal('0')
            assert resumen.salidas == Decimal('0')
            assert resumen.saldo == Decimal('0')

    def test_con_movimientos(self, app, movimiento_egreso, movimiento_ingreso):
        with app.app_context():
            resumen = obtener_resumen_caja()
            assert resumen.entradas == Decimal('500000')
            assert resumen.salidas == Decimal('100000')
            assert resumen.saldo == Decimal('400000')


class TestGastosOperativos:
    def test_sin_movimientos(self, app):
        with app.app_context():
            resultado = obtener_gastos_operativos()
            assert resultado == Decimal('0')

    def test_solo_reales(self, app, movimiento_egreso, rubro_puente, db_session):
        from datetime import date
        from app.modelos import Movimiento
        # Agregar un movimiento puente que NO debe contar
        mov_puente = Movimiento(
            fecha=date(2026, 1, 10),
            descripcion='Transferencia',
            monto=Decimal('200000'),
            tipo='EGRESO',
            centro_costo='OFICINA',
            rubro_id=rubro_puente.id,
        )
        db_session.add(mov_puente)
        db_session.commit()

        with app.app_context():
            resultado = obtener_gastos_operativos()
            # Solo debe contar el movimiento del rubro real (100000), no el puente (200000)
            assert resultado == Decimal('100000')


class TestGastosGtff:
    def test_sin_movimientos(self, app):
        with app.app_context():
            resultado = obtener_gastos_gtff()
            assert resultado == Decimal('0')

    def test_con_gtff(self, app, rubro_egreso, db_session):
        from datetime import date
        from app.modelos import Movimiento
        mov = Movimiento(
            fecha=date(2026, 1, 10),
            descripcion='Gasto Personal',
            monto=Decimal('50000'),
            tipo='EGRESO',
            centro_costo='GTFF',
            rubro_id=rubro_egreso.id,
        )
        db_session.add(mov)
        db_session.commit()

        with app.app_context():
            resultado = obtener_gastos_gtff()
            assert resultado == Decimal('50000')


class TestPuentes:
    def test_sin_puentes(self, app):
        with app.app_context():
            resultado = obtener_puentes()
            assert len(resultado) == 0

    def test_con_puentes(self, app, rubro_puente, db_session):
        from datetime import date
        from app.modelos import Movimiento
        mov = Movimiento(
            fecha=date(2026, 1, 10),
            descripcion='Transferencia',
            monto=Decimal('300000'),
            tipo='EGRESO',
            centro_costo='OFICINA',
            rubro_id=rubro_puente.id,
        )
        db_session.add(mov)
        db_session.commit()

        with app.app_context():
            resultado = obtener_puentes()
            assert len(resultado) == 1
            assert resultado[0].nombre == 'Transferencias a Terceros'
            assert resultado[0].total == Decimal('300000')


class TestAlertas:
    def test_sin_rubros_monitoreados(self, app):
        with app.app_context():
            resultado = obtener_alertas()
            assert len(resultado) == 0

    def test_alerta_verde(self, app, rubro_egreso, db_session):
        """Un rubro con presupuesto alto y gasto bajo debe estar verde."""
        from datetime import date
        from app.modelos import Movimiento
        # Presupuesto: 500000, Gasto: 50000 (10%)
        mov = Movimiento(
            fecha=date(2026, 1, 5),
            descripcion='Gasto bajo',
            monto=Decimal('50000'),
            tipo='EGRESO',
            centro_costo='OFICINA',
            rubro_id=rubro_egreso.id,
        )
        db_session.add(mov)
        db_session.commit()

        with app.app_context():
            alertas = obtener_alertas()
            assert len(alertas) == 1
            assert alertas[0].estado == 'verde'

    def test_alerta_roja(self, app, rubro_egreso, db_session):
        """Un rubro que supera el 100% debe estar rojo."""
        from datetime import date
        from app.modelos import Movimiento
        # Presupuesto: 500000, Gasto: 600000 (120%)
        mov = Movimiento(
            fecha=date(2026, 1, 5),
            descripcion='Gasto excesivo',
            monto=Decimal('600000'),
            tipo='EGRESO',
            centro_costo='OFICINA',
            rubro_id=rubro_egreso.id,
        )
        db_session.add(mov)
        db_session.commit()

        with app.app_context():
            alertas = obtener_alertas()
            assert len(alertas) == 1
            assert alertas[0].estado == 'rojo'
            assert alertas[0].porcentaje == 120
