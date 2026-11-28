# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Modo sin conexión   ·   Capa: ROUTE · recibe la petición HTTP, revisa el token/rol y llama al service
# Cadena: [offline_routes.py] → offline_service.py → repositories → MySQL
# Prefijo de las URL: /offline  (se registra en app/__init__.py)
#
# Endpoints de este archivo:
#   GET /offline/operaciones/<id_operacion>  →  def consultar_operacion()  ·  roles: cualquiera con sesión  ·
#       service: offline_service.consultar()
#
# Para modificar:
#   • Endpoint nuevo: copia un bloque completo (@bp.metodo + @jwt_required + def). La lógica va en el service, no
#       aquí.
#   • Cambiar quién puede usarlo: edita los roles de @jwt_required("ROL", ...). Vacío () = cualquiera con sesión.
#   • Filtro por URL (?campo=valor): campo = request.args.get("campo")  (importa request desde flask).
#   • Responder 201 al crear: return jsonify(...), 201.   El JSON del body se lee con json_requerido().
#   • Si cambias la URL aquí, cámbiala también en la app: src/services/api/<modulo>Api.js.
# <<< FIN GUÍA
"""Módulo Sin conexión (offline).

GET /offline/operaciones/<id_operacion>   ¿la API ya procesó esta operación? (200 sí / 404 no)

Las operaciones se envían con la cabecera X-Id-Operacion a las rutas marcadas con
@idempotente (ver app/offline.py): entregar tarea, asistencia por lote, reporte de
conducta, solicitar cita, registrar notas y enviar mensajes.
"""
from flask import Blueprint, jsonify

from app.auth import jwt_required, usuario_actual
from app.services import offline_service

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from flask import Blueprint, jsonify, request  # request.args.get("campo") lee ?campo=valor
from app.errors import ApiError  # raise ApiError(400, "mensaje")
# <<< FIN KIT DE IMPORTS

bp = Blueprint("offline", __name__, url_prefix="/offline")


# PISTA: GET /offline/operaciones/<id_operacion> · roles: cualquiera con sesión → offline_service.consultar()
# PISTA: en la app: no se usa desde la app (se prueba en Postman)
@bp.get("/operaciones/<id_operacion>")
@jwt_required()
def consultar_operacion(id_operacion):
    return jsonify(offline_service.consultar(usuario_actual(), id_operacion))
