# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Mensajería   ·   Capa: SERVICE · reglas del negocio: valida los datos, lanza los errores
#     (400/403/404/409) y guarda
# Cadena: routes → [mensaje_service.py] → mensaje_repository.py, notificacion_repository.py, perfil_repository.py
#     → MySQL
#
# Funciones (← quién la llama):
#   _conversacion_mia()  ← ver(), enviar(), marcar_leidos()
#   _otro()  ← ver(), enviar(), marcar_leidos()
#   _guardar_mensaje()  ← iniciar(), enviar()
#   contactos()  ← GET /mensajes/contactos, iniciar()
#   conversaciones()  ← GET /mensajes/conversaciones
#   iniciar()  ← POST /mensajes/conversaciones
#   ver()  ← GET /mensajes/conversaciones/<int:id_conversacion>
#   enviar()  ← POST /mensajes/conversaciones/<int:id_conversacion>
#   marcar_leidos()  ← PATCH /mensajes/conversaciones/<int:id_conversacion>/leido
#
# Para modificar:
#   • Regla nueva → dentro de la función: if <condición>: raise ApiError(400|403|404|409, "mensaje").
#   • Validar un campo del JSON → texto()/entero()/numero()/fecha()/fecha_hora()/enlace()/lista() de app/utils.py
#     (ej.: texto(datos, "campo", minimo=1, maximo=100, requerido=False)). Cambia minimo/maximo para la regla.
#   • Campo nuevo → léelo aquí y pásalo como parámetro a la función del repository (y agrega la columna).
#   • Guardar: db = get_db(); try: ...; db.commit()  except: db.rollback(); raise.
#   • El texto de cada error es lo que la app muestra al usuario (en un Aviso rojo).
# <<< FIN GUÍA
"""Reglas de la mensajería interna (chat entre dos usuarios).

¿Con quién puede escribir cada uno? (sus "contactos")
    ALUMNO     los docentes de su sección, los auxiliares y los psicólogos
    DOCENTE    los alumnos de sus secciones y todo el personal
    AUXILIAR, PSICOLOGO, ADMIN   cualquier usuario activo

Para EMPEZAR una conversación el otro debe ser tu contacto (si no, 403). Una vez
creada, cualquiera de los dos puede responder. Nadie más puede leerla (403).
Cada mensaje nuevo crea una notificación para el otro usuario y se envía al instante
por WebSocket (ver app/tiempo_real.py).
"""
from app import tiempo_real
from app.database import get_db
from app.errors import ApiError
from app.repositories import mensaje_repository, notificacion_repository, perfil_repository
from app.services import academico_service, cursos_service, notificacion_service
from app.utils import entero, texto

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from datetime import date, datetime, timedelta  # date.today(), datetime.now(), timedelta(days=7)
from app.errors import ApiError  # raise ApiError(400 | 403 | 404 | 409, "mensaje")
from app.utils import enlace, entero, fecha, fecha_hora, lista, numero, texto  # validan datos["campo"] (400 si falla)
# <<< FIN KIT DE IMPORTS

MAXIMO_CARACTERES = 2000
_VISTA_PREVIA = 100          # caracteres del último mensaje que se ven en la lista de chats
PERSONAL = ("ADMIN", "AUXILIAR", "PSICOLOGO", "DOCENTE")


# --- Ayudas -----------------------------------------------------------------------

# PISTA: _conversacion_mia() ← ver(), enviar(), marcar_leidos()
# PISTA: errores: 404 «Conversación no encontrada» · 403 «No participas en esta conversación»
# PISTA: usa mensaje_repository.buscar_conversacion()
def _conversacion_mia(usuario: dict, id_conversacion: int) -> dict:
    """La conversación, comprobando que el usuario participa en ella (404 / 403)."""
    conversacion = mensaje_repository.buscar_conversacion(id_conversacion)
    if conversacion is None:
        raise ApiError(404, "Conversación no encontrada")
    if usuario["id"] not in (conversacion["usuario1_id"], conversacion["usuario2_id"]):
        raise ApiError(403, "No participas en esta conversación")
    return conversacion


# PISTA: _otro() ← ver(), enviar(), marcar_leidos()
def _otro(conversacion: dict, id_usuario: int) -> int:
    """El id del otro participante."""
    if conversacion["usuario1_id"] == id_usuario:
        return conversacion["usuario2_id"]
    return conversacion["usuario1_id"]


