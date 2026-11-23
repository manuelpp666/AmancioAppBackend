# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Aula virtual · Clases virtuales   ·   Capa: REPOSITORY · solo SQL contra MySQL (SELECT / INSERT /
#     UPDATE / DELETE)
# Cadena: services → [clase_repository.py] → MySQL
# Tablas que toca: clase_virtual
#
# Funciones (operación · tablas ← quién la llama):
#   listar()  SELECT · clase_virtual  ← clase_service.listar()
#   buscar()  SELECT · clase_virtual  ← clase_service._buscar(), clase_service.crear(), clase_service.editar()
#   crear()  INSERT · clase_virtual  ← clase_service.crear()
#   actualizar()  UPDATE · clase_virtual  ← clase_service.editar()
#   eliminar()  DELETE · clase_virtual  ← clase_service.eliminar()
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
"""Consultas SQL de la tabla `clase_virtual` (enlaces de clases en línea)."""
from app.database import consultar_todos, consultar_uno, ejecutar, insertar

_COLUMNAS = "id_clase_virtual, id_carga_academica, tema, fecha, enlace, fecha_creacion"


# PISTA: listar() · SELECT en clase_virtual ← clase_service.listar()
def listar(id_carga: int) -> list:
    """Clases de un curso, ordenadas por fecha (la más próxima primero)."""
    return consultar_todos(f"""
        SELECT {_COLUMNAS}
        FROM clase_virtual
        WHERE id_carga_academica = %s
        ORDER BY fecha
    """, (id_carga,))


# PISTA: buscar() · SELECT en clase_virtual ← clase_service._buscar(), clase_service.crear(),
#     clase_service.editar()
def buscar(id_clase: int):
    return consultar_uno(f"SELECT {_COLUMNAS} FROM clase_virtual WHERE id_clase_virtual = %s",
                         (id_clase,))


# PISTA: crear() · INSERT en clase_virtual ← clase_service.crear()
def crear(id_carga: int, tema, fecha, enlace: str) -> int:
    return insertar("""
        INSERT INTO clase_virtual (id_carga_academica, tema, fecha, enlace)
        VALUES (%s, %s, %s, %s)
    """, (id_carga, tema, fecha, enlace))


# PISTA: actualizar() · UPDATE en clase_virtual ← clase_service.editar()
def actualizar(id_clase: int, tema, fecha, enlace: str) -> int:
    return ejecutar("""
        UPDATE clase_virtual
        SET tema = %s, fecha = %s, enlace = %s
        WHERE id_clase_virtual = %s
    """, (tema, fecha, enlace, id_clase))


# PISTA: eliminar() · DELETE en clase_virtual ← clase_service.eliminar()
def eliminar(id_clase: int) -> int:
    return ejecutar("DELETE FROM clase_virtual WHERE id_clase_virtual = %s", (id_clase,))
