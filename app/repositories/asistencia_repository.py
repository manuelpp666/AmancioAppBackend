# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Asistencia   ·   Capa: REPOSITORY · solo SQL contra MySQL (SELECT / INSERT / UPDATE / DELETE)
# Cadena: services → [asistencia_repository.py] → MySQL
# Tablas que toca: alumno, asistencia, matricula
#
# Funciones (operación · tablas ← quién la llama):
#   borrar_del_dia()  DELETE · asistencia, matricula  ← asistencia_service.registrar_lote()
#   registrar()  INSERT · asistencia  ← asistencia_service.registrar_lote()
#   de_seccion_y_fecha()  SELECT · asistencia, matricula, alumno  ← asistencia_service.registrar_lote(),
#       asistencia_service.de_seccion()
#   de_matricula()  SELECT · asistencia  ← asistencia_service.mi_asistencia()
#   resumen_de_matricula()  SELECT · asistencia  ← asistencia_service.mi_asistencia()
#   resumen_por_alumno()  SELECT · matricula, alumno, asistencia  ← asistencia_service.resumen_de_seccion()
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
"""Consultas SQL de la tabla `asistencia`.

La asistencia se guarda por matrícula (alumno + año) y fecha.
estado: P = presente, T = tardanza, F = falta, J = justificada.
estado_original: si es J, lo que tenía antes de justificarse (T o F).
    Los registros antiguos con J y sin estado_original se toman como falta (F),
    que era lo que significaba J antes.
"""
from app.database import consultar_todos, ejecutar, insertar

# estado_original solo tiene sentido en las justificadas (J).
_ORIGINAL = "CASE WHEN a.estado = 'J' THEN COALESCE(a.estado_original, 'F') END AS estado_original"


# PISTA: borrar_del_dia() · DELETE en asistencia, matricula ← asistencia_service.registrar_lote()
def borrar_del_dia(id_seccion: int, fecha) -> int:
    """Borra la asistencia ya registrada de una sección en una fecha (para volver
    a registrarla completa).
    Con subconsulta (IN) y no con DELETE ... JOIN: así funciona en MySQL y en PostgreSQL."""
    return ejecutar("""
        DELETE FROM asistencia
        WHERE fecha = %s
          AND id_matricula IN (SELECT id_matricula FROM matricula WHERE id_seccion = %s)
    """, (fecha, id_seccion))


# PISTA: registrar() · INSERT en asistencia ← asistencia_service.registrar_lote()
def registrar(id_matricula: int, fecha, estado: str, estado_original, observacion) -> int:
    return insertar("""
        INSERT INTO asistencia (id_matricula, fecha, estado, estado_original, observacion)
        VALUES (%s, %s, %s, %s, %s)
    """, (id_matricula, fecha, estado, estado_original, observacion))


# PISTA: de_seccion_y_fecha() · SELECT en asistencia, matricula, alumno ← asistencia_service.registrar_lote(),
#     asistencia_service.de_seccion()
def de_seccion_y_fecha(id_seccion: int, fecha) -> list:
    """Asistencia de una sección en un día, con el nombre de cada alumno."""
    return consultar_todos(f"""
        SELECT al.id_alumno, al.apellidos, al.nombres, a.estado, {_ORIGINAL}, a.observacion
        FROM asistencia a
        JOIN matricula m ON m.id_matricula = a.id_matricula
        JOIN alumno al ON al.id_alumno = m.id_alumno
        WHERE m.id_seccion = %s AND a.fecha = %s
        ORDER BY al.apellidos, al.nombres
    """, (id_seccion, fecha))


# PISTA: de_matricula() · SELECT en asistencia ← asistencia_service.mi_asistencia()
def de_matricula(id_matricula: int) -> list:
    """Historial de asistencia de un alumno en el año, del día más reciente al más antiguo."""
    return consultar_todos(f"""
        SELECT a.fecha, a.estado, {_ORIGINAL}, a.observacion
        FROM asistencia a
        WHERE a.id_matricula = %s
        ORDER BY a.fecha DESC
    """, (id_matricula,))


# PISTA: resumen_de_matricula() · SELECT en asistencia ← asistencia_service.mi_asistencia()
def resumen_de_matricula(id_matricula: int) -> list:
    """Cuántos días hay de cada estado: [{"estado": "P", "total": 10}, ...]"""
    return consultar_todos("""
        SELECT estado, COUNT(*) AS total
        FROM asistencia
        WHERE id_matricula = %s
        GROUP BY estado
    """, (id_matricula,))


# PISTA: resumen_por_alumno() · SELECT en matricula, alumno, asistencia ← asistencia_service.resumen_de_seccion()
def resumen_por_alumno(id_seccion: int, id_anio: str, desde, hasta) -> list:
    """Cuántos P, T, F y J tiene cada alumno de la sección entre dos fechas.

    SUM(a.estado = 'P') suma 1 por cada fila donde la condición es verdadera.
    El filtro de fechas va en el ON del LEFT JOIN (no en el WHERE): así el alumno
    sin registros en ese rango también sale, con 0 en todo.
    """
    return consultar_todos("""
        SELECT al.id_alumno, al.apellidos, al.nombres,
               COALESCE(SUM(a.estado = 'P'), 0) AS P,
               COALESCE(SUM(a.estado = 'T'), 0) AS T,
               COALESCE(SUM(a.estado = 'F'), 0) AS F,
               COALESCE(SUM(a.estado = 'J'), 0) AS J,
               COUNT(a.id_asistencia) AS dias
        FROM matricula m
        JOIN alumno al ON al.id_alumno = m.id_alumno
        LEFT JOIN asistencia a ON a.id_matricula = m.id_matricula
                              AND a.fecha BETWEEN %s AND %s
        WHERE m.id_seccion = %s AND m.id_anio_escolar = %s
        GROUP BY al.id_alumno, al.apellidos, al.nombres
        ORDER BY al.apellidos, al.nombres
    """, (desde, hasta, id_seccion, id_anio))
