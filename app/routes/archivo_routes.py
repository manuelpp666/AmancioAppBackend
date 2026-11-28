# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Archivos subidos   ·   Capa: ROUTE · recibe la petición HTTP, revisa el token/rol y llama al service
# Cadena: [archivo_routes.py] → archivo_service.py → repositories → MySQL
# Prefijo de las URL: /archivos  (se registra en app/__init__.py)
#
# Endpoints de este archivo:
#   GET /archivos/<int:id_archivo>  →  def abrir()  ·  roles: público (sin token)  ·  service:
#       archivo_service.para_abrir()
#
# Para modificar:
#   • Endpoint nuevo: copia un bloque completo (@bp.metodo + @jwt_required + def). La lógica va en el service, no
#       aquí.
#   • Cambiar quién puede usarlo: edita los roles de @jwt_required("ROL", ...). Vacío () = cualquiera con sesión.
#   • Filtro por URL (?campo=valor): campo = request.args.get("campo")  (importa request desde flask).
#   • Responder 201 al crear: return jsonify(...), 201.   El JSON del body se lee con json_requerido().
#   • Si cambias la URL aquí, cámbiala también en la app: src/services/api/<modulo>Api.js.
# <<< FIN GUÍA
"""Módulo Archivos: abrir un archivo subido (enunciado de una tarea o entrega de un alumno).

GET /archivos/<id_archivo>?token=<token>     devuelve el archivo

No usa el JWT de la sesión: el `token` viene dentro de la `url` que la API devuelve
junto con cada tarea o entrega (ver app/services/archivo_service.py). Así el archivo
se puede abrir directamente en el navegador del celular.
"""
from flask import Blueprint, request, send_file

from app.services import archivo_service

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from flask import Blueprint, jsonify, request  # request.args.get("campo") lee ?campo=valor
from app.errors import ApiError  # raise ApiError(400, "mensaje")
# <<< FIN KIT DE IMPORTS

bp = Blueprint("archivos", __name__, url_prefix="/archivos")


# PISTA: GET /archivos/<int:id_archivo> · roles: público (sin token) → archivo_service.para_abrir() · lee ?token
# PISTA: en la app: no se usa desde la app (se prueba en Postman)
@bp.get("/<int:id_archivo>")
def abrir(id_archivo):
    archivo = archivo_service.para_abrir(id_archivo, request.args.get("token"))
    respuesta = send_file(
        archivo["ruta"],
        mimetype=archivo["tipo"],
        download_name=archivo["nombre"],
        as_attachment=not archivo["en_navegador"],    # PDF e imágenes se ven; el resto se descarga
        max_age=0,
    )
    respuesta.headers["X-Content-Type-Options"] = "nosniff"
    respuesta.headers["Cache-Control"] = "private, no-store"
    return respuesta
