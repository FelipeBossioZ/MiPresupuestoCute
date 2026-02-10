import os
from pathlib import Path

directorio_base = Path(__file__).resolve().parent.parent


class Configuracion:
    """Configuración base de la aplicación."""
    SECRET_KEY: str = os.environ.get('SECRET_KEY', 'cambia-esto-en-produccion')
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False
    SQLALCHEMY_DATABASE_URI: str = os.environ.get(
        'DATABASE_URL',
        f'sqlite:///{directorio_base / "instance" / "finanzas.db"}'
    )
    MAX_CONTENT_LENGTH: int = 16 * 1024 * 1024  # 16MB máximo para uploads


class ConfigDesarrollo(Configuracion):
    DEBUG: bool = True


class ConfigPruebas(Configuracion):
    TESTING: bool = True
    SQLALCHEMY_DATABASE_URI: str = 'sqlite://'  # En memoria
    WTF_CSRF_ENABLED: bool = False
    LOGIN_DISABLED: bool = True


class ConfigProduccion(Configuracion):
    DEBUG: bool = False


configuraciones = {
    'desarrollo': ConfigDesarrollo,
    'pruebas': ConfigPruebas,
    'produccion': ConfigProduccion,
    'default': ConfigDesarrollo,
}
