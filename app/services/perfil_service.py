# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Perfil   ·   Capa: SERVICE · reglas del negocio: valida los datos, lanza los errores (400/403/404/409)
#     y guarda
# Cadena: routes → [perfil_service.py] → perfil_repository.py, usuario_repository.py → MySQL
#
# Funciones (← quién la llama):
#   _buscar_usuario()  ← _usuario_propio(), ver_perfil()
#   _usuario_propio()  ← _alumno_propio(), actualizar_contacto()
#   _alumno_propio()  ← actualizar_direccion(), actualizar_medicos()
#   ver_perfil()  ← GET /perfil/mi-perfil/<username>
#   ver_matricula()  ← GET /perfil/mi-matricula
#   _valor_final()  ← actualizar_contacto()
#   actualizar_contacto()  ← PATCH /perfil/contacto/<username>
#   actualizar_direccion()  ← PATCH /perfil/alumno/<username>/direccion
#   actualizar_medicos()  ← PATCH /perfil/alumno/<username>/medicos
#   cambiar_password()  ← POST /perfil/auth/change-password
#
# Para modificar:
#   • Regla nueva → dentro de la función: if <condición>: raise ApiError(400|403|404|409, "mensaje").
#   • Validar un campo del JSON → texto()/entero()/numero()/fecha()/fecha_hora()/enlace()/lista() de app/utils.py
#     (ej.: texto(datos, "campo", minimo=1, maximo=100, requerido=False)). Cambia minimo/maximo para la regla.
#   • Campo nuevo → léelo aquí y pásalo como parámetro a la función del repository (y agrega la columna).
#   • Guardar: db = get_db(); try: ...; db.commit()  except: db.rollback(); raise.
#   • El texto de cada error es lo que la app muestra al usuario (en un Aviso rojo).
# <<< FIN GUÍA
"""Reglas del perfil: ver los datos y la matrícula, editar el contacto, la
dirección y los datos médicos, y cambiar la contraseña.

¿Dónde está el correo y el teléfono?
- Docente, administrador, auxiliar y psicólogo: en su propia ficha.
- Alumno: la tabla `alumno` no los tiene; se usan los de su familiar
  (cada alumno tiene uno solo, en `alumno.id_familiar`).
"""
import json
import re

from app.auth import exigir_dueno_o_roles
from app.database import get_db
from app.errors import ApiError
from app.repositories import perfil_repository, usuario_repository
from app.services import academico_service
from app.security import get_password_hash, verify_password
from app.utils import EMAIL_RE, extraer_dni, texto

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from datetime import date, datetime, timedelta  # date.today(), datetime.now(), timedelta(days=7)
from app.errors import ApiError  # raise ApiError(400 | 403 | 404 | 409, "mensaje")
from app.utils import enlace, entero, fecha, fecha_hora, lista, numero, texto  # validan datos["campo"] (400 si falla)
# <<< FIN KIT DE IMPORTS

# Teléfono de contacto: 9 dígitos (celular en Perú). La app valida lo mismo.
TELEFONO_RE = re.compile(r"^[0-9]{9}$")


# --- Ayudas -------------------------------------------------------------------

# PISTA: _buscar_usuario() ← _usuario_propio(), ver_perfil()
# PISTA: errores: 404 «Usuario no encontrado»
# PISTA: usa usuario_repository.buscar_por_username()
def _buscar_usuario(username: str) -> dict:
    user = usuario_repository.buscar_por_username(username)
    if user is None:
        raise ApiError(404, "Usuario no encontrado")
    return user


# PISTA: _usuario_propio() ← _alumno_propio(), actualizar_contacto()
# PISTA: errores: 403 «No puedes editar un perfil ajeno»
def _usuario_propio(usuario: dict, username: str) -> dict:
    """Usuario de la URL, que además debe ser el mismo que inició sesión."""
    user = _buscar_usuario(username)
    if user["id_usuario"] != usuario["id"]:
        raise ApiError(403, "No puedes editar un perfil ajeno")
    return user


# PISTA: _alumno_propio() ← actualizar_direccion(), actualizar_medicos()
# PISTA: errores: 404 «Datos de alumno no encontrados»
# PISTA: usa perfil_repository.alumno_por_usuario()
def _alumno_propio(usuario: dict, username: str) -> dict:
    user = _usuario_propio(usuario, username)
    alumno = perfil_repository.alumno_por_usuario(user["id_usuario"])
    if alumno is None:
        raise ApiError(404, "Datos de alumno no encontrados")
    return alumno


# --- Ver perfil ---------------------------------------------------------------

