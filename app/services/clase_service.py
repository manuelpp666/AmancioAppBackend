# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Aula virtual · Clases virtuales   ·   Capa: SERVICE · reglas del negocio: valida los datos, lanza los
#     errores (400/403/404/409) y guarda
# Cadena: routes → [clase_service.py] → clase_repository.py → MySQL
#
# Funciones (← quién la llama):
#   _validar()  ← crear(), editar()
#   _buscar()  ← editar(), eliminar()
#   listar()  ← GET /clases/<int:id_carga>
#   crear()  ← POST /clases/<int:id_carga>
#   editar()  ← PUT /clases/item/<int:id_clase>
#   eliminar()  ← DELETE /clases/item/<int:id_clase>
#
# Para modificar:
#   • Regla nueva → dentro de la función: if <condición>: raise ApiError(400|403|404|409, "mensaje").
#   • Validar un campo del JSON → texto()/entero()/numero()/fecha()/fecha_hora()/enlace()/lista() de app/utils.py
#     (ej.: texto(datos, "campo", minimo=1, maximo=100, requerido=False)). Cambia minimo/maximo para la regla.
#   • Campo nuevo → léelo aquí y pásalo como parámetro a la función del repository (y agrega la columna).
#   • Guardar: db = get_db(); try: ...; db.commit()  except: db.rollback(); raise.
#   • El texto de cada error es lo que la app muestra al usuario (en un Aviso rojo).
# <<< FIN GUÍA
"""Reglas de las clases virtuales: el docente publica el enlace de una clase en
línea (Meet, Zoom...) y los alumnos del curso la consultan."""
from app.database import get_db
from app.errors import ApiError
from app.repositories import clase_repository
from app.services import cursos_service, notificacion_service
from app.utils import enlace, fecha_hora, texto

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from datetime import date, datetime, timedelta  # date.today(), datetime.now(), timedelta(days=7)
from app.errors import ApiError  # raise ApiError(400 | 403 | 404 | 409, "mensaje")
from app.utils import enlace, entero, fecha, fecha_hora, lista, numero, texto  # validan datos["campo"] (400 si falla)
# <<< FIN KIT DE IMPORTS


# PISTA: _validar() ← crear(), editar()
# PISTA: valida: tema (texto minimo=0, maximo=150, requerido=False); fecha (fecha_hora); enlace (enlace
#     requerido=True)
def _validar(datos: dict) -> dict:
    """fecha (AAAA-MM-DDTHH:MM) y enlace son obligatorios; tema es opcional."""
    return {
        "tema": texto(datos, "tema", minimo=0, maximo=150, requerido=False) or None,
        "fecha": fecha_hora(datos, "fecha"),
        "enlace": enlace(datos, "enlace", requerido=True),
    }


# PISTA: _buscar() ← editar(), eliminar()
# PISTA: errores: 404 «Clase no encontrada»
# PISTA: usa clase_repository.buscar()
def _buscar(id_clase: int) -> dict:
    clase = clase_repository.buscar(id_clase)
    if clase is None:
        raise ApiError(404, "Clase no encontrada")
    return clase


# PISTA: listar() ← GET /clases/<int:id_carga> · se ve en la app: PestanaClases.jsx
# PISTA: usa clase_repository.listar()
def listar(usuario: dict, id_carga: int) -> dict:
    carga = cursos_service.buscar_carga(id_carga)
    cursos_service.exigir_ver_curso(usuario, carga)
    return {"curso": carga, "clases": clase_repository.listar(id_carga)}


# PISTA: crear() ← POST /clases/<int:id_carga> · se ve en la app: PublicarView.jsx
# PISTA: usa clase_repository.crear(), clase_repository.buscar() · guarda en la BD (commit) · envía notificación
def crear(usuario: dict, id_carga: int, datos: dict) -> dict:
    carga = cursos_service.buscar_carga(id_carga)
    cursos_service.exigir_docente_del_curso(usuario, carga)
    c = _validar(datos)

    # PISTA: desde aquí se escribe en la BD: commit() guarda todo; si algo falla, rollback() lo deshace.
    db = get_db()
    try:
        id_clase = clase_repository.crear(id_carga, c["tema"], c["fecha"], c["enlace"])
        notificacion_service.notificar_seccion(
            carga, "CLASE", f"Clase virtual de {carga['curso']}",
            f"{c['tema'] or 'Clase en línea'} · {c['fecha']:%d/%m a las %H:%M}", id_clase)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"message": "Clase publicada", "clase": clase_repository.buscar(id_clase)}


# PISTA: editar() ← PUT /clases/item/<int:id_clase> · se ve en la app: PublicarView.jsx
# PISTA: usa clase_repository.actualizar(), clase_repository.buscar() · guarda en la BD (commit)
def editar(usuario: dict, id_clase: int, datos: dict) -> dict:
    clase = _buscar(id_clase)
    cursos_service.exigir_docente_del_curso(usuario, cursos_service.buscar_carga(clase["id_carga_academica"]))
    c = _validar(datos)

    # PISTA: desde aquí se escribe en la BD: commit() guarda todo; si algo falla, rollback() lo deshace.
    db = get_db()
    try:
        clase_repository.actualizar(id_clase, c["tema"], c["fecha"], c["enlace"])
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"message": "Clase actualizada", "clase": clase_repository.buscar(id_clase)}


# PISTA: eliminar() ← DELETE /clases/item/<int:id_clase> · se ve en la app: PestanaClases.jsx
# PISTA: usa clase_repository.eliminar() · guarda en la BD (commit)
def eliminar(usuario: dict, id_clase: int) -> dict:
    clase = _buscar(id_clase)
    cursos_service.exigir_docente_del_curso(usuario, cursos_service.buscar_carga(clase["id_carga_academica"]))

    # PISTA: desde aquí se escribe en la BD: commit() guarda todo; si algo falla, rollback() lo deshace.
    db = get_db()
    try:
        clase_repository.eliminar(id_clase)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"message": "Clase eliminada"}
