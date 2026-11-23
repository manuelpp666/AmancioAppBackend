# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Horario   ·   Capa: REPOSITORY · solo SQL contra MySQL (SELECT / INSERT / UPDATE / DELETE)
# Cadena: services → [horario_repository.py] → MySQL
# Tablas que toca: carga_academica, curso, docente, grado, horario_escolar, nivel, receso_horario, seccion
#
# Funciones (operación · tablas ← quién la llama):
#   de_seccion()  SELECT · horario_escolar, carga_academica, curso, docente  ← horario_service.mi_horario()
#   de_docente()  SELECT · horario_escolar, carga_academica, curso, seccion, grado, nivel  ←
#       horario_service.mi_horario()
#   recesos()  SELECT · receso_horario  ← horario_service.mi_horario()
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
"""Consultas SQL del horario escolar y de los recesos.

dia_semana: 1 = lunes ... 5 = viernes.
"""
from app.database import consultar_todos


# PISTA: de_seccion() · SELECT en horario_escolar, carga_academica, curso, docente ← horario_service.mi_horario()
def de_seccion(id_seccion: int, id_anio: str) -> list:
    """Bloques de clase de una sección (horario del alumno)."""
    return consultar_todos("""
        SELECT h.dia_semana, h.hora_inicio, h.hora_fin, c.nombre AS curso,
               CONCAT(d.nombres, ' ', d.apellidos) AS detalle
        FROM horario_escolar h
        JOIN carga_academica ca ON ca.id_carga_academica = h.id_carga_academica
        JOIN curso c ON c.id_curso = ca.id_curso
        LEFT JOIN docente d ON d.id_docente = ca.id_docente
        WHERE ca.id_seccion = %s AND ca.id_anio_escolar = %s
        ORDER BY h.dia_semana, h.hora_inicio
    """, (id_seccion, id_anio))


# PISTA: de_docente() · SELECT en horario_escolar, carga_academica, curso, seccion, grado, nivel ←
#     horario_service.mi_horario()
def de_docente(id_docente: int, id_anio: str) -> list:
    """Bloques de clase de un docente (en todas sus secciones)."""
    return consultar_todos("""
        SELECT h.dia_semana, h.hora_inicio, h.hora_fin, c.nombre AS curso,
               CONCAT(g.nombre, ' ', s.nombre, ' - ', n.nombre) AS detalle
        FROM horario_escolar h
        JOIN carga_academica ca ON ca.id_carga_academica = h.id_carga_academica
        JOIN curso c ON c.id_curso = ca.id_curso
        JOIN seccion s ON s.id_seccion = ca.id_seccion
        JOIN grado g ON g.id_grado = s.id_grado
        JOIN nivel n ON n.id_nivel = g.id_nivel
        WHERE ca.id_docente = %s AND ca.id_anio_escolar = %s
        ORDER BY h.dia_semana, h.hora_inicio
    """, (id_docente, id_anio))


# PISTA: recesos() · SELECT en receso_horario ← horario_service.mi_horario()
def recesos() -> list:
    return consultar_todos("""
        SELECT nombre, hora_inicio, hora_fin
        FROM receso_horario
        ORDER BY hora_inicio
    """)
