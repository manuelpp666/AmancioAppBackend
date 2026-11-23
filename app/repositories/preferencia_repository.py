# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Notificaciones (avisos)   ·   Capa: REPOSITORY · solo SQL contra MySQL (SELECT / INSERT / UPDATE /
#     DELETE)
# Cadena: services → [preferencia_repository.py] → MySQL
# Tablas que toca: preferencia_notificacion, silenciar_todo
#
# Funciones (operación · tablas ← quién la llama):
#   buscar()  SELECT · preferencia_notificacion  ← notificacion_service.preferencias(),
#       notificacion_service.guardar_preferencias()
#   de_usuarios()  SELECT · preferencia_notificacion  ← notificacion_service._quienes_reciben()
#   guardar()  INSERT/UPDATE · preferencia_notificacion, silenciar_todo  ←
#       notificacion_service.guardar_preferencias()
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
"""Consultas SQL de `preferencia_notificacion`: qué notificaciones push quiere recibir
cada usuario. Si un usuario no tiene fila, recibe todas."""
from app.database import consultar_todos, consultar_uno, ejecutar

_COLUMNAS = """id_usuario, silenciar_todo, pausado_hasta, tipos_silenciados,
               no_molestar_desde, no_molestar_hasta"""


# PISTA: buscar() · SELECT en preferencia_notificacion ← notificacion_service.preferencias(),
#     notificacion_service.guardar_preferencias()
def buscar(id_usuario: int):
    return consultar_uno(f"SELECT {_COLUMNAS} FROM preferencia_notificacion WHERE id_usuario = %s",
                         (id_usuario,))


# PISTA: de_usuarios() · SELECT en preferencia_notificacion ← notificacion_service._quienes_reciben()
def de_usuarios(id_usuarios: list) -> list:
    """Preferencias de varios usuarios (solo los que tienen fila)."""
    if not id_usuarios:
        return []
    marcas = ", ".join(["%s"] * len(id_usuarios))
    return consultar_todos(f"SELECT {_COLUMNAS} FROM preferencia_notificacion WHERE id_usuario IN ({marcas})",
                           tuple(id_usuarios))


# PISTA: guardar() · INSERT/UPDATE en preferencia_notificacion, silenciar_todo ←
#     notificacion_service.guardar_preferencias()
def guardar(id_usuario: int, silenciar_todo: bool, pausado_hasta, tipos_silenciados: str,
            no_molestar_desde, no_molestar_hasta) -> int:
    """Crea la fila del usuario o la reemplaza si ya existía (INSERT ... ON DUPLICATE KEY UPDATE)."""
    return ejecutar("""
        INSERT INTO preferencia_notificacion
            (id_usuario, silenciar_todo, pausado_hasta, tipos_silenciados,
             no_molestar_desde, no_molestar_hasta, fecha_actualizacion)
        VALUES (%s, %s, %s, %s, %s, %s, NOW())
        ON DUPLICATE KEY UPDATE
            silenciar_todo = VALUES(silenciar_todo),
            pausado_hasta = VALUES(pausado_hasta),
            tipos_silenciados = VALUES(tipos_silenciados),
            no_molestar_desde = VALUES(no_molestar_desde),
            no_molestar_hasta = VALUES(no_molestar_hasta),
            fecha_actualizacion = NOW()
    """, (id_usuario, int(silenciar_todo), pausado_hasta, tipos_silenciados,
          no_molestar_desde, no_molestar_hasta))
