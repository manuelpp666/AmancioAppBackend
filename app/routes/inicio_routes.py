# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Inicio (panel por rol)   ·   Capa: ROUTE · recibe la petición HTTP, revisa el token/rol y llama al
#     service
# Cadena: [inicio_routes.py] → inicio_service.py → repositories → MySQL
# Prefijo de las URL: /inicio  (se registra en app/__init__.py)
#
# Endpoints de este archivo:
#   GET /inicio  →  def panel()  ·  roles: cualquiera con sesión  ·  service: inicio_service.panel()
#       en la app: perfilApi.js · inicio() → InicioView.jsx
#
# Para modificar:
#   • Endpoint nuevo: copia un bloque completo (@bp.metodo + @jwt_required + def). La lógica va en el service, no
#       aquí.
#   • Cambiar quién puede usarlo: edita los roles de @jwt_required("ROL", ...). Vacío () = cualquiera con sesión.
#   • Filtro por URL (?campo=valor): campo = request.args.get("campo")  (importa request desde flask).
#   • Responder 201 al crear: return jsonify(...), 201.   El JSON del body se lee con json_requerido().
#   • Si cambias la URL aquí, cámbiala también en la app: src/services/api/<modulo>Api.js.
# <<< FIN GUÍA
"""Módulo Panel de inicio.

GET /inicio    resumen del día según el rol del token (alumno, docente, auxiliar,
               psicólogo o administrador). Ver app/services/inicio_service.py.
"""
from flask import Blueprint, jsonify

from app.auth import jwt_required, usuario_actual
from app.services import inicio_service

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from flask import Blueprint, jsonify, request  # request.args.get("campo") lee ?campo=valor
from app.errors import ApiError  # raise ApiError(400, "mensaje")
# <<< FIN KIT DE IMPORTS

bp = Blueprint("inicio", __name__, url_prefix="/inicio")


# PISTA: GET /inicio · roles: cualquiera con sesión → inicio_service.panel()
# PISTA: en la app: perfilApi.js · inicio() → InicioView.jsx
@bp.get("")
@jwt_required()
def panel():
    return jsonify(inicio_service.panel(usuario_actual()))