# PISTA: ver_perfil() ← GET /perfil/mi-perfil/<username> · se ve en la app: MiConductaView.jsx, PerfilView.jsx
# PISTA: errores: 404 «Datos de {user['rol'].lower()} no encontrados»
# PISTA: usa perfil_repository.ficha(), perfil_repository.familiar_por_id()
def ver_perfil(usuario: dict, username: str) -> dict:
    user = _buscar_usuario(username)
    exigir_dueno_o_roles(usuario, user["id_usuario"], "ADMIN")   # dueño o ADMIN

    ficha = perfil_repository.ficha(user["rol"], user["id_usuario"])
    if ficha is None:
        raise ApiError(404, f"Datos de {user['rol'].lower()} no encontrados")

    # Docente, admin, auxiliar o psicólogo: todas las columnas de su ficha.
    if user["rol"] != "ALUMNO":
        if isinstance(ficha.get("permisos"), str):            # admin: texto JSON → lista
            ficha["permisos"] = json.loads(ficha["permisos"])
        return {"rol": user["rol"], "datos": ficha}

    # Alumno: los datos que la app necesita, más el contacto de su familiar.
    familiar = None
    if ficha["id_familiar"] is not None:
        familiar = perfil_repository.familiar_por_id(ficha["id_familiar"])
    datos = {
        "id_alumno": ficha["id_alumno"],
        "id_usuario": ficha["id_usuario"],
        "dni": ficha["dni"],
        "nombres": ficha["nombres"],
        "apellidos": ficha["apellidos"],
        "fecha_nacimiento": ficha["fecha_nacimiento"],
        "genero": ficha["genero"],
        "direccion": ficha["direccion"],
        "enfermedad": ficha["enfermedad"],
        "talla_polo": ficha["talla_polo"],
        "colegio_procedencia": ficha["colegio_procedencia"],
        "estado_ingreso": ficha["estado_ingreso"],
        "telefono": familiar["telefono"] if familiar else None,
        "email": familiar["email"] if familiar else None,
    }
    return {"rol": user["rol"], "datos": datos, "familiar": familiar}


# PISTA: ver_matricula() ← GET /perfil/mi-matricula · se ve en la app: PerfilView.jsx
# PISTA: errores: 404 «Datos de alumno no encontrados» · 404 «No estás matriculado en el año
#     {anio['id_anio_escolar']}»
# PISTA: usa perfil_repository.alumno_por_usuario(), perfil_repository.matricula_detalle()
def ver_matricula(usuario: dict) -> dict:
    """Estado de la matrícula del alumno en el año activo (sin información económica)."""
    alumno = perfil_repository.alumno_por_usuario(usuario["id"])
    if alumno is None:
        raise ApiError(404, "Datos de alumno no encontrados")
    anio = academico_service.anio_activo()
    matricula = perfil_repository.matricula_detalle(alumno["id_alumno"], anio["id_anio_escolar"])
    if matricula is None:
        raise ApiError(404, f"No estás matriculado en el año {anio['id_anio_escolar']}")
    return matricula


# --- Editar ---------------------------------------------------------------------

# PISTA: _valor_final() ← actualizar_contacto()
def _valor_final(enviado, registro_actual, campo: str):
    """Valor a guardar: si se envió el campo, ese ("" = borrar el dato);
    si no se envió, se conserva el valor que ya tenía."""
    if enviado is not None:
        return enviado or None
    if registro_actual is None:
        return None
    return registro_actual[campo]


# PISTA: actualizar_contacto() ← PATCH /perfil/contacto/<username> · se ve en la app: EditarPerfilView.jsx
# PISTA: valida: telefono (texto minimo=0, maximo=9, requerido=False); email (texto minimo=0, maximo=100,
#     requerido=False)
# PISTA: errores: 400 «El teléfono debe tener 9 dígitos (solo números)» · 400 «El correo no tiene un formato
#     válido» · 404 «La cuenta no tiene una ficha asociada»
# PISTA: usa perfil_repository.ficha(), perfil_repository.familiar_por_id(),
#     perfil_repository.actualizar_contacto(), perfil_repository.actualizar_contacto_familiar(),
#     perfil_repository.crear_familiar(), perfil_repository.asignar_familiar() · guarda en la BD (commit)
def actualizar_contacto(usuario: dict, username: str, datos: dict) -> dict:
    user = _usuario_propio(usuario, username)

    # Los dos campos son opcionales: se cambia solo lo que se envíe.
    telefono = texto(datos, "telefono", minimo=0, maximo=9, requerido=False)
    email = texto(datos, "email", minimo=0, maximo=100, requerido=False)
    if telefono and not TELEFONO_RE.match(telefono):
        raise ApiError(400, "El teléfono debe tener 9 dígitos (solo números)")
    if email and not EMAIL_RE.match(email):
        raise ApiError(400, "El correo no tiene un formato válido")

    ficha = perfil_repository.ficha(user["rol"], user["id_usuario"])
    if ficha is None:
        raise ApiError(404, "La cuenta no tiene una ficha asociada")

    # ¿Dónde se guarda? En el familiar si es alumno; en la ficha si no.
    familiar = None
    if user["rol"] == "ALUMNO" and ficha["id_familiar"] is not None:
        familiar = perfil_repository.familiar_por_id(ficha["id_familiar"])
    actual = familiar if user["rol"] == "ALUMNO" else ficha

    nuevo_telefono = _valor_final(telefono, actual, "telefono")
    nuevo_email = _valor_final(email, actual, "email")

    # PISTA: desde aquí se escribe en la BD: commit() guarda todo; si algo falla, rollback() lo deshace.
    db = get_db()
    try:
        if user["rol"] != "ALUMNO":
            perfil_repository.actualizar_contacto(user["rol"], user["id_usuario"],
                                                  nuevo_telefono, nuevo_email)
        elif familiar is not None:
            perfil_repository.actualizar_contacto_familiar(familiar["id_familiar"],
                                                           nuevo_telefono, nuevo_email)
        else:
            # Alumno sin familiar: DOS cambios relacionados (crear el familiar y
            # enlazarlo al alumno). Si el segundo falla, el ROLLBACK deshace el primero.
            id_familiar = perfil_repository.crear_familiar(nuevo_telefono, nuevo_email)
            perfil_repository.asignar_familiar(ficha["id_alumno"], id_familiar)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return {"message": "Datos de contacto actualizados con éxito",
            "datos": {"telefono": nuevo_telefono, "email": nuevo_email}}


