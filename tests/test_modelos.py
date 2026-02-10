from decimal import Decimal
from datetime import date
from app.modelos import Usuario, Rubro, Movimiento


class TestUsuario:
    def test_crear_usuario(self, db_session):
        usuario = Usuario(nombre_usuario='test')
        usuario.establecer_contrasena('mi_clave_123')
        db_session.add(usuario)
        db_session.commit()

        assert usuario.id is not None
        assert usuario.nombre_usuario == 'test'
        assert usuario.password_hash != 'mi_clave_123'

    def test_verificar_contrasena_correcta(self, db_session):
        usuario = Usuario(nombre_usuario='test2')
        usuario.establecer_contrasena('clave_segura')
        db_session.add(usuario)
        db_session.commit()

        assert usuario.verificar_contrasena('clave_segura') is True

    def test_verificar_contrasena_incorrecta(self, db_session):
        usuario = Usuario(nombre_usuario='test3')
        usuario.establecer_contrasena('clave_correcta')
        db_session.add(usuario)
        db_session.commit()

        assert usuario.verificar_contrasena('clave_incorrecta') is False


class TestRubro:
    def test_crear_rubro(self, db_session):
        rubro = Rubro(
            codigo_oficial='42',
            nombre='Servicios Publicos',
            tipo='EGRESO',
            es_real=True,
            presupuesto_mensual=Decimal('200000'),
        )
        db_session.add(rubro)
        db_session.commit()

        assert rubro.id is not None
        assert rubro.presupuesto_mensual == Decimal('200000')

    def test_precision_decimal(self, db_session):
        rubro = Rubro(
            codigo_oficial='50',
            nombre='Test Precision',
            tipo='EGRESO',
            presupuesto_mensual=Decimal('123456.78'),
        )
        db_session.add(rubro)
        db_session.commit()

        recuperado = db_session.get(Rubro, rubro.id)
        assert recuperado.presupuesto_mensual == Decimal('123456.78')

    def test_relacion_movimientos(self, rubro_egreso, movimiento_egreso):
        movimientos = rubro_egreso.movimientos.all()
        assert len(movimientos) == 1
        assert movimientos[0].descripcion == 'Pago Servicios'


class TestMovimiento:
    def test_crear_movimiento(self, db_session, rubro_egreso):
        mov = Movimiento(
            fecha=date(2026, 2, 1),
            descripcion='Test',
            monto=Decimal('50000.50'),
            tipo='EGRESO',
            centro_costo='OFICINA',
            rubro_id=rubro_egreso.id,
        )
        db_session.add(mov)
        db_session.commit()

        assert mov.id is not None
        assert mov.monto == Decimal('50000.50')

    def test_precision_monto(self, db_session, rubro_egreso):
        """Verifica que Decimal no pierde precisión como lo haría float."""
        mov = Movimiento(
            fecha=date(2026, 2, 1),
            descripcion='Precision test',
            monto=Decimal('0.10') + Decimal('0.20'),
            tipo='EGRESO',
            centro_costo='OFICINA',
            rubro_id=rubro_egreso.id,
        )
        db_session.add(mov)
        db_session.commit()

        recuperado = db_session.get(Movimiento, mov.id)
        assert recuperado.monto == Decimal('0.30')

    def test_relacion_rubro(self, movimiento_egreso):
        assert movimiento_egreso.rubro.nombre == 'Gastos Generales'
