# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Mensajería   ·   Capa: ROUTE · recibe la petición HTTP, revisa el token/rol y llama al service
# Cadena: [mensaje_routes.py] → mensaje_service.py → repositories → MySQL
# Prefijo de las URL: /mensajes  (se registra en app/__init__.py)
#
# Endpoints de este archivo:
#   GET /mensajes/contactos  →  def contactos()  ·  roles: cualquiera con sesión  ·  service:
#       mensaje_service.contactos()
#       en la app: mensajesApi.js · contactos() → ContactosView.jsx
#   GET /mensajes/conversaciones  →  def conversaciones()  ·  roles: cualquiera con sesión  ·  service:
#       mensaje_service.conversaciones()
#       en la app: mensajesApi.js · conversaciones() → useChatViewModel.js, ChatView.jsx, MensajesView.jsx
#   POST /mensajes/conversaciones  →  def iniciar()  ·  roles: cualquiera con sesión  ·  service:
#       mensaje_service.iniciar()
#       en la app: mensajesApi.js · iniciar()
#   GET /mensajes/conversaciones/<int:id_conversacion>  →  def ver()  ·  roles: cualquiera con sesión  ·
#       service: mensaje_service.ver()
#       en la app: mensajesApi.js · conversacion() → useChatViewModel.js, ChatView.jsx
#   POST /mensajes/conversaciones/<int:id_conversacion>  →  def enviar()  ·  roles: cualquiera con sesión  ·
#       service: mensaje_service.enviar()
#       en la app: mensajesApi.js · responder()
#   PATCH /mensajes/conversaciones/<int:id_conversacion>/leido  →  def marcar_leidos()  ·  roles: cualquiera con
#       sesión  ·  service: mensaje_service.marcar_leidos()
#       en la app: mensajesApi.js · marcarLeida() → useChatViewModel.js, ChatView.jsx
#
# Para modificar:
#   • Endpoint nuevo: copia un bloque completo (@bp.metodo + @jwt_required + def). La lógica va en el service, no
#       aquí.
#   • Cambiar quién puede usarlo: edita los roles de @jwt_required("ROL", ...). Vacío () = cualquiera con sesión.
#   • Filtro por URL (?campo=valor): campo = request.args.get("campo")  (importa request desde flask).
#   • Responder 201 al crear: return jsonify(...), 201.   El JSON del body se lee con json_requerido().
#   • Si cambias la URL aquí, cámbiala también en la app: src/services/api/<modulo>Api.js.
# <<< FIN GUÍA
"""Módulo Mensajería interna (chat entre dos usuarios).

GET   /mensajes/contactos                      con quién puedo iniciar una conversación
GET   /mensajes/conversaciones                 mis conversaciones (último mensaje y no leídos)
POST  /mensajes/conversaciones                 escribir a un contacto (201 nueva / 200 ya existía)
GET   /mensajes/conversaciones/<id>            los mensajes de una conversación
GET   /mensajes/conversaciones/<id>?desde=<id_mensaje>   solo los mensajes NUEVOS (tiempo real)
POST  /mensajes/conversaciones/<id>            responder en una conversación
PATCH /mensajes/conversaciones/<id>/leido      marcar como leídos los mensajes recibidos

JSON:
    iniciar:   {"id_usuario": 5, "contenido": "Hola profesor..."}
    responder: {"contenido": "..."}
Los POST aceptan la cabecera X-Id-Operacion (envío sin conexión, ver app/offline.py).

TIEMPO REAL: con el chat abierto, la app pregunta cada pocos segundos por los mensajes
nuevos (?desde=<id del último mensaje que tiene>). La respuesta es pequeña: solo lo
nuevo y `leidos_hasta` (hasta qué mensaje mío ya leyó el otro, para el "leído").
Con la app cerrada, el aviso llega como notificación push.
"""
from flask import Blueprint, jsonify, request

from app.auth import jwt_required, usuario_actual
from app.offline import idempotente
from app.services import mensaje_service
from app.utils import json_requerido

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from flask import Blueprint, jsonify, request  # request.args.get("campo") lee ?campo=valor
from app.errors import ApiError  # raise ApiError(400, "mensaje")
# <<< FIN KIT DE IMPORTS

bp = Blueprint("mensajes", __name__, url_prefix="/mensajes")


# PISTA: GET /mensajes/contactos · roles: cualquiera con sesión → mensaje_service.contactos()
# PISTA: en la app: mensajesApi.js · contactos() → ContactosView.jsx
@bp.get("/contactos")
@jwt_required()
def contactos():
    return jsonify(mensaje_service.contactos(usuario_actual()))


# PISTA: GET /mensajes/conversaciones · roles: cualquiera con sesión → mensaje_service.conversaciones()
# PISTA: en la app: mensajesApi.js · conversaciones() → useChatViewModel.js, ChatView.jsx, MensajesView.jsx
@bp.get("/conversaciones")
@jwt_required()
def conversaciones():
    return jsonify(mensaje_service.conversaciones(usuario_actual()))


# PISTA: POST /mensajes/conversaciones · roles: cualquiera con sesión → mensaje_service.iniciar() · admite modo
#     sin conexión (@idempotente)
# PISTA: en la app: mensajesApi.js · iniciar()
@bp.post("/conversaciones")
@jwt_required()
@idempotente
def iniciar():
    respuesta, codigo = mensaje_service.iniciar(usuario_actual(), json_requerido())
    return jsonify(respuesta), codigo


# PISTA: GET /mensajes/conversaciones/<int:id_conversacion> · roles: cualquiera con sesión →
#     mensaje_service.ver() · lee ?desde
# PISTA: en la app: mensajesApi.js · conversacion() → useChatViewModel.js, ChatView.jsx
@bp.get("/conversaciones/<int:id_conversacion>")
@jwt_required()
def ver(id_conversacion):
    desde = request.args.get("desde", type=int)      # None = toda la conversación
    return jsonify(mensaje_service.ver(usuario_actual(), id_conversacion, desde))


# PISTA: POST /mensajes/conversaciones/<int:id_conversacion> · roles: cualquiera con sesión →
#     mensaje_service.enviar() · admite modo sin conexión (@idempotente)
# PISTA: en la app: mensajesApi.js · responder()
@bp.post("/conversaciones/<int:id_conversacion>")
@jwt_required()
@idempotente
def enviar(id_conversacion):
    return jsonify(mensaje_service.enviar(usuario_actual(), id_conversacion, json_requerido())), 201


# PISTA: PATCH /mensajes/conversaciones/<int:id_conversacion>/leido · roles: cualquiera con sesión →
#     mensaje_service.marcar_leidos()
# PISTA: en la app: mensajesApi.js · marcarLeida() → useChatViewModel.js, ChatView.jsx
@bp.patch("/conversaciones/<int:id_conversacion>/leido")
@jwt_required()
def marcar_leidos(id_conversacion):
    return jsonify(mensaje_service.marcar_leidos(usuario_actual(), id_conversacion))
