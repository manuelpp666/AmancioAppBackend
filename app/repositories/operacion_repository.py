# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Modo sin conexión   ·   Capa: REPOSITORY · solo SQL contra MySQL (SELECT / INSERT / UPDATE / DELETE)
# Cadena: services → [operacion_repository.py] → MySQL
# Tablas que toca: operacion_offline
#
# Funciones (operación · tablas ← quién la llama):
#   buscar()  SELECT · operacion_offline  ← offline_service.respuesta_previa(), offline_service.consultar()
#   guardar()  INSERT · operacion_offline  ← offline_service.registrar()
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
"""Consultas SQL de la tabla `operacion_offline` (operaciones ya procesadas)."""
from app.database import consultar_uno, insertar


# PISTA: buscar() · SELECT en operacion_offline ← offline_service.respuesta_previa(), offline_service.consultar()
def buscar(id_operacion: str):
    return consultar_uno("""
        SELECT id_operacion, id_usuario, metodo, ruta, codigo, respuesta, fecha
        FROM operacion_offline
        WHERE id_operacion = %s
    """, (id_operacion,))


# PISTA: guardar() · INSERT en operacion_offline ← offline_service.registrar()
def guardar(id_operacion: str, id_usuario: int, metodo: str, ruta: str, codigo: int, respuesta: str) -> int:
    return insertar("""
        INSERT INTO operacion_offline (id_operacion, id_usuario, metodo, ruta, codigo, respuesta)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (id_operacion, id_usuario, metodo, ruta, codigo, respuesta))
