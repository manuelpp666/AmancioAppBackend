# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Aula virtual · Cursos   ·   Capa: SERVICE · reglas del negocio: valida los datos, lanza los errores
#     (400/403/404/409) y guarda
# Cadena: routes → [cursos_service.py] → cursos_repository.py, perfil_repository.py → MySQL
#
# Funciones (← quién la llama):
#   buscar_carga()  ← clase_service.listar(), clase_service.crear(), clase_service.editar(),
#       clase_service.eliminar() (+15 más)
#   matricula_actual()  ← asistencia_service.mi_asistencia(), horario_service.mi_horario(),
#       inicio_service._panel_alumno(), mensaje_service.contactos() (+2 más)
#   _es_el_docente()  ← exigir_ver_curso(), exigir_docente_del_curso()
#   _es_alumno_del_curso()  ← exigir_ver_curso()
#   exigir_ver_curso()  ← clase_service.listar(), material_service.listar(), tarea_service.listar(),
#       tarea_service.obtener() (+1 más)
#   exigir_docente_del_curso()  ← clase_service.crear(), clase_service.editar(), clase_service.eliminar(),
#       material_service.publicar() (+10 más)
#   mis_cursos()  ← GET /cursos/mis-cursos
#   alumnos_del_curso()  ← GET /cursos/<int:id_carga>/alumnos
#
# Para modificar:
#   • Regla nueva → dentro de la función: if <condición>: raise ApiError(400|403|404|409, "mensaje").
#   • Validar un campo del JSON → texto()/entero()/numero()/fecha()/fecha_hora()/enlace()/lista() de app/utils.py
#     (ej.: texto(datos, "campo", minimo=1, maximo=100, requerido=False)). Cambia minimo/maximo para la regla.
#   • Campo nuevo → léelo aquí y pásalo como parámetro a la función del repository (y agrega la columna).
#   • Guardar: db = get_db(); try: ...; db.commit()  except: db.rollback(); raise.
#   • El texto de cada error es lo que la app muestra al usuario (en un Aviso rojo).
# <<< FIN GUÍA
"""Reglas de los cursos y de quién puede verlos o editarlos.

Un "curso" de la app es una carga académica: un curso dictado por un docente
en una sección durante un año (ej. Matemática · 3ro A · 2026 · Carlos).

¿Quién puede VER un curso?     su docente, los alumnos de esa sección y el ADMIN.
¿Quién puede EDITAR un curso?  (publicar material, clases...) solo su docente.

Estas reglas las usan también los services de material y de clases virtuales.
"""
from app.errors import ApiError
from app.repositories import cursos_repository, perfil_repository
from app.services import academico_service

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from datetime import date, datetime, timedelta  # date.today(), datetime.now(), timedelta(days=7)
from app.errors import ApiError  # raise ApiError(400 | 403 | 404 | 409, "mensaje")
from app.utils import enlace, entero, fecha, fecha_hora, lista, numero, texto  # validan datos["campo"] (400 si falla)
# <<< FIN KIT DE IMPORTS


# PISTA: buscar_carga() ← clase_service.listar(), clase_service.crear(), clase_service.editar(),
#     clase_service.eliminar(), material_service.listar() (+14 más)
# PISTA: errores: 404 «Curso no encontrado»
# PISTA: usa cursos_repository.buscar_carga()
def buscar_carga(id_carga: int) -> dict:
    carga = cursos_repository.buscar_carga(id_carga)
    if carga is None:
        raise ApiError(404, "Curso no encontrado")
    return carga


# PISTA: matricula_actual() ← asistencia_service.mi_asistencia(), horario_service.mi_horario(),
#     inicio_service._panel_alumno(), mensaje_service.contactos(), nota_service._matricula_del_alumno() (+1 más)
# PISTA: usa perfil_repository.alumno_por_usuario(), cursos_repository.matricula_del_anio()
def matricula_actual(id_usuario: int):
    """Matrícula del alumno (por su cuenta) en el año activo, o None."""
    alumno = perfil_repository.alumno_por_usuario(id_usuario)
    if alumno is None:
        return None
    anio = academico_service.anio_activo()
    return cursos_repository.matricula_del_anio(alumno["id_alumno"], anio["id_anio_escolar"])


