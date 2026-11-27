# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Sesión (login)   ·   Capa: REPOSITORY · solo SQL contra MySQL (SELECT / INSERT / UPDATE / DELETE)
# Cadena: services → [usuario_repository.py] → MySQL
# Tablas que toca: administrador, usuario
#
# Funciones (operación · tablas ← quién la llama):
#   buscar_por_username()  SELECT · usuario  ← auth_service.login(), perfil_service._buscar_usuario()
#   buscar_por_id()  SELECT · usuario  ← auth_service.mis_permisos(), perfil_service.cambiar_password()
#   crear()  INSERT · usuario  ← —
#   cambiar_password()  UPDATE · usuario  ← perfil_service.cambiar_password()
#   permisos_de_admin()  SELECT · administrador  ← auth_service.mis_permisos()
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
"""Consultas SQL de la tabla `usuario` (cuentas de acceso)."""
from app.database import consultar_uno, ejecutar, insertar


# PISTA: buscar_por_username() · SELECT en usuario ← auth_service.login(), perfil_service._buscar_usuario()
def buscar_por_username(username: str):
    # UPPER en los dos lados: "alu-33333333" = "ALU-33333333" también en PostgreSQL
    # (MySQL ya compara sin distinguir mayúsculas; PostgreSQL sí las distingue).
    return consultar_uno("""
        SELECT id_usuario, username, password_hash, rol, activo, debe_cambiar_password
        FROM usuario
        WHERE UPPER(username) = UPPER(%s)
    """, (username,))


# PISTA: buscar_por_id() · SELECT en usuario ← auth_service.mis_permisos(), perfil_service.cambiar_password()
def buscar_por_id(id_usuario: int):
    return consultar_uno("""
        SELECT id_usuario, username, password_hash, rol, activo, debe_cambiar_password
        FROM usuario
        WHERE id_usuario = %s
    """, (id_usuario,))


# PISTA: crear() · INSERT en usuario ← —
def crear(username: str, password_hash: str, rol: str, debe_cambiar_password: bool) -> int:
    return insertar("""
        INSERT INTO usuario (username, password_hash, rol, activo, debe_cambiar_password)
        VALUES (%s, %s, %s, 1, %s)
    """, (username, password_hash, rol, debe_cambiar_password))


# PISTA: cambiar_password() · UPDATE en usuario ← perfil_service.cambiar_password()
def cambiar_password(id_usuario: int, password_hash: str) -> int:
    """Guarda la clave nueva y apaga la marca de "primer ingreso"."""
    return ejecutar("""
        UPDATE usuario
        SET password_hash = %s, debe_cambiar_password = 0
        WHERE id_usuario = %s
    """, (password_hash, id_usuario))


# PISTA: permisos_de_admin() · SELECT en administrador ← auth_service.mis_permisos()
def permisos_de_admin(id_usuario: int):
    """Permisos del administrador (texto JSON), o None si no es admin."""
    fila = consultar_uno("SELECT permisos FROM administrador WHERE id_usuario = %s",
                         (id_usuario,))
    return fila["permisos"] if fila else None
