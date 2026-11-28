# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Asistencia   ·   Capa: SERVICE · reglas del negocio: valida los datos, lanza los errores
#     (400/403/404/409) y guarda
# Cadena: routes → [asistencia_service.py] → academico_repository.py, asistencia_repository.py,
#     cursos_repository.py → MySQL
#
# Funciones (← quién la llama):
#   _resumen()  ← mi_asistencia()
#   _estado_original()  ← registrar_lote()
#   registrar_lote()  ← POST /asistencia/lote
#   de_seccion()  ← GET /asistencia/seccion/<int:id_seccion>
#   mi_asistencia()  ← GET /asistencia/mia, inicio_service._panel_alumno()
#   resumen_de_seccion()  ← GET /asistencia/seccion/<int:id_seccion>/resumen
#
# Para modificar:
#   • Regla nueva → dentro de la función: if <condición>: raise ApiError(400|403|404|409, "mensaje").
#   • Validar un campo del JSON → texto()/entero()/numero()/fecha()/fecha_hora()/enlace()/lista() de app/utils.py
#     (ej.: texto(datos, "campo", minimo=1, maximo=100, requerido=False)). Cambia minimo/maximo para la regla.
#   • Campo nuevo → léelo aquí y pásalo como parámetro a la función del repository (y agrega la columna).
#   • Guardar: db = get_db(); try: ...; db.commit()  except: db.rollback(); raise.
#   • El texto de cada error es lo que la app muestra al usuario (en un Aviso rojo).
# <<< FIN GUÍA
"""Reglas de la asistencia.

El auxiliar registra la asistencia de TODA una sección en una sola operación
(POST /asistencia/lote). Es una TRANSACCIÓN: se guardan todos los alumnos o
ninguno. Si algo falla a mitad de camino, el ROLLBACK deshace lo que ya se
había escrito y la base queda como estaba.

estado: P = presente, T = tardanza, F = falta, J = justificada.

JUSTIFICAR sin perder lo que pasó: cuando el alumno justifica una tardanza o una
falta, se registra J y se guarda en `estado_original` lo que tenía antes (T o F).
Así la app muestra los dos: "Tardanza" + "Justificada".
    {"id_alumno": 3, "estado": "J", "estado_original": "T"}
Si llega J sin estado_original, se usa lo que ya estaba registrado ese día (T o F);
si no había nada, se toma como falta (F).
"""
from datetime import date

from app.database import get_db
from app.errors import ApiError
from app.repositories import academico_repository, asistencia_repository, cursos_repository
from app.services import academico_service, cursos_service
from app.utils import entero, fecha, lista, texto

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from datetime import date, datetime, timedelta  # date.today(), datetime.now(), timedelta(days=7)
from app.errors import ApiError  # raise ApiError(400 | 403 | 404 | 409, "mensaje")
from app.utils import enlace, entero, fecha, fecha_hora, lista, numero, texto  # validan datos["campo"] (400 si falla)
# <<< FIN KIT DE IMPORTS

ESTADOS = ("P", "T", "F", "J")
JUSTIFICADA = "J"
SE_PUEDEN_JUSTIFICAR = ("T", "F")      # tardanza y falta
ORIGINAL_POR_DEFECTO = "F"             # J sin dato de antes = falta justificada


# PISTA: _resumen() ← mi_asistencia()
def _resumen(conteos: list) -> dict:
    """[{"estado": "F", "total": 2}, ...]  →  {"P": 0, "T": 0, "F": 2, "J": 0}"""
    resumen = {estado: 0 for estado in ESTADOS}
    for fila in conteos:
        resumen[fila["estado"]] = fila["total"]
    return resumen


# PISTA: _estado_original() ← registrar_lote()
# PISTA: errores: 400 «estado_original debe ser T (tardanza) o F (falta)»
def _estado_original(registro: dict, estado: str, anterior: dict | None):
    """Qué tenía el alumno antes de justificarse (T o F). Solo para J; si no, None."""
    if estado != JUSTIFICADA:
        return None
    original = (texto(registro, "estado_original", minimo=0, maximo=1, requerido=False) or "").upper()
    if original:
        if original not in SE_PUEDEN_JUSTIFICAR:
            raise ApiError(400, "estado_original debe ser T (tardanza) o F (falta)")
        return original
    # No lo enviaron: lo que había ese día (si ya era J, su original; si era T o F, ese).
    if anterior is not None:
        previo = anterior["estado_original"] if anterior["estado"] == JUSTIFICADA else anterior["estado"]
        if previo in SE_PUEDEN_JUSTIFICAR:
            return previo
    return ORIGINAL_POR_DEFECTO


