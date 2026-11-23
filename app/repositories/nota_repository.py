# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Notas   ·   Capa: REPOSITORY · solo SQL contra MySQL (SELECT / INSERT / UPDATE / DELETE)
# Cadena: services → [nota_repository.py] → MySQL
# Tablas que toca: alumno, cierre_bimestre, curso, funciona, matricula, nota, resumen_nota, valor
#
# Funciones (operación · tablas ← quién la llama):
#   guardar_nota()  INSERT/UPDATE · funciona, nota, valor  ← nota_service.registrar_notas(), app/datos_prueba.py
#   notas_del_curso()  SELECT · matricula, alumno, nota  ← nota_service.notas_del_curso()
#   promedios_del_bimestre()  SELECT · matricula, alumno, nota  ← nota_service.aplicar_cierre()
#   notas_de_alumno()  SELECT · nota  ← nota_service.mis_notas()
#   bimestres_cerrados()  SELECT · cierre_bimestre  ← nota_service.notas_del_curso(),
#       nota_service.registrar_notas(), nota_service.cerrar_bimestre() (+1 más)
#   registrar_cierre()  INSERT · cierre_bimestre  ← nota_service.aplicar_cierre()
#   guardar_promedio_bimestre()  INSERT/UPDATE · resumen_nota  ← nota_service.aplicar_cierre()
#   resumen()  SELECT · resumen_nota  ← nota_service.actualizar_promedio_final()
#   actualizar_promedio_final()  UPDATE · resumen_nota  ← nota_service.actualizar_promedio_final()
#   libreta()  SELECT · resumen_nota, curso  ← nota_service.mi_libreta()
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
"""Consultas SQL de notas.

Tablas que se usan:
    nota             una nota de una evaluación (ej. "Práctica 1": 15.5)
                     tipo_nota = nombre de la evaluación
    resumen_nota     la libreta: el promedio de cada bimestre ya cerrado, en
                     columnas nota_bimestre1 ... nota_bimestre4, y el promedio final
    cierre_bimestre  qué bimestres ya cerró el docente en cada curso
"""
from app.database import consultar_todos, consultar_uno, ejecutar, insertar


# --- Notas de las evaluaciones ----------------------------------------------------

# PISTA: guardar_nota() · INSERT/UPDATE en funciona, nota, valor ← nota_service.registrar_notas(),
#     app/datos_prueba.py
def guardar_nota(id_matricula: int, id_curso: int, bimestre: int, evaluacion: str, valor: float) -> int:
    """Crea la nota, o la actualiza si ese alumno ya tenía nota en esa evaluación.

    ON DUPLICATE KEY UPDATE funciona gracias a la clave única
    (id_matricula, id_curso, bimestre, tipo_nota) de la tabla `nota`.
    """
    return insertar("""
        INSERT INTO nota (id_matricula, id_curso, bimestre, tipo_nota, valor)
        VALUES (%s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE valor = VALUES(valor), fecha_registro = NOW()
    """, (id_matricula, id_curso, bimestre, evaluacion, valor))


# PISTA: notas_del_curso() · SELECT en matricula, alumno, nota ← nota_service.notas_del_curso()
def notas_del_curso(id_curso: int, id_seccion: int, id_anio: str, bimestre: int) -> list:
    """Todas las notas de un curso en un bimestre, una fila por alumno y evaluación.

    LEFT JOIN: los alumnos sin notas también salen (con evaluacion y valor en NULL).
    """
    return consultar_todos("""
        SELECT a.id_alumno, a.apellidos, a.nombres, n.tipo_nota AS evaluacion, n.valor
        FROM matricula m
        JOIN alumno a ON a.id_alumno = m.id_alumno
        LEFT JOIN nota n ON n.id_matricula = m.id_matricula
                        AND n.id_curso = %s AND n.bimestre = %s
        WHERE m.id_seccion = %s AND m.id_anio_escolar = %s
        ORDER BY a.apellidos, a.nombres, n.fecha_registro, n.id_nota
    """, (id_curso, bimestre, id_seccion, id_anio))


# PISTA: promedios_del_bimestre() · SELECT en matricula, alumno, nota ← nota_service.aplicar_cierre()
def promedios_del_bimestre(id_curso: int, id_seccion: int, id_anio: str, bimestre: int) -> list:
    """Promedio de cada alumno en un bimestre (AVG de sus evaluaciones).
    Si un alumno no tiene notas, sale con promedio NULL y 0 evaluaciones."""
    return consultar_todos("""
        SELECT m.id_matricula, a.nombres, a.apellidos,
               ROUND(AVG(n.valor), 2) AS promedio, COUNT(n.id_nota) AS evaluaciones
        FROM matricula m
        JOIN alumno a ON a.id_alumno = m.id_alumno
        LEFT JOIN nota n ON n.id_matricula = m.id_matricula
                        AND n.id_curso = %s AND n.bimestre = %s
        WHERE m.id_seccion = %s AND m.id_anio_escolar = %s
        GROUP BY m.id_matricula, a.nombres, a.apellidos
        ORDER BY a.apellidos, a.nombres
    """, (id_curso, bimestre, id_seccion, id_anio))


