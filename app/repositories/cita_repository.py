# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Citas de psicología   ·   Capa: REPOSITORY · solo SQL contra MySQL (SELECT / INSERT / UPDATE / DELETE)
# Cadena: services → [cita_repository.py] → MySQL
# Tablas que toca: alumno, cita_psicologia
#
# Funciones (operación · tablas ← quién la llama):
#   crear()  INSERT · cita_psicologia  ← cita_service.solicitar()
#   buscar()  SELECT · cita_psicologia  ← cita_service._buscar()
#   contar_activas()  SELECT · cita_psicologia  ← cita_service.solicitar()
#   de_alumno()  SELECT · cita_psicologia, alumno  ← cita_service.mis_citas()
#   pendientes()  — · —  ← cita_service.agenda(), inicio_service.panel()
#   del_dia()  — · —  ← cita_service.agenda(), inicio_service.panel()
#   programar()  UPDATE · cita_psicologia  ← cita_service.programar()
#   completar()  UPDATE · cita_psicologia  ← cita_service.completar()
#   cancelar()  UPDATE · cita_psicologia  ← cita_service.cancelar()
#   activa_de_alumno()  SELECT · cita_psicologia  ← inicio_service._panel_alumno()
#   historial_completo()  — · —  ← cita_service.historial_de_alumno()
#
# Para modificar:
#   • Mostrar un dato más en la app → agrégalo al SELECT (con alias: AS nombre_en_json). Lo que sale aquí es el
#       JSON.
#   • Dato de otra tabla → JOIN (o LEFT JOIN si puede no existir) y su columna en el SELECT.
#   • Columna nueva → ALTER TABLE (o database/schema.sql + COLUMNAS_NUEVAS en app/migraciones.py),
#     luego agrégala al INSERT (columna + %s + valor en la tupla) y al SELECT.
#   • Ordenar → ORDER BY campo DESC.  Filtrar → AND campo = %s (+ valor en la tupla). Nunca pegues texto en el
#       SQL.
#   • Tupla de un solo valor: (valor,)  ← la coma es obligatoria.
#   • consultar_uno → dict o None · consultar_todos → lista · insertar → id nuevo · ejecutar → filas afectadas.
# <<< FIN GUÍA
"""Consultas SQL de la tabla `cita_psicologia`.

estado: PENDIENTE (solicitada) → PROGRAMADA → ATENDIDA, o CANCELADA.
"""
from app.database import consultar_todos, consultar_uno, ejecutar, insertar


# PISTA: crear() · INSERT en cita_psicologia ← cita_service.solicitar()
def crear(id_alumno: int, motivo: str, disponibilidad) -> int:
    return insertar("""
        INSERT INTO cita_psicologia (id_alumno, motivo, disponibilidad, estado)
        VALUES (%s, %s, %s, 'PENDIENTE')
    """, (id_alumno, motivo, disponibilidad))


# PISTA: buscar() · SELECT en cita_psicologia ← cita_service._buscar()
def buscar(id_cita: int):
    return consultar_uno("""
        SELECT id_cita, id_alumno, id_psicologo, motivo, fecha_cita, estado
        FROM cita_psicologia
        WHERE id_cita = %s
    """, (id_cita,))


# PISTA: contar_activas() · SELECT en cita_psicologia ← cita_service.solicitar()
def contar_activas(id_alumno: int) -> int:
    """Cuántas citas tiene el alumno sin terminar (PENDIENTE o PROGRAMADA)."""
    fila = consultar_uno("""
        SELECT COUNT(*) AS total
        FROM cita_psicologia
        WHERE id_alumno = %s AND estado IN ('PENDIENTE', 'PROGRAMADA')
    """, (id_alumno,))
    return fila["total"]


# PISTA: de_alumno() · SELECT en cita_psicologia, alumno ← cita_service.mis_citas()
def de_alumno(id_alumno: int) -> list:
    """Historial del alumno. NO incluye la observación del psicólogo (es reservada)."""
    return consultar_todos("""
        SELECT id_cita, motivo, disponibilidad, fecha_solicitud, fecha_cita, estado,
               motivo_cancelacion
        FROM cita_psicologia
        WHERE id_alumno = %s
        ORDER BY fecha_solicitud DESC
    """, (id_alumno,))


# Datos de la cita con el nombre del alumno, para el psicólogo.
_SELECT_AGENDA = """
    SELECT c.id_cita, c.id_alumno, CONCAT(a.nombres, ' ', a.apellidos) AS alumno,
           c.motivo, c.disponibilidad, c.fecha_solicitud, c.fecha_cita, c.estado, c.observacion
    FROM cita_psicologia c
    JOIN alumno a ON a.id_alumno = c.id_alumno
"""


# PISTA: pendientes() · — en — ← cita_service.agenda(), inicio_service.panel()
def pendientes() -> list:
    """Solicitudes que aún no tienen fecha, la más antigua primero."""
    return consultar_todos(_SELECT_AGENDA + """
        WHERE c.estado = 'PENDIENTE'
        ORDER BY c.fecha_solicitud
    """)


# PISTA: del_dia() · — en — ← cita_service.agenda(), inicio_service.panel()
def del_dia(dia) -> list:
    """Citas programadas o atendidas en una fecha, por hora."""
    return consultar_todos(_SELECT_AGENDA + """
        WHERE DATE(c.fecha_cita) = %s AND c.estado IN ('PROGRAMADA', 'ATENDIDA')
        ORDER BY c.fecha_cita
    """, (dia,))


# PISTA: programar() · UPDATE en cita_psicologia ← cita_service.programar()
def programar(id_cita: int, fecha_cita, id_psicologo: int) -> int:
    return ejecutar("""
        UPDATE cita_psicologia
        SET fecha_cita = %s, id_psicologo = %s, estado = 'PROGRAMADA'
        WHERE id_cita = %s
    """, (fecha_cita, id_psicologo, id_cita))


# PISTA: completar() · UPDATE en cita_psicologia ← cita_service.completar()
def completar(id_cita: int, observacion: str) -> int:
    return ejecutar("""
        UPDATE cita_psicologia
        SET estado = 'ATENDIDA', observacion = %s
        WHERE id_cita = %s
    """, (observacion, id_cita))


# PISTA: cancelar() · UPDATE en cita_psicologia ← cita_service.cancelar()
def cancelar(id_cita: int, motivo: str) -> int:
    return ejecutar("""
        UPDATE cita_psicologia
        SET estado = 'CANCELADA', motivo_cancelacion = %s
        WHERE id_cita = %s
    """, (motivo, id_cita))


# PISTA: activa_de_alumno() · SELECT en cita_psicologia ← inicio_service._panel_alumno()
def activa_de_alumno(id_alumno: int):
    """La cita sin terminar del alumno (PENDIENTE o PROGRAMADA), o None."""
    return consultar_uno("""
        SELECT id_cita, motivo, fecha_cita, estado
        FROM cita_psicologia
        WHERE id_alumno = %s AND estado IN ('PENDIENTE', 'PROGRAMADA')
        ORDER BY fecha_solicitud DESC
        LIMIT 1
    """, (id_alumno,))


# PISTA: historial_completo() · — en — ← cita_service.historial_de_alumno()
def historial_completo(id_alumno: int) -> list:
    """Todas las citas del alumno CON la observación (solo para el psicólogo)."""
    return consultar_todos(_SELECT_AGENDA + """
        WHERE c.id_alumno = %s
        ORDER BY c.fecha_solicitud DESC
    """, (id_alumno,))
