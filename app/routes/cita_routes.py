# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Citas de psicología   ·   Capa: ROUTE · recibe la petición HTTP, revisa el token/rol y llama al service
# Cadena: [cita_routes.py] → cita_service.py → repositories → MySQL
# Prefijo de las URL: /citas  (se registra en app/__init__.py)
#
# Endpoints de este archivo:
#   POST /citas  →  def solicitar()  ·  roles: ALUMNO  ·  service: cita_service.solicitar()
#       en la app: conductaApi.js · solicitarCita() → SolicitarCitaView.jsx
#   GET /citas/mis-citas  →  def mis_citas()  ·  roles: ALUMNO  ·  service: cita_service.mis_citas()
#       en la app: conductaApi.js · misCitas() → MisCitasView.jsx
#   GET /citas/agenda  →  def agenda()  ·  roles: PSICOLOGO  ·  service: cita_service.agenda()
#       en la app: conductaApi.js · agenda() → AgendaView.jsx
#   PATCH /citas/<int:id_cita>/programar  →  def programar()  ·  roles: PSICOLOGO  ·  service:
#       cita_service.programar()
#       en la app: conductaApi.js · programarCita() → CitaDetalleView.jsx
#   PATCH /citas/<int:id_cita>/completar  →  def completar()  ·  roles: PSICOLOGO  ·  service:
#       cita_service.completar()
#       en la app: conductaApi.js · completarCita() → CitaDetalleView.jsx
#   PATCH /citas/<int:id_cita>/cancelar  →  def cancelar()  ·  roles: PSICOLOGO  ·  service:
#       cita_service.cancelar()
#       en la app: conductaApi.js · cancelarCita() → CitaDetalleView.jsx
#   GET /citas/alumno/<int:id_alumno>  →  def historial_de_alumno()  ·  roles: PSICOLOGO  ·  service:
#       cita_service.historial_de_alumno()
#       en la app: conductaApi.js · historialCitas() → HistorialAlumnoView.jsx
#
# Para modificar:
#   • Endpoint nuevo: copia un bloque completo (@bp.metodo + @jwt_required + def). La lógica va en el service, no
#       aquí.
#   • Cambiar quién puede usarlo: edita los roles de @jwt_required("ROL", ...). Vacío () = cualquiera con sesión.
#   • Filtro por URL (?campo=valor): campo = request.args.get("campo")  (importa request desde flask).
#   • Responder 201 al crear: return jsonify(...), 201.   El JSON del body se lee con json_requerido().
#   • Si cambias la URL aquí, cámbiala también en la app: src/services/api/<modulo>Api.js.
# <<< FIN GUÍA
"""Módulo Citas de psicología.

POST  /citas                           ALUMNO: solicita una cita
GET   /citas/mis-citas                 ALUMNO: su historial
GET   /citas/agenda?fecha=<f>          PSICOLOGO: citas del día y solicitudes pendientes
PATCH /citas/<id_cita>/programar       PSICOLOGO: {"fecha_cita": "2026-10-20T10:00"}
PATCH /citas/<id_cita>/completar       PSICOLOGO: {"observacion": "..."}
PATCH /citas/<id_cita>/cancelar        PSICOLOGO: {"motivo": "..."}
GET   /citas/alumno/<id_alumno>        PSICOLOGO: historial completo del alumno (con observaciones)
"""
from flask import Blueprint, jsonify

from app.auth import jwt_required, usuario_actual
from app.offline import idempotente
from app.services import cita_service
from app.utils import fecha_de_query, json_requerido

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from flask import Blueprint, jsonify, request  # request.args.get("campo") lee ?campo=valor
from app.errors import ApiError  # raise ApiError(400, "mensaje")
# <<< FIN KIT DE IMPORTS

bp = Blueprint("citas", __name__, url_prefix="/citas")


# PISTA: POST /citas · roles: ALUMNO → cita_service.solicitar() · admite modo sin conexión (@idempotente)
# PISTA: en la app: conductaApi.js · solicitarCita() → SolicitarCitaView.jsx
@bp.post("")
@jwt_required("ALUMNO")
@idempotente
def solicitar():
    return jsonify(cita_service.solicitar(usuario_actual(), json_requerido())), 201


# PISTA: GET /citas/mis-citas · roles: ALUMNO → cita_service.mis_citas()
# PISTA: en la app: conductaApi.js · misCitas() → MisCitasView.jsx
@bp.get("/mis-citas")
@jwt_required("ALUMNO")
def mis_citas():
    return jsonify(cita_service.mis_citas(usuario_actual()))


# PISTA: GET /citas/agenda · roles: PSICOLOGO → cita_service.agenda() · lee ?fecha
# PISTA: en la app: conductaApi.js · agenda() → AgendaView.jsx
@bp.get("/agenda")
@jwt_required("PSICOLOGO")
def agenda():
    return jsonify(cita_service.agenda(fecha_de_query()))


# PISTA: PATCH /citas/<int:id_cita>/programar · roles: PSICOLOGO → cita_service.programar()
# PISTA: en la app: conductaApi.js · programarCita() → CitaDetalleView.jsx
@bp.patch("/<int:id_cita>/programar")
@jwt_required("PSICOLOGO")
def programar(id_cita):
    return jsonify(cita_service.programar(usuario_actual(), id_cita, json_requerido()))


# PISTA: PATCH /citas/<int:id_cita>/completar · roles: PSICOLOGO → cita_service.completar()
# PISTA: en la app: conductaApi.js · completarCita() → CitaDetalleView.jsx
@bp.patch("/<int:id_cita>/completar")
@jwt_required("PSICOLOGO")
def completar(id_cita):
    return jsonify(cita_service.completar(id_cita, json_requerido()))


# PISTA: PATCH /citas/<int:id_cita>/cancelar · roles: PSICOLOGO → cita_service.cancelar()
# PISTA: en la app: conductaApi.js · cancelarCita() → CitaDetalleView.jsx
@bp.patch("/<int:id_cita>/cancelar")
@jwt_required("PSICOLOGO")
def cancelar(id_cita):
    return jsonify(cita_service.cancelar(id_cita, json_requerido()))


# PISTA: GET /citas/alumno/<int:id_alumno> · roles: PSICOLOGO → cita_service.historial_de_alumno()
# PISTA: en la app: conductaApi.js · historialCitas() → HistorialAlumnoView.jsx
@bp.get("/alumno/<int:id_alumno>")
@jwt_required("PSICOLOGO")
def historial_de_alumno(id_alumno):
    return jsonify(cita_service.historial_de_alumno(id_alumno))
