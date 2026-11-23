# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Perfil   ·   Capa: REPOSITORY · solo SQL contra MySQL (SELECT / INSERT / UPDATE / DELETE)
# Cadena: services → [perfil_repository.py] → MySQL
# Tablas que toca: alumno, docente, familiar, grado, matricula, nivel, psicologo, seccion
#
# Funciones (operación · tablas ← quién la llama):
#   ficha()  SELECT · —  ← inicio_service.panel(), perfil_service.ver_perfil(),
#       perfil_service.actualizar_contacto()
#   alumno_por_usuario()  SELECT · alumno  ← cita_service.solicitar(), cita_service.mis_citas(),
#       cursos_service.matricula_actual() (+6 más)
#   docente_por_usuario()  SELECT · docente  ← cursos_service._es_el_docente(), cursos_service.mis_cursos(),
#       horario_service.mi_horario() (+1 más)
#   psicologo_por_usuario()  SELECT · psicologo  ← cita_service.programar()
#   alumno_por_id()  SELECT · alumno  ← cita_service.historial_de_alumno(), conducta_service.registrar_reporte(),
#       conducta_service.estado_conducta()
#   actualizar_contacto()  UPDATE · —  ← perfil_service.actualizar_contacto()
#   actualizar_direccion()  UPDATE · alumno  ← perfil_service.actualizar_direccion()
#   actualizar_enfermedad()  UPDATE · alumno  ← perfil_service.actualizar_medicos()
#   matricula_detalle()  SELECT · matricula, grado, nivel, seccion  ← perfil_service.ver_matricula()
#   familiar_por_id()  SELECT · familiar  ← perfil_service.ver_perfil(), perfil_service.actualizar_contacto()
#   crear_familiar()  INSERT · familiar  ← perfil_service.actualizar_contacto()
#   asignar_familiar()  UPDATE · alumno  ← perfil_service.actualizar_contacto()
#   actualizar_contacto_familiar()  UPDATE · familiar  ← perfil_service.actualizar_contacto()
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
"""Consultas SQL de las fichas de cada persona (alumno, docente, personal) y
del familiar del alumno."""
from app.database import consultar_uno, ejecutar, insertar

# Tabla donde está la ficha de cada rol. El nombre de la tabla no puede ir como
# parámetro %s, por eso sale de este diccionario fijo (nunca de lo que envía el usuario).
TABLA_POR_ROL = {
    "ALUMNO": "alumno",
    "DOCENTE": "docente",
    "ADMIN": "administrador",
    "AUXILIAR": "auxiliar",
    "PSICOLOGO": "psicologo",
}


# PISTA: ficha() · SELECT en — ← inicio_service.panel(), perfil_service.ver_perfil(),
#     perfil_service.actualizar_contacto()
def ficha(rol: str, id_usuario: int):
    """Todas las columnas de la ficha de una cuenta, o None."""
    tabla = TABLA_POR_ROL[rol]
    return consultar_uno(f"SELECT * FROM {tabla} WHERE id_usuario = %s", (id_usuario,))


# PISTA: alumno_por_usuario() · SELECT en alumno ← cita_service.solicitar(), cita_service.mis_citas(),
#     cursos_service.matricula_actual(), cursos_service._es_alumno_del_curso() (+5 más)
def alumno_por_usuario(id_usuario: int):
    return consultar_uno("SELECT * FROM alumno WHERE id_usuario = %s", (id_usuario,))


# PISTA: docente_por_usuario() · SELECT en docente ← cursos_service._es_el_docente(),
#     cursos_service.mis_cursos(), horario_service.mi_horario(), mensaje_service.contactos()
def docente_por_usuario(id_usuario: int):
    return consultar_uno("SELECT * FROM docente WHERE id_usuario = %s", (id_usuario,))


# PISTA: psicologo_por_usuario() · SELECT en psicologo ← cita_service.programar()
def psicologo_por_usuario(id_usuario: int):
    return consultar_uno("SELECT * FROM psicologo WHERE id_usuario = %s", (id_usuario,))


