# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Archivos subidos   ·   Capa: REPOSITORY · solo SQL contra MySQL (SELECT / INSERT / UPDATE / DELETE)
# Cadena: services → [archivo_repository.py] → MySQL
# Tablas que toca: archivo
#
# Funciones (operación · tablas ← quién la llama):
#   crear()  INSERT · archivo  ← archivo_service.guardar()
#   buscar()  SELECT · archivo  ← archivo_service.eliminar(), archivo_service.para_abrir()
#   eliminar()  DELETE · archivo  ← archivo_service.eliminar()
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
"""Consultas SQL de la tabla `archivo` (archivos subidos: PDF, Word, imágenes...).

El archivo en sí está en la carpeta CARPETA_ARCHIVOS del servidor con el nombre
`nombre_guardado` (aleatorio); aquí se guarda su nombre original, tipo y tamaño.
"""
from app.database import consultar_uno, ejecutar, insertar


# PISTA: crear() · INSERT en archivo ← archivo_service.guardar()
def crear(id_usuario: int, nombre_original: str, nombre_guardado: str, tipo_mime: str,
          tamano_bytes: int) -> int:
    return insertar("""
        INSERT INTO archivo (id_usuario, nombre_original, nombre_guardado, tipo_mime, tamano_bytes)
        VALUES (%s, %s, %s, %s, %s)
    """, (id_usuario, nombre_original, nombre_guardado, tipo_mime, tamano_bytes))


# PISTA: buscar() · SELECT en archivo ← archivo_service.eliminar(), archivo_service.para_abrir()
def buscar(id_archivo: int):
    return consultar_uno("""
        SELECT id_archivo, id_usuario, nombre_original, nombre_guardado, tipo_mime, tamano_bytes
        FROM archivo
        WHERE id_archivo = %s
    """, (id_archivo,))


# PISTA: eliminar() · DELETE en archivo ← archivo_service.eliminar()
def eliminar(id_archivo: int) -> int:
    return ejecutar("DELETE FROM archivo WHERE id_archivo = %s", (id_archivo,))
