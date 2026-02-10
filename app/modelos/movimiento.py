from app.extensiones import db


class Movimiento(db.Model):
    __tablename__ = 'movimiento'

    id = db.Column(db.Integer, primary_key=True)
    fecha = db.Column(db.Date, nullable=False, index=True)
    descripcion = db.Column(db.String(255), nullable=False)
    detalle = db.Column(db.String(255), default='')
    monto = db.Column(db.Numeric(12, 2), nullable=False)
    tipo = db.Column(db.String(20), nullable=False)  # INGRESO o EGRESO
    centro_costo = db.Column(db.String(20), nullable=False, default='OFICINA')
    rubro_id = db.Column(db.Integer, db.ForeignKey('rubro.id'), nullable=False, index=True)

    rubro = db.relationship('Rubro', back_populates='movimientos')

    created_at = db.Column(db.DateTime, server_default=db.func.now())
    updated_at = db.Column(db.DateTime, server_default=db.func.now(), onupdate=db.func.now())

    def __repr__(self) -> str:
        return f'<Movimiento {self.fecha} {self.tipo} ${self.monto}>'
