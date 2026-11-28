# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Notificaciones push   ·   Capa: ROUTE · recibe la petición HTTP, revisa el token/rol y llama al service
# Cadena: [dispositivo_routes.py] → dispositivo_service.py → repositories → MySQL
# Prefijo de las URL: /dispositivos  (se registra en app/__init__.py)
#
# Endpoints de este archivo:
#   POST /dispositivos/token  →  def registrar_token()  ·  roles: cualquiera con sesión  ·  service:
#       dispositivo_service.registrar()
#       en la app: mensajesApi.js · registrarDispositivo() → SesionContext.jsx
#   DELETE /dispositivos/token  →  def eliminar_token()  ·  roles: cualquiera con sesión  ·  service:
#       dispositivo_service.eliminar()
#       en la app: mensajesApi.js · eliminarDispositivo() → MenuMas.jsx, SesionContext.jsx,
#           CambiarPasswordView.jsx, PerfilView.jsx
#
# Para modificar:
#   • Endpoint nuevo: copia un bloque completo (@bp.metodo + @jwt_required + def). La lógica va en el service, no
#       aquí.
#   • Cambiar quién puede usarlo: edita los roles de @jwt_required("ROL", ...). Vacío () = cualquiera con sesión.
#   • Filtro por URL (?campo=valor): campo = request.args.get("campo")  (importa request desde flask).
#   • Responder 201 al crear: return jsonify(...), 201.   El JSON del body se lee con json_requerido().
#   • Si cambias la URL aquí, cámbiala también en la app: src/services/api/<modulo>Api.js.
# <<< FIN GUÍA
"""Módulo Dispositivos: token de notificaciones push del celular.

POST   /dispositivos/token   registrar (201 si es nuevo, 200 si ya existía)
DELETE /dispositivos/token   dejar de enviar notificaciones a ese celular
"""
from flask import Blueprint, jsonify

from app.auth import jwt_required, usuario_actual
from app.services import dispositivo_service
from app.utils import json_requerido

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from flask import Blueprint, jsonify, request  # request.args.get("campo") lee ?campo=valor
from app.errors import ApiError  # raise ApiError(400, "mensaje")
# <<< FIN KIT DE IMPORTS

bp = Blueprint("dispositivos", __name__, url_prefix="/dispositivos")


# PISTA: POST /dispositivos/token · roles: cualquiera con sesión → dispositivo_service.registrar()
# PISTA: en la app: mensajesApi.js · registrarDispositivo() → SesionContext.jsx
@bp.post("/token")
@jwt_required()
def registrar_token():
    respuesta, codigo = dispositivo_service.registrar(usuario_actual(), json_requerido())
    return jsonify(respuesta), codigo


# PISTA: DELETE /dispositivos/token · roles: cualquiera con sesión → dispositivo_service.eliminar()
# PISTA: en la app: mensajesApi.js · eliminarDispositivo() → MenuMas.jsx, SesionContext.jsx,
#     CambiarPasswordView.jsx, PerfilView.jsx
@bp.delete("/token")
@jwt_required()
def eliminar_token():
    return jsonify(dispositivo_service.eliminar(usuario_actual(), json_requerido()))
