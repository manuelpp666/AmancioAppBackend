# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Perfil   ·   Capa: ROUTE · recibe la petición HTTP, revisa el token/rol y llama al service
# Cadena: [perfil_routes.py] → perfil_service.py → repositories → MySQL
# Prefijo de las URL: /perfil  (se registra en app/__init__.py)
#
# Endpoints de este archivo:
#   GET /perfil/mi-perfil/<username>  →  def mi_perfil()  ·  roles: cualquiera con sesión  ·  service:
#       perfil_service.ver_perfil()
#       en la app: perfilApi.js · miPerfil() → MiConductaView.jsx, PerfilView.jsx
#   GET /perfil/mi-matricula  →  def mi_matricula()  ·  roles: ALUMNO  ·  service: perfil_service.ver_matricula()
#       en la app: perfilApi.js · miMatricula() → PerfilView.jsx
#   PATCH /perfil/contacto/<username>  →  def actualizar_contacto()  ·  roles: cualquiera con sesión  ·  service:
#       perfil_service.actualizar_contacto()
#       en la app: perfilApi.js · actualizarContacto() → EditarPerfilView.jsx
#   PATCH /perfil/alumno/<username>/direccion  →  def actualizar_direccion()  ·  roles: ALUMNO  ·  service:
#       perfil_service.actualizar_direccion()
#       en la app: perfilApi.js · actualizarDireccion() → EditarPerfilView.jsx
#   PATCH /perfil/alumno/<username>/medicos  →  def actualizar_medicos()  ·  roles: ALUMNO  ·  service:
#       perfil_service.actualizar_medicos()
#       en la app: perfilApi.js · actualizarMedicos() → EditarPerfilView.jsx
#   POST /perfil/auth/change-password  →  def change_password()  ·  roles: cualquiera con sesión  ·  service:
#       perfil_service.cambiar_password()
#       en la app: authApi.js · cambiarPassword() → SesionContext.jsx, CambiarPasswordView.jsx
#
# Para modificar:
#   • Endpoint nuevo: copia un bloque completo (@bp.metodo + @jwt_required + def). La lógica va en el service, no
#       aquí.
#   • Cambiar quién puede usarlo: edita los roles de @jwt_required("ROL", ...). Vacío () = cualquiera con sesión.
#   • Filtro por URL (?campo=valor): campo = request.args.get("campo")  (importa request desde flask).
#   • Responder 201 al crear: return jsonify(...), 201.   El JSON del body se lee con json_requerido().
#   • Si cambias la URL aquí, cámbiala también en la app: src/services/api/<modulo>Api.js.
# <<< FIN GUÍA
"""Módulo Perfil: ver los datos propios y la matrícula, editarlos y cambiar la contraseña.

GET   /perfil/mi-perfil/<username>            el propio, o cualquiera si es ADMIN
GET   /perfil/mi-matricula                    ALUMNO: nivel, grado, sección y condición del año activo
PATCH /perfil/contacto/<username>             teléfono y/o correo
PATCH /perfil/alumno/<username>/direccion     solo ALUMNO
PATCH /perfil/alumno/<username>/medicos       solo ALUMNO
POST  /perfil/auth/change-password            cambiar la contraseña (también en el primer ingreso)
"""
from flask import Blueprint, jsonify

from app.auth import jwt_required, usuario_actual
from app.services import perfil_service
from app.utils import json_requerido

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from flask import Blueprint, jsonify, request  # request.args.get("campo") lee ?campo=valor
from app.errors import ApiError  # raise ApiError(400, "mensaje")
# <<< FIN KIT DE IMPORTS

bp = Blueprint("perfil", __name__, url_prefix="/perfil")


# PISTA: GET /perfil/mi-perfil/<username> · roles: cualquiera con sesión → perfil_service.ver_perfil()
# PISTA: en la app: perfilApi.js · miPerfil() → MiConductaView.jsx, PerfilView.jsx
@bp.get("/mi-perfil/<username>")
@jwt_required()
def mi_perfil(username):
    return jsonify(perfil_service.ver_perfil(usuario_actual(), username))


# PISTA: GET /perfil/mi-matricula · roles: ALUMNO → perfil_service.ver_matricula()
# PISTA: en la app: perfilApi.js · miMatricula() → PerfilView.jsx
@bp.get("/mi-matricula")
@jwt_required("ALUMNO")
def mi_matricula():
    return jsonify(perfil_service.ver_matricula(usuario_actual()))


# PISTA: PATCH /perfil/contacto/<username> · roles: cualquiera con sesión → perfil_service.actualizar_contacto()
# PISTA: en la app: perfilApi.js · actualizarContacto() → EditarPerfilView.jsx
@bp.patch("/contacto/<username>")
@jwt_required()
def actualizar_contacto(username):
    return jsonify(perfil_service.actualizar_contacto(usuario_actual(), username, json_requerido()))


# PISTA: PATCH /perfil/alumno/<username>/direccion · roles: ALUMNO → perfil_service.actualizar_direccion()
# PISTA: en la app: perfilApi.js · actualizarDireccion() → EditarPerfilView.jsx
@bp.patch("/alumno/<username>/direccion")
@jwt_required("ALUMNO")
def actualizar_direccion(username):
    return jsonify(perfil_service.actualizar_direccion(usuario_actual(), username, json_requerido()))


# PISTA: PATCH /perfil/alumno/<username>/medicos · roles: ALUMNO → perfil_service.actualizar_medicos()
# PISTA: en la app: perfilApi.js · actualizarMedicos() → EditarPerfilView.jsx
@bp.patch("/alumno/<username>/medicos")
@jwt_required("ALUMNO")
def actualizar_medicos(username):
    return jsonify(perfil_service.actualizar_medicos(usuario_actual(), username, json_requerido()))


# PISTA: POST /perfil/auth/change-password · roles: cualquiera con sesión → perfil_service.cambiar_password()
# PISTA: en la app: authApi.js · cambiarPassword() → SesionContext.jsx, CambiarPasswordView.jsx
@bp.post("/auth/change-password")
@jwt_required()
def change_password():
    return jsonify(perfil_service.cambiar_password(usuario_actual(), json_requerido()))
