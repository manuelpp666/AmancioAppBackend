# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Citas de psicología   ·   Capa: SERVICE · reglas del negocio: valida los datos, lanza los errores
#     (400/403/404/409) y guarda
# Cadena: routes → [cita_service.py] → cita_repository.py, perfil_repository.py → MySQL
#
# Funciones (← quién la llama):
#   _buscar()  ← programar(), completar(), cancelar()
#   _exigir_estado()  ← programar(), completar(), cancelar()
#   solicitar()  ← POST /citas
#   mis_citas()  ← GET /citas/mis-citas
#   agenda()  ← GET /citas/agenda
#   programar()  ← PATCH /citas/<int:id_cita>/programar
#   completar()  ← PATCH /citas/<int:id_cita>/completar
#   cancelar()  ← PATCH /citas/<int:id_cita>/cancelar
#   historial_de_alumno()  ← GET /citas/alumno/<int:id_alumno>
#
# Para modificar:
#   • Regla nueva → dentro de la función: if <condición>: raise ApiError(400|403|404|409, "mensaje").
#   • Validar un campo del JSON → texto()/entero()/numero()/fecha()/fecha_hora()/enlace()/lista() de app/utils.py
#     (ej.: texto(datos, "campo", minimo=1, maximo=100, requerido=False)). Cambia minimo/maximo para la regla.
#   • Campo nuevo → léelo aquí y pásalo como parámetro a la función del repository (y agrega la columna).
#   • Guardar: db = get_db(); try: ...; db.commit()  except: db.rollback(); raise.
#   • El texto de cada error es lo que la app muestra al usuario (en un Aviso rojo).
# <<< FIN GUÍA
"""Reglas de las citas de psicología.

Ciclo de vida de una cita:
    PENDIENTE  (el alumno la solicita)
        ↓ el psicólogo la programa (y puede reprogramarla)
    PROGRAMADA
        ↓ el psicólogo la atiende y escribe su observación
    ATENDIDA
Una cita PENDIENTE o PROGRAMADA también puede pasar a CANCELADA.

La observación del psicólogo es reservada: el alumno no la ve.
"""
from datetime import date, datetime

from app.database import get_db
from app.errors import ApiError
from app.repositories import cita_repository, perfil_repository
from app.services import notificacion_service
from app.utils import fecha_hora, texto

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from datetime import date, datetime, timedelta  # date.today(), datetime.now(), timedelta(days=7)
from app.errors import ApiError  # raise ApiError(400 | 403 | 404 | 409, "mensaje")
from app.utils import enlace, entero, fecha, fecha_hora, lista, numero, texto  # validan datos["campo"] (400 si falla)
# <<< FIN KIT DE IMPORTS


# PISTA: _buscar() ← programar(), completar(), cancelar()
# PISTA: errores: 404 «Cita no encontrada»
# PISTA: usa cita_repository.buscar()
def _buscar(id_cita: int) -> dict:
    cita = cita_repository.buscar(id_cita)
    if cita is None:
        raise ApiError(404, "Cita no encontrada")
    return cita


# PISTA: _exigir_estado() ← programar(), completar(), cancelar()
# PISTA: errores: 409 «La cita está {cita['estado']} y no permite esta acción»
def _exigir_estado(cita: dict, *permitidos: str) -> None:
    """Error 409 si la cita no está en uno de los estados que permiten la acción."""
    if cita["estado"] not in permitidos:
        raise ApiError(409, f"La cita está {cita['estado']} y no permite esta acción")


# --- Alumno ---------------------------------------------------------------------

# PISTA: solicitar() ← POST /citas · se ve en la app: SolicitarCitaView.jsx
# PISTA: valida: motivo (texto minimo=5, maximo=200); disponibilidad (texto minimo=0, maximo=200,
#     requerido=False)
# PISTA: errores: 404 «Datos de alumno no encontrados» · 409 «Ya tienes una cita pendiente o programada»
# PISTA: usa perfil_repository.alumno_por_usuario(), cita_repository.contar_activas(), cita_repository.crear() ·
#     guarda en la BD (commit)
def solicitar(usuario: dict, datos: dict) -> dict:
    motivo = texto(datos, "motivo", minimo=5, maximo=200)
    disponibilidad = texto(datos, "disponibilidad", minimo=0, maximo=200, requerido=False) or None

    alumno = perfil_repository.alumno_por_usuario(usuario["id"])
    if alumno is None:
        raise ApiError(404, "Datos de alumno no encontrados")
    # Regla: solo una cita activa (pendiente o programada) a la vez.
    if cita_repository.contar_activas(alumno["id_alumno"]) > 0:
        raise ApiError(409, "Ya tienes una cita pendiente o programada")

    # PISTA: desde aquí se escribe en la BD: commit() guarda todo; si algo falla, rollback() lo deshace.
    db = get_db()
    try:
        id_cita = cita_repository.crear(alumno["id_alumno"], motivo, disponibilidad)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"message": "Cita solicitada", "id_cita": id_cita}


