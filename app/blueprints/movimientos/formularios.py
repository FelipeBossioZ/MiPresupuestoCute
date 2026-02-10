from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed, FileRequired
from wtforms import StringField, DateField, DecimalField, SelectField, TextAreaField
from wtforms.validators import DataRequired, Length, NumberRange


class FormMovimiento(FlaskForm):
    fecha = DateField('Fecha', validators=[DataRequired()])
    centro = SelectField(
        'Centro de Costo',
        choices=[('OFICINA', 'Oficina'), ('GTFF', 'GTFF')],
        validators=[DataRequired()],
    )
    rubro = SelectField('Rubro', coerce=int, validators=[DataRequired()])
    descripcion = StringField(
        'Concepto General',
        validators=[DataRequired(), Length(max=255)],
    )
    detalle = TextAreaField(
        'Detalle Específico',
        validators=[Length(max=255)],
    )
    monto = DecimalField(
        'Monto',
        places=2,
        validators=[DataRequired(), NumberRange(min=0.01)],
    )


class FormImportar(FlaskForm):
    archivo = FileField(
        'Archivo Excel',
        validators=[
            FileRequired(),
            FileAllowed(['xlsx', 'xls'], 'Solo archivos Excel (.xlsx, .xls)'),
        ],
    )
