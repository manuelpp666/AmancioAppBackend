# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Horario   ·   Capa: ROUTE · recibe la petición HTTP, revisa el token/rol y llama al service
# Cadena: [horario_routes.py] → horario_service.py → repositories → MySQL
# Prefijo de las URL: /horario  (se registra en app/__init__.py)
#
# Endpoints de este archivo:
#   GET /horario/mi-horario  →  def mi_horario()  ·  roles: ALUMNO, DOCENTE  ·  service:
#       horario_service.mi_horario()
#       en la app: academicoApi.js · miHorario() → HorarioView.jsx
#
# Para modificar:
#   • Endpoint nuevo: copia un bloque completo (@bp.metodo + @jwt_required + def). La lógica va en el service, no
#       aquí.
#   • Cambiar quién puede usarlo: edita los roles de @jwt_required("ROL", ...). Vacío () = cualquiera con sesión.
#   • Filtro por URL (?campo=valor): campo = request.args.get("campo")  (importa request desde flask).
#   • Responder 201 al crear: return jsonify(...), 201.   El JSON del body se lee con json_requerido().
#   • Si cambias la URL aquí, cámbiala también en la app: src/services/api/<modulo>Api.js.
# <<< FIN GUÍA
"""Módulo Horario escolar.

GET /horario/mi-horario     ALUMNO: horario de su sección · DOCENTE: horario de sus cursos
"""
from flask import Blueprint, jsonify

from app.auth import jwt_required, usuario_actual
from app.services import horario_service

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from flask import Blueprint, jsonify, request  # request.args.get("campo") lee ?campo=valor
from app.errors import ApiError  # raise ApiError(400, "mensaje")
# <<< FIN KIT DE IMPORTS

bp = Blueprint("horario", __name__, url_prefix="/horario")


# PISTA: GET /horario/mi-horario · roles: ALUMNO, DOCENTE → horario_service.mi_horario()
# PISTA: en la app: academicoApi.js · miHorario() → HorarioView.jsx
@bp.get("/mi-horario")
@jwt_required("ALUMNO", "DOCENTE")
def mi_horario():
    return jsonify(horario_service.mi_horario(usuario_actual()))
