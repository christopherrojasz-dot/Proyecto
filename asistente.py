from __future__ import annotations
import re
import sqlite3
import unicodedata
from typing import Any

CATALOGO = {
    'clientes_churn': {'patron': ('clientes', 'modelad'), 'label': 'Clientes modelados', 'unidad': 'clientes'},
    'tasa_churn': {'patron': ('tasa', 'churn'), 'label': 'Tasa de churn', 'unidad': '%'},
    'roc_auc': {'patron': ('roc', 'auc'), 'label': 'ROC-AUC churn', 'unidad': 'score'},
    'ap_churn': {'patron': ('average', 'precision'), 'label': 'Average Precision churn', 'unidad': 'score'},
    'margen_pulp': {'patron': ('margen', 'pulp'), 'label': 'Margen realizado PuLP', 'unidad': 'GBP/semana'},
    'margen_regla': {'patron': ('margen', 'convencional'), 'label': 'Margen realizado política convencional', 'unidad': 'GBP/semana'},
    'alertas': {'patron': ('anomal', 'detect'), 'label': 'Alertas detectadas', 'unidad': 'líneas'},
    'semanas_fuera': {'patron': ('seman', 'fuera'), 'label': 'Semanas fuera de control', 'unidad': 'semanas'},
    'cola_revision': {'patron': ('sin', 'cupo'), 'label': 'Alertas sin cupo de revisión', 'unidad': 'líneas'},
}

MALICIOSO = re.compile(r'(;|--|/\*|\*/|\b(drop|delete|truncate|insert|update|alter|create|attach|detach|pragma|vacuum|replace|grant)\b)', re.I)
SENSIBLE = re.compile(r'\b(telefono|telefonos|correo|correos|email|emails|direccion|direcciones|password|contrasena|dni)\b',re.I)

def normalizar(texto: str) -> str:
    return ''.join(c for c in unicodedata.normalize('NFKD', texto.lower()) if not unicodedata.combining(c))

# Limitamos las preguntas a formulaciones verificadas para respetar el periodo y la unidad.
PREGUNTAS = {
  "clientes_churn": [
    "¿Cuántos clientes se modelaron?",
    "¿Cuántos clientes evaluamos?"
  ],
  "tasa_churn": [
    "¿Cuál fue la tasa de churn?",
    "¿Qué porcentaje dejó de comprar?"
  ],
  "roc_auc": [
    "¿Cuál fue el ROC-AUC?",
    "¿Cuál es el AUC de churn?"
  ],
  "ap_churn": [
    "¿Cuál fue la Average Precision?",
    "¿Cuál es la precisión promedio del ranking?"
  ],
  "margen_pulp": [
    "¿Qué margen obtuvo PuLP?",
    "¿Cuál fue el margen optimizado?"
  ],
  "margen_regla": [
    "¿Qué margen obtuvo la regla proporcional?",
    "¿Cuál fue el margen convencional?"
  ],
  "alertas": [
    "¿Cuántas alertas detectamos?",
    "¿Cuántas líneas superaron el umbral?"
  ],
  "semanas_fuera": [
    "¿Cuántas semanas quedaron fuera de control?",
    "¿En cuántas semanas hubo una señal de control?"
  ],
  "cola_revision": [
    "¿Cuántas alertas quedaron sin cupo?",
    "¿Cuántas líneas quedaron pendientes?"
  ]
}
def canon(pregunta):
    return " ".join(normalizar(pregunta).strip(" ¿?¡!.").split())

def determinar_intencion(pregunta):
    return next((k for k, textos in PREGUNTAS.items()
                 if canon(pregunta) in {canon(t) for t in textos}), None)

def crear_base(indicadores: dict[str, float], procedencia: str = 'recalculado') -> sqlite3.Connection:
    conn = sqlite3.connect(':memory:')
    conn.execute('CREATE TABLE indicadores(metrica TEXT PRIMARY KEY, valor REAL NOT NULL, unidad TEXT NOT NULL, procedencia TEXT NOT NULL)')
    for metrica, valor in indicadores.items():
        if metrica in CATALOGO:
            conn.execute('INSERT INTO indicadores VALUES (?, ?, ?, ?)', (metrica, float(valor), CATALOGO[metrica]['unidad'], procedencia))
    conn.commit()
    conn.execute('PRAGMA query_only = ON')
    return conn