# PISTA: registrar_lote() ← POST /asistencia/lote · se ve en la app: useRegistroAsistenciaViewModel.js,
#     RegistrarAsistenciaView.jsx
# PISTA: valida: id_seccion (entero minimo=1, maximo=2_000_000_000); fecha (fecha); registros (lista)
# PISTA: errores: 400 «No se puede registrar asistencia de una fecha futura» · 404 «Sección no encontrada» · 400
#     «La sección no pertenece al año escolar activo» · 400 «La sección no tiene alumnos matriculados» · 400
#     «Cada registro debe ser un objeto con id_alumno y estado» · 400 «Estado '{estado}' no válido: usa P, T, F o
#     J» · 400 «El alumno {id_alumno} no está matriculado en esta sección» · 400 «El alumno {id_alumno} aparece
#     dos veces» · 400 «Falta registrar a: »
# PISTA: usa academico_repository.seccion_por_id(), cursos_repository.alumnos_de_seccion(),
#     asistencia_repository.de_seccion_y_fecha(), asistencia_repository.borrar_del_dia(),
#     asistencia_repository.registrar() · guarda en la BD (commit)
def registrar_lote(datos: dict) -> dict:
    # --- 1. Validar los datos generales ---------------------------------------
    id_seccion = entero(datos, "id_seccion", minimo=1, maximo=2_000_000_000)
    dia = fecha(datos, "fecha")
    if dia > date.today():
        raise ApiError(400, "No se puede registrar asistencia de una fecha futura")
    registros = lista(datos, "registros")        # 400 si no es lista o está vacía

    anio = academico_service.anio_activo()
    seccion = academico_repository.seccion_por_id(id_seccion)
    if seccion is None:
        raise ApiError(404, "Sección no encontrada")
    if seccion["id_anio_escolar"] != anio["id_anio_escolar"]:
        raise ApiError(400, "La sección no pertenece al año escolar activo")

    # Alumnos matriculados en la sección: {id_alumno: fila con id_matricula y nombre}
    matriculados = {a["id_alumno"]: a for a in
                    cursos_repository.alumnos_de_seccion(id_seccion, anio["id_anio_escolar"])}
    if not matriculados:
        raise ApiError(400, "La sección no tiene alumnos matriculados")

    # Lo que ya estaba registrado ese día (para saber qué se está justificando).
    antes = {r["id_alumno"]: r for r in asistencia_repository.de_seccion_y_fecha(id_seccion, dia)}

    # --- 2. Validar cada registro ----------------------------------------------
    marcados = {}   # id_alumno → (estado, estado_original, observacion)
    for registro in registros:
        if not isinstance(registro, dict):
            raise ApiError(400, "Cada registro debe ser un objeto con id_alumno y estado")
        id_alumno = entero(registro, "id_alumno", minimo=1, maximo=2_000_000_000)
        estado = texto(registro, "estado", minimo=1, maximo=1).upper()
        observacion = texto(registro, "observacion", minimo=0, maximo=150, requerido=False) or None

        if estado not in ESTADOS:
            raise ApiError(400, f"Estado '{estado}' no válido: usa P, T, F o J")
        if id_alumno not in matriculados:
            raise ApiError(400, f"El alumno {id_alumno} no está matriculado en esta sección")
        if id_alumno in marcados:
            raise ApiError(400, f"El alumno {id_alumno} aparece dos veces")
        original = _estado_original(registro, estado, antes.get(id_alumno))
        marcados[id_alumno] = (estado, original, observacion)

    # Regla del colegio: el registro debe estar COMPLETO (todos los alumnos).
    faltan = [f"{a['nombres']} {a['apellidos']}" for i, a in matriculados.items() if i not in marcados]
    if faltan:
        raise ApiError(400, "Falta registrar a: " + ", ".join(faltan))

    # --- 3. Guardar todo en una TRANSACCIÓN ------------------------------------
    # PISTA: desde aquí se escribe en la BD: commit() guarda todo; si algo falla, rollback() lo deshace.
    db = get_db()
    try:
        # Si ya había asistencia de ese día, se reemplaza por la nueva.
        asistencia_repository.borrar_del_dia(id_seccion, dia)
        for id_alumno, (estado, original, observacion) in marcados.items():
            id_matricula = matriculados[id_alumno]["id_matricula"]
            asistencia_repository.registrar(id_matricula, dia, estado, original, observacion)
        db.commit()        # todo salió bien: se guardan TODOS los registros
    except Exception:
        db.rollback()      # algo falló: no se guarda NINGUNO
        raise

    conteo = {estado: 0 for estado in ESTADOS}
    for estado, _, _ in marcados.values():
        conteo[estado] += 1
    return {
        "message": "Asistencia registrada",
        "seccion": f"{seccion['grado']} {seccion['nombre']} - {seccion['nivel']}",
        "fecha": dia,
        "total": len(marcados),
        "resumen": conteo,
    }


