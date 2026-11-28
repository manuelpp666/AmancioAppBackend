# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Aula virtual · Tareas   ·   Capa: ROUTE · recibe la petición HTTP, revisa el token/rol y llama al
#     service
# Cadena: [tarea_routes.py] → tarea_service.py → repositories → MySQL
# Prefijo de las URL: /tareas  (se registra en app/__init__.py)
#
# Endpoints de este archivo:
#   GET /tareas/<int:id_carga>  →  def listar()  ·  roles: cualquiera con sesión  ·  service:
#       tarea_service.listar()
#       en la app: cursosApi.js · tareas() → PestanaTareas.jsx
#   GET /tareas/item/<int:id_tarea>  →  def obtener()  ·  roles: cualquiera con sesión  ·  service:
#       tarea_service.obtener()
#       en la app: cursosApi.js · tarea() → TareaDetalleView.jsx
#   POST /tareas/<int:id_carga>  →  def publicar()  ·  roles: DOCENTE  ·  service: tarea_service.publicar()
#       en la app: cursosApi.js · publicarTarea() → PublicarView.jsx
#   DELETE /tareas/item/<int:id_tarea>  →  def eliminar()  ·  roles: DOCENTE  ·  service:
#       tarea_service.eliminar()
#       en la app: cursosApi.js · eliminarTarea() → PestanaTareas.jsx
#   POST /tareas/item/<int:id_tarea>/entregar  →  def entregar()  ·  roles: ALUMNO  ·  service:
#       tarea_service.entregar()
#       en la app: cursosApi.js · entregarTarea() → TareaDetalleView.jsx
#   GET /tareas/item/<int:id_tarea>/entregas  →  def entregas()  ·  roles: DOCENTE  ·  service:
#       tarea_service.entregas()
#       en la app: cursosApi.js · entregas() → EntregasView.jsx
#   PATCH /tareas/entregas/<int:id_entrega>/calificar  →  def calificar()  ·  roles: DOCENTE  ·  service:
#       tarea_service.calificar()
#       en la app: cursosApi.js · calificarEntrega() → CalificarEntregaView.jsx
#
# Para modificar:
#   • Endpoint nuevo: copia un bloque completo (@bp.metodo + @jwt_required + def). La lógica va en el service, no
#       aquí.
#   • Cambiar quién puede usarlo: edita los roles de @jwt_required("ROL", ...). Vacío () = cualquiera con sesión.
#   • Filtro por URL (?campo=valor): campo = request.args.get("campo")  (importa request desde flask).
#   • Responder 201 al crear: return jsonify(...), 201.   El JSON del body se lee con json_requerido().
#   • Si cambias la URL aquí, cámbiala también en la app: src/services/api/<modulo>Api.js.
# <<< FIN GUÍA
"""Módulo Tareas y entregas.

GET    /tareas/<id_carga>                          ver las tareas (docente, alumnos del curso o ADMIN)
POST   /tareas/<id_carga>                          DOCENTE del curso: publica una tarea
DELETE /tareas/item/<id_tarea>                     DOCENTE del curso: borra (409 si ya tiene entregas)
POST   /tareas/item/<id_tarea>/entregar            ALUMNO del curso: entrega con un archivo y/o un enlace
GET    /tareas/item/<id_tarea>/entregas            DOCENTE del curso: quién entregó y quién no
PATCH  /tareas/entregas/<id_entrega>/calificar     DOCENTE del curso: nota 0-20 y observación

JSON:
    publicar:  {"titulo", "fecha_entrega": "2026-11-20T23:59", "bimestre", "descripcion"?, "archivo_url"?}
    entregar:  {"archivo_url"?: "https://...", "comentario"?}
    calificar: {"calificacion": 17, "observacion"?}

Con ARCHIVO (publicar y entregar): se envía como multipart/form-data con dos campos:
    datos   → el mismo JSON de arriba, como texto
    archivo → el archivo (PDF, Word, Excel, PowerPoint, imagen...; ver archivo_service.py)
Para entregar hace falta al menos uno: el archivo o el enlace.
"""
from flask import Blueprint, jsonify

from app.auth import jwt_required, usuario_actual
from app.offline import idempotente
from app.services import tarea_service
from app.utils import datos_y_archivo, json_requerido

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from flask import Blueprint, jsonify, request  # request.args.get("campo") lee ?campo=valor
from app.errors import ApiError  # raise ApiError(400, "mensaje")
# <<< FIN KIT DE IMPORTS

bp = Blueprint("tareas", __name__, url_prefix="/tareas")


# PISTA: GET /tareas/<int:id_carga> · roles: cualquiera con sesión → tarea_service.listar()
# PISTA: en la app: cursosApi.js · tareas() → PestanaTareas.jsx
@bp.get("/<int:id_carga>")
@jwt_required()
def listar(id_carga):
    return jsonify(tarea_service.listar(usuario_actual(), id_carga))


# PISTA: GET /tareas/item/<int:id_tarea> · roles: cualquiera con sesión → tarea_service.obtener()
# PISTA: en la app: cursosApi.js · tarea() → TareaDetalleView.jsx
@bp.get("/item/<int:id_tarea>")
@jwt_required()
def obtener(id_tarea):
    return jsonify(tarea_service.obtener(usuario_actual(), id_tarea))


# PISTA: POST /tareas/<int:id_carga> · roles: DOCENTE → tarea_service.publicar()
# PISTA: en la app: cursosApi.js · publicarTarea() → PublicarView.jsx
@bp.post("/<int:id_carga>")
@jwt_required("DOCENTE")
def publicar(id_carga):
    datos, archivo = datos_y_archivo()
    return jsonify(tarea_service.publicar(usuario_actual(), id_carga, datos, archivo)), 201


# PISTA: DELETE /tareas/item/<int:id_tarea> · roles: DOCENTE → tarea_service.eliminar()
# PISTA: en la app: cursosApi.js · eliminarTarea() → PestanaTareas.jsx
@bp.delete("/item/<int:id_tarea>")
@jwt_required("DOCENTE")
def eliminar(id_tarea):
    return jsonify(tarea_service.eliminar(usuario_actual(), id_tarea))


# PISTA: POST /tareas/item/<int:id_tarea>/entregar · roles: ALUMNO → tarea_service.entregar() · admite modo sin
#     conexión (@idempotente)
# PISTA: en la app: cursosApi.js · entregarTarea() → TareaDetalleView.jsx
@bp.post("/item/<int:id_tarea>/entregar")
@jwt_required("ALUMNO")
@idempotente
def entregar(id_tarea):
    datos, archivo = datos_y_archivo()
    respuesta, codigo = tarea_service.entregar(usuario_actual(), id_tarea, datos, archivo)
    return jsonify(respuesta), codigo


# PISTA: GET /tareas/item/<int:id_tarea>/entregas · roles: DOCENTE → tarea_service.entregas()
# PISTA: en la app: cursosApi.js · entregas() → EntregasView.jsx
@bp.get("/item/<int:id_tarea>/entregas")
@jwt_required("DOCENTE")
def entregas(id_tarea):
    return jsonify(tarea_service.entregas(usuario_actual(), id_tarea))


# PISTA: PATCH /tareas/entregas/<int:id_entrega>/calificar · roles: DOCENTE → tarea_service.calificar()
# PISTA: en la app: cursosApi.js · calificarEntrega() → CalificarEntregaView.jsx
@bp.patch("/entregas/<int:id_entrega>/calificar")
@jwt_required("DOCENTE")
def calificar(id_entrega):
    return jsonify(tarea_service.calificar(usuario_actual(), id_entrega, json_requerido()))
