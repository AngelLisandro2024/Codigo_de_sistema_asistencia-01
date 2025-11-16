from flask import Flask, render_template, request, redirect, url_for, flash, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os
from io import BytesIO

# --- Nuevas dependencias para la auto-apertura del navegador ---
import webbrowser
import threading
import time
# -------------------------------------------------------------

# Dependencias para PDF
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors

# Importar funciones de conteo
from sqlalchemy import func

# Determinar la ruta base del proyecto
basedir = os.path.abspath(os.path.dirname(__file__))

# --- CONFIGURACIÓN DE LA APLICACIÓN ---
app = Flask(__name__)
# Clave secreta necesaria para la sesión de Flask
app.config['SECRET_KEY'] = 'mi_clave_secreta_super_segura' 
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'asistencia.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False 

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login' 
login_manager.login_message = "Por favor, inicia sesión para acceder a esta página."

# --- MODELOS DE DATOS ---

# 1. Modelo de Usuario (Para el Login)
class Usuario(UserMixin, db.Model):
    __tablename__ = 'usuarios'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)

    def set_password(self, password):
        """Hashea la contraseña para guardarla de forma segura."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Verifica la contraseña hasheada."""
        return check_password_hash(self.password_hash, password)

# 2. Modelo de Registro de Asistencia
class RegistroAsistencia(db.Model):
    __tablename__ = 'registros'
    
    id = db.Column(db.Integer, primary_key=True)
    empleado_id = db.Column(db.String(50), nullable=False)
    nombre_empleado = db.Column(db.String(100), nullable=False)
    accion = db.Column(db.String(10), nullable=False) # 'entrada' o 'salida'
    # La fecha y hora se toma automáticamente al momento de crear el objeto
    timestamp = db.Column(db.DateTime, default=datetime.utcnow) 

    def __repr__(self):
        return f'<Registro {self.empleado_id} - {self.nombre_empleado}>'

# Función que Flask-Login usa para recargar el objeto Usuario
@login_manager.user_loader
def load_user(user_id):
    return db.session.get(Usuario, int(user_id))

# --- RUTAS DE AUTENTICACIÓN ---

# Ruta de Registro de Nuevo Usuario
@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user_exists = db.session.execute(db.select(Usuario).filter_by(username=username)).scalar_one_or_none()
        
        if user_exists:
            flash('El nombre de usuario ya está registrado.', 'danger')
            return render_template('register.html')

        new_user = Usuario(username=username)
        new_user.set_password(password)
        
        db.session.add(new_user)
        db.session.commit()
        
        flash('Registro exitoso. ¡Ahora puedes iniciar sesión!', 'success')
        return redirect(url_for('login'))
        
    return render_template('register.html')


# Ruta de Login
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = db.session.execute(db.select(Usuario).filter_by(username=username)).scalar_one_or_none()
        
        if user and user.check_password(password):
            login_user(user)
            flash('¡Inicio de sesión exitoso!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
        else:
            flash('Usuario o contraseña incorrectos.', 'danger')
    
    return render_template('login.html')

# Ruta de Logout
@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Has cerrado sesión correctamente.', 'info')
    return redirect(url_for('login'))

# --- RUTAS PRINCIPALES DEL SISTEMA ---

# Ruta principal (Registro de asistencia) - Requiere Login
@app.route('/', methods=['GET', 'POST'])
@login_required
def index():
    if request.method == 'POST':
        empleado_id = request.form.get('empleado_id')
        nombre_empleado = request.form.get('nombre_empleado')
        accion = request.form.get('accion')
        
        if empleado_id and nombre_empleado and accion in ['entrada', 'salida']:
            # La marca de tiempo (timestamp) se genera automáticamente en el modelo (datetime.utcnow)
            nuevo_registro = RegistroAsistencia(
                empleado_id=empleado_id, 
                nombre_empleado=nombre_empleado,
                accion=accion
            )
            db.session.add(nuevo_registro)
            db.session.commit()
            # Informar al usuario que se registró la hora actual
            flash(f'Registro de {accion.capitalize()} para {nombre_empleado} guardado con hora actual.', 'success')
            return redirect(url_for('index'))
        else:
            flash('Error: Datos de registro incompletos.', 'danger')
    
    registros = db.session.execute(
        db.select(RegistroAsistencia).order_by(RegistroAsistencia.timestamp.desc()).limit(15)
    ).scalars().all()

    return render_template('index.html', registros=registros)

# Ruta de reportes y consultas (Filtro por ID) - Requiere Login
@app.route('/reportes', methods=['GET'])
@login_required
def reportes():
    registros = []
    empleado_id = request.args.get('empleado_id') 

    if empleado_id:
        registros = db.session.execute(
            db.select(RegistroAsistencia)
            .filter_by(empleado_id=empleado_id)
            .order_by(RegistroAsistencia.timestamp.desc())
        ).scalars().all()

    return render_template('reportes.html', registros=registros, empleado_id_buscado=empleado_id)

# --- RUTA DE GENERACIÓN DE PDF POR EMPLEADO ---

@app.route('/generar_pdf/<empleado_id>')
@login_required
def generar_pdf(empleado_id):
    # 1. Obtener los registros filtrados
    registros = db.session.execute(
        db.select(RegistroAsistencia)
        .filter_by(empleado_id=empleado_id)
        .order_by(RegistroAsistencia.timestamp.asc())
    ).scalars().all()
    
    if not registros:
        flash(f"No hay datos para el reporte PDF del ID: {empleado_id}", 'warning')
        return redirect(url_for('reportes'))

    # 2. Configurar el buffer y el documento PDF
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()
    
    # 3. Título del reporte
    nombre_empleado = registros[0].nombre_empleado if registros else "Desconocido"
    elements.append(Paragraph(f"<b>REPORTE DE ASISTENCIA INDIVIDUAL: {nombre_empleado} ({empleado_id})</b>", styles['h1']))
    elements.append(Spacer(1, 18))

    # 4. Preparar los datos de la tabla
    data = [['ID', 'Nombre', 'Acción', 'Fecha/Hora']]
    for r in registros:
        # Formatear la fecha/hora para la salida del PDF
        data.append([
            r.empleado_id, 
            r.nombre_empleado, 
            r.accion.capitalize(), 
            r.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        ])

    table = Table(data, colWidths=[60, 120, 80, 150])
    
    # 5. Estilo de la tabla
    style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.blue),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ])
    table.setStyle(style)
    elements.append(table)

    # 6. Generar el PDF y enviarlo
    doc.build(elements)
    buffer.seek(0)
    
    return send_file(
        buffer, 
        download_name=f'Reporte_Asistencia_ID_{empleado_id}.pdf',
        mimetype='application/pdf',
        as_attachment=True
    )

