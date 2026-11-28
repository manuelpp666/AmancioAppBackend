# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Aula virtual · Clases virtuales   ·   Capa: ROUTE · recibe la petición HTTP, revisa el token/rol y
#     llama al service
# Cadena: [clase_routes.py] → clase_service.py → repositories → MySQL
# Prefijo de las URL: /clases  (se registra en app/__init__.py)
#
# Endpoints de este archivo:
#   GET /clases/<int:id_carga>  →  def listar()  ·  roles: cualquiera con sesión  ·  service:
#       clase_service.listar()
#       en la app: cursosApi.js · clases() → PestanaClases.jsx
#   POST /clases/<int:id_carga>  →  def crear()  ·  roles: DOCENTE  ·  service: clase_service.crear()
#       en la app: cursosApi.js · crearClase() → PublicarView.jsx
#   PUT /clases/item/<int:id_clase>  →  def editar()  ·  roles: DOCENTE  ·  service: clase_service.editar()
#       en la app: cursosApi.js · editarClase() → PublicarView.jsx
#   DELETE /clases/item/<int:id_clase>  →  def eliminar()  ·  roles: DOCENTE  ·  service:
#       clase_service.eliminar()
#       en la app: cursosApi.js · eliminarClase() → PestanaClases.jsx
#
# Para modificar:
#   • Endpoint nuevo: copia un bloque completo (@bp.metodo + @jwt_required + def). La lógica va en el service, no
#       aquí.
#   • Cambiar quién puede usarlo: edita los roles de @jwt_required("ROL", ...). Vacío () = cualquiera con sesión.
#   • Filtro por URL (?campo=valor): campo = request.args.get("campo")  (importa request desde flask).
#   • Responder 201 al crear: return jsonify(...), 201.   El JSON del body se lee con json_requerido().
#   • Si cambias la URL aquí, cámbiala también en la app: src/services/api/<modulo>Api.js.
# <<< FIN GUÍA
"""Módulo Clases virtuales: enlaces de clases en línea de cada curso.

GET    /clases/<id_carga>           ver (docente del curso, sus alumnos o ADMIN)
POST   /clases/<id_carga>           publicar (docente del curso)
PUT    /clases/item/<id_clase>      editar (docente del curso)
DELETE /clases/item/<id_clase>      borrar (docente del curso)

JSON de POST y PUT: {"fecha": "2026-10-20T10:00", "enlace": "https://...", "tema"?}
"""
from flask import Blueprint, jsonify

from app.auth import jwt_required, usuario_actual
from app.services import clase_service
from app.utils import json_requerido

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from flask import Blueprint, jsonify, request  # request.args.get("campo") lee ?campo=valor
from app.errors import ApiError  # raise ApiError(400, "mensaje")
# <<< FIN KIT DE IMPORTS

bp = Blueprint("clases", __name__, url_prefix="/clases")


# PISTA: GET /clases/<int:id_carga> · roles: cualquiera con sesión → clase_service.listar()
# PISTA: en la app: cursosApi.js · clases() → PestanaClases.jsx
@bp.get("/<int:id_carga>")
@jwt_required()
def listar(id_carga):
    return jsonify(clase_service.listar(usuario_actual(), id_carga))


# PISTA: POST /clases/<int:id_carga> · roles: DOCENTE → clase_service.crear()
# PISTA: en la app: cursosApi.js · crearClase() → PublicarView.jsx
@bp.post("/<int:id_carga>")
@jwt_required("DOCENTE")
def crear(id_carga):
    return jsonify(clase_service.crear(usuario_actual(), id_carga, json_requerido())), 201


# PISTA: PUT /clases/item/<int:id_clase> · roles: DOCENTE → clase_service.editar()
# PISTA: en la app: cursosApi.js · editarClase() → PublicarView.jsx
@bp.put("/item/<int:id_clase>")
@jwt_required("DOCENTE")
def editar(id_clase):
    return jsonify(clase_service.editar(usuario_actual(), id_clase, json_requerido()))


# PISTA: DELETE /clases/item/<int:id_clase> · roles: DOCENTE → clase_service.eliminar()
# PISTA: en la app: cursosApi.js · eliminarClase() → PestanaClases.jsx
@bp.delete("/item/<int:id_clase>")
@jwt_required("DOCENTE")
def eliminar(id_clase):
    return jsonify(clase_service.eliminar(usuario_actual(), id_clase))
