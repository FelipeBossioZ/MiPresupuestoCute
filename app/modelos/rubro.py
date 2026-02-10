from decimal import Decimal
from app.extensiones import db


class Rubro(db.Model):
    __tablename__ = 'rubro'

    id = db.Column(db.Integer, primary_key=True)
    codigo_oficial = db.Column(db.String(20), unique=True, nullable=False, index=True)
    nombre = db.Column(db.String(150), nullable=False)
    tipo = db.Column(db.String(20), nullable=False)  # INGRESO o EGRESO
    es_real = db.Column(db.Boolean, default=True, nullable=False)
    presupuesto_mensual = db.Column(
        db.Numeric(12, 2), default=Decimal('0.00'), nullable=False
    )

    movimientos = db.relationship('Movimiento', back_populates='rubro', lazy='dynamic')

    created_at = db.Column(db.DateTime, server_default=db.func.now())
    updated_at = db.Column(db.DateTime, server_default=db.func.now(), onupdate=db.func.now())

    def __repr__(self) -> str:
        return f'<Rubro {self.codigo_oficial}: {self.nombre}>'