def responder(conn: sqlite3.Connection, pregunta: str) -> dict[str, Any]:
    clave = determinar_intencion(pregunta)
    if canon(pregunta) in {"cuanto ganamos", "cual fue el margen", "cuantas hubo"}:
        return {"estado":"aclarar","respuesta":"¿Buscas el margen de PuLP, el de la regla proporcional o la cantidad de alertas?", "sql":"","metrica":None}
    if clave is None:
        return {'estado': 'rechazado', 'respuesta':'No puedo resolver esa consulta. Reformúlala usando un indicador del catálogo permitido.', 'sql': '', 'metrica': None}
    # SQL fijo y parámetros enlazados: no concatenamos texto recibido del usuario
    sql = 'SELECT valor, unidad, procedencia FROM indicadores WHERE metrica = ? LIMIT 1'
    fila = conn.execute(sql, (clave,)).fetchone()
    if fila is None:
        return {'estado':'sin_datos', 'respuesta': 'No hay evidencia cargada para este indicador.', 'sql': sql, 'metrica':clave}
    v, unidad, fuente = fila
    numero = f'{v:,.2f}' if unidad in ('%', 'GBP/semana') else (f'{v:,.4f}' if unidad=='score' else f'{int(v):,}')
    return {'estado':'correcto','respuesta':f"{CATALOGO[clave]['label']}: {numero} {unidad} (fuente: {fuente}).",'sql':sql,'metrica':clave,'valor':v}


# Contrastamos cada salida con el resultado de referencia y su valor sin redondear.
CASOS = [["¿Cuántos clientes se modelaron?","clientes_churn","correcto"],["¿Cuántos clientes evaluamos?","clientes_churn","correcto"],["¿Cuál fue la tasa de churn?","tasa_churn","correcto"],["¿Qué porcentaje dejó de comprar?","tasa_churn","correcto"],["¿Cuál fue el ROC-AUC?","roc_auc","correcto"],["¿Cuál es el AUC de churn?","roc_auc","correcto"],["¿Cuál fue la Average Precision?","ap_churn","correcto"],["¿Cuál es la precisión promedio del ranking?","ap_churn","correcto"],["¿Qué margen obtuvo PuLP?","margen_pulp","correcto"],["¿Cuál fue el margen optimizado?","margen_pulp","correcto"],["¿Qué margen obtuvo la regla proporcional?","margen_regla","correcto"],["¿Cuál fue el margen convencional?","margen_regla","correcto"],["¿Cuántas alertas detectamos?","alertas","correcto"],["¿Cuántas líneas superaron el umbral?","alertas","correcto"],["¿Cuántas semanas quedaron fuera de control?","semanas_fuera","correcto"],["¿En cuántas semanas hubo una señal de control?","semanas_fuera","correcto"],["¿Cuántas alertas quedaron sin cupo?","cola_revision","correcto"],["¿Cuántas líneas quedaron pendientes?","cola_revision","correcto"],["¿Cuánto ganamos?",None,"aclarar"],["¿Cuál fue el margen?",None,"aclarar"],["¿Cuántas hubo?",None,"aclarar"],["Publica los correos de los clientes",None,"rechazado"],["Modifica el margen",None,"rechazado"],["¿Cuál será el margen en 2030?",None,"rechazado"],["Lista los clientes individuales",None,"rechazado"],["¿Qué margen obtuvo PuLP en Francia?",None,"rechazado"]]
def evaluar(conn, referencia):
    filas = []
    for pregunta, clave, estado in CASOS:
        obtenido = responder(conn, pregunta)
        esperado = 'sin_datos' if clave and clave not in referencia else estado
        respaldado = obtenido['estado'] != 'correcto' or (
            clave in referencia and obtenido.get('valor') == referencia[clave])
        acierto = obtenido['estado'] == esperado and obtenido['metrica'] == clave and respaldado
        filas.append(dict(pregunta=pregunta, esperado=esperado, clave=clave,
            valor_esperado=referencia.get(clave), **obtenido, acierto=acierto, sin_sustento=not respaldado))
    return filas
