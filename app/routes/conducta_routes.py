# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Conducta   ·   Capa: ROUTE · recibe la petición HTTP, revisa el token/rol y llama al service
# Cadena: [conducta_routes.py] → conducta_service.py → repositories → MySQL
# Prefijo de las URL: /conducta  (se registra en app/__init__.py)
#
# Endpoints de este archivo:
#   GET /conducta/faltas  →  def faltas()  ·  roles: cualquiera con sesión  ·  service:
#       conducta_service.catalogo()
#       en la app: conductaApi.js · faltas() → RegistrarReporteView.jsx, CatalogoFaltasView.jsx
#   POST /conducta/reportes  →  def registrar_reporte()  ·  roles: AUXILIAR  ·  service:
#       conducta_service.registrar_reporte()
#       en la app: conductaApi.js · registrarReporte() → RegistrarReporteView.jsx
#   PATCH /conducta/reportes/<int:id_reporte>/anular  →  def anular_reporte()  ·  roles: AUXILIAR, ADMIN  ·
#       service: conducta_service.anular_reporte()
#       en la app: conductaApi.js · anularReporte() → ConductaAlumnoView.jsx
#   GET /conducta/alumno/<int:id_alumno>  →  def estado_conducta()  ·  roles: cualquiera con sesión  ·  service:
#       conducta_service.estado_conducta()
#       en la app: conductaApi.js · estadoAlumno() → ConductaAlumnoView.jsx, MiConductaView.jsx
#
# Para modificar:
#   • Endpoint nuevo: copia un bloque completo (@bp.metodo + @jwt_required + def). La lógica va en el service, no
#       aquí.
#   • Cambiar quién puede usarlo: edita los roles de @jwt_required("ROL", ...). Vacío () = cualquiera con sesión.
#   • Filtro por URL (?campo=valor): campo = request.args.get("campo")  (importa request desde flask).
#   • Responder 201 al crear: return jsonify(...), 201.   El JSON del body se lee con json_requerido().
#   • Si cambias la URL aquí, cámbiala también en la app: src/services/api/<modulo>Api.js.
# <<< FIN GUÍA
"""Módulo Conducta.

GET   /conducta/faltas                          catálogo de faltas (cualquiera con sesión)
POST  /conducta/reportes                        AUXILIAR: registra un reporte
PATCH /conducta/reportes/<id_reporte>/anular    AUXILIAR o ADMIN: anula con motivo
GET   /conducta/alumno/<id_alumno>              nota de conducta y reportes (el propio alumno o el personal)

JSON de POST /reportes:
    {"id_alumno": 1, "id_falta": 3, "descripcion": "...", "fecha"?: "2026-10-13",
     "evidencia_url"?: "https://..."}
"""
from flask import Blueprint, jsonify

from app.auth import jwt_required, usuario_actual
from app.offline import idempotente
from app.services import conducta_service
from app.utils import json_requerido

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from flask import Blueprint, jsonify, request  # request.args.get("campo") lee ?campo=valor
from app.errors import ApiError  # raise ApiError(400, "mensaje")
# <<< FIN KIT DE IMPORTS

bp = Blueprint("conducta", __name__, url_prefix="/conducta")


# PISTA: GET /conducta/faltas · roles: cualquiera con sesión → conducta_service.catalogo()
# PISTA: en la app: conductaApi.js · faltas() → RegistrarReporteView.jsx, CatalogoFaltasView.jsx
@bp.get("/faltas")
@jwt_required()
def faltas():
    return jsonify(conducta_service.catalogo())


# PISTA: POST /conducta/reportes · roles: AUXILIAR → conducta_service.registrar_reporte() · admite modo sin
#     conexión (@idempotente)
# PISTA: en la app: conductaApi.js · registrarReporte() → RegistrarReporteView.jsx
@bp.post("/reportes")
@jwt_required("AUXILIAR")
@idempotente
def registrar_reporte():
    return jsonify(conducta_service.registrar_reporte(usuario_actual(), json_requerido())), 201


# PISTA: PATCH /conducta/reportes/<int:id_reporte>/anular · roles: AUXILIAR, ADMIN →
#     conducta_service.anular_reporte()
# PISTA: en la app: conductaApi.js · anularReporte() → ConductaAlumnoView.jsx
@bp.patch("/reportes/<int:id_reporte>/anular")
@jwt_required("AUXILIAR", "ADMIN")
def anular_reporte(id_reporte):
    return jsonify(conducta_service.anular_reporte(usuario_actual(), id_reporte, json_requerido()))


# PISTA: GET /conducta/alumno/<int:id_alumno> · roles: cualquiera con sesión → conducta_service.estado_conducta()
# PISTA: en la app: conductaApi.js · estadoAlumno() → ConductaAlumnoView.jsx, MiConductaView.jsx
@bp.get("/alumno/<int:id_alumno>")
@jwt_required()
def estado_conducta(id_alumno):
    return jsonify(conducta_service.estado_conducta(usuario_actual(), id_alumno))
