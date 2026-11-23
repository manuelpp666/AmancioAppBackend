# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Notificaciones push   ·   Capa: REPOSITORY · solo SQL contra MySQL (SELECT / INSERT / UPDATE / DELETE)
# Cadena: services → [dispositivo_repository.py] → MySQL
# Tablas que toca: dispositivo_push
#
# Funciones (operación · tablas ← quién la llama):
#   buscar_por_token()  SELECT · dispositivo_push  ← dispositivo_service.registrar()
#   crear()  INSERT · dispositivo_push  ← dispositivo_service.registrar()
#   reasignar()  UPDATE · dispositivo_push  ← dispositivo_service.registrar()
#   desactivar()  UPDATE · dispositivo_push  ← auth_service.logout(), dispositivo_service.eliminar()
#   tokens_activos()  SELECT · dispositivo_push  ← —
#   dispositivos_activos()  SELECT · dispositivo_push  ← notificacion_service.enviar_pendientes()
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
"""Consultas SQL de la tabla `dispositivo_push` (tokens de notificaciones)."""
from app.database import consultar_todos, consultar_uno, ejecutar, insertar


# PISTA: buscar_por_token() · SELECT en dispositivo_push ← dispositivo_service.registrar()
def buscar_por_token(token: str):
    return consultar_uno("""
        SELECT id_dispositivo, id_usuario, token, plataforma, activo
        FROM dispositivo_push
        WHERE token = %s
    """, (token,))


# PISTA: crear() · INSERT en dispositivo_push ← dispositivo_service.registrar()
def crear(id_usuario: int, token: str, plataforma: str) -> int:
    return insertar("""
        INSERT INTO dispositivo_push (id_usuario, token, plataforma, activo)
        VALUES (%s, %s, %s, 1)
    """, (id_usuario, token, plataforma))


# PISTA: reasignar() · UPDATE en dispositivo_push ← dispositivo_service.registrar()
def reasignar(id_dispositivo: int, id_usuario: int, plataforma: str) -> int:
    """El celular pasa a ser del usuario que acaba de iniciar sesión, y se reactiva."""
    return ejecutar("""
        UPDATE dispositivo_push
        SET id_usuario = %s, plataforma = %s, activo = 1, fecha_actualizacion = NOW()
        WHERE id_dispositivo = %s
    """, (id_usuario, plataforma, id_dispositivo))


# PISTA: desactivar() · UPDATE en dispositivo_push ← auth_service.logout(), dispositivo_service.eliminar()
def desactivar(token: str, id_usuario: int) -> int:
    """Deja de enviar notificaciones a ese celular (solo si es del usuario)."""
    return ejecutar("""
        UPDATE dispositivo_push
        SET activo = 0, fecha_actualizacion = NOW()
        WHERE token = %s AND id_usuario = %s
    """, (token, id_usuario))


# PISTA: tokens_activos() · SELECT en dispositivo_push ← —
def tokens_activos(id_usuarios: list) -> list:
    """Tokens de los celulares activos de esos usuarios (para enviarles una notificación push)."""
    if not id_usuarios:
        return []
    marcas = ", ".join(["%s"] * len(id_usuarios))      # un %s por cada usuario
    filas = consultar_todos(f"""
        SELECT token FROM dispositivo_push
        WHERE activo = 1 AND id_usuario IN ({marcas})
    """, tuple(id_usuarios))
    return [fila["token"] for fila in filas]


# PISTA: dispositivos_activos() · SELECT en dispositivo_push ← notificacion_service.enviar_pendientes()
def dispositivos_activos(id_usuarios: list) -> list:
    """Dispositivos (id_usuario, token) de los celulares activos de esos usuarios."""
    if not id_usuarios:
        return []
    marcas = ", ".join(["%s"] * len(id_usuarios))
    filas = consultar_todos(f"""
        SELECT id_usuario, token FROM dispositivo_push
        WHERE activo = 1 AND id_usuario IN ({marcas})
    """, tuple(id_usuarios))
    return filas
