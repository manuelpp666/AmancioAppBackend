# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Notificaciones (avisos)   ·   Capa: ROUTE · recibe la petición HTTP, revisa el token/rol y llama al
#     service
# Cadena: [notificacion_routes.py] → notificacion_service.py → repositories → MySQL
# Prefijo de las URL: /notificaciones  (se registra en app/__init__.py)
#
# Endpoints de este archivo:
#   GET /notificaciones  →  def mis_notificaciones()  ·  roles: cualquiera con sesión  ·  service:
#       notificacion_service.mis_notificaciones()
#       en la app: mensajesApi.js · notificaciones() → NotificacionesView.jsx
#   PATCH /notificaciones/<int:id_notificacion>/leida  →  def marcar_leida()  ·  roles: cualquiera con sesión  ·
#       service: notificacion_service.marcar_leida()
#       en la app: mensajesApi.js · marcarNotificacionLeida() → abrirNotificacion.js, NotificacionesView.jsx
#   PATCH /notificaciones/leer-todas  →  def marcar_todas()  ·  roles: cualquiera con sesión  ·  service:
#       notificacion_service.marcar_todas()
#       en la app: mensajesApi.js · marcarTodasLeidas() → NotificacionesView.jsx
#   GET /notificaciones/contadores  →  def contadores()  ·  roles: cualquiera con sesión  ·  service:
#       notificacion_service.contadores()
#       en la app: mensajesApi.js · contadores() → SesionContext.jsx
#   GET /notificaciones/preferencias  →  def preferencias()  ·  roles: cualquiera con sesión  ·  service:
#       notificacion_service.preferencias()
#       en la app: mensajesApi.js · preferencias() → AjustesNotificacionesView.jsx
#   PUT /notificaciones/preferencias  →  def guardar_preferencias()  ·  roles: cualquiera con sesión  ·  service:
#       notificacion_service.guardar_preferencias()
#       en la app: mensajesApi.js · guardarPreferencias() → AjustesNotificacionesView.jsx
#
# Para modificar:
#   • Endpoint nuevo: copia un bloque completo (@bp.metodo + @jwt_required + def). La lógica va en el service, no
#       aquí.
#   • Cambiar quién puede usarlo: edita los roles de @jwt_required("ROL", ...). Vacío () = cualquiera con sesión.
#   • Filtro por URL (?campo=valor): campo = request.args.get("campo")  (importa request desde flask).
#   • Responder 201 al crear: return jsonify(...), 201.   El JSON del body se lee con json_requerido().
#   • Si cambias la URL aquí, cámbiala también en la app: src/services/api/<modulo>Api.js.
# <<< FIN GUÍA
"""Módulo Notificaciones: la bandeja de avisos de cada usuario.

GET   /notificaciones?solo_no_leidas=1      mis notificaciones (las 50 más recientes)
PATCH /notificaciones/<id>/leida            marcar una como leída (solo las propias)
PATCH /notificaciones/leer-todas            marcar todas como leídas
GET   /notificaciones/contadores            {mensajes_no_leidos, notificaciones_no_leidas} (globos del menú)
GET   /notificaciones/preferencias          qué notificaciones push recibo (y los tipos que existen)
PUT   /notificaciones/preferencias          silenciar o limitar las notificaciones push

JSON de preferencias (todo opcional; lo que no se envía queda igual):
    {"silenciar_todo": false, "tipos_silenciados": ["CLASE"], "pausar_horas": 8,
     "no_molestar_desde": "22:00", "no_molestar_hasta": "07:00"}

Las notificaciones las crean los otros módulos (nueva tarea, calificación, cita
programada, nuevo mensaje...). Ver app/services/notificacion_service.py.
"""
from flask import Blueprint, jsonify, request

from app.auth import jwt_required, usuario_actual
from app.services import notificacion_service
from app.utils import json_requerido

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from flask import Blueprint, jsonify, request  # request.args.get("campo") lee ?campo=valor
from app.errors import ApiError  # raise ApiError(400, "mensaje")
# <<< FIN KIT DE IMPORTS

bp = Blueprint("notificaciones", __name__, url_prefix="/notificaciones")


# PISTA: GET /notificaciones · roles: cualquiera con sesión → notificacion_service.mis_notificaciones() · lee
#     ?solo_no_leidas
# PISTA: en la app: mensajesApi.js · notificaciones() → NotificacionesView.jsx
@bp.get("")
@jwt_required()
def mis_notificaciones():
    solo_no_leidas = request.args.get("solo_no_leidas") in ("1", "true")
    return jsonify(notificacion_service.mis_notificaciones(usuario_actual(), solo_no_leidas))


# PISTA: PATCH /notificaciones/<int:id_notificacion>/leida · roles: cualquiera con sesión →
#     notificacion_service.marcar_leida()
# PISTA: en la app: mensajesApi.js · marcarNotificacionLeida() → abrirNotificacion.js, NotificacionesView.jsx
@bp.patch("/<int:id_notificacion>/leida")
@jwt_required()
def marcar_leida(id_notificacion):
    return jsonify(notificacion_service.marcar_leida(usuario_actual(), id_notificacion))


# PISTA: PATCH /notificaciones/leer-todas · roles: cualquiera con sesión → notificacion_service.marcar_todas()
# PISTA: en la app: mensajesApi.js · marcarTodasLeidas() → NotificacionesView.jsx
@bp.patch("/leer-todas")
@jwt_required()
def marcar_todas():
    return jsonify(notificacion_service.marcar_todas(usuario_actual()))


# PISTA: GET /notificaciones/contadores · roles: cualquiera con sesión → notificacion_service.contadores()
# PISTA: en la app: mensajesApi.js · contadores() → SesionContext.jsx
@bp.get("/contadores")
@jwt_required()
def contadores():
    """Solo los números de no leídos (la app los pide cada pocos segundos para los globos)."""
    return jsonify(notificacion_service.contadores(usuario_actual()))


# PISTA: GET /notificaciones/preferencias · roles: cualquiera con sesión → notificacion_service.preferencias()
# PISTA: en la app: mensajesApi.js · preferencias() → AjustesNotificacionesView.jsx
@bp.get("/preferencias")
@jwt_required()
def preferencias():
    return jsonify(notificacion_service.preferencias(usuario_actual()))


# PISTA: PUT /notificaciones/preferencias · roles: cualquiera con sesión →
#     notificacion_service.guardar_preferencias()
# PISTA: en la app: mensajesApi.js · guardarPreferencias() → AjustesNotificacionesView.jsx
@bp.put("/preferencias")
@jwt_required()
def guardar_preferencias():
    return jsonify(notificacion_service.guardar_preferencias(usuario_actual(), json_requerido()))
