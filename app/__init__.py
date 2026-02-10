import os
import logging
from flask import Flask
from app.config import configuraciones
from app.extensiones import db, migrate, login_manager, csrf


def crear_app(nombre_config: str | None = None) -> Flask:
    """Crea y configura la aplicación Flask."""
    if nombre_config is None:
        nombre_config = os.environ.get('FLASK_CONFIG', 'default')

    app = Flask(__name__)
    app.config.from_object(configuraciones[nombre_config])

    # Inicializar extensiones
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Registrar blueprints
    from app.blueprints.auth import auth_bp
    from app.blueprints.principal import principal_bp
    from app.blueprints.movimientos import movimientos_bp
    from app.blueprints.rubros import rubros_bp
    from app.blueprints.cuentas_pagar import cuentas_pagar_bp
    from app.blueprints.cuentas_cobrar import cuentas_cobrar_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(principal_bp)
    app.register_blueprint(movimientos_bp)
    app.register_blueprint(rubros_bp)
    app.register_blueprint(cuentas_pagar_bp)
    app.register_blueprint(cuentas_cobrar_bp)

    # Comandos CLI
    _registrar_comandos(app)

    # Logging
    if not app.debug and not app.testing:
        logging.basicConfig(level=logging.INFO)

    return app


def _registrar_comandos(app: Flask) -> None:
    """Registra comandos CLI personalizados."""

    @app.cli.command('crear-usuario')
    def comando_crear_usuario():
        """Crea el usuario administrador."""
        import click
        from app.modelos import Usuario

        nombre = click.prompt('Nombre de usuario')
        contrasena = click.prompt('Contraseña', hide_input=True, confirmation_prompt=True)

        existente = Usuario.query.filter_by(nombre_usuario=nombre).first()
        if existente:
            click.echo(f'El usuario "{nombre}" ya existe.')
            return

        usuario = Usuario(nombre_usuario=nombre)
        usuario.establecer_contrasena(contrasena)
        db.session.add(usuario)
        db.session.commit()
        click.echo(f'Usuario "{nombre}" creado exitosamente.')
