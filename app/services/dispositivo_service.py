# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Notificaciones push   ·   Capa: SERVICE · reglas del negocio: valida los datos, lanza los errores
#     (400/403/404/409) y guarda
# Cadena: routes → [dispositivo_service.py] → dispositivo_repository.py → MySQL
#
# Funciones (← quién la llama):
#   registrar()  ← POST /dispositivos/token
#   eliminar()  ← DELETE /dispositivos/token
#
# Para modificar:
#   • Regla nueva → dentro de la función: if <condición>: raise ApiError(400|403|404|409, "mensaje").
#   • Validar un campo del JSON → texto()/entero()/numero()/fecha()/fecha_hora()/enlace()/lista() de app/utils.py
#     (ej.: texto(datos, "campo", minimo=1, maximo=100, requerido=False)). Cambia minimo/maximo para la regla.
#   • Campo nuevo → léelo aquí y pásalo como parámetro a la función del repository (y agrega la columna).
#   • Guardar: db = get_db(); try: ...; db.commit()  except: db.rollback(); raise.
#   • El texto de cada error es lo que la app muestra al usuario (en un Aviso rojo).
# <<< FIN GUÍA
"""Reglas del token de notificaciones push de cada celular."""
from app.database import get_db
from app.errors import ApiError
from app.repositories import dispositivo_repository
from app.utils import texto

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from datetime import date, datetime, timedelta  # date.today(), datetime.now(), timedelta(days=7)
from app.errors import ApiError  # raise ApiError(400 | 403 | 404 | 409, "mensaje")
from app.utils import enlace, entero, fecha, fecha_hora, lista, numero, texto  # validan datos["campo"] (400 si falla)
# <<< FIN KIT DE IMPORTS

PLATAFORMAS = ("android", "ios")


# PISTA: registrar() ← POST /dispositivos/token · se ve en la app: SesionContext.jsx
# PISTA: valida: token (texto minimo=10, maximo=255); plataforma (texto minimo=3, maximo=20)
# PISTA: errores: 400 «La plataforma debe ser 'android' o 'ios'»
# PISTA: usa dispositivo_repository.buscar_por_token(), dispositivo_repository.crear(),
#     dispositivo_repository.reasignar() · guarda en la BD (commit)
def registrar(usuario: dict, datos: dict) -> tuple[dict, int]:
    """Guarda el token. Devuelve (respuesta, código): 201 si es nuevo, 200 si ya existía."""
    token = texto(datos, "token", minimo=10, maximo=255)
    plataforma = texto(datos, "plataforma", minimo=3, maximo=20).lower()
    if plataforma not in PLATAFORMAS:
        raise ApiError(400, "La plataforma debe ser 'android' o 'ios'")

    existente = dispositivo_repository.buscar_por_token(token)

    # PISTA: desde aquí se escribe en la BD: commit() guarda todo; si algo falla, rollback() lo deshace.
    db = get_db()
    try:
        if existente is None:
            dispositivo_repository.crear(usuario["id"], token, plataforma)
            codigo = 201
        else:
            # Celular ya conocido: pasa al usuario actual (puede que antes lo
            # usara otra persona) y se vuelve a activar.
            dispositivo_repository.reasignar(existente["id_dispositivo"], usuario["id"], plataforma)
            codigo = 200
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"message": "Token registrado"}, codigo


# PISTA: eliminar() ← DELETE /dispositivos/token · se ve en la app: MenuMas.jsx, SesionContext.jsx,
#     CambiarPasswordView.jsx, PerfilView.jsx
# PISTA: valida: token (texto minimo=10, maximo=255)
# PISTA: errores: 404 «Ese token no está registrado para tu cuenta»
# PISTA: usa dispositivo_repository.desactivar() · guarda en la BD (commit)
def eliminar(usuario: dict, datos: dict) -> dict:
    token = texto(datos, "token", minimo=10, maximo=255)

    # PISTA: desde aquí se escribe en la BD: commit() guarda todo; si algo falla, rollback() lo deshace.
    db = get_db()
    try:
        # Solo se desactiva si el token es del usuario (el WHERE lo comprueba).
        filas = dispositivo_repository.desactivar(token, usuario["id"])
        db.commit()
    except Exception:
        db.rollback()
        raise
    if filas == 0:
        raise ApiError(404, "Ese token no está registrado para tu cuenta")
    return {"message": "Token desasociado"}
