# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Modo sin conexión   ·   Capa: SERVICE · reglas del negocio: valida los datos, lanza los errores
#     (400/403/404/409) y guarda
# Cadena: routes → [offline_service.py] → operacion_repository.py → MySQL
#
# Funciones (← quién la llama):
#   validar_id()  ← app/offline.py, consultar()
#   respuesta_previa()  ← app/offline.py
#   registrar()  ← app/offline.py
#   consultar()  ← GET /offline/operaciones/<id_operacion>
#
# Para modificar:
#   • Regla nueva → dentro de la función: if <condición>: raise ApiError(400|403|404|409, "mensaje").
#   • Validar un campo del JSON → texto()/entero()/numero()/fecha()/fecha_hora()/enlace()/lista() de app/utils.py
#     (ej.: texto(datos, "campo", minimo=1, maximo=100, requerido=False)). Cambia minimo/maximo para la regla.
#   • Campo nuevo → léelo aquí y pásalo como parámetro a la función del repository (y agrega la columna).
#   • Guardar: db = get_db(); try: ...; db.commit()  except: db.rollback(); raise.
#   • El texto de cada error es lo que la app muestra al usuario (en un Aviso rojo).
# <<< FIN GUÍA
"""Reglas de las operaciones hechas sin conexión (idempotencia).

Problema: sin internet, la app guarda la operación (entregar una tarea, enviar un
mensaje...) y la envía cuando vuelve la conexión. Si la red se corta justo después
de que el servidor la guardó, el celular no recibe la respuesta y la REINTENTA:
sin control, la tarea se entregaría dos veces o el mensaje saldría repetido.

Solución: la app manda en cada operación un id único (cabecera X-Id-Operacion).
La primera vez se ejecuta y se guarda su respuesta; si llega otra vez el mismo id,
se devuelve la respuesta guardada SIN volver a ejecutarla. El decorador que lo
hace está en app/offline.py.
"""
import re

from app.database import ErrorIntegridad, get_db
from app.errors import ApiError
from app.repositories import operacion_repository

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from datetime import date, datetime, timedelta  # date.today(), datetime.now(), timedelta(days=7)
from app.errors import ApiError  # raise ApiError(400 | 403 | 404 | 409, "mensaje")
from app.utils import enlace, entero, fecha, fecha_hora, lista, numero, texto  # validan datos["campo"] (400 si falla)
# <<< FIN KIT DE IMPORTS

# Letras, números, guion y guion bajo; de 8 a 64 caracteres (ej. un UUID).
FORMATO_ID = re.compile(r"^[A-Za-z0-9_-]{8,64}$")


# PISTA: validar_id() ← app/offline.py, consultar()
# PISTA: errores: 400 «X-Id-Operacion debe tener de 8 a 64 letras, números, '-' o '_'»
def validar_id(id_operacion: str) -> str:
    if not FORMATO_ID.match(id_operacion):
        raise ApiError(400, "X-Id-Operacion debe tener de 8 a 64 letras, números, '-' o '_'")
    return id_operacion


# PISTA: respuesta_previa() ← app/offline.py
# PISTA: errores: 409 «Ese id de operación ya fue usado por otro usuario»
# PISTA: usa operacion_repository.buscar()
def respuesta_previa(usuario: dict, id_operacion: str):
    """La operación ya procesada con ese id, o None si es nueva.
    409 si ese id lo usó otro usuario (los ids deben ser únicos)."""
    previa = operacion_repository.buscar(id_operacion)
    if previa is not None and previa["id_usuario"] != usuario["id"]:
        raise ApiError(409, "Ese id de operación ya fue usado por otro usuario")
    return previa


# PISTA: registrar() ← app/offline.py
# PISTA: usa operacion_repository.guardar() · guarda en la BD (commit)
def registrar(usuario: dict, id_operacion: str, metodo: str, ruta: str, codigo: int, respuesta: str) -> None:
    """Guarda la respuesta de una operación que salió bien (en su propia transacción)."""
    # PISTA: desde aquí se escribe en la BD: commit() guarda todo; si algo falla, rollback() lo deshace.
    db = get_db()
    try:
        operacion_repository.guardar(id_operacion, usuario["id"], metodo, ruta, codigo, respuesta)
        db.commit()
    except ErrorIntegridad:
        db.rollback()      # otro reintento con el mismo id se guardó primero: no pasa nada
    except Exception:
        db.rollback()
        raise


# PISTA: consultar() ← GET /offline/operaciones/<id_operacion>
# PISTA: errores: 404 «Esa operación no se ha procesado» · 403 «Esa operación no es tuya»
# PISTA: usa operacion_repository.buscar()
def consultar(usuario: dict, id_operacion: str) -> dict:
    """¿Se procesó esta operación? Para que la app sepa si debe reenviarla."""
    previa = operacion_repository.buscar(validar_id(id_operacion))
    if previa is None:
        raise ApiError(404, "Esa operación no se ha procesado")
    if previa["id_usuario"] != usuario["id"]:
        raise ApiError(403, "Esa operación no es tuya")
    return {"id_operacion": previa["id_operacion"], "metodo": previa["metodo"], "ruta": previa["ruta"],
            "codigo": previa["codigo"], "fecha": previa["fecha"]}
