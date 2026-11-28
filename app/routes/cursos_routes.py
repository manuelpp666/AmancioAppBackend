# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Aula virtual · Cursos   ·   Capa: ROUTE · recibe la petición HTTP, revisa el token/rol y llama al
#     service
# Cadena: [cursos_routes.py] → cursos_service.py → repositories → MySQL
# Prefijo de las URL: /cursos  (se registra en app/__init__.py)
#
# Endpoints de este archivo:
#   GET /cursos/mis-cursos  →  def mis_cursos()  ·  roles: ALUMNO, DOCENTE  ·  service:
#       cursos_service.mis_cursos()
#       en la app: cursosApi.js · misCursos() → CursosView.jsx
#   GET /cursos/<int:id_carga>/alumnos  →  def alumnos_del_curso()  ·  roles: DOCENTE, ADMIN  ·  service:
#       cursos_service.alumnos_del_curso()
#       en la app: cursosApi.js · alumnos() → PestanaAlumnos.jsx
#
# Para modificar:
#   • Endpoint nuevo: copia un bloque completo (@bp.metodo + @jwt_required + def). La lógica va en el service, no
#       aquí.
#   • Cambiar quién puede usarlo: edita los roles de @jwt_required("ROL", ...). Vacío () = cualquiera con sesión.
#   • Filtro por URL (?campo=valor): campo = request.args.get("campo")  (importa request desde flask).
#   • Responder 201 al crear: return jsonify(...), 201.   El JSON del body se lee con json_requerido().
#   • Si cambias la URL aquí, cámbiala también en la app: src/services/api/<modulo>Api.js.
# <<< FIN GUÍA
"""Módulo Mis cursos.

GET /cursos/mis-cursos              alumno: cursos de su sección · docente: cursos que dicta
GET /cursos/<id_carga>/alumnos      docente del curso (o ADMIN): alumnos matriculados
"""
from flask import Blueprint, jsonify

from app.auth import jwt_required, usuario_actual
from app.services import cursos_service

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from flask import Blueprint, jsonify, request  # request.args.get("campo") lee ?campo=valor
from app.errors import ApiError  # raise ApiError(400, "mensaje")
# <<< FIN KIT DE IMPORTS

bp = Blueprint("cursos", __name__, url_prefix="/cursos")


# PISTA: GET /cursos/mis-cursos · roles: ALUMNO, DOCENTE → cursos_service.mis_cursos()
# PISTA: en la app: cursosApi.js · misCursos() → CursosView.jsx
@bp.get("/mis-cursos")
@jwt_required("ALUMNO", "DOCENTE")
def mis_cursos():
    return jsonify(cursos_service.mis_cursos(usuario_actual()))


# PISTA: GET /cursos/<int:id_carga>/alumnos · roles: DOCENTE, ADMIN → cursos_service.alumnos_del_curso()
# PISTA: en la app: cursosApi.js · alumnos() → PestanaAlumnos.jsx
@bp.get("/<int:id_carga>/alumnos")
@jwt_required("DOCENTE", "ADMIN")
def alumnos_del_curso(id_carga):
    return jsonify(cursos_service.alumnos_del_curso(usuario_actual(), id_carga))
