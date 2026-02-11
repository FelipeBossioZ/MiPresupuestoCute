from decimal import Decimal
from app.extensiones import db


class CuentaPorCobrar(db.Model):
    """Facturas y cuentas de cobro que nos deben pagar."""
    __tablename__ = 'cuenta_por_cobrar'

    id = db.Column(db.Integer, primary_key=True)
    cliente = db.Column(db.String(150), nullable=False)
    concepto = db.Column(db.String(255), nullable=False)
    monto = db.Column(db.Numeric(12, 2), nullable=False)
    fecha_emision = db.Column(db.Date, nullable=False)
    fecha_vencimiento = db.Column(db.Date, nullable=False, index=True)
    estado = db.Column(db.String(20), nullable=False, default='PENDIENTE', index=True)
    notas = db.Column(db.Text, default='')

    # Relacion con rubro (opcional, para categorizar)
    rubro_id = db.Column(db.Integer, db.ForeignKey('rubro.id'), nullable=True)
    rubro = db.relationship('Rubro', backref='cuentas_por_cobrar')

    # Cuando se cobra, se puede vincular al movimiento generado
    movimiento_id = db.Column(db.Integer, db.ForeignKey('movimiento.id'), nullable=True)
    movimiento = db.relationship('Movimiento', backref='cuenta_cobrada')

    created_at = db.Column(db.DateTime, server_default=db.func.now())
    updated_at = db.Column(db.DateTime, server_default=db.func.now(), onupdate=db.func.now())

    def __repr__(self) -> str:
        return f'<CuentaPorCobrar {self.cliente}: ${self.monto} vence {self.fecha_vencimiento}>'
