# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Notas   ·   Capa: ROUTE · recibe la petición HTTP, revisa el token/rol y llama al service
# Cadena: [nota_routes.py] → nota_service.py → repositories → MySQL
# Prefijo de las URL: /notas  (se registra en app/__init__.py)
#
# Endpoints de este archivo:
#   GET /notas/<int:id_carga>  →  def notas_del_curso()  ·  roles: DOCENTE, ADMIN  ·  service:
#       nota_service.notas_del_curso()
#       en la app: notasApi.js · delCurso() → useNotasCursoViewModel.js, NotasCursoView.jsx
#   POST /notas/<int:id_carga>  →  def registrar_notas()  ·  roles: DOCENTE  ·  service:
#       nota_service.registrar_notas()
#       en la app: notasApi.js · registrar() → useNotasCursoViewModel.js, NotasCursoView.jsx
#   POST /notas/<int:id_carga>/cerrar-bimestre  →  def cerrar_bimestre()  ·  roles: DOCENTE  ·  service:
#       nota_service.cerrar_bimestre()
#       en la app: notasApi.js · cerrarBimestre() → useNotasCursoViewModel.js, NotasCursoView.jsx
#   GET /notas/mis-notas  →  def mis_notas()  ·  roles: ALUMNO  ·  service: nota_service.mis_notas()
#       en la app: notasApi.js · misNotas() → MisNotasView.jsx
#   GET /notas/mi-libreta  →  def mi_libreta()  ·  roles: ALUMNO  ·  service: nota_service.mi_libreta()
#       en la app: notasApi.js · miLibreta() → MisNotasView.jsx
#
# Para modificar:
#   • Endpoint nuevo: copia un bloque completo (@bp.metodo + @jwt_required + def). La lógica va en el service, no
#       aquí.
#   • Cambiar quién puede usarlo: edita los roles de @jwt_required("ROL", ...). Vacío () = cualquiera con sesión.
#   • Filtro por URL (?campo=valor): campo = request.args.get("campo")  (importa request desde flask).
#   • Responder 201 al crear: return jsonify(...), 201.   El JSON del body se lee con json_requerido().
#   • Si cambias la URL aquí, cámbiala también en la app: src/services/api/<modulo>Api.js.
# <<< FIN GUÍA
"""Módulo Notas y libreta.

GET  /notas/<id_carga>?bimestre=<n>        DOCENTE del curso (o ADMIN): registro de notas del curso
POST /notas/<id_carga>                     DOCENTE del curso: registra las notas de una evaluación
POST /notas/<id_carga>/cerrar-bimestre     DOCENTE del curso: cierra el bimestre (pasa a la libreta)
GET  /notas/mis-notas?bimestre=<n>         ALUMNO: sus cursos con evaluaciones y promedio
GET  /notas/mi-libreta                     ALUMNO: promedios de los bimestres cerrados

Si no se indica ?bimestre, se usa el bimestre en curso.

JSON de POST /notas/<id_carga>:
    {"bimestre": 3, "evaluacion": "Práctica 1",
     "notas": [{"id_alumno": 1, "valor": 15.5}, {"id_alumno": 3, "valor": 18}]}
JSON de /cerrar-bimestre:  {"bimestre": 3}
"""
from flask import Blueprint, jsonify, request

from app.auth import jwt_required, usuario_actual
from app.offline import idempotente
from app.services import nota_service
from app.utils import json_requerido

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from flask import Blueprint, jsonify, request  # request.args.get("campo") lee ?campo=valor
from app.errors import ApiError  # raise ApiError(400, "mensaje")
# <<< FIN KIT DE IMPORTS

bp = Blueprint("notas", __name__, url_prefix="/notas")


# PISTA: GET /notas/<int:id_carga> · roles: DOCENTE, ADMIN → nota_service.notas_del_curso() · lee ?bimestre
# PISTA: en la app: notasApi.js · delCurso() → useNotasCursoViewModel.js, NotasCursoView.jsx
@bp.get("/<int:id_carga>")
@jwt_required("DOCENTE", "ADMIN")
def notas_del_curso(id_carga):
    bimestre = request.args.get("bimestre", type=int)
    return jsonify(nota_service.notas_del_curso(usuario_actual(), id_carga, bimestre))


# PISTA: POST /notas/<int:id_carga> · roles: DOCENTE → nota_service.registrar_notas() · admite modo sin conexión
#     (@idempotente)
# PISTA: en la app: notasApi.js · registrar() → useNotasCursoViewModel.js, NotasCursoView.jsx
@bp.post("/<int:id_carga>")
@jwt_required("DOCENTE")
@idempotente
def registrar_notas(id_carga):
    return jsonify(nota_service.registrar_notas(usuario_actual(), id_carga, json_requerido())), 201


# PISTA: POST /notas/<int:id_carga>/cerrar-bimestre · roles: DOCENTE → nota_service.cerrar_bimestre()
# PISTA: en la app: notasApi.js · cerrarBimestre() → useNotasCursoViewModel.js, NotasCursoView.jsx
@bp.post("/<int:id_carga>/cerrar-bimestre")
@jwt_required("DOCENTE")
def cerrar_bimestre(id_carga):
    return jsonify(nota_service.cerrar_bimestre(usuario_actual(), id_carga, json_requerido()))


# PISTA: GET /notas/mis-notas · roles: ALUMNO → nota_service.mis_notas() · lee ?bimestre
# PISTA: en la app: notasApi.js · misNotas() → MisNotasView.jsx
@bp.get("/mis-notas")
@jwt_required("ALUMNO")
def mis_notas():
    bimestre = request.args.get("bimestre", type=int)
    return jsonify(nota_service.mis_notas(usuario_actual(), bimestre))


# PISTA: GET /notas/mi-libreta · roles: ALUMNO → nota_service.mi_libreta()
# PISTA: en la app: notasApi.js · miLibreta() → MisNotasView.jsx
@bp.get("/mi-libreta")
@jwt_required("ALUMNO")
def mi_libreta():
    return jsonify(nota_service.mi_libreta(usuario_actual()))
