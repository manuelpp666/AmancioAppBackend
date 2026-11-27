# >>> GUÍA DEL ARCHIVO (comentarios de estudio: busca «PISTA:» para ver las pistas)
# Qué es: Conexión a la base de datos (MySQL o PostgreSQL) y funciones para ejecutar SQL.
#
# Para modificar:
#   Funciones de SQL que usan TODOS los repositories: consultar_uno, consultar_todos, insertar, ejecutar.
#   get_db() da la conexión de la petición; los services hacen commit()/rollback().
#   MySQL o PostgreSQL: DB_MOTOR en el .env. El SQL se escribe estilo MySQL; con PostgreSQL lo
#     traduce _adaptar_a_postgres() (ON DUPLICATE KEY, CONCAT, IF, IFNULL, YEAR, CURDATE...).
# <<< FIN GUÍA
"""Conexión a la base de datos (MySQL o PostgreSQL) y funciones para ejecutar SQL.

Qué motor se usa lo decide DB_MOTOR en el archivo .env:
    DB_MOTOR=mysql       MySQL / MariaDB con XAMPP (es el valor por defecto)
    DB_MOTOR=postgres    PostgreSQL (por ejemplo, con pgAdmin)

Cada petición HTTP usa UNA conexión, que se abre la primera vez que se pide
(`get_db`) y se cierra al terminar la petición (`cerrar_db`).

La conexión trabaja con autocommit desactivado: nada queda guardado hasta que
el Service hace `db.commit()`. Si algo falla, el Service hace `db.rollback()`
y se deshacen TODOS los cambios de esa operación (eso es una transacción).

Los repositories usan estas cuatro funciones:
    consultar_uno(sql, params)    SELECT que devuelve una fila (dict) o None
    consultar_todos(sql, params)  SELECT que devuelve una lista de filas (dicts)
    insertar(sql, params)         INSERT; devuelve el id de la fila creada
    ejecutar(sql, params)         UPDATE / DELETE; devuelve cuántas filas afectó

Los valores SIEMPRE van en `params` con %s, nunca pegados al texto del SQL:
así el conector los escapa y se evita la inyección SQL.

El SQL de los repositories se escribe igual para los dos motores. Con PostgreSQL,
`_adaptar_a_postgres()` cambia solo lo poco que es distinto (ver esa función).
"""
import re
import time
from datetime import timedelta

from flask import g

from app import config

ES_POSTGRES = config.DB_MOTOR == "postgres"

if ES_POSTGRES:
    import psycopg
    from psycopg.adapt import Loader
    from psycopg.rows import dict_row
    from psycopg.types.numeric import Int2Dumper

    # Errores que los demás archivos atrapan sin importar el motor.
    ErrorIntegridad = psycopg.IntegrityError     # clave repetida o FK inválida
    ErrorConexion = psycopg.OperationalError     # la base no responde
else:
    import pymysql
    from pymysql.constants import CLIENT

    ErrorIntegridad = pymysql.err.IntegrityError
    ErrorConexion = pymysql.err.OperationalError


def _host_y_puerto():
    """DB_HOST puede venir como "127.0.0.1:3310"; se separa el host del puerto."""
    if ":" in config.DB_HOST:
        host, puerto = config.DB_HOST.rsplit(":", 1)
        return host, int(puerto)
    return config.DB_HOST, (5432 if ES_POSTGRES else 3306)


def conectar():
    """Abre una conexión nueva con la base de datos."""
    return _conectar_postgres() if ES_POSTGRES else _conectar_mysql()


def _conectar_mysql():
    host, puerto = _host_y_puerto()
    return pymysql.connect(
        host=host,
        port=puerto,
        user=config.DB_USER,
        password=config.DB_PASS,
        database=config.DB_NAME,
        charset="utf8mb4",                      # tildes, ñ y emojis
        cursorclass=pymysql.cursors.DictCursor,  # cada fila llega como dict {"columna": valor}
        autocommit=False,                        # los cambios se confirman con commit()
        # UPDATE devuelve las filas ENCONTRADAS por el WHERE (aunque el valor no
        # cambie), no solo las que cambiaron. Así "0" significa "no existe".
        client_flag=CLIENT.FOUND_ROWS,
    )


