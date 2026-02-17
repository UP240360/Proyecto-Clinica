from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin


db = SQLAlchemy()

class Paciente(UserMixin, db.Model):
    __tablename__ = 'pacientes'

    id = db.Column(db.Integer, primary_key=True)
    tipo = db.Column(db.String(10), default="paciente")
    
    nombre_completo = db.Column(db.String(150), nullable=False)
    fecha_nacimiento = db.Column(db.Date, nullable=False)
    sexo = db.Column(db.String(20), nullable=False)
    curp = db.Column(db.String(18), unique=True, nullable=False)
    
    telefono = db.Column(db.String(20), nullable=False)
    correo = db.Column(db.String(120), unique=True, nullable=False)
    
    password_hash = db.Column(db.String(255), nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(
            password,
            method='pbkdf2:sha256',
            salt_length=16
        )

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Doctor(UserMixin, db.Model):
    __tablename__ = 'doctores'

    id = db.Column(db.Integer, primary_key=True)
    tipo = db.Column(db.String(10), default="doctor")
    nombre = db.Column(db.String(100), nullable=False)
    correo = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))

    def set_password(self, password):
        self.password_hash = generate_password_hash(
            password,
            method='pbkdf2:sha256',
            salt_length=16
        )

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


# --------------------------------------------------------
# 📌 AQUI VA LA CLASE CITA (YA CORRECTAMENTE INDENTADA)
# --------------------------------------------------------
class Cita(db.Model):
    __tablename__ = 'citas'

    id = db.Column(db.Integer, primary_key=True)

    fecha = db.Column(db.Date, nullable=False)
    hora = db.Column(db.Time, nullable=False)
    motivo = db.Column(db.String(255), nullable=False)

    paciente_id = db.Column(db.Integer, db.ForeignKey('pacientes.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctores.id'), nullable=False)

    paciente = db.relationship("Paciente", backref="citas")
    doctor = db.relationship("Doctor", backref="citas")

class Estudio(db.Model):
    __tablename__ = "estudios"

    id = db.Column(db.Integer, primary_key=True)
    fecha = db.Column(db.String(20))
    descripcion = db.Column(db.String(200))
    archivo_pdf = db.Column(db.String(200))

    # ForeignKey CORRECTO
    paciente_id = db.Column(db.Integer, db.ForeignKey("pacientes.id"))

    # Relación
    paciente = db.relationship("Paciente", backref="estudios")

