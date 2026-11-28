# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Notificaciones (avisos)   ·   Capa: REPOSITORY · solo SQL contra MySQL (SELECT / INSERT / UPDATE /
#     DELETE)
# Cadena: services → [notificacion_repository.py] → MySQL
# Tablas que toca: alumno, matricula, notificacion
#
# Funciones (operación · tablas ← quién la llama):
#   crear()  INSERT · notificacion  ← notificacion_service.notificar()
#   de_usuario()  SELECT · notificacion  ← notificacion_service.mis_notificaciones()
#   contar_no_leidas()  SELECT · notificacion  ← inicio_service.panel(),
#       notificacion_service.mis_notificaciones(), notificacion_service.contadores()
#   buscar()  SELECT · notificacion  ← notificacion_service.marcar_leida()
#   marcar_leida()  UPDATE · notificacion  ← notificacion_service.marcar_leida()
#   marcar_leidas_de()  UPDATE · notificacion  ← mensaje_service.marcar_leidos()
#   marcar_todas()  UPDATE · notificacion  ← notificacion_service.marcar_todas()
#   usuarios_de_seccion()  SELECT · matricula, alumno  ← notificacion_service.notificar_seccion()
#   usuario_de_alumno()  SELECT · alumno  ← notificacion_service.notificar_alumno()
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
"""Consultas SQL de la tabla `notificacion` (bandeja de avisos de cada usuario)."""
from app.database import consultar_todos, consultar_uno, ejecutar, insertar


# PISTA: crear() · INSERT en notificacion ← notificacion_service.notificar()
def crear(id_usuario: int, tipo: str, titulo: str, mensaje: str, id_referencia) -> int:
    return insertar("""
        INSERT INTO notificacion (id_usuario, tipo, titulo, mensaje, id_referencia, leida)
        VALUES (%s, %s, %s, %s, %s, 0)
    """, (id_usuario, tipo, titulo, mensaje, id_referencia))


# PISTA: de_usuario() · SELECT en notificacion ← notificacion_service.mis_notificaciones()
def de_usuario(id_usuario: int, solo_no_leidas: bool, limite: int = 50) -> list:
    """Notificaciones del usuario, la más reciente primero."""
    sql = """
        SELECT id_notificacion, tipo, titulo, mensaje, id_referencia, leida, fecha
        FROM notificacion
        WHERE id_usuario = %s
    """
    if solo_no_leidas:
        sql += " AND leida = 0"
    sql += " ORDER BY fecha DESC, id_notificacion DESC LIMIT %s"
    return consultar_todos(sql, (id_usuario, limite))


# PISTA: contar_no_leidas() · SELECT en notificacion ← inicio_service.panel(),
#     notificacion_service.mis_notificaciones(), notificacion_service.contadores()
def contar_no_leidas(id_usuario: int) -> int:
    fila = consultar_uno("SELECT COUNT(*) AS total FROM notificacion WHERE id_usuario = %s AND leida = 0",
                         (id_usuario,))
    return fila["total"]


# PISTA: buscar() · SELECT en notificacion ← notificacion_service.marcar_leida()
def buscar(id_notificacion: int):
    return consultar_uno("SELECT id_notificacion, id_usuario, leida FROM notificacion WHERE id_notificacion = %s",
                         (id_notificacion,))


# PISTA: marcar_leida() · UPDATE en notificacion ← notificacion_service.marcar_leida()
def marcar_leida(id_notificacion: int) -> int:
    return ejecutar("UPDATE notificacion SET leida = 1 WHERE id_notificacion = %s", (id_notificacion,))


# PISTA: marcar_leidas_de() · UPDATE en notificacion ← mensaje_service.marcar_leidos()
def marcar_leidas_de(id_usuario: int, tipo: str, id_referencia: int) -> int:
    """Marca como leídos los avisos de un tipo sobre un mismo elemento
    (por ejemplo, los "Mensaje de..." de una conversación que el usuario ya abrió)."""
    return ejecutar("""
        UPDATE notificacion SET leida = 1
        WHERE id_usuario = %s AND tipo = %s AND id_referencia = %s AND leida = 0
    """, (id_usuario, tipo, id_referencia))


# PISTA: marcar_todas() · UPDATE en notificacion ← notificacion_service.marcar_todas()
def marcar_todas(id_usuario: int) -> int:
    """Marca como leídas todas las pendientes del usuario. Devuelve cuántas eran."""
    return ejecutar("UPDATE notificacion SET leida = 1 WHERE id_usuario = %s AND leida = 0",
                    (id_usuario,))


# --- A quién avisar -----------------------------------------------------------

# PISTA: usuarios_de_seccion() · SELECT en matricula, alumno ← notificacion_service.notificar_seccion()
def usuarios_de_seccion(id_seccion: int, id_anio: str) -> list:
    """Cuentas (id_usuario) de los alumnos matriculados en una sección."""
    filas = consultar_todos("""
        SELECT a.id_usuario
        FROM matricula m
        JOIN alumno a ON a.id_alumno = m.id_alumno
        WHERE m.id_seccion = %s AND m.id_anio_escolar = %s AND a.id_usuario IS NOT NULL
    """, (id_seccion, id_anio))
    return [fila["id_usuario"] for fila in filas]


# PISTA: usuario_de_alumno() · SELECT en alumno ← notificacion_service.notificar_alumno()
def usuario_de_alumno(id_alumno: int):
    fila = consultar_uno("SELECT id_usuario FROM alumno WHERE id_alumno = %s", (id_alumno,))
    return fila["id_usuario"] if fila else None

def usuario_de_rol(rol: str) -> list:
    filas = consultar_todos("SELECT id_usuario FROM usuario WHERE rol = %s", (rol,))
    return [fila["id_usuario"] for fila in filas]
