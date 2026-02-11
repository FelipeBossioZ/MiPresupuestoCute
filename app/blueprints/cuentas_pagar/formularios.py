from flask_wtf import FlaskForm
from wtforms import StringField, DateField, DecimalField, SelectField, TextAreaField
from wtforms.validators import DataRequired, Length, NumberRange, Optional


class FormCuentaPorPagar(FlaskForm):
    proveedor = StringField(
        'Proveedor',
        validators=[DataRequired(), Length(max=150)],
    )
    concepto = StringField(
        'Concepto / No. Factura',
        validators=[DataRequired(), Length(max=255)],
    )
    monto = DecimalField(
        'Monto',
        places=2,
        validators=[DataRequired(), NumberRange(min=0.01)],
    )
    fecha_emision = DateField('Fecha de Emision', validators=[DataRequired()])
    fecha_vencimiento = DateField('Fecha de Vencimiento', validators=[DataRequired()])
    rubro = SelectField('Rubro (opcional)', coerce=int, validators=[Optional()])
    notas = TextAreaField('Notas', validators=[Length(max=500)])
