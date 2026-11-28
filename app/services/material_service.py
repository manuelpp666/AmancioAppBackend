# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Aula virtual · Materiales   ·   Capa: SERVICE · reglas del negocio: valida los datos, lanza los errores
#     (400/403/404/409) y guarda
# Cadena: routes → [material_service.py] → material_repository.py → MySQL
#
# Funciones (← quién la llama):
#   _validar()  ← publicar(), editar()
#   _buscar()  ← editar(), eliminar()
#   listar()  ← GET /material/<int:id_carga>
#   publicar()  ← POST /material/<int:id_carga>
#   editar()  ← PUT /material/item/<int:id_material>
#   eliminar()  ← DELETE /material/item/<int:id_material>
#
# Para modificar:
#   • Regla nueva → dentro de la función: if <condición>: raise ApiError(400|403|404|409, "mensaje").
#   • Validar un campo del JSON → texto()/entero()/numero()/fecha()/fecha_hora()/enlace()/lista() de app/utils.py
#     (ej.: texto(datos, "campo", minimo=1, maximo=100, requerido=False)). Cambia minimo/maximo para la regla.
#   • Campo nuevo → léelo aquí y pásalo como parámetro a la función del repository (y agrega la columna).
#   • Guardar: db = get_db(); try: ...; db.commit()  except: db.rollback(); raise.
#   • El texto de cada error es lo que la app muestra al usuario (en un Aviso rojo).
# <<< FIN GUÍA
"""Reglas del material de clase: el docente publica, los alumnos consultan."""
from app.database import get_db
from app.errors import ApiError
from app.repositories import material_repository
from app.services import cursos_service
from app.utils import enlace, entero, texto

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from datetime import date, datetime, timedelta  # date.today(), datetime.now(), timedelta(days=7)
from app.errors import ApiError  # raise ApiError(400 | 403 | 404 | 409, "mensaje")
from app.utils import enlace, entero, fecha, fecha_hora, lista, numero, texto  # validan datos["campo"] (400 si falla)
# <<< FIN KIT DE IMPORTS


# PISTA: _validar() ← publicar(), editar()
# PISTA: valida: titulo (texto minimo=3, maximo=150); bimestre (entero minimo=1, maximo=4); descripcion (texto
#     minimo=0, maximo=2000, requerido=False); archivo_url (enlace maximo=255)
def _validar(datos: dict) -> dict:
    """Valida el JSON de un material. titulo y bimestre son obligatorios."""
    return {
        "titulo": texto(datos, "titulo", minimo=3, maximo=150),
        "bimestre": entero(datos, "bimestre", minimo=1, maximo=4),
        "descripcion": texto(datos, "descripcion", minimo=0, maximo=2000, requerido=False) or None,
        "archivo_url": enlace(datos, "archivo_url", maximo=255),
    }


# PISTA: _buscar() ← editar(), eliminar()
# PISTA: errores: 404 «Material no encontrado»
# PISTA: usa material_repository.buscar()
def _buscar(id_material: int) -> dict:
    material = material_repository.buscar(id_material)
    if material is None:
        raise ApiError(404, "Material no encontrado")
    return material


# PISTA: listar() ← GET /material/<int:id_carga> · se ve en la app: PestanaMateriales.jsx
# PISTA: usa material_repository.listar()
def listar(usuario: dict, id_carga: int, bimestre=None) -> dict:
    carga = cursos_service.buscar_carga(id_carga)
    cursos_service.exigir_ver_curso(usuario, carga)
    return {"curso": carga, "materiales": material_repository.listar(id_carga, bimestre)}


# PISTA: publicar() ← POST /material/<int:id_carga> · se ve en la app: PublicarView.jsx
# PISTA: usa material_repository.crear(), material_repository.buscar() · guarda en la BD (commit)
def publicar(usuario: dict, id_carga: int, datos: dict) -> dict:
    carga = cursos_service.buscar_carga(id_carga)
    cursos_service.exigir_docente_del_curso(usuario, carga)
    m = _validar(datos)

    # PISTA: desde aquí se escribe en la BD: commit() guarda todo; si algo falla, rollback() lo deshace.
    db = get_db()
    try:
        id_material = material_repository.crear(id_carga, m["titulo"], m["bimestre"],
                                                 m["descripcion"], m["archivo_url"])
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"message": "Material publicado", "material": material_repository.buscar(id_material)}


# PISTA: editar() ← PUT /material/item/<int:id_material> · se ve en la app: PublicarView.jsx
# PISTA: usa material_repository.actualizar(), material_repository.buscar() · guarda en la BD (commit)
def editar(usuario: dict, id_material: int, datos: dict) -> dict:
    """PUT reemplaza el material completo: los campos opcionales que no se envíen quedan vacíos."""
    material = _buscar(id_material)
    cursos_service.exigir_docente_del_curso(usuario, cursos_service.buscar_carga(material["id_carga_academica"]))
    m = _validar(datos)

    # PISTA: desde aquí se escribe en la BD: commit() guarda todo; si algo falla, rollback() lo deshace.
    db = get_db()
    try:
        material_repository.actualizar(id_material, m["titulo"], m["bimestre"],
                                       m["descripcion"], m["archivo_url"])
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"message": "Material actualizado", "material": material_repository.buscar(id_material)}


# PISTA: eliminar() ← DELETE /material/item/<int:id_material> · se ve en la app: PestanaMateriales.jsx
# PISTA: usa material_repository.eliminar() · guarda en la BD (commit)
def eliminar(usuario: dict, id_material: int) -> dict:
    material = _buscar(id_material)
    cursos_service.exigir_docente_del_curso(usuario, cursos_service.buscar_carga(material["id_carga_academica"]))

    # PISTA: desde aquí se escribe en la BD: commit() guarda todo; si algo falla, rollback() lo deshace.
    db = get_db()
    try:
        material_repository.eliminar(id_material)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"message": "Material eliminado"}