# --- RUTA: REPORTE GENERAL DE PDF ---

@app.route('/generar_pdf_general')
@login_required
def generar_pdf_general():
    # 1. Obtener TODOS los registros, ordenados por fecha ascendente
    registros = db.session.execute(
        db.select(RegistroAsistencia)
        .order_by(RegistroAsistencia.timestamp.asc())
    ).scalars().all()
    
    if not registros:
        flash("No hay datos para generar el Reporte General.", 'warning')
        return redirect(url_for('reportes'))

    # 2. Configurar el buffer y el documento PDF
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()
    
    # 3. Título del reporte
    elements.append(Paragraph("<b>REPORTE GENERAL DE TODOS LOS REGISTROS DE ASISTENCIA</b>", styles['h1']))
    elements.append(Paragraph(f"Generado el: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
    elements.append(Spacer(1, 18))

    # 4. Preparar los datos de la tabla
    data = [['ID', 'Nombre', 'Acción', 'Fecha/Hora']]
    for r in registros:
        data.append([
            r.empleado_id, 
            r.nombre_empleado, 
            r.accion.capitalize(), 
            r.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        ])

    table = Table(data, colWidths=[60, 120, 80, 150])
    
    # 5. Estilo de la tabla (igual que el individual)
    style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.blue),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ])
    table.setStyle(style)
    elements.append(table)

    # 6. Generar el PDF y enviarlo
    doc.build(elements)
    buffer.seek(0)
    
    return send_file(
        buffer, 
        download_name=f'Reporte_General_Asistencia_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf',
        mimetype='application/pdf',
        as_attachment=True
    )


# Función que abrirá el navegador después de un breve retraso
def open_browser():
    # Espera 1 segundo para asegurar que el servidor Flask está completamente listo
    time.sleep(1) 
    # Abre la URL predeterminada en una nueva pestaña del navegador del sistema
    webbrowser.open_new_tab('http://127.0.0.1:5000/')

# --- INICIALIZACIÓN DE LA APLICACIÓN (MODIFICACIÓN PARA AUTO-ABRIR) ---
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        
        # Contar usuarios para la inicialización
        user_count = db.session.execute(db.select(func.count(Usuario.id))).scalar_one()
        
        if user_count == 0:
            admin_user = Usuario(username='admin')
            admin_user.set_password('password123') 
            db.session.add(admin_user)
            db.session.commit()
            print("------------------------------------------------------------------")
            print("USUARIO ADMINISTRADOR INICIAL CREADO:")
            print("Usuario: admin")
            print("Contraseña: password123")
            print("Utiliza la ruta /register para añadir más usuarios.")
            print("------------------------------------------------------------------")
    
    # Iniciar el hilo para abrir el navegador ANTES de iniciar el servidor
    # Esto permite que la aplicación se inicie sin bloquear el servidor.
    threading.Thread(target=open_browser).start()
    
    # IMPORTANTE: Desactivar debug=True (establecido en False) cuando se empaqueta, 
    # ya que el modo debug reinicia el servidor y abriría el navegador dos veces.
    app.run(debug=False)