# PISTA: notas_de_alumno() · SELECT en nota ← nota_service.mis_notas()
def notas_de_alumno(id_matricula: int, bimestre: int) -> list:
    """Notas de un alumno en un bimestre, en todos sus cursos."""
    return consultar_todos("""
        SELECT n.id_curso, n.tipo_nota AS evaluacion, n.valor
        FROM nota n
        WHERE n.id_matricula = %s AND n.bimestre = %s
        ORDER BY n.fecha_registro, n.id_nota
    """, (id_matricula, bimestre))


# --- Cierre de bimestre ------------------------------------------------------------

# PISTA: bimestres_cerrados() · SELECT en cierre_bimestre ← nota_service.notas_del_curso(),
#     nota_service.registrar_notas(), nota_service.cerrar_bimestre(), app/datos_prueba.py
def bimestres_cerrados(id_carga: int) -> list:
    """Números de los bimestres ya cerrados en un curso, ej. [1, 2]."""
    filas = consultar_todos("""
        SELECT bimestre FROM cierre_bimestre
        WHERE id_carga_academica = %s
        ORDER BY bimestre
    """, (id_carga,))
    return [fila["bimestre"] for fila in filas]


# PISTA: registrar_cierre() · INSERT en cierre_bimestre ← nota_service.aplicar_cierre()
def registrar_cierre(id_carga: int, bimestre: int, id_usuario: int) -> int:
    return insertar("""
        INSERT INTO cierre_bimestre (id_carga_academica, bimestre, cerrado_por)
        VALUES (%s, %s, %s)
    """, (id_carga, bimestre, id_usuario))


# --- Libreta (resumen_nota) ---------------------------------------------------------

# PISTA: guardar_promedio_bimestre() · INSERT/UPDATE en resumen_nota ← nota_service.aplicar_cierre()
def guardar_promedio_bimestre(id_matricula: int, id_curso: int, bimestre: int, promedio: float) -> int:
    """Pasa el promedio de un bimestre a la libreta (crea la fila si no existe).

    La columna depende del bimestre (nota_bimestre1 ... nota_bimestre4). Su nombre
    no puede ir como %s, así que se arma con el número, que el service ya validó
    que sea 1, 2, 3 o 4.
    """
    columna = f"nota_bimestre{int(bimestre)}"
    return insertar(f"""
        INSERT INTO resumen_nota (id_matricula, id_curso, {columna}, estado_curso)
        VALUES (%s, %s, %s, 'EN CURSO')
        ON DUPLICATE KEY UPDATE {columna} = VALUES({columna})
    """, (id_matricula, id_curso, promedio))


# PISTA: resumen() · SELECT en resumen_nota ← nota_service.actualizar_promedio_final()
def resumen(id_matricula: int, id_curso: int):
    return consultar_uno("""
        SELECT nota_bimestre1, nota_bimestre2, nota_bimestre3, nota_bimestre4
        FROM resumen_nota
        WHERE id_matricula = %s AND id_curso = %s
    """, (id_matricula, id_curso))


# PISTA: actualizar_promedio_final() · UPDATE en resumen_nota ← nota_service.actualizar_promedio_final()
def actualizar_promedio_final(id_matricula: int, id_curso: int, promedio_final: float,
                              estado: str) -> int:
    return ejecutar("""
        UPDATE resumen_nota
        SET promedio_final = %s, estado_curso = %s
        WHERE id_matricula = %s AND id_curso = %s
    """, (promedio_final, estado, id_matricula, id_curso))


# PISTA: libreta() · SELECT en resumen_nota, curso ← nota_service.mi_libreta()
def libreta(id_matricula: int) -> list:
    """La libreta del alumno: una fila por curso con los promedios de los bimestres cerrados."""
    return consultar_todos("""
        SELECT c.id_curso, c.nombre AS curso, r.nota_bimestre1, r.nota_bimestre2,
               r.nota_bimestre3, r.nota_bimestre4, r.promedio_final, r.estado_curso
        FROM resumen_nota r
        JOIN curso c ON c.id_curso = r.id_curso
        WHERE r.id_matricula = %s
        ORDER BY c.nombre
    """, (id_matricula,))
