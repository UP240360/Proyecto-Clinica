from flask import Flask, render_template, redirect, url_for, request, flash, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, Doctor, Paciente, Cita
import re
from datetime import datetime, date, timedelta
import os
from werkzeug.utils import secure_filename
from models import Estudio


app = Flask(__name__)
app.secret_key = "secreto123"

# Configuración BD
app.config['SQLALCHEMY_DATABASE_URI'] = "mysql+pymysql://root:@localhost/clinica_db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

UPLOAD_FOLDER = "static/pdfs/"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Login Manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login_paciente"


# =========================
# FUNCIONES
# =========================
def validar_password(password):
    if len(password) < 8:
        return False, "La contraseña debe tener al menos 8 caracteres."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"[0-9]", password):
        return False, "La contraseña debe contener letras y números."
    return True, ""


@login_manager.user_loader
def load_user(user_id):
    return Doctor.query.get(int(user_id)) or Paciente.query.get(int(user_id))


# =========================
# REGISTRO PACIENTE
# =========================
@app.route("/register/paciente", methods=["GET", "POST"])
def register_paciente():
    if current_user.is_authenticated:
        return redirect(url_for("pacientes" if current_user.tipo == "paciente" else "doctores"))

    if request.method == "POST":
        nombre = request.form.get("nombre_completo")
        fecha_nacimiento = request.form.get("fecha_nacimiento")
        sexo = request.form.get("sexo")
        curp = request.form.get("curp")
        telefono = request.form.get("telefono")
        correo = request.form.get("correo")
        password = request.form.get("password")

        valido, mensaje = validar_password(password)
        if not valido:
            flash(mensaje, "danger")
            return redirect(url_for("register_paciente"))

        if Paciente.query.filter_by(correo=correo).first():
            flash("Ya existe un paciente con ese correo.", "warning")
            return redirect(url_for("register_paciente"))

        if Paciente.query.filter_by(curp=curp).first():
            flash("La CURP ya está registrada.", "warning")
            return redirect(url_for("register_paciente"))

        paciente = Paciente(
            nombre_completo=nombre,
            fecha_nacimiento=fecha_nacimiento,
            sexo=sexo,
            curp=curp,
            telefono=telefono,
            correo=correo
        )

        paciente.set_password(password)
        db.session.add(paciente)
        db.session.commit()

        flash("Paciente registrado correctamente. Inicia sesión.", "success")
        return redirect(url_for("login_paciente"))

    return render_template("register_paciente.html")


# =========================
# REGISTRO DOCTOR
# =========================
@app.route("/register/doctor", methods=["GET", "POST"])
def register_doctor():
    if current_user.is_authenticated:
        return redirect(url_for("doctores" if current_user.tipo == "doctor" else "pacientes"))

    if request.method == "POST":
        nombre = request.form.get("nombre")
        correo = request.form.get("correo")
        password = request.form.get("password")

        if not nombre or not correo or not password:
            flash("Todos los campos son obligatorios.", "danger")
            return redirect(url_for("register_doctor"))

        valido, mensaje = validar_password(password)
        if not valido:
            flash(mensaje, "danger")
            return redirect(url_for("register_doctor"))

        if Doctor.query.filter_by(correo=correo).first():
            flash("Ya existe un doctor con ese correo.", "warning")
            return redirect(url_for("register_doctor"))

        doctor = Doctor(nombre=nombre, correo=correo)
        doctor.set_password(password)

        db.session.add(doctor)
        db.session.commit()

        flash("Doctor registrado correctamente. Inicia sesión.", "success")
        return redirect(url_for("login_doctor"))

    return render_template("register_doctor.html")


# =========================
# LOGIN PACIENTE
# =========================
@app.route("/login/paciente", methods=["GET", "POST"])
def login_paciente():
    if current_user.is_authenticated:
        return redirect(url_for("pacientes" if current_user.tipo == "paciente" else "doctores"))

    if request.method == "POST":
        correo = request.form.get("correo")
        password = request.form.get("password")

        paciente = Paciente.query.filter_by(correo=correo).first()

        if not paciente:
            flash("No se encontró ningún paciente con ese correo.", "warning")
        elif paciente.check_password(password):
            login_user(paciente)
            return redirect(url_for("pacientes"))
        else:
            flash("Contraseña incorrecta.", "danger")

    return render_template("login_paciente.html")