# PISTA: mis_citas() ← GET /citas/mis-citas · se ve en la app: MisCitasView.jsx
# PISTA: errores: 404 «Datos de alumno no encontrados»
# PISTA: usa perfil_repository.alumno_por_usuario(), cita_repository.de_alumno()
def mis_citas(usuario: dict) -> list:
    alumno = perfil_repository.alumno_por_usuario(usuario["id"])
    if alumno is None:
        raise ApiError(404, "Datos de alumno no encontrados")
    return cita_repository.de_alumno(alumno["id_alumno"])


# --- Psicólogo -----------------------------------------------------------------

# PISTA: agenda() ← GET /citas/agenda · se ve en la app: AgendaView.jsx
# PISTA: usa cita_repository.del_dia(), cita_repository.pendientes()
def agenda(dia=None) -> dict:
    """Citas del día (por defecto, hoy) y solicitudes que aún no tienen fecha."""
    dia = dia or date.today()
    return {
        "fecha": dia,
        "citas": cita_repository.del_dia(dia),
        "pendientes": cita_repository.pendientes(),
    }


# PISTA: programar() ← PATCH /citas/<int:id_cita>/programar · se ve en la app: CitaDetalleView.jsx
# PISTA: valida: fecha_cita (fecha_hora)
# PISTA: errores: 400 «La cita debe programarse en una fecha y hora futuras» · 404 «Datos de psicólogo no
#     encontrados»
# PISTA: usa perfil_repository.psicologo_por_usuario(), cita_repository.programar() · guarda en la BD (commit) ·
#     envía notificación
def programar(usuario: dict, id_cita: int, datos: dict) -> dict:
    """Programa una cita pendiente o reprograma una ya programada."""
    fecha_cita = fecha_hora(datos, "fecha_cita")
    if fecha_cita <= datetime.now():
        raise ApiError(400, "La cita debe programarse en una fecha y hora futuras")

    cita = _buscar(id_cita)
    _exigir_estado(cita, "PENDIENTE", "PROGRAMADA")
    psicologo = perfil_repository.psicologo_por_usuario(usuario["id"])
    if psicologo is None:
        raise ApiError(404, "Datos de psicólogo no encontrados")

    # PISTA: desde aquí se escribe en la BD: commit() guarda todo; si algo falla, rollback() lo deshace.
    db = get_db()
    try:
        cita_repository.programar(id_cita, fecha_cita, psicologo["id_psicologo"])
        accion = "reprogramada" if cita["estado"] == "PROGRAMADA" else "programada"
        notificacion_service.notificar_alumno(
            cita["id_alumno"], "CITA", f"Cita {accion}",
            f"Tu cita con psicología es el {fecha_cita:%d/%m a las %H:%M}", id_cita)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"message": f"Cita {accion}", "fecha_cita": fecha_cita}


# PISTA: completar() ← PATCH /citas/<int:id_cita>/completar · se ve en la app: CitaDetalleView.jsx
# PISTA: valida: observacion (texto minimo=3, maximo=2000)
# PISTA: usa cita_repository.completar() · guarda en la BD (commit)
def completar(id_cita: int, datos: dict) -> dict:
    observacion = texto(datos, "observacion", minimo=3, maximo=2000)
    cita = _buscar(id_cita)
    _exigir_estado(cita, "PROGRAMADA")

    # PISTA: desde aquí se escribe en la BD: commit() guarda todo; si algo falla, rollback() lo deshace.
    db = get_db()
    try:
        cita_repository.completar(id_cita, observacion)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"message": "Cita atendida"}


# PISTA: cancelar() ← PATCH /citas/<int:id_cita>/cancelar · se ve en la app: CitaDetalleView.jsx
# PISTA: valida: motivo (texto minimo=5, maximo=300)
# PISTA: usa cita_repository.cancelar() · guarda en la BD (commit) · envía notificación
def cancelar(id_cita: int, datos: dict) -> dict:
    motivo = texto(datos, "motivo", minimo=5, maximo=300)
    cita = _buscar(id_cita)
    _exigir_estado(cita, "PENDIENTE", "PROGRAMADA")

    # PISTA: desde aquí se escribe en la BD: commit() guarda todo; si algo falla, rollback() lo deshace.
    db = get_db()
    try:
        cita_repository.cancelar(id_cita, motivo)
        notificacion_service.notificar_alumno(cita["id_alumno"], "CITA", "Cita cancelada", motivo, id_cita)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"message": "Cita cancelada"}


# PISTA: historial_de_alumno() ← GET /citas/alumno/<int:id_alumno> · se ve en la app: HistorialAlumnoView.jsx
# PISTA: errores: 404 «Alumno no encontrado»
# PISTA: usa perfil_repository.alumno_por_id(), cita_repository.historial_completo()
def historial_de_alumno(id_alumno: int) -> dict:
    """Para el psicólogo: todas las citas de un alumno, con sus observaciones."""
    alumno = perfil_repository.alumno_por_id(id_alumno)
    if alumno is None:
        raise ApiError(404, "Alumno no encontrado")
    citas = cita_repository.historial_completo(id_alumno)
    atendidas = sum(1 for c in citas if c["estado"] == "ATENDIDA")
    return {"alumno": f"{alumno['nombres']} {alumno['apellidos']}",
            "total": len(citas), "atendidas": atendidas, "citas": citas}
