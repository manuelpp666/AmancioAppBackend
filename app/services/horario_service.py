# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Módulo: Horario   ·   Capa: SERVICE · reglas del negocio: valida los datos, lanza los errores (400/403/404/409)
#     y guarda
# Cadena: routes → [horario_service.py] → horario_repository.py, perfil_repository.py → MySQL
#
# Funciones (← quién la llama):
#   mi_horario()  ← GET /horario/mi-horario, inicio_service._clases_de_hoy()
#
# Para modificar:
#   • Regla nueva → dentro de la función: if <condición>: raise ApiError(400|403|404|409, "mensaje").
#   • Validar un campo del JSON → texto()/entero()/numero()/fecha()/fecha_hora()/enlace()/lista() de app/utils.py
#     (ej.: texto(datos, "campo", minimo=1, maximo=100, requerido=False)). Cambia minimo/maximo para la regla.
#   • Campo nuevo → léelo aquí y pásalo como parámetro a la función del repository (y agrega la columna).
#   • Guardar: db = get_db(); try: ...; db.commit()  except: db.rollback(); raise.
#   • El texto de cada error es lo que la app muestra al usuario (en un Aviso rojo).
# <<< FIN GUÍA
"""Reglas del horario escolar: el alumno ve el de su sección y el docente el
de sus cursos, ordenado por día y hora."""
from app.errors import ApiError
from app.repositories import horario_repository, perfil_repository
from app.services import academico_service, cursos_service
from app.utils import hora_texto

# >>> KIT DE IMPORTS (para el examen): lo que suele hacer falta. Si no se usa, no pasa nada.
from datetime import date, datetime, timedelta  # date.today(), datetime.now(), timedelta(days=7)
from app.errors import ApiError  # raise ApiError(400 | 403 | 404 | 409, "mensaje")
from app.utils import enlace, entero, fecha, fecha_hora, lista, numero, texto  # validan datos["campo"] (400 si falla)
# <<< FIN KIT DE IMPORTS

DIAS = {1: "Lunes", 2: "Martes", 3: "Miércoles", 4: "Jueves", 5: "Viernes"}


# PISTA: mi_horario() ← GET /horario/mi-horario, inicio_service._clases_de_hoy() · se ve en la app:
#     HorarioView.jsx
# PISTA: errores: 404 «Datos de docente no encontrados»
# PISTA: usa horario_repository.de_seccion(), perfil_repository.docente_por_usuario(),
#     horario_repository.de_docente(), horario_repository.recesos()
def mi_horario(usuario: dict) -> dict:
    anio = academico_service.anio_activo()

    if usuario["rol"] == "ALUMNO":
        matricula = cursos_service.matricula_actual(usuario["id"])
        if matricula is None or matricula["id_seccion"] is None:
            bloques = []
        else:
            bloques = horario_repository.de_seccion(matricula["id_seccion"], anio["id_anio_escolar"])
    else:
        docente = perfil_repository.docente_por_usuario(usuario["id"])
        if docente is None:
            raise ApiError(404, "Datos de docente no encontrados")
        bloques = horario_repository.de_docente(docente["id_docente"], anio["id_anio_escolar"])

    # Agrupar los bloques por día (los 5 días salen siempre, aunque estén vacíos).
    dias = [{"dia": nombre, "bloques": []} for nombre in DIAS.values()]
    for b in bloques:
        dias[b["dia_semana"] - 1]["bloques"].append({
            "hora_inicio": hora_texto(b["hora_inicio"]),
            "hora_fin": hora_texto(b["hora_fin"]),
            "curso": b["curso"],
            "detalle": b["detalle"],   # alumno: el docente · docente: la sección
        })

    recesos = [{"nombre": r["nombre"], "hora_inicio": hora_texto(r["hora_inicio"]),
                "hora_fin": hora_texto(r["hora_fin"])} for r in horario_repository.recesos()]
    return {"anio": anio["id_anio_escolar"], "dias": dias, "recesos": recesos}
