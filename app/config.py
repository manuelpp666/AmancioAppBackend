# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Qué es: Configuración del servidor.
#
# Para modificar:
#   Variables de entorno (.env): base de datos, clave JWT, horas de sesión, carpeta de archivos.
#   Para un valor configurable nuevo: léelo aquí con os.getenv("NOMBRE", "valor por defecto").
# <<< FIN GUÍA
"""Configuración del servidor.

Todo se lee de variables de entorno: en la PC vienen del archivo `.env`
(ver `.env.example`) y en Render se escriben en su panel. Así las contraseñas
nunca quedan escritas en el código.
"""
import os

from dotenv import load_dotenv

load_dotenv()  # carga el archivo .env (si existe) en las variables de entorno


def _entero(nombre: str, defecto: int) -> int:
    """Lee una variable de entorno como número; si falta o no es número, usa el defecto."""
    try:
        return int(os.getenv(nombre) or defecto)
    except ValueError:
        return defecto


# --- Base de datos (MySQL o PostgreSQL) ---------------------------------------
# "mysql" (XAMPP, por defecto) o "postgres" (PostgreSQL / pgAdmin). Ver app/database.py.
DB_MOTOR = (os.getenv("DB_MOTOR") or "mysql").strip().lower()
if DB_MOTOR in ("postgresql", "pg"):
    DB_MOTOR = "postgres"
DB_USER = os.getenv("DB_USER")
DB_PASS = os.getenv("DB_PASS", "")      # en XAMPP, root no tiene contraseña
DB_HOST = os.getenv("DB_HOST")          # "host" o "host:puerto", ej. 127.0.0.1:3310 o 127.0.0.1:5432
DB_NAME = os.getenv("DB_NAME")

# --- JWT (token de sesión) ---------------------------------------------------
SECRET_KEY = os.getenv("SECRET_KEY")    # clave con la que se firman los tokens
JWT_ALGORITHM = os.getenv("ALGORITHM") or "HS256"
# Duración del token (la sesión). No hay renovación automática: al vencer, la app vuelve
# al inicio de sesión. 480 min = 8 horas, una jornada (antes 60: cortaba demos largas).
JWT_EXPIRE_MINUTES = _entero("ACCESS_TOKEN_EXPIRE_MINUTES", 480)

# --- Otros --------------------------------------------------------------------
# En producción se apaga el modo debug del servidor.
ES_PRODUCCION = (os.getenv("ENTORNO") or "desarrollo").strip().lower() == "produccion"
# Orígenes permitidos para CORS (solo si se prueba en navegador), separados por comas.
ALLOWED_ORIGINS = [o.strip() for o in (os.getenv("ALLOWED_ORIGINS") or "").split(",") if o.strip()]
# --- Archivos subidos (tareas y entregas) -------------------------------------
# Carpeta donde se guardan los archivos (PDF, Word, imágenes...). Está en .gitignore.
CARPETA_ARCHIVOS = os.path.abspath(os.getenv("CARPETA_ARCHIVOS") or "media")
MAX_ARCHIVO_MB = _entero("MAX_ARCHIVO_MB", 10)    # tamaño máximo de UN archivo
# Cuántas horas sirve el enlace para abrir un archivo (se renueva al volver a consultar).
HORAS_ENLACE_ARCHIVO = _entero("HORAS_ENLACE_ARCHIVO", 12)
# Tamaño máximo de una petición: el archivo + el resto de los datos.
MAX_CONTENT_MB = max(_entero("MAX_CONTENT_MB", 12), MAX_ARCHIVO_MB + 1)

# Mensajes y notificaciones al instante por WebSocket (ver app/tiempo_real.py).
TIEMPO_REAL_ACTIVO = (os.getenv("TIEMPO_REAL_ACTIVO") or "1").strip().lower() in ("1", "true", "si")

# Al encender el servidor, crear las tablas y columnas nuevas que falten (ver app/migraciones.py).
ACTUALIZAR_BASE_AL_INICIAR = (os.getenv("ACTUALIZAR_BASE_AL_INICIAR") or "1").strip().lower() in ("1", "true", "si")
# Costo del hash bcrypt: más alto = más seguro pero más lento. Se limita entre 10 y 16.
BCRYPT_ROUNDS = max(10, min(_entero("BCRYPT_ROUNDS", 12), 16))
# Notificaciones push al celular (Expo). Apagado por defecto: las notificaciones se
# guardan igual en la base (GET /notificaciones); con PUSH_ACTIVO=1 además se envían.
PUSH_ACTIVO = (os.getenv("PUSH_ACTIVO") or "0").strip().lower() in ("1", "true", "si")


def verificar() -> None:
    """Detiene el arranque con un mensaje claro si falta algo esencial en el .env."""
    obligatorias = {"DB_USER": DB_USER, "DB_HOST": DB_HOST, "DB_NAME": DB_NAME,
                    "SECRET_KEY": SECRET_KEY}
    faltan = [nombre for nombre, valor in obligatorias.items() if not valor]
    if faltan:
        raise RuntimeError("Faltan variables de entorno: " + ", ".join(faltan))
    if DB_MOTOR not in ("mysql", "postgres"):
        raise RuntimeError("DB_MOTOR debe ser mysql o postgres.")
    if len(SECRET_KEY) < 32:
        raise RuntimeError("SECRET_KEY es demasiado corta: usa al menos 32 caracteres aleatorios.")