# --- Permisos -----------------------------------------------------------------

# PISTA: _es_el_docente() ← exigir_ver_curso(), exigir_docente_del_curso()
# PISTA: usa perfil_repository.docente_por_usuario()
def _es_el_docente(usuario: dict, carga: dict) -> bool:
    docente = perfil_repository.docente_por_usuario(usuario["id"])
    return docente is not None and carga["id_docente"] == docente["id_docente"]


# PISTA: _es_alumno_del_curso() ← exigir_ver_curso()
# PISTA: usa perfil_repository.alumno_por_usuario(), cursos_repository.matricula_del_anio()
def _es_alumno_del_curso(usuario: dict, carga: dict) -> bool:
    alumno = perfil_repository.alumno_por_usuario(usuario["id"])
    if alumno is None:
        return False
    matricula = cursos_repository.matricula_del_anio(alumno["id_alumno"], carga["anio"])
    return matricula is not None and matricula["id_seccion"] == carga["id_seccion"]


# PISTA: exigir_ver_curso() ← clase_service.listar(), material_service.listar(), tarea_service.listar(),
#     tarea_service.obtener(), tarea_service.entregar()
# PISTA: errores: 403 «No tienes acceso a este curso»
def exigir_ver_curso(usuario: dict, carga: dict) -> None:
    """Error 403 si el usuario no puede ver este curso."""
    if usuario["rol"] == "ADMIN":
        return
    if usuario["rol"] == "DOCENTE" and _es_el_docente(usuario, carga):
        return
    if usuario["rol"] == "ALUMNO" and _es_alumno_del_curso(usuario, carga):
        return
    raise ApiError(403, "No tienes acceso a este curso")


# PISTA: exigir_docente_del_curso() ← clase_service.crear(), clase_service.editar(), clase_service.eliminar(),
#     material_service.publicar(), material_service.editar() (+9 más)
# PISTA: errores: 403 «Solo el docente de este curso puede hacer esto»
def exigir_docente_del_curso(usuario: dict, carga: dict) -> None:
    """Error 403 si el usuario no es el docente que dicta este curso."""
    if not _es_el_docente(usuario, carga):
        raise ApiError(403, "Solo el docente de este curso puede hacer esto")


# --- Casos de uso ---------------------------------------------------------------

# PISTA: mis_cursos() ← GET /cursos/mis-cursos · se ve en la app: CursosView.jsx
# PISTA: usa cursos_repository.cursos_de_seccion(), perfil_repository.docente_por_usuario(),
#     cursos_repository.cursos_de_docente()
def mis_cursos(usuario: dict) -> list:
    """Alumno: cursos de su sección. Docente: cursos que dicta. Del año activo."""
    anio = academico_service.anio_activo()

    if usuario["rol"] == "ALUMNO":
        matricula = matricula_actual(usuario["id"])
        if matricula is None or matricula["id_seccion"] is None:
            return []   # todavía no está matriculado en una sección
        return cursos_repository.cursos_de_seccion(matricula["id_seccion"], anio["id_anio_escolar"])

    docente = perfil_repository.docente_por_usuario(usuario["id"])
    if docente is None:
        return []
    return cursos_repository.cursos_de_docente(docente["id_docente"], anio["id_anio_escolar"])


# PISTA: alumnos_del_curso() ← GET /cursos/<int:id_carga>/alumnos · se ve en la app: PestanaAlumnos.jsx
# PISTA: usa cursos_repository.alumnos_de_seccion()
def alumnos_del_curso(usuario: dict, id_carga: int) -> dict:
    carga = buscar_carga(id_carga)
    # Un docente solo ve los alumnos de SUS cursos (el ADMIN, de todos).
    if usuario["rol"] == "DOCENTE":
        exigir_docente_del_curso(usuario, carga)
    alumnos = cursos_repository.alumnos_de_seccion(carga["id_seccion"], carga["anio"])
    return {"curso": carga, "alumnos": alumnos}
