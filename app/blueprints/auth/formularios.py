from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField
from wtforms.validators import DataRequired, Length


class FormLogin(FlaskForm):
    nombre_usuario = StringField(
        'Usuario',
        validators=[DataRequired(), Length(min=2, max=80)]
    )
    contrasena = PasswordField(
        'Contraseña',
        validators=[DataRequired()]
    )