# =========================
# LOGIN DOCTOR
# =========================
@app.route("/login/doctor", methods=["GET", "POST"])
def login_doctor():
    if current_user.is_authenticated:
        return redirect(url_for("doctores" if current_user.tipo == "doctor" else "pacientes"))

    if request.method == "POST":
        correo = request.form.get("correo")
        password = request.form.get("password")

        doctor = Doctor.query.filter_by(correo=correo).first()

        if not doctor:
            flash("No se encontró ningún doctor con ese correo.", "warning")
        elif doctor.check_password(password):
            login_user(doctor)
            return redirect(url_for("doctores"))
        else:
            flash("Contraseña incorrecta.", "danger")

    return render_template("login_doctor.html")


# =========================
# LOGOUT
# =========================
@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("index"))


# =========================
# INICIO
# =========================
@app.route("/")
def index():
    return render_template("index.html")


# =========================
# PÁGINAS
# =========================
@app.route("/pacientes")
@login_required
def pacientes():
    if current_user.tipo != "paciente":
        flash("No tienes permisos.", "danger")
        return redirect(url_for("index"))

    citas = Cita.query.filter_by(paciente_id=current_user.id).order_by(Cita.fecha).all()
    return render_template("pacientes.html", citas=citas)


@app.route("/doctores")
@login_required
def doctores():
    if current_user.tipo != "doctor":
        flash("Acceso restringido", "danger")
        return redirect(url_for("index"))

    return render_template("doctores.html")



# =========================
# AGENDAR CITA (PACIENTE)
# =========================
@app.route("/agendar_cita", methods=["GET", "POST"])
@login_required
def agendar_cita():

    # Permitir pacientes y doctores
    if current_user.tipo not in ["paciente", "doctor"]:
        flash("No tienes permiso para agendar citas.", "danger")
        return redirect(url_for("index"))

    doctores = Doctor.query.all()

    if request.method == "POST":
        fecha = request.form["fecha"]
        hora = request.form["hora"]
        motivo = request.form["motivo"]
        doctor_id = request.form["doctor_id"]

        nueva_cita = Cita(
            paciente_id=current_user.id,
            doctor_id=doctor_id,
            fecha=fecha,
            hora=hora,
            motivo=motivo
        )

        db.session.add(nueva_cita)
        db.session.commit()

        flash("Cita agendada correctamente.", "success")
        return redirect(url_for("citas"))

    return render_template("agendar_cita.html", doctores=doctores)



# =========================
# AGENDAR CITA (DOCTOR)
# =========================
@app.route("/agendar_cita_doc", methods=["GET", "POST"])
@login_required
def agendar_cita_doc():
    if current_user.tipo != "doctor":
        flash("Solo los doctores pueden agendar citas.", "danger")
        return redirect(url_for("index"))

    pacientes = Paciente.query.all()

    if request.method == "POST":
        fecha = request.form.get("fecha")
        hora = request.form.get("hora")
        motivo = request.form.get("motivo")
        paciente_id = request.form.get("paciente_id")

        cita_existente = Cita.query.filter_by(
            fecha=fecha,
            hora=hora,
            doctor_id=current_user.id
        ).first()

        if cita_existente:
            flash("Ese horario ya está ocupado.", "danger")
            return redirect(url_for("agendar_cita_doc"))

        nueva = Cita(
            fecha=fecha,
            hora=hora,
            motivo=motivo,
            paciente_id=paciente_id,
            doctor_id=current_user.id
        )

        db.session.add(nueva)
        db.session.commit()

        flash("Cita agendada correctamente.", "success")
        return redirect(url_for("doctores"))

    return render_template("agendar_cita_doc.html", pacientes=pacientes)


# =========================
# AJAX
# =========================
@app.route("/verificar_cita")
def verificar_cita():
    doctor_id = request.args.get("doctor")
    fecha = request.args.get("fecha")
    hora = request.args.get("hora")

    cita = Cita.query.filter_by(doctor_id=doctor_id, fecha=fecha, hora=hora).first()
    return {"disponible": cita is None}


@app.route("/horarios_disponibles")
def horarios_disponibles():
    doctor_id = request.args.get("doctor")
    fecha = request.args.get("fecha")

    horarios = [
        "08:00", "09:00", "10:00",
        "11:00", "12:00", "13:00",
        "15:00", "16:00", "17:00"
    ]

    citas = Cita.query.filter_by(doctor_id=doctor_id, fecha=fecha).all()
    ocupados = {c.hora.strftime("%H:%M") for c in citas}

    disponibles = [h for h in horarios if h not in ocupados]
    return jsonify(disponibles)


