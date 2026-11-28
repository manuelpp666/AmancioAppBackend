# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Sesión (login)   ·   Capa: SERVICE · reglas del negocio: valida los datos, lanza los errores
#     (400/403/404/409) y guarda
# Cadena: routes → [auth_service.py] → dispositivo_repository.py, usuario_repository.py → MySQL
#
# Funciones (← quién la llama):
#   login()  ← POST /usuarios/login
#   mis_permisos()  ← GET /usuarios/mis-permisos
#   logout()  ← POST /usuarios/logout
#
# Para modificar:
#   • Regla nueva → dentro de la función: if <condición>: raise ApiError(400|403|404|409, "mensaje").
#   • Validar un campo del JSON → texto()/entero()/numero()/fecha()/fecha_hora()/enlace()/lista() de app/utils.py
#     (ej.: texto(datos, "campo", minimo=1, maximo=100, requerido=False)). Cambia minimo/maximo para la regla.
#   • Campo nuevo → léelo aquí y pásalo como parámetro a la función del repository (y agrega la columna).
#   • Guardar: db = get_db(); try: ...; db.commit()  except: db.rollback(); raise.
#   • El texto de cada error es lo que la app muestra al usuario (en un Aviso rojo).
# <<< FIN GUÍA
"""Reglas del inicio de sesión, los permisos y el cierre de sesión."""
import json

from app.auth import crear_token
from app.database import get_db
from app.errors import ApiError
from app.repositories import dispositivo_repository, usuario_repository
from app.security import verify_password
from app.utils import texto

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from datetime import date, datetime, timedelta  # date.today(), datetime.now(), timedelta(days=7)
from app.errors import ApiError  # raise ApiError(400 | 403 | 404 | 409, "mensaje")
from app.utils import enlace, entero, fecha, fecha_hora, lista, numero, texto  # validan datos["campo"] (400 si falla)
# <<< FIN KIT DE IMPORTS


# PISTA: login() ← POST /usuarios/login · se ve en la app: SesionContext.jsx, LoginView.jsx
# PISTA: valida: username (texto minimo=3, maximo=50); password (texto minimo=1, maximo=200, strip=False)
# PISTA: errores: 401 «Credenciales inválidas» · 403 «Cuenta desactivada»
# PISTA: usa usuario_repository.buscar_por_username()
def login(datos: dict) -> dict:
    # 1. Validar lo que llegó.
    username = texto(datos, "username", minimo=3, maximo=50)
    password = texto(datos, "password", minimo=1, maximo=200, strip=False)

    # 2. Buscar el usuario y comprobar la contraseña. Si falla cualquiera de los
    #    dos se da el mismo mensaje, para no revelar si el usuario existe.
    user = usuario_repository.buscar_por_username(username)
    if user is None or not verify_password(password, user["password_hash"]):
        raise ApiError(401, "Credenciales inválidas")

    # 3. Una cuenta desactivada no puede entrar.
    if not user["activo"]:
        raise ApiError(403, "Cuenta desactivada")

    # 4. Todo bien: se entrega el token.
    return {
        "id_usuario": user["id_usuario"],
        "username": user["username"],
        "rol": user["rol"],
        "access_token": crear_token(user),
        "token_type": "bearer",
        # Primer ingreso: si es True, la app obliga a cambiar la contraseña
        # (la inicial es el DNI) antes de dejar usar el campus.
        "debe_cambiar_password": bool(user["debe_cambiar_password"]),
    }


# PISTA: mis_permisos() ← GET /usuarios/mis-permisos
# PISTA: errores: 401 «La cuenta ya no existe»
# PISTA: usa usuario_repository.buscar_por_id(), usuario_repository.permisos_de_admin()
def mis_permisos(usuario: dict) -> dict:
    """Rol y permisos actuales, leídos de la base (por si cambiaron tras el login)."""
    user = usuario_repository.buscar_por_id(usuario["id"])
    if user is None:
        raise ApiError(401, "La cuenta ya no existe")

    permisos = None
    if user["rol"] == "ADMIN":
        texto_json = usuario_repository.permisos_de_admin(user["id_usuario"])
        permisos = json.loads(texto_json) if texto_json else None   # se guarda como texto JSON

    return {"rol": user["rol"], "activo": bool(user["activo"]), "permisos": permisos,
            "debe_cambiar_password": bool(user["debe_cambiar_password"])}


# PISTA: logout() ← POST /usuarios/logout · se ve en la app: MenuMas.jsx, SesionContext.jsx,
#     CambiarPasswordView.jsx, PerfilView.jsx
# PISTA: usa dispositivo_repository.desactivar() · guarda en la BD (commit)
def logout(usuario: dict, datos: dict) -> dict:
    """El JWT no se puede borrar en el servidor (la app lo elimina del celular).
    Si la app envía el token de su dispositivo, se deja de enviarle notificaciones."""
    token_dispositivo = (datos.get("token_dispositivo") or "").strip()
    if token_dispositivo:
        # PISTA: desde aquí se escribe en la BD: commit() guarda todo; si algo falla, rollback() lo deshace.
        db = get_db()
        try:
            dispositivo_repository.desactivar(token_dispositivo, usuario["id"])
            db.commit()
        except Exception:
            db.rollback()
            raise
    return {"message": "Sesión cerrada"}
