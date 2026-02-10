from app.extensiones import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash


class Usuario(UserMixin, db.Model):
    __tablename__ = 'usuario'

    id = db.Column(db.Integer, primary_key=True)
    nombre_usuario = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)

    def establecer_contrasena(self, contrasena: str) -> None:
        """Hashea y guarda la contraseña."""
        self.password_hash = generate_password_hash(contrasena)

    def verificar_contrasena(self, contrasena: str) -> bool:
        """Verifica la contraseña contra el hash guardado."""
        return check_password_hash(self.password_hash, contrasena)


@login_manager.user_loader
def cargar_usuario(user_id: str) -> Usuario | None:
    return db.session.get(Usuario, int(user_id))