# PISTA: _guardar_mensaje() ← iniciar(), enviar()
# PISTA: usa mensaje_repository.crear_mensaje(), mensaje_repository.actualizar_ultimo(),
#     mensaje_repository.usuario_con_nombre(), mensaje_repository.buscar_mensaje() · envía notificación
def _guardar_mensaje(usuario: dict, id_conversacion: int, id_destino: int, contenido: str) -> int:
    """Inserta el mensaje, actualiza la conversación y avisa al otro.
    NO hace commit: lo hace quien la llama (todo va en una transacción)."""
    id_mensaje = mensaje_repository.crear_mensaje(id_conversacion, usuario["id"], contenido)
    mensaje_repository.actualizar_ultimo(id_conversacion, contenido[:_VISTA_PREVIA])
    remitente = mensaje_repository.usuario_con_nombre(usuario["id"])
    notificacion_service.notificar([id_destino], "MENSAJE", f"Mensaje de {remitente['nombre']}",
                                   contenido[:_VISTA_PREVIA], id_conversacion)

    # Tiempo real (WebSocket): el mensaje aparece al instante en el chat del otro y
    # en los demás dispositivos del que lo envió. Se envía después del commit.
    mensaje = mensaje_repository.buscar_mensaje(id_mensaje)
    tiempo_real.anotar([id_destino], "mensaje",
                       {"id_conversacion": id_conversacion, "mensaje": {**mensaje, "mio": False}})
    tiempo_real.anotar([usuario["id"]], "mensaje",
                       {"id_conversacion": id_conversacion, "mensaje": {**mensaje, "mio": True}})
    return id_mensaje


# --- Casos de uso -------------------------------------------------------------------

# PISTA: contactos() ← GET /mensajes/contactos, iniciar() · se ve en la app: ContactosView.jsx
# PISTA: usa mensaje_repository.docentes_de_seccion(), mensaje_repository.personal(),
#     perfil_repository.docente_por_usuario(), mensaje_repository.alumnos_de_docente()
def contactos(usuario: dict) -> list:
    """Con quién puede iniciar una conversación el usuario (según su rol)."""
    anio = academico_service.anio_activo()["id_anio_escolar"]

    if usuario["rol"] == "ALUMNO":
        matricula = cursos_service.matricula_actual(usuario["id"])
        docentes = (mensaje_repository.docentes_de_seccion(matricula["id_seccion"], anio)
                    if matricula and matricula["id_seccion"] else [])
        return docentes + mensaje_repository.personal(("AUXILIAR", "PSICOLOGO"), usuario["id"])

    if usuario["rol"] == "DOCENTE":
        docente = perfil_repository.docente_por_usuario(usuario["id"])
        alumnos = mensaje_repository.alumnos_de_docente(docente["id_docente"], anio) if docente else []
        return mensaje_repository.personal(PERSONAL, usuario["id"]) + alumnos

    # AUXILIAR, PSICOLOGO y ADMIN pueden escribir a cualquiera.
    return mensaje_repository.personal(PERSONAL + ("ALUMNO",), usuario["id"])


# PISTA: conversaciones() ← GET /mensajes/conversaciones · se ve en la app: useChatViewModel.js, ChatView.jsx,
#     MensajesView.jsx
# PISTA: usa mensaje_repository.conversaciones_de()
def conversaciones(usuario: dict) -> list:
    return mensaje_repository.conversaciones_de(usuario["id"])


# PISTA: iniciar() ← POST /mensajes/conversaciones
# PISTA: valida: id_usuario (entero minimo=1, maximo=2_000_000_000); contenido (texto minimo=1,
#     maximo=MAXIMO_CARACTERES)
# PISTA: errores: 400 «No puedes enviarte mensajes a ti mismo» · 404 «Usuario no encontrado» · 403 «No puedes
#     iniciar una conversación con este usuario»
# PISTA: usa mensaje_repository.usuario_con_nombre(), mensaje_repository.conversacion_entre(),
#     mensaje_repository.crear_conversacion() · guarda en la BD (commit)
def iniciar(usuario: dict, datos: dict) -> tuple[dict, int]:
    """Escribe a un contacto. Si ya tenían una conversación, se usa esa (200);
    si no, se crea (201). Todo en una transacción."""
    id_destino = entero(datos, "id_usuario", minimo=1, maximo=2_000_000_000)
    contenido = texto(datos, "contenido", minimo=1, maximo=MAXIMO_CARACTERES)
    if id_destino == usuario["id"]:
        raise ApiError(400, "No puedes enviarte mensajes a ti mismo")
    destino = mensaje_repository.usuario_con_nombre(id_destino)
    if destino is None or not destino["activo"]:
        raise ApiError(404, "Usuario no encontrado")
    if id_destino not in {c["id_usuario"] for c in contactos(usuario)}:
        raise ApiError(403, "No puedes iniciar una conversación con este usuario")

    existente = mensaje_repository.conversacion_entre(usuario["id"], id_destino)

    # PISTA: desde aquí se escribe en la BD: commit() guarda todo; si algo falla, rollback() lo deshace.
    db = get_db()
    try:
        if existente is None:
            id_conversacion = mensaje_repository.crear_conversacion(usuario["id"], id_destino)
            codigo = 201
        else:
            id_conversacion = existente["id_conversacion"]
            codigo = 200
        id_mensaje = _guardar_mensaje(usuario, id_conversacion, id_destino, contenido)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"message": "Mensaje enviado", "id_conversacion": id_conversacion,
            "id_mensaje": id_mensaje}, codigo


