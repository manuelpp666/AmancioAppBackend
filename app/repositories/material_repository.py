# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Aula virtual · Materiales   ·   Capa: REPOSITORY · solo SQL contra MySQL (SELECT / INSERT / UPDATE /
#     DELETE)
# Cadena: services → [material_repository.py] → MySQL
# Tablas que toca: material_clase
#
# Funciones (operación · tablas ← quién la llama):
#   listar()  SELECT · material_clase  ← material_service.listar()
#   buscar()  SELECT · material_clase  ← material_service._buscar(), material_service.publicar(),
#       material_service.editar()
#   crear()  INSERT · material_clase  ← material_service.publicar()
#   actualizar()  UPDATE · material_clase  ← material_service.editar()
#   eliminar()  DELETE · material_clase  ← material_service.eliminar()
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
"""Consultas SQL de la tabla `material_clase`."""
from app.database import consultar_todos, consultar_uno, ejecutar, insertar

_COLUMNAS = """id_material, id_carga_academica, titulo, descripcion, archivo_url,
               bimestre, fecha_publicacion"""


# PISTA: listar() · SELECT en material_clase ← material_service.listar()
def listar(id_carga: int, bimestre=None) -> list:
    """Material de un curso, el más reciente primero. Filtro opcional por bimestre."""
    sql = f"SELECT {_COLUMNAS} FROM material_clase WHERE id_carga_academica = %s"
    params = [id_carga]
    if bimestre is not None:
        sql += " AND bimestre = %s"
        params.append(bimestre)
    sql += " ORDER BY fecha_publicacion DESC, id_material DESC"
    return consultar_todos(sql, tuple(params))


# PISTA: buscar() · SELECT en material_clase ← material_service._buscar(), material_service.publicar(),
#     material_service.editar()
def buscar(id_material: int):
    return consultar_uno(f"SELECT {_COLUMNAS} FROM material_clase WHERE id_material = %s",
                         (id_material,))


# PISTA: crear() · INSERT en material_clase ← material_service.publicar()
def crear(id_carga: int, titulo: str, bimestre: int, descripcion, archivo_url) -> int:
    return insertar("""
        INSERT INTO material_clase (id_carga_academica, titulo, bimestre, descripcion, archivo_url)
        VALUES (%s, %s, %s, %s, %s)
    """, (id_carga, titulo, bimestre, descripcion, archivo_url))


# PISTA: actualizar() · UPDATE en material_clase ← material_service.editar()
def actualizar(id_material: int, titulo: str, bimestre: int, descripcion, archivo_url) -> int:
    return ejecutar("""
        UPDATE material_clase
        SET titulo = %s, bimestre = %s, descripcion = %s, archivo_url = %s
        WHERE id_material = %s
    """, (titulo, bimestre, descripcion, archivo_url, id_material))


# PISTA: eliminar() · DELETE en material_clase ← material_service.eliminar()
def eliminar(id_material: int) -> int:
    return ejecutar("DELETE FROM material_clase WHERE id_material = %s", (id_material,))