# --- Solo PostgreSQL: que los datos lleguen igual que con MySQL -------------------------------
if ES_POSTGRES:
    class _HoraComoTimedelta(Loader):
        """PyMySQL devuelve las columnas TIME como timedelta: aquí se hace lo mismo."""
        def load(self, data):
            h, m, s = bytes(data).decode().split(":")
            return timedelta(hours=int(h), minutes=int(m), seconds=float(s))

    class _BoolComoEntero(Int2Dumper):
        """Las columnas sí/no son SMALLINT 0/1 (como TINYINT(1) en MySQL): True se guarda como 1."""
        def dump(self, obj):
            return b"1" if obj else b"0"


def _conectar_postgres():
    host, puerto = _host_y_puerto()
    conexion = psycopg.connect(
        host=host,
        port=puerto,
        user=config.DB_USER,
        password=config.DB_PASS,
        dbname=config.DB_NAME,
        row_factory=dict_row,               # cada fila llega como dict {"columna": valor}
        autocommit=False,                   # los cambios se confirman con commit()
        # Los valores se ponen en el SQL antes de enviarlo (como PyMySQL), así
        # PostgreSQL no tiene que adivinar el tipo de cada %s.
        cursor_factory=psycopg.ClientCursor,
    )
    conexion.adapters.register_loader("time", _HoraComoTimedelta)
    conexion.adapters.register_dumper(bool, _BoolComoEntero)
    # NOW() y CURRENT_DATE con la misma hora que la PC (como MySQL en XAMPP).
    minutos = -(time.altzone if time.localtime().tm_isdst > 0 else time.timezone) // 60
    signo = "-" if minutos < 0 else "+"
    with conexion.cursor() as cursor:
        cursor.execute(f"SET TIME ZONE INTERVAL '{signo}{abs(minutos) // 60:02d}:{abs(minutos) % 60:02d}' HOUR TO MINUTE")
    conexion.commit()
    return conexion


def get_db():
    """Conexión de la petición actual (se crea la primera vez que se pide).
    `g` es un espacio de Flask que dura solo lo que dura la petición."""
    if "db" not in g:
        g.db = conectar()
    return g.db


