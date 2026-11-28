# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Académico (año y secciones)   ·   Capa: SERVICE · reglas del negocio: valida los datos, lanza los
#     errores (400/403/404/409) y guarda
# Cadena: routes → [academico_service.py] → academico_repository.py → MySQL
#
# Funciones (← quién la llama):
#   anio_activo()  ← asistencia_service.registrar_lote(), conducta_service.estado_conducta(),
#       cursos_service.matricula_actual(), cursos_service.mis_cursos() (+9 más)
#   ver_anio_activo()  ← GET /academico/anio-activo
#   grados()  ← GET /academico/grados
#   secciones()  ← GET /academico/secciones
#   cursos()  ← GET /academico/cursos
#
# Para modificar:
#   • Regla nueva → dentro de la función: if <condición>: raise ApiError(400|403|404|409, "mensaje").
#   • Validar un campo del JSON → texto()/entero()/numero()/fecha()/fecha_hora()/enlace()/lista() de app/utils.py
#     (ej.: texto(datos, "campo", minimo=1, maximo=100, requerido=False)). Cambia minimo/maximo para la regla.
#   • Campo nuevo → léelo aquí y pásalo como parámetro a la función del repository (y agrega la columna).
#   • Guardar: db = get_db(); try: ...; db.commit()  except: db.rollback(); raise.
#   • El texto de cada error es lo que la app muestra al usuario (en un Aviso rojo).
# <<< FIN GUÍA
"""Reglas del catálogo académico (solo lectura)."""
from app.errors import ApiError
from app.repositories import academico_repository

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from datetime import date, datetime, timedelta  # date.today(), datetime.now(), timedelta(days=7)
from app.errors import ApiError  # raise ApiError(400 | 403 | 404 | 409, "mensaje")
from app.utils import enlace, entero, fecha, fecha_hora, lista, numero, texto  # validan datos["campo"] (400 si falla)
# <<< FIN KIT DE IMPORTS


# PISTA: anio_activo() ← asistencia_service.registrar_lote(), conducta_service.estado_conducta(),
#     cursos_service.matricula_actual(), cursos_service.mis_cursos(), horario_service.mi_horario() (+8 más)
# PISTA: errores: 404 «No hay un año escolar activo»
# PISTA: usa academico_repository.anio_activo()
def anio_activo() -> dict:
    """Año escolar en curso, o error 404 si no hay ninguno activo.
    Lo usan también otros services (cursos, asistencia, conducta, horario)."""
    anio = academico_repository.anio_activo()
    if anio is None:
        raise ApiError(404, "No hay un año escolar activo")
    return anio


# PISTA: ver_anio_activo() ← GET /academico/anio-activo · se ve en la app: useNotasCursoViewModel.js,
#     NotasCursoView.jsx, MisNotasView.jsx, PublicarView.jsx
# PISTA: usa academico_repository.bimestres()
def ver_anio_activo() -> dict:
    anio = anio_activo()
    anio["bimestres"] = academico_repository.bimestres(anio["id_anio_escolar"])
    return anio


# PISTA: grados() ← GET /academico/grados
# PISTA: usa academico_repository.grados_con_nivel()
def grados() -> list:
    """Niveles con la lista de sus grados: [{"nivel": "Primaria", "grados": [...]}, ...]"""
    niveles = []
    for fila in academico_repository.grados_con_nivel():
        # Las filas vienen ordenadas por nivel: si cambia el nivel, se abre uno nuevo.
        if not niveles or niveles[-1]["id_nivel"] != fila["id_nivel"]:
            niveles.append({"id_nivel": fila["id_nivel"], "nivel": fila["nivel"], "grados": []})
        niveles[-1]["grados"].append({"id_grado": fila["id_grado"], "nombre": fila["nombre"]})
    return niveles


# PISTA: secciones() ← GET /academico/secciones · se ve en la app: useRegistroAsistenciaViewModel.js,
#     RegistrarAsistenciaView.jsx, ConductaView.jsx, ReporteAsistenciaView.jsx
# PISTA: usa academico_repository.secciones()
def secciones(id_grado=None) -> list:
    anio = anio_activo()
    return academico_repository.secciones(anio["id_anio_escolar"], id_grado)


# PISTA: cursos() ← GET /academico/cursos
# PISTA: usa academico_repository.cursos()
def cursos() -> list:
    return academico_repository.cursos()