# PISTA: de_seccion() ← GET /asistencia/seccion/<int:id_seccion> · se ve en la app:
#     useRegistroAsistenciaViewModel.js, RegistrarAsistenciaView.jsx
# PISTA: errores: 404 «Sección no encontrada»
# PISTA: usa academico_repository.seccion_por_id(), asistencia_repository.de_seccion_y_fecha()
def de_seccion(id_seccion: int, dia=None) -> dict:
    """Asistencia registrada de una sección en un día (por defecto, hoy)."""
    dia = dia or date.today()
    seccion = academico_repository.seccion_por_id(id_seccion)
    if seccion is None:
        raise ApiError(404, "Sección no encontrada")
    registros = asistencia_repository.de_seccion_y_fecha(id_seccion, dia)
    return {
        "seccion": f"{seccion['grado']} {seccion['nombre']} - {seccion['nivel']}",
        "fecha": dia,
        "registrada": len(registros) > 0,
        "registros": registros,
    }


# PISTA: mi_asistencia() ← GET /asistencia/mia, inicio_service._panel_alumno() · se ve en la app:
#     MiAsistenciaView.jsx
# PISTA: usa asistencia_repository.de_matricula(), asistencia_repository.resumen_de_matricula()
def mi_asistencia(usuario: dict) -> dict:
    """Historial del alumno en el año activo, con el total de cada estado."""
    matricula = cursos_service.matricula_actual(usuario["id"])
    if matricula is None:
        return {"registros": [], "resumen": _resumen([])}
    return {
        "registros": asistencia_repository.de_matricula(matricula["id_matricula"]),
        "resumen": _resumen(asistencia_repository.resumen_de_matricula(matricula["id_matricula"])),
    }


# PISTA: resumen_de_seccion() ← GET /asistencia/seccion/<int:id_seccion>/resumen · se ve en la app:
#     ReporteAsistenciaView.jsx, useRegistroAsistenciaViewModel.js, RegistrarAsistenciaView.jsx, ConductaView.jsx
# PISTA: errores: 400 «Indica ?desde=AAAA-MM-DD&hasta=AAAA-MM-DD» · 400 «'desde' no puede ser mayor que 'hasta'»
#     · 404 «Sección no encontrada»
# PISTA: usa academico_repository.seccion_por_id(), asistencia_repository.resumen_por_alumno()
def resumen_de_seccion(id_seccion: int, desde, hasta) -> dict:
    """Reporte de asistencia de una sección entre dos fechas: por cada alumno, cuántos
    P, T, F y J tiene y su porcentaje de asistencia ((P + T) / días registrados)."""
    if desde is None or hasta is None:
        raise ApiError(400, "Indica ?desde=AAAA-MM-DD&hasta=AAAA-MM-DD")
    if desde > hasta:
        raise ApiError(400, "'desde' no puede ser mayor que 'hasta'")
    seccion = academico_repository.seccion_por_id(id_seccion)
    if seccion is None:
        raise ApiError(404, "Sección no encontrada")

    alumnos = asistencia_repository.resumen_por_alumno(id_seccion, seccion["id_anio_escolar"], desde, hasta)
    for a in alumnos:
        for estado in ESTADOS:
            a[estado] = int(a[estado])         # SUM devuelve Decimal
        a["porcentaje"] = round((a["P"] + a["T"]) * 100 / a["dias"], 1) if a["dias"] else None
    return {"seccion": f"{seccion['grado']} {seccion['nombre']} - {seccion['nivel']}",
            "desde": desde, "hasta": hasta, "alumnos": alumnos}