def cerrar_db(_error=None) -> None:
    """Se ejecuta al final de cada petición. Lo que no tuvo commit se descarta."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


# --- Funciones que usan los repositories ----------------------------------------------------

def consultar_uno(sql: str, params: tuple = ()):
    """SELECT que devuelve una sola fila (dict), o None si no hay resultados."""
    with get_db().cursor() as cursor:
        cursor.execute(_sql(sql), params)
        return cursor.fetchone()


def consultar_todos(sql: str, params: tuple = ()) -> list:
    """SELECT que devuelve todas las filas (lista de dicts; vacía si no hay)."""
    with get_db().cursor() as cursor:
        cursor.execute(_sql(sql), params)
        return list(cursor.fetchall())


def insertar(sql: str, params: tuple = ()) -> int:
    """INSERT. Devuelve el id (AUTO_INCREMENT / IDENTITY) de la fila creada."""
    with get_db().cursor() as cursor:
        if not ES_POSTGRES:
            cursor.execute(sql, params)
            return cursor.lastrowid
        # PostgreSQL no tiene lastrowid: se pide el id con RETURNING.
        sql = _sql(sql)
        id_columna = _columna_id(sql)
        if id_columna and "RETURNING" not in sql.upper():
            sql = f"{sql.rstrip().rstrip(';')} RETURNING {id_columna}"
        cursor.execute(sql, params)
        fila = cursor.fetchone() if cursor.description else None
        return next(iter(fila.values())) if fila else 0


def ejecutar(sql: str, params: tuple = ()) -> int:
    """UPDATE o DELETE. Devuelve cuántas filas cumplieron el WHERE (0 = ninguna)."""
    with get_db().cursor() as cursor:
        if not ES_POSTGRES:
            return cursor.execute(sql, params)
        cursor.execute(_sql(sql), params)
        return cursor.rowcount


# --- Solo PostgreSQL: las pocas diferencias de SQL ------------------------------------------

# Columnas de la clave única que usa cada INSERT ... ON DUPLICATE KEY UPDATE.
# (MySQL la deduce sola; PostgreSQL necesita que se le diga: ON CONFLICT (columnas)).
CLAVES_UNICAS = {
    "nota": "id_matricula, id_curso, bimestre, tipo_nota",
    "resumen_nota": "id_matricula, id_curso",
    "preferencia_notificacion": "id_usuario",
}

# Palabras que pueden ir después de AS y no son un alias (CAST(x AS INT)).
_TIPOS_SQL = {"INT", "INTEGER", "SIGNED", "UNSIGNED", "CHAR", "DATE", "DATETIME", "TIME",
              "DECIMAL", "NUMERIC", "TEXT", "VARCHAR"}


def _sql(sql: str) -> str:
    return _adaptar_a_postgres(sql) if ES_POSTGRES else sql


def _adaptar_a_postgres(sql: str) -> str:
    """Convierte lo poco del SQL de MySQL que PostgreSQL escribe distinto:

    1. INSERT ... ON DUPLICATE KEY UPDATE c = VALUES(c)
           →  INSERT ... ON CONFLICT (clave única) DO UPDATE SET c = EXCLUDED.c
    2. Alias con mayúsculas (AS P): PostgreSQL los pasaría a minúsculas ("p"),
       así que se ponen entre comillas (AS "P") para que el JSON no cambie.
    3. `nombre` (comillas invertidas de MySQL)  →  "nombre"
    4. Funciones de MySQL (se traducen con el mismo resultado):
           CONCAT(a, b)    → (a || b)        (con un NULL da NULL, igual que MySQL)
           IF(c, a, b)     → CASE WHEN c THEN a ELSE b END
           IFNULL(a, b)    → COALESCE(a, b)
           YEAR(f) / MONTH(f) / DAY(f) → EXTRACT(YEAR FROM f) ...
           CURDATE()       → CURRENT_DATE
           SUM(a = 'P')    → SUM(CASE WHEN a = 'P' THEN 1 ELSE 0 END)
    """
    for nombre, convertir in _FUNCIONES_MYSQL.items():
        sql = _reemplazar_funcion(sql, nombre, convertir)
    if "ON DUPLICATE KEY UPDATE" in sql:
        tabla = re.search(r"INSERT\s+INTO\s+`?(\w+)`?", sql, re.I).group(1)
        sql = sql.replace("ON DUPLICATE KEY UPDATE",
                          f"ON CONFLICT ({CLAVES_UNICAS[tabla]}) DO UPDATE SET")
        sql = re.sub(r"VALUES\((\w+)\)", r"EXCLUDED.\1", sql)
    sql = re.sub(r"\bAS\s+([A-Za-z_]\w*)",
                 lambda m: m.group(0) if m.group(1).islower() or m.group(1).upper() in _TIPOS_SQL
                 else f'AS "{m.group(1)}"', sql)
    return sql.replace("`", '"')


def _argumentos(sql: str, inicio: int):
    """Lee los argumentos de una función desde `inicio` (justo después del "(").
    Devuelve (lista de argumentos, posición después del ")"). Respeta paréntesis
    anidados y textos entre comillas simples."""
    args, actual, nivel, i = [], [], 1, inicio
    while i < len(sql):
        c = sql[i]
        if c == "'":                                  # texto: se copia hasta la comilla que cierra
            fin = i + 1
            while fin < len(sql) and not (sql[fin] == "'" and sql[fin + 1:fin + 2] != "'"):
                fin += 2 if sql[fin:fin + 2] == "''" else 1
            actual.append(sql[i:fin + 1])
            i = fin + 1
            continue
        if c == "(":
            nivel += 1
        elif c == ")":
            nivel -= 1
            if nivel == 0:
                args.append("".join(actual).strip())
                return [a for a in args if a != ""], i + 1
        elif c == "," and nivel == 1:
            args.append("".join(actual).strip())
            actual = []
            i += 1
            continue
        actual.append(c)
        i += 1
    raise ValueError("Paréntesis sin cerrar en el SQL")


def _reemplazar_funcion(sql: str, nombre: str, convertir) -> str:
    """Reemplaza cada nombre(...) del SQL por convertir(argumentos)."""
    patron = re.compile(r"(?<![\w.])" + nombre + r"\s*\(", re.I)
    partes, pos = [], 0
    while (m := patron.search(sql, pos)):
        args, fin = _argumentos(sql, m.end())
        args = [_reemplazar_funcion(a, nombre, convertir) for a in args]   # anidadas
        partes += [sql[pos:m.start()], convertir(args)]
        pos = fin
    return "".join(partes) + sql[pos:]


def _es_condicion(expresion: str) -> bool:
    """¿La expresión es una comparación (a = 'P', x > 3...) fuera de paréntesis?"""
    if re.match(r"\s*CASE\b", expresion, re.I):      # SUM(CASE WHEN ... END) ya es un número
        return False
    sin_parentesis = re.sub(r"'(?:[^']|'')*'", "''", expresion)
    while re.search(r"\([^()]*\)", sin_parentesis):
        sin_parentesis = re.sub(r"\([^()]*\)", "", sin_parentesis)
    return bool(re.search(r"(<>|!=|<=|>=|=|<|>)|\b(IS|IN|LIKE|BETWEEN|AND|OR)\b", sin_parentesis, re.I))


_FUNCIONES_MYSQL = {
    "CONCAT": lambda a: "(" + " || ".join(f"CAST({x} AS TEXT)" for x in a) + ")",
    "IFNULL": lambda a: f"COALESCE({', '.join(a)})",
    "IF": lambda a: f"(CASE WHEN {a[0]} THEN {a[1]} ELSE {a[2]} END)",
    "YEAR": lambda a: f"CAST(EXTRACT(YEAR FROM {a[0]}) AS INTEGER)",
    "MONTH": lambda a: f"CAST(EXTRACT(MONTH FROM {a[0]}) AS INTEGER)",
    "DAY": lambda a: f"CAST(EXTRACT(DAY FROM {a[0]}) AS INTEGER)",
    "CURDATE": lambda a: "CURRENT_DATE",
    "SUM": lambda a: f"SUM(CASE WHEN {a[0]} THEN 1 ELSE 0 END)" if _es_condicion(a[0]) else f"SUM({a[0]})",
}


_ids_por_tabla = {}


def _columna_id(sql: str):
    """Nombre de la columna autoincremental (IDENTITY) de la tabla del INSERT, o None."""
    m = re.search(r"INSERT\s+INTO\s+\"?(\w+)\"?", sql, re.I)
    if not m:
        return None
    tabla = m.group(1)
    if tabla not in _ids_por_tabla:
        with get_db().cursor() as cursor:
            cursor.execute("""
                SELECT column_name FROM information_schema.columns
                WHERE table_schema = current_schema() AND table_name = %s
                  AND (is_identity = 'YES' OR column_default LIKE 'nextval%%')
            """, (tabla,))
            fila = cursor.fetchone()
        _ids_por_tabla[tabla] = fila["column_name"] if fila else None
    return _ids_por_tabla[tabla]
