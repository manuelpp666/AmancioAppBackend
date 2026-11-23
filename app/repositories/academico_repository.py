# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Académico (año y secciones)   ·   Capa: REPOSITORY · solo SQL contra MySQL (SELECT / INSERT / UPDATE /
#     DELETE)
# Cadena: services → [academico_repository.py] → MySQL
# Tablas que toca: anio_escolar, area, bimestre, curso, grado, nivel, seccion
#
# Funciones (operación · tablas ← quién la llama):
#   anio_activo()  SELECT · anio_escolar  ← academico_service.anio_activo()
#   bimestres()  SELECT · bimestre  ← academico_service.ver_anio_activo()
#   bimestre_de_fecha()  SELECT · bimestre  ← conducta_service.estado_conducta(),
#       nota_service._bimestre_o_actual()
#   grados_con_nivel()  SELECT · grado, nivel  ← academico_service.grados()
#   secciones()  SELECT · seccion, grado, nivel  ← academico_service.secciones()
#   seccion_por_id()  SELECT · seccion, grado, nivel  ← asistencia_service.registrar_lote(),
#       asistencia_service.de_seccion(), asistencia_service.resumen_de_seccion()
#   cursos()  SELECT · curso, area  ← academico_service.cursos()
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
"""Consultas SQL de la estructura académica: año escolar, bimestres, grados,
secciones y cursos."""
from app.database import consultar_todos, consultar_uno


# PISTA: anio_activo() · SELECT en anio_escolar ← academico_service.anio_activo()
def anio_activo():
    """El año escolar marcado como activo, o None."""
    return consultar_uno("""
        SELECT id_anio_escolar, fecha_inicio, fecha_fin, tipo
        FROM anio_escolar
        WHERE activo = 1
        LIMIT 1
    """)


# PISTA: bimestres() · SELECT en bimestre ← academico_service.ver_anio_activo()
def bimestres(id_anio: str) -> list:
    return consultar_todos("""
        SELECT numero, fecha_inicio, fecha_fin
        FROM bimestre
        WHERE id_anio_escolar = %s
        ORDER BY numero
    """, (id_anio,))


# PISTA: bimestre_de_fecha() · SELECT en bimestre ← conducta_service.estado_conducta(),
#     nota_service._bimestre_o_actual()
def bimestre_de_fecha(id_anio: str, dia):
    """Bimestre en el que cae una fecha. Si cae en vacaciones entre bimestres,
    devuelve el último que ya empezó. None si el año aún no empezó."""
    return consultar_uno("""
        SELECT numero, fecha_inicio, fecha_fin
        FROM bimestre
        WHERE id_anio_escolar = %s AND fecha_inicio <= %s
        ORDER BY numero DESC
        LIMIT 1
    """, (id_anio, dia))


# PISTA: grados_con_nivel() · SELECT en grado, nivel ← academico_service.grados()
def grados_con_nivel() -> list:
    """Todos los grados con el nombre de su nivel, en orden."""
    return consultar_todos("""
        SELECT n.id_nivel, n.nombre AS nivel, g.id_grado, g.nombre
        FROM grado g
        JOIN nivel n ON n.id_nivel = g.id_nivel
        ORDER BY n.id_nivel, g.orden
    """)


# PISTA: secciones() · SELECT en seccion, grado, nivel ← academico_service.secciones()
def secciones(id_anio: str, id_grado=None) -> list:
    """Secciones de un año. Si se indica id_grado, solo las de ese grado."""
    sql = """
        SELECT s.id_seccion, s.nombre, s.vacantes, s.id_grado,
               g.nombre AS grado, n.nombre AS nivel
        FROM seccion s
        JOIN grado g ON g.id_grado = s.id_grado
        JOIN nivel n ON n.id_nivel = g.id_nivel
        WHERE s.id_anio_escolar = %s
    """
    params = [id_anio]
    if id_grado is not None:          # filtro opcional
        sql += " AND s.id_grado = %s"
        params.append(id_grado)
    sql += " ORDER BY g.orden, s.nombre"
    return consultar_todos(sql, tuple(params))


# PISTA: seccion_por_id() · SELECT en seccion, grado, nivel ← asistencia_service.registrar_lote(),
#     asistencia_service.de_seccion(), asistencia_service.resumen_de_seccion()
def seccion_por_id(id_seccion: int):
    return consultar_uno("""
        SELECT s.id_seccion, s.nombre, s.id_anio_escolar, g.nombre AS grado, n.nombre AS nivel
        FROM seccion s
        JOIN grado g ON g.id_grado = s.id_grado
        JOIN nivel n ON n.id_nivel = g.id_nivel
        WHERE s.id_seccion = %s
    """, (id_seccion,))


# PISTA: cursos() · SELECT en curso, area ← academico_service.cursos()
def cursos() -> list:
    return consultar_todos("""
        SELECT c.id_curso, c.nombre, a.nombre AS area
        FROM curso c
        LEFT JOIN area a ON a.id_area = c.id_area
        ORDER BY c.nombre
    """)