# PISTA: alumno_por_id() · SELECT en alumno ← cita_service.historial_de_alumno(),
#     conducta_service.registrar_reporte(), conducta_service.estado_conducta()
def alumno_por_id(id_alumno: int):
    return consultar_uno("SELECT * FROM alumno WHERE id_alumno = %s", (id_alumno,))


# PISTA: actualizar_contacto() · UPDATE en — ← perfil_service.actualizar_contacto()
def actualizar_contacto(rol: str, id_usuario: int, telefono, email) -> int:
    """Teléfono y correo en la ficha del personal (docente, admin, auxiliar, psicólogo)."""
    tabla = TABLA_POR_ROL[rol]
    return ejecutar(f"UPDATE {tabla} SET telefono = %s, email = %s WHERE id_usuario = %s",
                    (telefono, email, id_usuario))


# PISTA: actualizar_direccion() · UPDATE en alumno ← perfil_service.actualizar_direccion()
def actualizar_direccion(id_alumno: int, direccion: str) -> int:
    return ejecutar("UPDATE alumno SET direccion = %s WHERE id_alumno = %s",
                    (direccion, id_alumno))


# PISTA: actualizar_enfermedad() · UPDATE en alumno ← perfil_service.actualizar_medicos()
def actualizar_enfermedad(id_alumno: int, enfermedad) -> int:
    return ejecutar("UPDATE alumno SET enfermedad = %s WHERE id_alumno = %s",
                    (enfermedad, id_alumno))


# --- Matrícula del alumno -------------------------------------------------------

# PISTA: matricula_detalle() · SELECT en matricula, grado, nivel, seccion ← perfil_service.ver_matricula()
def matricula_detalle(id_alumno: int, id_anio: str):
    """Matrícula del alumno en un año con su nivel, grado y sección (sin datos de pagos)."""
    return consultar_uno("""
        SELECT m.id_matricula, m.id_anio_escolar AS anio, n.nombre AS nivel, g.nombre AS grado,
               s.nombre AS seccion, m.estado, m.condicion, m.tipo_matricula, m.fecha_matricula
        FROM matricula m
        JOIN grado g ON g.id_grado = m.id_grado
        JOIN nivel n ON n.id_nivel = g.id_nivel
        LEFT JOIN seccion s ON s.id_seccion = m.id_seccion
        WHERE m.id_alumno = %s AND m.id_anio_escolar = %s
    """, (id_alumno, id_anio))


# --- Familiar del alumno ------------------------------------------------------

# PISTA: familiar_por_id() · SELECT en familiar ← perfil_service.ver_perfil(),
#     perfil_service.actualizar_contacto()
def familiar_por_id(id_familiar: int):
    return consultar_uno("""
        SELECT id_familiar, dni, nombres, apellidos, telefono, email, direccion
        FROM familiar
        WHERE id_familiar = %s
    """, (id_familiar,))


# PISTA: crear_familiar() · INSERT en familiar ← perfil_service.actualizar_contacto()
def crear_familiar(telefono, email) -> int:
    return insertar("INSERT INTO familiar (telefono, email) VALUES (%s, %s)", (telefono, email))


# PISTA: asignar_familiar() · UPDATE en alumno ← perfil_service.actualizar_contacto()
def asignar_familiar(id_alumno: int, id_familiar: int) -> int:
    return ejecutar("UPDATE alumno SET id_familiar = %s WHERE id_alumno = %s",
                    (id_familiar, id_alumno))


# PISTA: actualizar_contacto_familiar() · UPDATE en familiar ← perfil_service.actualizar_contacto()
def actualizar_contacto_familiar(id_familiar: int, telefono, email) -> int:
    return ejecutar("UPDATE familiar SET telefono = %s, email = %s WHERE id_familiar = %s",
                    (telefono, email, id_familiar))
