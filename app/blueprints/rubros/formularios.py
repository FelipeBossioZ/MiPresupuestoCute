from flask_wtf import FlaskForm
from wtforms import DecimalField, BooleanField, HiddenField
from wtforms.validators import Optional


class FormConfigRubro(FlaskForm):
    id = HiddenField()
    presupuesto_mensual = DecimalField('Meta Mensual', places=2, validators=[Optional()])
    es_real = BooleanField('Es Real')
