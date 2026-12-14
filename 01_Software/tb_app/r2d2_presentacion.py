"""Inicio, datos y simulación académica de R2D2 TB."""

import streamlit as st

from tb_app.graficos import grafico_cohortes
from tb_app.presentacion import decimal, entero
from tb_app.r2d2 import (CAMPOS, PAISES, VARIANTES, EntradaInvalida, cargar_evidencia,
                         cargar_manifiesto, cargar_simuladores, conteo, simular)


DOI_DATOS = "https://doi.org/10.11588/data/KGVQ4T"
DOI_ARTICULO = "https://doi.org/10.1093/cid/ciae549"
DESCRIPCIONES = {
    "cad": "Puntaje de 0 a 100 que CAD4TB v7 calculó a partir de la radiografía de tórax.",
    "pcr": "Proteína C reactiva medida en sangre. Es un indicador de inflamación y se expresa en mg/L.",
    "host_response": "Puntaje de una prueba de sangre que mide la respuesta del organismo. Usa una escala propia.",
}


def inicio(repositorio):
    evidencia = cargar_evidencia(repositorio)
    resultados = evidencia["resultados"]["ultra"]
    completo = resultados["cad_pcr_hr"]
    muestra = conteo(completo["total"])
    st.markdown("""
    <div class="hero-tb">
      <div class="institucion-tb">UNMSM · INTELIGENCIA ARTIFICIAL</div>
      <h1>Tamizaje de tuberculosis pulmonar</h1>
      <p>Estudiamos cuánto ayudan un puntaje de radiografía y dos mediciones de sangre a distinguir
      resultados positivos y negativos de Xpert Ultra en esputo.</p>
    </div>
    """, unsafe_allow_html=True)
    st.warning("Prototipo académico. La simulación es para ejemplos y carece de uso diagnóstico o clínico.")
    tarjetas = (
        ("Registros evaluados", entero(muestra.total), "Con Xpert Ultra interpretable"),
        ("Países", len(PAISES), "Un país reservado por ronda"),
        ("ROC-AUC media", decimal(completo["media_roc_auc"]), "Variante de tres mediciones"),
        ("Sensibilidad", decimal(100 * completo["total"]["sensibilidad"], 1) + " %", "Positivos identificados"),
    )
    for columna, (rotulo, valor, detalle) in zip(st.columns(4), tarjetas, strict=True):
        with columna, st.container(border=True):
            st.metric(rotulo, valor)
            st.caption(detalle)

    st.subheader("Cómo funciona")
    st.markdown("""
    <ol class="flujo-tb">
      <li><strong>Mediciones de radiografía y sangre</strong><span aria-hidden="true">→</span></li>
      <li><strong>Regresión logística</strong><span aria-hidden="true">→</span></li>
      <li><strong>Clase estimada</strong><span aria-hidden="true">→</span></li>
      <li><strong>Comparación con Xpert Ultra en esputo</strong></li>
    </ol>
    """, unsafe_allow_html=True)
    st.subheader("Qué encontramos")
    dos = resultados["cad_pcr"]["media_roc_auc"]
    tres = completo["media_roc_auc"]
    pais, fila = min(completo["por_pais"].items(), key=lambda item: item[1]["sensibilidad"])
    st.write(f"La ROC-AUC media fue **{decimal(dos)}** con radiografía y proteína C reactiva y subió a "
             f"**{decimal(tres)}** al añadir Host Response. En **{PAISES[pais]}** la sensibilidad de la "
             f"variante completa fue **{decimal(100 * fila['sensibilidad'], 1)} %**. El desempeño varía por país.")
    st.caption("Validación geográfica dentro del estudio R2D2 TB. Queda pendiente evaluar en otro estudio independiente.")


