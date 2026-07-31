# ⏱️ Sistema Web de Control de Asistencia de Personal (Flask + SQLite)

Aplicación web full-stack desarrollada en Python para la gestión eficiente, registro e historial de entradas y salidas del personal. El sistema cuenta con autenticación segura de usuarios, almacenamiento persistente en SQLite y un módulo de exportación de reportes individuales y generales en formato PDF.

---

## ✨ Características Principales

* **🔒 Autenticación y Seguridad:** Sistema completo de inicio de sesión (`login`), registro de usuarios (`register`) y cierre de sesión (`logout`) utilizando **Flask-Login** y encriptación de contraseñas (`Werkzeug`).
* **📝 Registro Simplificado de Asistencia:** Módulo intuitivo para marcar marcas de tiempo (`timestamp`) automatizadas de entradas y salidas vinculadas a un ID y nombre de empleado.
* **📊 Panel de Consultas y Historial:** Visualización en tiempo real de los últimos registros cargados y buscador por ID de empleado.
* **📄 Generación de Reportes PDF:** Exportación dinámica de reportes de asistencia en formato PDF (individuales por empleado o listados generales) impulsados por **ReportLab**.
* **🚀 Auto-Apertura en Navegador:** Script optimizado que inicializa la base de datos y abre automáticamente el navegador web predeterminado en el entorno local al ejecutar la aplicación.

---

## 🛠️ Stack Tecnológico

* **Backend:** Python (Flask)
* **Base de Datos & ORM:** SQLite / Flask-SQLAlchemy (SQLAlchemy)
* **Seguridad & Autenticación:** Flask-Login / Werkzeug Security
* **Generación de Reportes:** ReportLab (Documentos PDF dinámicos)
* **Frontend:** HTML5 (Jinja2 Templates) / CSS3 (Diseño responsivo con variables e interfaz limpia)

---

## 📁 Estructura del Proyecto

```text
Codigo_de_sistema_asistencia-01/
└── Codigo de sistema_asistencia 01/
    ├── static/
    │   └── style.css            # Hoja de estilos con diseño responsivo y alertas
    ├── templates/
    │   ├── index.html           # Panel principal de registro de entradas/salidas
    │   ├── login.html           # Formulario de inicio de sesión
    │   ├── register.html        # Formulario de registro de nuevo usuario
    │   └── reportes.html        # Módulo de filtrado y generación de PDFs
    ├── app.py                   # Lógica backend, modelos ORM y rutas de la aplicación
    └── requirements.txt         # Lista de dependencias del proyecto
```
⚙️ Guía de Personalización y Ejecución Rápida
Clonar el Repositorio e Instalar Dependencias:

Bash

pip install -r requirements.txt

Ejecutar la Aplicación:

Bash

python app.py

Al iniciar por primera vez, el sistema creará automáticamente la base de datos asistencia.db y un usuario administrador inicial con las credenciales: Usuario: admin | Contraseña: password123.

Personalizar la Configuración:

Cambia la clave secreta SECRET_KEY en app.py por una clave encriptada segura para producción.

Ajusta los estilos, paleta de colores y componentes visuales desde static/style.css.

Edita las plantillas HTML en la carpeta templates/ para agregar nuevos campos al formulario de registro.

👨‍💻 Sobre el Desarrollador
Ángel Fernández | T.S.U en Informática

Desarrollador de software backend y creador de soluciones digitales enfocadas en funcionalidad, rendimiento y diseño accesible.
