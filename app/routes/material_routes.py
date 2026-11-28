# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Aula virtual · Materiales   ·   Capa: ROUTE · recibe la petición HTTP, revisa el token/rol y llama al
#     service
# Cadena: [material_routes.py] → material_service.py → repositories → MySQL
# Prefijo de las URL: /material  (se registra en app/__init__.py)
#
# Endpoints de este archivo:
#   GET /material/<int:id_carga>  →  def listar()  ·  roles: cualquiera con sesión  ·  service:
#       material_service.listar()
#       en la app: cursosApi.js · materiales() → PestanaMateriales.jsx
#   POST /material/<int:id_carga>  →  def publicar()  ·  roles: DOCENTE  ·  service: material_service.publicar()
#       en la app: cursosApi.js · publicarMaterial() → PublicarView.jsx
#   PUT /material/item/<int:id_material>  →  def editar()  ·  roles: DOCENTE  ·  service:
#       material_service.editar()
#       en la app: cursosApi.js · editarMaterial() → PublicarView.jsx
#   DELETE /material/item/<int:id_material>  →  def eliminar()  ·  roles: DOCENTE  ·  service:
#       material_service.eliminar()
#       en la app: cursosApi.js · eliminarMaterial() → PestanaMateriales.jsx
#
# Para modificar:
#   • Endpoint nuevo: copia un bloque completo (@bp.metodo + @jwt_required + def). La lógica va en el service, no
#       aquí.
#   • Cambiar quién puede usarlo: edita los roles de @jwt_required("ROL", ...). Vacío () = cualquiera con sesión.
#   • Filtro por URL (?campo=valor): campo = request.args.get("campo")  (importa request desde flask).
#   • Responder 201 al crear: return jsonify(...), 201.   El JSON del body se lee con json_requerido().
#   • Si cambias la URL aquí, cámbiala también en la app: src/services/api/<modulo>Api.js.
# <<< FIN GUÍA
"""Módulo Material de clase.

GET    /material/<id_carga>?bimestre=<n>   ver (docente del curso, sus alumnos o ADMIN)
POST   /material/<id_carga>                publicar (docente del curso)
PUT    /material/item/<id_material>        editar (docente del curso)
DELETE /material/item/<id_material>        borrar (docente del curso)

JSON de POST y PUT: {"titulo", "bimestre" (1-4), "descripcion"?, "archivo_url"?}
"""
from flask import Blueprint, jsonify, request

from app.auth import jwt_required, usuario_actual
from app.services import material_service
from app.utils import json_requerido

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from flask import Blueprint, jsonify, request  # request.args.get("campo") lee ?campo=valor
from app.errors import ApiError  # raise ApiError(400, "mensaje")
# <<< FIN KIT DE IMPORTS

bp = Blueprint("material", __name__, url_prefix="/material")


# PISTA: GET /material/<int:id_carga> · roles: cualquiera con sesión → material_service.listar() · lee ?bimestre
# PISTA: en la app: cursosApi.js · materiales() → PestanaMateriales.jsx
@bp.get("/<int:id_carga>")
@jwt_required()
def listar(id_carga):
    bimestre = request.args.get("bimestre", type=int)   # ?bimestre=2 (opcional)
    return jsonify(material_service.listar(usuario_actual(), id_carga, bimestre))


# PISTA: POST /material/<int:id_carga> · roles: DOCENTE → material_service.publicar()
# PISTA: en la app: cursosApi.js · publicarMaterial() → PublicarView.jsx
@bp.post("/<int:id_carga>")
@jwt_required("DOCENTE")
def publicar(id_carga):
    return jsonify(material_service.publicar(usuario_actual(), id_carga, json_requerido())), 201


# PISTA: PUT /material/item/<int:id_material> · roles: DOCENTE → material_service.editar()
# PISTA: en la app: cursosApi.js · editarMaterial() → PublicarView.jsx
@bp.put("/item/<int:id_material>")
@jwt_required("DOCENTE")
def editar(id_material):
    return jsonify(material_service.editar(usuario_actual(), id_material, json_requerido()))


# PISTA: DELETE /material/item/<int:id_material> · roles: DOCENTE → material_service.eliminar()
# PISTA: en la app: cursosApi.js · eliminarMaterial() → PestanaMateriales.jsx
@bp.delete("/item/<int:id_material>")
@jwt_required("DOCENTE")
def eliminar(id_material):
    return jsonify(material_service.eliminar(usuario_actual(), id_material))