# PISTA: actualizar_direccion() ← PATCH /perfil/alumno/<username>/direccion · se ve en la app:
#     EditarPerfilView.jsx
# PISTA: valida: direccion (texto minimo=3, maximo=300)
# PISTA: usa perfil_repository.actualizar_direccion() · guarda en la BD (commit)
def actualizar_direccion(usuario: dict, username: str, datos: dict) -> dict:
    alumno = _alumno_propio(usuario, username)
    direccion = texto(datos, "direccion", minimo=3, maximo=300)

    # PISTA: desde aquí se escribe en la BD: commit() guarda todo; si algo falla, rollback() lo deshace.
    db = get_db()
    try:
        perfil_repository.actualizar_direccion(alumno["id_alumno"], direccion)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"message": "Dirección actualizada con éxito", "direccion": direccion}


# PISTA: actualizar_medicos() ← PATCH /perfil/alumno/<username>/medicos · se ve en la app: EditarPerfilView.jsx
# PISTA: valida: enfermedad (texto minimo=0, maximo=150, requerido=False)
# PISTA: usa perfil_repository.actualizar_enfermedad() · guarda en la BD (commit)
def actualizar_medicos(usuario: dict, username: str, datos: dict) -> dict:
    alumno = _alumno_propio(usuario, username)
    enfermedad = texto(datos, "enfermedad", minimo=0, maximo=150, requerido=False) or None

    # PISTA: desde aquí se escribe en la BD: commit() guarda todo; si algo falla, rollback() lo deshace.
    db = get_db()
    try:
        perfil_repository.actualizar_enfermedad(alumno["id_alumno"], enfermedad)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"message": "Datos médicos actualizados", "enfermedad": enfermedad}


# PISTA: cambiar_password() ← POST /perfil/auth/change-password · se ve en la app: SesionContext.jsx,
#     CambiarPasswordView.jsx
# PISTA: valida: current_password (texto minimo=1, maximo=200, strip=False); new_password (texto minimo=8,
#     maximo=200, strip=False)
# PISTA: errores: 404 «Usuario no encontrado» · 400 «La contraseña actual es incorrecta» · 400 «La nueva
#     contraseña no puede ser tu DNI. Elige una distinta.» · 400 «La nueva contraseña debe ser distinta de la
#     actual»
# PISTA: usa usuario_repository.buscar_por_id(), usuario_repository.cambiar_password() · guarda en la BD (commit)
def cambiar_password(usuario: dict, datos: dict) -> dict:
    actual = texto(datos, "current_password", minimo=1, maximo=200, strip=False)
    nueva = texto(datos, "new_password", minimo=8, maximo=200, strip=False)

    # Se cambia la clave del usuario que inició sesión (el del token).
    user = usuario_repository.buscar_por_id(usuario["id"])
    if user is None:
        raise ApiError(404, "Usuario no encontrado")

    # Reglas de negocio
    if not verify_password(actual, user["password_hash"]):
        raise ApiError(400, "La contraseña actual es incorrecta")
    if nueva.strip() == extraer_dni(user["username"]):
        raise ApiError(400, "La nueva contraseña no puede ser tu DNI. Elige una distinta.")
    if verify_password(nueva, user["password_hash"]):
        raise ApiError(400, "La nueva contraseña debe ser distinta de la actual")

    # PISTA: desde aquí se escribe en la BD: commit() guarda todo; si algo falla, rollback() lo deshace.
    db = get_db()
    try:
        # Guarda el hash (nunca la clave) y apaga la marca de primer ingreso.
        usuario_repository.cambiar_password(user["id_usuario"], get_password_hash(nueva))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"message": "Contraseña actualizada con éxito"}
