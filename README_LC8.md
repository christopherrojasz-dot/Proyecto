# Online Retail II · Decisiones comerciales

Analizamos las transacciones del minorista británico para decidir qué inventario asignar, cómo evaluar una campaña de retención y qué alertas revisar cada semana.

[Abrir el cuaderno ejecutado en Google Colab](https://colab.research.google.com/github/christopherrojasz-dot/Proyecto/blob/main/LC8_Online_Retail_II.ipynb)

## Reproducción

En Colab usamos **Entorno de ejecución → Ejecutar todas**. Descargamos las dos hojas del ZIP oficial de UCI, verificamos su huella y generamos las tablas y el paquete de Streamlit. Como alternativa podemos colocar el mismo ZIP oficial junto al cuaderno con el nombre `online+retail+ii.zip`.

## Aplicación

Desde la raíz instalamos las dependencias con `python -m pip install -r requirements.txt` y abrimos el tablero con `python -m streamlit run app.py`. En Streamlit Community Cloud seleccionamos este repositorio, la rama `main` y `app.py`. El tablero usa los archivos agregados de esta ejecución y verifica sus huellas.

**Fuente:** Daqing Chen, *Online Retail II*, [UCI](https://doi.org/10.24432/C5CG6D), CC BY 4.0. Filtramos, agregamos y modelamos las transacciones históricas.