@app.route("/fechas_disponibles")
def fechas_disponibles():
    doctor_id = request.args.get("doctor")

    fechas = []
    hoy = date.today()

    horarios_totales = {
        "08:00","09:00","10:00","11:00","12:00",
        "13:00","15:00","16:00","17:00"
    }

    for i in range(15):
        dia = hoy + timedelta(days=i)

        if dia.weekday() in (5, 6):  # Sábado o domingo
            continue

        fecha_str = dia.strftime("%Y-%m-%d")

        citas = Cita.query.filter_by(doctor_id=doctor_id, fecha=fecha_str).all()
        horas_ocupadas = {c.hora.strftime("%H:%M") for c in citas}

        if horas_ocupadas != horarios_totales:
            fechas.append(fecha_str)

    return jsonify(fechas)


# =========================
# AGENDA DOCTOR
# =========================
@app.route("/citas")
@login_required
def citas():
    if current_user.tipo != "doctor":
        flash("Acceso restringido", "danger")
        return redirect(url_for("index"))

    fecha = request.args.get("fecha")

    query = Cita.query

    if fecha:
        query = query.filter(Cita.fecha == fecha)

    citas = query.all()

    return render_template("citas.html", citas=citas)

@app.route("/detalle_cita/<int:id>")
@login_required
def detalle_cita(id):
    cita = Cita.query.get_or_404(id)
    return render_template("detalle_cita.html", cita=cita)

@app.route("/subir_estudio/<int:paciente_id>", methods=["GET", "POST"])
@login_required
def subir_estudio(paciente_id):
    if current_user.tipo != "doctor":
        flash("Solo los doctores pueden subir estudios.", "danger")
        return redirect(url_for("index"))

    paciente = Paciente.query.get(paciente_id)

    if request.method == "POST":
        archivo = request.files["pdf"]
        descripcion = request.form["descripcion"]
        fecha = request.form["fecha"]

        filename = secure_filename(archivo.filename)
        ruta = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        archivo.save(ruta)

        nuevo = Estudio(
            pacientes_id=pacientes.id,
            doctor_id=current_user.id,
            fecha=fecha,
            descripcion=descripcion,
            archivo_pdf=filename
        )

        db.session.add(nuevo)
        db.session.commit()

        flash("Estudio subido correctamente.", "success")
        return redirect(url_for("historial_paciente", pacientes_id=pacientes.id))

    return render_template("subir_estudio.html", pacientes=pacientes)

# =========================
# HISTORIAL DE UN PACIENTE (POR DOCTOR)
# =========================
@app.route("/historial/paciente/<int:paciente_id>")
@login_required
def historial_paciente(paciente_id):
    if current_user.tipo != "doctor":
        flash("Acceso restringido.", "danger")
        return redirect(url_for("index"))

    paciente = Paciente.query.get_or_404(paciente_id)
    citas = Cita.query.filter_by(paciente_id=paciente.id).all()
    estudios = Estudio.query.filter_by(paciente_id=paciente.id).all()

    return render_template(
        "historial_paciente.html",
        paciente=paciente,
        citas=citas,
        estudios=estudios
    )


# =========================
# MI PROPIO HISTORIAL (PACIENTE LOGUEADO)
# =========================
@app.route("/mi_historial")
@login_required
def mi_historial():
    if current_user.tipo != "paciente":
        flash("Acceso restringido.", "danger")
        return redirect(url_for("index"))

    citas = Cita.query.filter_by(paciente_id=current_user.id).all()
    estudios = Estudio.query.filter_by(paciente_id=current_user.id).all()

    return render_template(
        "mi_historial.html",
        citas=citas,
        estudios=estudios
    )


# =========================
# VER HISTORIALES DE PACIENTES (PARA DOCTOR)
# =========================
@app.route("/ver_historiales_doctor")
@login_required
def ver_historiales_doctor():
    if current_user.tipo != "doctor":
        flash("Acceso restringido.", "danger")
        return redirect(url_for("index"))

    pacientes = Paciente.query.all()
    hoy = date.today()  # Obtenemos la fecha actual

    return render_template("ver_historiales_doctor.html", pacientes=pacientes, hoy=hoy)


# =========================
# VER HISTORIALES DE PACIENTE LOGUEADO
# =========================
@app.route("/ver_historiales_paciente")
@login_required
def ver_historiales_paciente():
    if current_user.tipo != "paciente":
        flash("Acceso restringido.", "danger")
        return redirect(url_for("index"))

    citas = Cita.query.filter_by(paciente_id=current_user.id).all()
    estudios = Estudio.query.filter_by(paciente_id=current_user.id).all()
    return render_template("ver_historiales_paciente.html", citas=citas, estudios=estudios)


# =========================
# INICIALIZAR APP
# =========================
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)

