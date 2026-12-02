from pathlib import Path
import hashlib
import json
import pandas as pd
import streamlit as st
from asistente import crear_base, responder, PREGUNTAS

st.set_page_config(page_title="Online Retail II | Decisiones",layout="wide")
base=Path(__file__).resolve().parent
res=json.loads((base/"resultados.json").read_text(encoding="utf8"))
# Comprobamos que las tablas corresponden a la misma ejecución que el resumen.
for archivo, huella in res["archivos"].items():
    if hashlib.sha256((base/archivo).read_bytes()).hexdigest()!=huella:
        st.error("La tabla "+archivo+" no coincide con la ejecución publicada.")
        st.stop()
def tabla(nombre):
    return pd.read_csv(base/(nombre+".csv"))
ind=res["indicadores"]
st.title("Online Retail II")
st.caption("Evaluación histórica · minorista británico · moneda GBP")
st.write(res["decision"])
clientes,demanda,inventario,control,asistente=st.tabs(["Clientes","Demanda","Inventario","Control","Asistente"])
with clientes:
    st.subheader("¿A quién contactaríamos?")
    a,b,c=st.columns(3)
    a.metric("Clientes evaluados",int(ind["clientes_churn"]))
    b.metric("Abandono a 90 días",f"{ind['tasa_churn']:.1f} %")
    c.metric("Umbral económico",f"{res['umbral']:.2f}")
    st.write(res["retencion"])
    st.dataframe(tabla("auditoria_subgrupos"),hide_index=True)
    st.caption("Usamos los clientes de entrenamiento como referencia para explicar el puntaje en log-odds.")
    st.bar_chart(tabla("shap").set_index("variable")["magnitud_media"])
with demanda:
    st.subheader("¿Cuántas unidades podríamos desviar del pedido real?")
    st.write(res["demanda"])
    st.line_chart(tabla("pronostico_semanal").set_index("semana")[["real","naive","media_movil4"]])
    st.dataframe(tabla("errores"),hide_index=True)
with inventario:
    st.subheader("¿Qué cantidades asignaríamos por semana?")
    st.write(res["inventario"])
    st.dataframe(tabla("asignacion"),hide_index=True)
    st.write("Sensibilidad a los límites de capacidad y presupuesto")
    st.dataframe(tabla("sensibilidad"),hide_index=True)
with control:
    st.subheader("¿Qué semanas investigaríamos?")
    st.write(res["control"])
    control_semanal=tabla("anomalias_semanales").set_index("semana")
    st.line_chart(control_semanal[["proporcion","LIC","LSC"]])
    st.dataframe(control_semanal.loc[(control_semanal.index>="2011-07-04") & control_semanal.fuera])
with asistente:
    st.subheader("Consulta de indicadores")
    st.caption("Consultamos únicamente los agregados de la evaluación.")
    with st.expander("Preguntas disponibles"):
        for opciones in PREGUNTAS.values():
            st.write(opciones[0])
    pregunta=st.text_input("Escribe una pregunta",placeholder="¿Qué margen obtuvo PuLP?")
    if pregunta:
        with crear_base(ind,res["procedencia"]) as conn:
            st.write(responder(conn,pregunta)["respuesta"])
    st.caption(res["evaluacion"])
    st.dataframe(tabla("pruebas_asistente")[["pregunta","estado","respuesta","acierto"]],hide_index=True)
st.caption("Fuente: Daqing Chen · UCI Online Retail II · DOI 10.24432/C5CG6D · CC BY 4.0")
