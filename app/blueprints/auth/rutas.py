from flask import render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, current_user
from app.blueprints.auth import auth_bp
from app.blueprints.auth.formularios import FormLogin
from app.modelos import Usuario


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('principal.dashboard'))

    formulario = FormLogin()
    if formulario.validate_on_submit():
        usuario = Usuario.query.filter_by(
            nombre_usuario=formulario.nombre_usuario.data
        ).first()

        if usuario and usuario.verificar_contrasena(formulario.contrasena.data):
            login_user(usuario)
            siguiente = request.args.get('next')
            return redirect(siguiente or url_for('principal.dashboard'))

        flash('Usuario o contraseña incorrectos.', 'danger')

    return render_template('auth/login.html', formulario=formulario)


@auth_bp.route('/logout')
def logout():
    logout_user()
    flash('Sesión cerrada.', 'info')
    return redirect(url_for('auth.login'))
