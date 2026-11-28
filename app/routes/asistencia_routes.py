# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Asistencia   ·   Capa: ROUTE · recibe la petición HTTP, revisa el token/rol y llama al service
# Cadena: [asistencia_routes.py] → asistencia_service.py → repositories → MySQL
# Prefijo de las URL: /asistencia  (se registra en app/__init__.py)
#
# Endpoints de este archivo:
#   POST /asistencia/lote  →  def registrar_lote()  ·  roles: AUXILIAR  ·  service:
#       asistencia_service.registrar_lote()
#       en la app: asistenciaApi.js · registrarLote() → useRegistroAsistenciaViewModel.js,
#           RegistrarAsistenciaView.jsx
#   GET /asistencia/seccion/<int:id_seccion>  →  def de_seccion()  ·  roles: AUXILIAR, DOCENTE, ADMIN  ·
#       service: asistencia_service.de_seccion()
#       en la app: asistenciaApi.js · deSeccion() → useRegistroAsistenciaViewModel.js,
#           RegistrarAsistenciaView.jsx
#   GET /asistencia/mia  →  def mi_asistencia()  ·  roles: ALUMNO  ·  service: asistencia_service.mi_asistencia()
#       en la app: asistenciaApi.js · mia() → MiAsistenciaView.jsx
#   GET /asistencia/seccion/<int:id_seccion>/resumen  →  def resumen_de_seccion()  ·  roles: AUXILIAR, DOCENTE,
#       ADMIN  ·  service: asistencia_service.resumen_de_seccion()
#       en la app: asistenciaApi.js · resumen() → ReporteAsistenciaView.jsx, useRegistroAsistenciaViewModel.js,
#           RegistrarAsistenciaView.jsx, ConductaView.jsx
#
# Para modificar:
#   • Endpoint nuevo: copia un bloque completo (@bp.metodo + @jwt_required + def). La lógica va en el service, no
#       aquí.
#   • Cambiar quién puede usarlo: edita los roles de @jwt_required("ROL", ...). Vacío () = cualquiera con sesión.
#   • Filtro por URL (?campo=valor): campo = request.args.get("campo")  (importa request desde flask).
#   • Responder 201 al crear: return jsonify(...), 201.   El JSON del body se lee con json_requerido().
#   • Si cambias la URL aquí, cámbiala también en la app: src/services/api/<modulo>Api.js.
# <<< FIN GUÍA
"""Módulo Asistencia.

POST /asistencia/lote                               AUXILIAR: registra toda una sección (transacción)
GET  /asistencia/seccion/<id_seccion>?fecha=<f>     AUXILIAR, DOCENTE, ADMIN: asistencia de un día
GET  /asistencia/mia                                ALUMNO: su historial y resumen
GET  /asistencia/seccion/<id_seccion>/resumen?desde=<f>&hasta=<f>
                                                    AUXILIAR, DOCENTE, ADMIN: P/T/F/J y % por alumno

JSON de /lote:
    {"id_seccion": 2, "fecha": "2026-10-13",
     "registros": [{"id_alumno": 1, "estado": "P"},
                   {"id_alumno": 3, "estado": "T", "observacion": "Llegó 8:15"},
                   {"id_alumno": 4, "estado": "J", "estado_original": "F"}]}
    J = justificada; estado_original = lo que se justificó (T tardanza o F falta).
"""
from flask import Blueprint, jsonify

from app.auth import jwt_required, usuario_actual
from app.offline import idempotente
from app.services import asistencia_service
from app.utils import fecha_de_query, json_requerido

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from flask import Blueprint, jsonify, request  # request.args.get("campo") lee ?campo=valor
from app.errors import ApiError  # raise ApiError(400, "mensaje")
# <<< FIN KIT DE IMPORTS

bp = Blueprint("asistencia", __name__, url_prefix="/asistencia")


# PISTA: POST /asistencia/lote · roles: AUXILIAR → asistencia_service.registrar_lote() · admite modo sin conexión
#     (@idempotente)
# PISTA: en la app: asistenciaApi.js · registrarLote() → useRegistroAsistenciaViewModel.js,
#     RegistrarAsistenciaView.jsx
@bp.post("/lote")
@jwt_required("AUXILIAR")
@idempotente
def registrar_lote():
    return jsonify(asistencia_service.registrar_lote(json_requerido())), 201


# PISTA: GET /asistencia/seccion/<int:id_seccion> · roles: AUXILIAR, DOCENTE, ADMIN →
#     asistencia_service.de_seccion() · lee ?fecha
# PISTA: en la app: asistenciaApi.js · deSeccion() → useRegistroAsistenciaViewModel.js,
#     RegistrarAsistenciaView.jsx
@bp.get("/seccion/<int:id_seccion>")
@jwt_required("AUXILIAR", "DOCENTE", "ADMIN")
def de_seccion(id_seccion):
    return jsonify(asistencia_service.de_seccion(id_seccion, fecha_de_query()))


# PISTA: GET /asistencia/mia · roles: ALUMNO → asistencia_service.mi_asistencia()
# PISTA: en la app: asistenciaApi.js · mia() → MiAsistenciaView.jsx
@bp.get("/mia")
@jwt_required("ALUMNO")
def mi_asistencia():
    return jsonify(asistencia_service.mi_asistencia(usuario_actual()))


# PISTA: GET /asistencia/seccion/<int:id_seccion>/resumen · roles: AUXILIAR, DOCENTE, ADMIN →
#     asistencia_service.resumen_de_seccion() · lee ?desde, ?hasta
# PISTA: en la app: asistenciaApi.js · resumen() → ReporteAsistenciaView.jsx, useRegistroAsistenciaViewModel.js,
#     RegistrarAsistenciaView.jsx, ConductaView.jsx
@bp.get("/seccion/<int:id_seccion>/resumen")
@jwt_required("AUXILIAR", "DOCENTE", "ADMIN")
def resumen_de_seccion(id_seccion):
    return jsonify(asistencia_service.resumen_de_seccion(
        id_seccion, fecha_de_query("desde"), fecha_de_query("hasta")))
