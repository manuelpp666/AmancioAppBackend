# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Académico (año y secciones)   ·   Capa: ROUTE · recibe la petición HTTP, revisa el token/rol y llama al
#     service
# Cadena: [academico_routes.py] → academico_service.py → repositories → MySQL
# Prefijo de las URL: /academico  (se registra en app/__init__.py)
#
# Endpoints de este archivo:
#   GET /academico/anio-activo  →  def anio_activo()  ·  roles: cualquiera con sesión  ·  service:
#       academico_service.ver_anio_activo()
#       en la app: academicoApi.js · anioActivo() → useNotasCursoViewModel.js, NotasCursoView.jsx,
#           MisNotasView.jsx, PublicarView.jsx
#   GET /academico/grados  →  def grados()  ·  roles: cualquiera con sesión  ·  service:
#       academico_service.grados()
#   GET /academico/secciones  →  def secciones()  ·  roles: cualquiera con sesión  ·  service:
#       academico_service.secciones()
#       en la app: academicoApi.js · secciones() → useRegistroAsistenciaViewModel.js,
#           RegistrarAsistenciaView.jsx, ConductaView.jsx, ReporteAsistenciaView.jsx
#   GET /academico/cursos  →  def cursos()  ·  roles: cualquiera con sesión  ·  service:
#       academico_service.cursos()
#
# Para modificar:
#   • Endpoint nuevo: copia un bloque completo (@bp.metodo + @jwt_required + def). La lógica va en el service, no
#       aquí.
#   • Cambiar quién puede usarlo: edita los roles de @jwt_required("ROL", ...). Vacío () = cualquiera con sesión.
#   • Filtro por URL (?campo=valor): campo = request.args.get("campo")  (importa request desde flask).
#   • Responder 201 al crear: return jsonify(...), 201.   El JSON del body se lee con json_requerido().
#   • Si cambias la URL aquí, cámbiala también en la app: src/services/api/<modulo>Api.js.
# <<< FIN GUÍA
"""Módulo Catálogo académico: listas de solo lectura (requieren iniciar sesión).

GET /academico/anio-activo              año escolar actual con sus 4 bimestres
GET /academico/grados                   niveles con sus grados
GET /academico/secciones?grado=<id>     secciones del año actual (filtro opcional)
GET /academico/cursos                   cursos con su área
"""
from flask import Blueprint, jsonify, request

from app.auth import jwt_required
from app.services import academico_service

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from flask import Blueprint, jsonify, request  # request.args.get("campo") lee ?campo=valor
from app.errors import ApiError  # raise ApiError(400, "mensaje")
# <<< FIN KIT DE IMPORTS

bp = Blueprint("academico", __name__, url_prefix="/academico")


# PISTA: GET /academico/anio-activo · roles: cualquiera con sesión → academico_service.ver_anio_activo()
# PISTA: en la app: academicoApi.js · anioActivo() → useNotasCursoViewModel.js, NotasCursoView.jsx,
#     MisNotasView.jsx, PublicarView.jsx
@bp.get("/anio-activo")
@jwt_required()
def anio_activo():
    return jsonify(academico_service.ver_anio_activo())


# PISTA: GET /academico/grados · roles: cualquiera con sesión → academico_service.grados()
# PISTA: en la app: no se usa desde la app (se prueba en Postman)
@bp.get("/grados")
@jwt_required()
def grados():
    return jsonify(academico_service.grados())


# PISTA: GET /academico/secciones · roles: cualquiera con sesión → academico_service.secciones() · lee ?grado
# PISTA: en la app: academicoApi.js · secciones() → useRegistroAsistenciaViewModel.js,
#     RegistrarAsistenciaView.jsx, ConductaView.jsx, ReporteAsistenciaView.jsx
@bp.get("/secciones")
@jwt_required()
def secciones():
    id_grado = request.args.get("grado", type=int)   # ?grado=9 (opcional)
    return jsonify(academico_service.secciones(id_grado))


# PISTA: GET /academico/cursos · roles: cualquiera con sesión → academico_service.cursos()
# PISTA: en la app: no se usa desde la app (se prueba en Postman)
@bp.get("/cursos")
@jwt_required()
def cursos():
    return jsonify(academico_service.cursos())