def datos(repositorio):
    evidencia = cargar_evidencia(repositorio)
    ultra = evidencia["resultados"]["ultra"]["cad"]
    original = evidencia["resultados"]["microbiologica"]["cad"]
    muestra = conteo(ultra["total"])
    st.title("Datos de R2D2 TB")
    st.write("Estudio prospectivo con participantes de cinco países. La referencia principal es el resultado "
             "de **Xpert Ultra en esputo**. También se evaluó una referencia compuesta (Xpert Ultra o cultivo).")
    for columna, (rotulo, valor) in zip(st.columns(4), (
        ("Extracto publicado", evidencia["n_original"]), ("Xpert positivo", muestra.positivos),
        ("Xpert negativo", muestra.negativos), ("Xpert indeterminado", evidencia["n_original"] - muestra.total),
    ), strict=True):
        with columna:
            st.metric(rotulo, entero(valor), border=True)
    st.subheader("Xpert Ultra por país")
    filas, resumen = [], []
    for codigo, pais in PAISES.items():
        pais_datos = conteo(ultra["por_pais"][codigo])
        for clase, n in (("Xpert positivo", pais_datos.positivos), ("Xpert negativo", pais_datos.negativos)):
            filas.append({"Cohorte": pais, "Clase": clase, "Registros": n, "Proporción muestral": n / pais_datos.total})
        resumen.append({"País": pais, "Evaluados": pais_datos.total, "Positivos": pais_datos.positivos,
                        "Negativos": pais_datos.negativos,
                        "Indeterminados": original["por_pais"][codigo]["n"] - pais_datos.total})
    st.altair_chart(grafico_cohortes(filas, altura=268), width="stretch", theme=None)
    st.caption("Se excluyen los resultados indeterminados de esta referencia. Las proporciones describen la muestra del estudio.")
    with st.expander("Conteos exactos por país"):
        st.dataframe(resumen, hide_index=True, width="stretch")
    st.subheader("Qué recibe el modelo")
    for columna, (campo, rotulo) in zip(st.columns(3), CAMPOS.items(), strict=True):
        with columna, st.container(border=True):
            st.markdown(f"**{rotulo}**")
            st.write(DESCRIPCIONES[campo])
    with st.expander("Qué se usó como referencia"):
        st.write("El resultado en esputo se usa para comprobar el acierto del modelo. El puntaje semicuantitativo "
                 "de esputo también queda fuera de las entradas. La comparación básica usa edad, sexo, VIH y diabetes medida.")
    st.markdown(f"[Datos públicos de Heidelberg, CC BY 4.0]({DOI_DATOS}) · [Publicación del estudio]({DOI_ARTICULO})")


def simulacion(repositorio):
    st.title("Simulación académica")
    st.write("Introduce mediciones ficticias para comparar la regresión logística de dos entradas con la de tres.")
    st.warning("Usa solo valores de ejemplo. La clase estimada carece de uso para diagnóstico o decisiones clínicas.")
    manifiesto = cargar_manifiesto(repositorio)
    with st.form("simulacion_r2d2"):
        pais = st.selectbox("País reservado", tuple(PAISES), format_func=PAISES.__getitem__, key="sim_pais",
                            help="Determina qué modelos del ejercicio se cargan. El país no es un predictor.")
        valores = {}
        ejemplos = {"cad": 58.0, "pcr": 12.0, "host_response": -1.50}
        for columna, (campo, rotulo) in zip(st.columns(3), CAMPOS.items(), strict=True):
            minimo, maximo = manifiesto["limites"][campo]
            with columna:
                valores[campo] = st.number_input(rotulo, min_value=minimo, max_value=maximo,
                    value=ejemplos[campo], format="%.6f" if campo == "cad" else "%.2f", key=f"sim_{campo}",
                    help=DESCRIPCIONES[campo] + f" Intervalo observado de {decimal(minimo, 3)} a {decimal(maximo, 3)}.")
        ejecutar = st.form_submit_button("Ejecutar simulación", type="primary")
    if ejecutar:
        try:
            resultado = simular(cargar_simuladores(manifiesto), manifiesto, pais, valores)
        except EntradaInvalida as error:
            st.error(str(error))
        else:
            st.info("Ambas variantes coinciden." if len(set(resultado.values())) == 1 else
                    "Las variantes asignan clases distintas al mismo ejemplo.")
            for columna, (variante, positiva) in zip(st.columns(2), resultado.items(), strict=True):
                with columna, st.container(border=True):
                    st.markdown(f"**{VARIANTES[variante]}**")
                    st.write("Clase Xpert Ultra positiva" if positiva else "Clase Xpert Ultra negativa")
    with st.expander("Cómo se asigna la clase", expanded=True):
        st.write("Las dos variantes cargan los modelos congelados de la ronda seleccionada. Cada una compara "
                 "su puntuación interna con un umbral elegido usando los otros cuatro países. "
                 "Se muestra la clase estimada. El formulario ya contiene un ejemplo ficticio.")
