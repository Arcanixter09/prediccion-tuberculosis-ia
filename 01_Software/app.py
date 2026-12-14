"""Punto de entrada de Streamlit para el prototipo académico."""

import streamlit as st

from tb_app.datos import ErrorEvidencia, ErrorModelo, RepositorioEvidencias
from tb_app.presentacion import estilos
from tb_app.r2d2_evaluacion import modelos
from tb_app.r2d2_presentacion import datos, inicio, simulacion


st.set_page_config(page_title="Tamizaje de tuberculosis · UNMSM", layout="wide")
estilos()

paginas = {"Inicio": inicio, "Datos": datos, "Modelos y evaluación": modelos, "Simulación académica": simulacion}
with st.sidebar:
    st.caption("UNMSM · Inteligencia Artificial")
    st.markdown("### R2D2 TB")
    pagina = st.radio("Secciones", tuple(paginas), label_visibility="collapsed", key="seccion")

try:
    paginas[pagina](RepositorioEvidencias())
except ErrorEvidencia as error:
    st.error(f"No se pudo completar la sección. {error}")
    st.caption("Comprueba el archivo indicado y vuelve a cargar la página.")
except ErrorModelo as error:
    st.error(f"No se pudo completar la simulación. {error}")