# PISTA: ver() ← GET /mensajes/conversaciones/<int:id_conversacion> · se ve en la app: useChatViewModel.js,
#     ChatView.jsx
# PISTA: usa mensaje_repository.usuario_con_nombre(), mensaje_repository.mensajes_de(),
#     mensaje_repository.ultimo_leido()
def ver(usuario: dict, id_conversacion: int, desde: int | None = None) -> dict:
    """Los mensajes de una conversación (solo para sus dos participantes).

    Con `desde` (id de un mensaje) devuelve solo los posteriores: así la app, con el
    chat abierto, pide cada pocos segundos únicamente lo nuevo.
    `leidos_hasta`: id del último mensaje MÍO que el otro ya leyó (para el "leído")."""
    conversacion = _conversacion_mia(usuario, id_conversacion)
    contacto = mensaje_repository.usuario_con_nombre(_otro(conversacion, usuario["id"]))
    mensajes = mensaje_repository.mensajes_de(id_conversacion, desde)
    for m in mensajes:
        m["mio"] = m["remitente_id"] == usuario["id"]      # para dibujar la burbuja a la derecha
    return {"id_conversacion": id_conversacion,
            "contacto": {"id_usuario": contacto["id_usuario"], "nombre": contacto["nombre"],
                         "rol": contacto["rol"]},
            "mensajes": mensajes,
            "leidos_hasta": mensaje_repository.ultimo_leido(id_conversacion, usuario["id"])}


# PISTA: enviar() ← POST /mensajes/conversaciones/<int:id_conversacion>
# PISTA: valida: contenido (texto minimo=1, maximo=MAXIMO_CARACTERES)
# PISTA: guarda en la BD (commit)
def enviar(usuario: dict, id_conversacion: int, datos: dict) -> dict:
    """Responde en una conversación existente."""
    contenido = texto(datos, "contenido", minimo=1, maximo=MAXIMO_CARACTERES)
    conversacion = _conversacion_mia(usuario, id_conversacion)

    # PISTA: desde aquí se escribe en la BD: commit() guarda todo; si algo falla, rollback() lo deshace.
    db = get_db()
    try:
        id_mensaje = _guardar_mensaje(usuario, id_conversacion, _otro(conversacion, usuario["id"]),
                                      contenido)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"message": "Mensaje enviado", "id_conversacion": id_conversacion, "id_mensaje": id_mensaje}


# PISTA: marcar_leidos() ← PATCH /mensajes/conversaciones/<int:id_conversacion>/leido · se ve en la app:
#     useChatViewModel.js, ChatView.jsx
# PISTA: usa mensaje_repository.marcar_leidos(), notificacion_repository.marcar_leidas_de(),
#     mensaje_repository.ultimo_leido() · guarda en la BD (commit)
def marcar_leidos(usuario: dict, id_conversacion: int) -> dict:
    conversacion = _conversacion_mia(usuario, id_conversacion)
    otro = _otro(conversacion, usuario["id"])

    # PISTA: desde aquí se escribe en la BD: commit() guarda todo; si algo falla, rollback() lo deshace.
    db = get_db()
    try:
        marcados = mensaje_repository.marcar_leidos(id_conversacion, usuario["id"])
        # Los avisos "Mensaje de ..." de esta conversación también quedan leídos.
        notificacion_repository.marcar_leidas_de(usuario["id"], "MENSAJE", id_conversacion)
        if marcados:
            # Tiempo real: al otro se le marca "leído" en sus mensajes al instante.
            tiempo_real.anotar([otro], "leido", {
                "id_conversacion": id_conversacion,
                "leidos_hasta": mensaje_repository.ultimo_leido(id_conversacion, otro),
            })
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"message": "Mensajes leídos", "marcados": marcados}
