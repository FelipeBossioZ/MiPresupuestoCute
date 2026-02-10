import pytest
from decimal import Decimal
from datetime import date
from app import crear_app
from app.extensiones import db as _db
from app.modelos import Usuario, Rubro, Movimiento


@pytest.fixture
def app():
    """Crea una instancia de la app con configuración de pruebas."""
    app = crear_app('pruebas')
    with app.app_context():
        _db.create_all()
        yield app
        _db.session.rollback()
        _db.drop_all()


@pytest.fixture
def client(app):
    """Cliente de pruebas HTTP."""
    return app.test_client()


@pytest.fixture
def db_session(app):
    """Sesión de base de datos para pruebas."""
    with app.app_context():
        yield _db.session


@pytest.fixture
def usuario_ejemplo(db_session):
    """Crea un usuario de prueba."""
    usuario = Usuario(nombre_usuario='admin')
    usuario.establecer_contrasena('test123')
    db_session.add(usuario)
    db_session.commit()
    return usuario


@pytest.fixture
def rubro_egreso(db_session):
    """Crea un rubro de egreso de ejemplo."""
    rubro = Rubro(
        codigo_oficial='1',
        nombre='Gastos Generales',
        tipo='EGRESO',
        es_real=True,
        presupuesto_mensual=Decimal('500000'),
    )
    db_session.add(rubro)
    db_session.commit()
    return rubro


@pytest.fixture
def rubro_ingreso(db_session):
    """Crea un rubro de ingreso de ejemplo."""
    rubro = Rubro(
        codigo_oficial='A',
        nombre='Ventas',
        tipo='INGRESO',
        es_real=True,
        presupuesto_mensual=Decimal('0'),
    )
    db_session.add(rubro)
    db_session.commit()
    return rubro


@pytest.fixture
def rubro_puente(db_session):
    """Crea un rubro puente (no real) de ejemplo."""
    rubro = Rubro(
        codigo_oficial='99',
        nombre='Transferencias a Terceros',
        tipo='EGRESO',
        es_real=False,
        presupuesto_mensual=Decimal('0'),
    )
    db_session.add(rubro)
    db_session.commit()
    return rubro


@pytest.fixture
def movimiento_egreso(db_session, rubro_egreso):
    """Crea un movimiento de egreso de ejemplo."""
    mov = Movimiento(
        fecha=date(2026, 1, 15),
        descripcion='Pago Servicios',
        detalle='Factura EPM Enero',
        monto=Decimal('100000'),
        tipo='EGRESO',
        centro_costo='OFICINA',
        rubro_id=rubro_egreso.id,
    )
    db_session.add(mov)
    db_session.commit()
    return mov


@pytest.fixture
def movimiento_ingreso(db_session, rubro_ingreso):
    """Crea un movimiento de ingreso de ejemplo."""
    mov = Movimiento(
        fecha=date(2026, 1, 20),
        descripcion='Venta Producto A',
        detalle='Cliente X',
        monto=Decimal('500000'),
        tipo='INGRESO',
        centro_costo='OFICINA',
        rubro_id=rubro_ingreso.id,
    )
    db_session.add(mov)
    db_session.commit()
    return mov
