# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Sesión (login)   ·   Capa: ROUTE · recibe la petición HTTP, revisa el token/rol y llama al service
# Cadena: [auth_routes.py] → auth_service.py → repositories → MySQL
# Prefijo de las URL: /usuarios  (se registra en app/__init__.py)
#
# Endpoints de este archivo:
#   POST /usuarios/login  →  def login()  ·  roles: público (sin token)  ·  service: auth_service.login()
#       en la app: authApi.js · login() → SesionContext.jsx, LoginView.jsx
#   GET /usuarios/mis-permisos  →  def mis_permisos()  ·  roles: cualquiera con sesión  ·  service:
#       auth_service.mis_permisos()
#       en la app: authApi.js · misPermisos()
#   POST /usuarios/logout  →  def logout()  ·  roles: cualquiera con sesión  ·  service: auth_service.logout()
#       en la app: authApi.js · logout() → MenuMas.jsx, SesionContext.jsx, CambiarPasswordView.jsx,
#           PerfilView.jsx
#
# Para modificar:
#   • Endpoint nuevo: copia un bloque completo (@bp.metodo + @jwt_required + def). La lógica va en el service, no
#       aquí.
#   • Cambiar quién puede usarlo: edita los roles de @jwt_required("ROL", ...). Vacío () = cualquiera con sesión.
#   • Filtro por URL (?campo=valor): campo = request.args.get("campo")  (importa request desde flask).
#   • Responder 201 al crear: return jsonify(...), 201.   El JSON del body se lee con json_requerido().
#   • Si cambias la URL aquí, cámbiala también en la app: src/services/api/<modulo>Api.js.
# <<< FIN GUÍA
"""Módulo Usuarios: iniciar sesión, consultar permisos y cerrar sesión.

POST /usuarios/login          público: usuario + contraseña → token
GET  /usuarios/mis-permisos   requiere token
POST /usuarios/logout         requiere token
"""
from flask import Blueprint, jsonify, request

from app.auth import jwt_required, usuario_actual
from app.services import auth_service
from app.utils import json_requerido

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from flask import Blueprint, jsonify, request  # request.args.get("campo") lee ?campo=valor
from app.errors import ApiError  # raise ApiError(400, "mensaje")
# <<< FIN KIT DE IMPORTS

bp = Blueprint("usuarios", __name__, url_prefix="/usuarios")


# PISTA: POST /usuarios/login · roles: público (sin token) → auth_service.login()
# PISTA: en la app: authApi.js · login() → SesionContext.jsx, LoginView.jsx
@bp.post("/login")
def login():
    return jsonify(auth_service.login(json_requerido()))


# PISTA: GET /usuarios/mis-permisos · roles: cualquiera con sesión → auth_service.mis_permisos()
# PISTA: en la app: authApi.js · misPermisos()
@bp.get("/mis-permisos")
@jwt_required()
def mis_permisos():
    return jsonify(auth_service.mis_permisos(usuario_actual()))


# PISTA: POST /usuarios/logout · roles: cualquiera con sesión → auth_service.logout()
# PISTA: en la app: authApi.js · logout() → MenuMas.jsx, SesionContext.jsx, CambiarPasswordView.jsx,
#     PerfilView.jsx
@bp.post("/logout")
@jwt_required()
def logout():
    datos = request.get_json(silent=True) or {}   # el cuerpo es opcional
    return jsonify(auth_service.logout(usuario_actual(), datos))
