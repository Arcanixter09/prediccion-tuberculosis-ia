"""Vistas generales y simulación académica de Streamlit."""

import streamlit as st

from tb_app.graficos import grafico_cohortes
from tb_app.inferencia import OPCIONES, ErrorEntrada, cargar_modelos, simular
from tb_app.servicios import MODELOS, PREDICTORES, UMBRAL_V1, cohortes, distribucion, evaluaciones, exclusiones, predictores


DOI_DATOS = "https://doi.org/10.7281/T1/W2AG3A"
DOI_ARTICULO = "https://doi.org/10.1371/journal.pmed.1003420"


def estilos():
    st.markdown("""
    <style>
    .stMainBlockContainer { max-width: 1230px; padding: 2.5rem clamp(1rem, 4vw, 3.75rem) 3rem; }
    [data-testid="stSidebar"] { border-right: 1px solid #d6e4e9; }
    [data-testid="stSidebar"] .stRadio [role="radiogroup"] { gap: .35rem; }
    [data-testid="stSidebar"] .stRadio label {
        padding: .46rem .55rem; border-radius: .45rem; align-items: center;
    }
    [data-testid="stSidebar"] .stRadio label:has(input:checked) { background: #d9eeeb; }
    .hero-tb {
        background: radial-gradient(ellipse at 105% 10%, #17676a 0%, transparent 60%), #102d40;
        color: #f6fcff; border-radius: 1rem; border: 1px solid #285367;
        padding: clamp(1.4rem, 4vw, 3.1rem); margin-bottom: .3rem;
    }
    .hero-tb h1 { color: inherit; line-height: 1.08; font-size: clamp(2rem, 4.5vw, 3.65rem); max-width: 880px; }
    .hero-tb p { color: #d4e8ee; max-width: 690px; font-size: 1.08rem; margin: .55rem 0 0; }
    .hero-tb .institucion-tb { color: #b4f3e6; font-size: .8rem; font-weight: 700; letter-spacing: .08em; }
    [data-testid="stMetricValue"] { font-weight: 700; font-variant-numeric: tabular-nums; }
    [data-testid="stMetricLabel"] p { font-size: .94rem; }
    [class*="st-key-tarjeta_"], .st-key-lectura_evaluacion [data-testid="stMetric"] {
        background: #fff; border-radius: .65rem;
    }
    .flujo-tb {
        display: flex; flex-wrap: wrap; gap: .5rem; padding: 0; margin: 0;
        list-style: none !important; align-items: center;
    }
    .flujo-tb li { display: flex; align-items: center; gap: .5rem; margin: 0; }
    .flujo-tb strong {
        display: block; background: #e6f2f2; color: #144f51; padding: .45rem .7rem;
        border-radius: .35rem; font-size: .9rem;
    }
    .flujo-tb span { color: #396477; }
    [data-testid="stCaptionContainer"] { color: #455f6d !important; opacity: 1 !important; }
    @media (max-width: 1120px) {
        .st-key-curvas_evaluacion [data-testid="stHorizontalBlock"] { flex-direction: column; }
        .st-key-curvas_evaluacion [data-testid="stColumn"] { width: 100% !important; }
    }
    @media (max-width: 650px) { .stMainBlockContainer { padding-top: 2rem; } }
    </style>
    """, unsafe_allow_html=True)


def entero(n):
    return f"{n:,}".replace(",", "\u202f")


def decimal(n, decimales=3):
    return f"{n:.{decimales}f}".replace(".", ",")


def inicio(repositorio):
    st.markdown("""
    <div class="hero-tb">
      <div class="institucion-tb">UNMSM · INTELIGENCIA ARTIFICIAL</div>
      <h1>Clasificación del resultado de Xpert MTB/RIF</h1>
      <p>Estudiamos si los datos clínicos y demográficos ayudan a distinguir resultados positivos y negativos
      en el contexto del diagnóstico de tuberculosis.</p>
    </div>
    """, unsafe_allow_html=True)
    st.warning("Prototipo académico. Esta aplicación no es una herramienta diagnóstica.")
    estudios = cohortes(repositorio)
    nombres = predictores(repositorio)
    info = evaluaciones(repositorio)
    tarjetas = [(e.nombre, entero(e.candidata.total), e.rol) for e in estudios] + [
        ("Modelos evaluados", len(info["modelos"]), "Regresión logística y árbol"),
        ("Predictores de V1", len(nombres), "Edad, sexo y diabetes"),
    ]
    for indice, (espacio, (rotulo, cifra, ayuda)) in enumerate(zip(st.columns(4), tarjetas, strict=True)):
        with espacio, st.container(border=True, key=f"tarjeta_inicio_{indice}"):
            st.metric(rotulo, cifra)
            st.caption(ayuda)

    st.subheader("Cómo funciona")
    pasos = ("Datos clínicos", "Preparación", "Modelos ML", "Evaluación", "Visualización")
    elementos = '<span aria-hidden="true">→</span>'
    st.markdown('<ol class="flujo-tb">' + "".join(
        f"<li><strong>{paso}</strong>{elementos if indice < len(pasos) - 1 else ''}</li>"
        for indice, paso in enumerate(pasos)
    ) + "</ol>", unsafe_allow_html=True)
    st.caption("Las dos cohortes se armonizaron para compartir los mismos predictores y la referencia Xpert.")

    st.subheader("Hallazgos de la evaluación")
    for espacio, (codigo, nombre) in zip(st.columns(2), MODELOS.items(), strict=True):
        filas = {fila["Métrica"]: fila for fila in info["modelos"][codigo]["comparacion"]}
        roc = filas["ROC-AUC"]
        sensibilidad = filas["Sensibilidad"]["Δ externo − interno (pp)"]
        especificidad = filas["Especificidad"]["Δ externo − interno (pp)"]
        with espacio, st.container(border=True, key=f"tarjeta_hallazgo_{codigo}"):
            st.markdown(f"**{nombre}**")
            st.write(f"ROC-AUC de **{decimal(roc['Kharitode'])}** en Kharitode y "
                     f"**{decimal(roc['STOMP-TB'])}** en STOMP-TB.")
            cambio = f"Sensibilidad {sensibilidad:+.1f} pp · Especificidad {especificidad:+.1f} pp"
            st.caption(f"Cambio de Kharitode a STOMP-TB · {cambio.replace('.', ',')}")
    st.caption("Ambos modelos detectaron una mayor proporción de positivos en STOMP-TB, "
               "con una menor proporción de negativos correctamente clasificados.")


def datos(repositorio):
    st.title("Datos")
    st.write("Kharitode aportó los registros de desarrollo y prueba interna. STOMP-TB se reservó para la validación externa.")
    estudios = cohortes(repositorio)
    alcance = st.radio("Registros a consultar", ("Selección candidata", "Extracto original"),
                       horizontal=True, key="alcance")
    candidata = alcance == "Selección candidata"
    resumenes = [estudio.candidata if candidata else estudio.original for estudio in estudios]
    for indice, (espacio, estudio, resumen) in enumerate(zip(st.columns(2), estudios, resumenes, strict=True)):
        with espacio, st.container(border=True, key=f"tarjeta_cohorte_{indice}"):
            st.metric(estudio.nombre, entero(resumen.total))
            st.caption(f"{estudio.lugar} · {entero(resumen.positivos)} positivos · {entero(resumen.negativos)} negativos")

    st.subheader("Distribución de resultados Xpert")
    st.write("Xpert MTB/RIF es una prueba molecular que detecta material genético de la bacteria de la tuberculosis "
             "y marcadores de resistencia a rifampicina. Aquí se usa el resultado positivo o negativo para "
             "tuberculosis como referencia al evaluar los modelos.")
    filas = distribucion(estudios, candidata)
    st.altair_chart(grafico_cohortes(filas), width="stretch", theme=None)
    st.caption("Las proporciones corresponden a muestras seleccionadas de casos y controles. "
               "No representan necesariamente la prevalencia en la población.")

    st.subheader("Procedencia y uso experimental")
    st.dataframe([{
        "Cohorte": e.nombre, "Procedencia": e.lugar, "Periodo": e.periodo,
        "Registros": r.total, "Uso experimental": e.rol,
    } for e, r in zip(estudios, resumenes, strict=True)], hide_index=True, width="stretch")
    with st.expander("Conteos, proporciones y criterios de selección"):
        st.dataframe(filas, hide_index=True, width="stretch", column_config={
            "Proporción muestral": st.column_config.NumberColumn(format="percent"),
        })
        st.dataframe([{
            "Cohorte": e.nombre, "Extracto original": e.original.total, "Selección candidata": e.candidata.total,
            "Cohorte publicada": e.publicado.total, "Variables originales": e.variables,
            "45 años o más en el extracto": e.proporcion_45_o_mas,
            "Duplicados excedentes en el extracto": e.duplicados_excedentes,
        } for e in estudios], hide_index=True, width="stretch", column_config={
            "45 años o más en el extracto": st.column_config.NumberColumn(format="percent"),
        })
        k = estudios[0]
        diferencia = k.candidata.negativos - k.publicado.negativos
        st.write(f"La selección candidata de Kharitode contiene {entero(diferencia)} negativos más que la cohorte publicada. "
                 "Los extractos carecen de identificadores para verificar repeticiones individuales. En STOMP-TB "
                 "faltan campos para comprobar por registro todos los criterios de selección.")

    st.subheader("Los tres predictores de V1")
    explicaciones = {
        "Grupo de edad": "Intervalos usados en los estudios, en lugar de edades individuales.",
        "Sexo registrado": "Categoría registrada en el extracto y armonizada entre los estudios.",
        "Diabetes declarada": "Antecedente declarado en el estudio, independiente de una prueba de laboratorio.",
    }
    for indice, (espacio, nombre) in enumerate(zip(st.columns(3), predictores(repositorio), strict=True)):
        with espacio, st.container(border=True, key=f"tarjeta_predictor_{indice}"):
            st.markdown(f"**{nombre}**")
            st.write(explicaciones[nombre])
    with st.expander("Variables descartadas y motivos"):
        for nombre, motivo in exclusiones(repositorio).items():
            st.markdown(f"**{nombre}.** {motivo}")
        st.markdown("**Campos de Xpert y datos posteriores.** Se excluyeron de la entrada para evitar usar el "
                    "resultado que el modelo intenta clasificar o información posterior a la prueba.")
    st.markdown(f"[Depósito de Johns Hopkins]({DOI_DATOS}) · [Artículo de Baik et al.]({DOI_ARTICULO})")


def simulacion(repositorio):
    st.title("Simulación académica")
    st.write("Prueba una combinación de ejemplo y compara la clase que asigna cada modelo V1.")
    st.warning("Usa entradas de ejemplo. El resultado es exclusivamente educativo y no debe usarse "
               "para diagnosticar tuberculosis ni tomar decisiones clínicas.")
    modelos = cargar_modelos(repositorio)
    with st.form("ejemplo_v1"):
        valores = {}
        for espacio, (campo, opciones) in zip(st.columns(3), OPCIONES.items(), strict=True):
            with espacio:
                valores[campo] = st.selectbox(PREDICTORES[campo], tuple(opciones), index=None,
                                              placeholder="Selecciona una opción", format_func=opciones.__getitem__,
                                              key=campo)
        ejecutar = st.form_submit_button("Ejecutar simulación", type="primary")

    if ejecutar:
        try:
            resultado = simular(modelos, valores)
        except ErrorEntrada as error:
            st.error(str(error))
        else:
            coincide = len(set(resultado.values())) == 1
            st.info("Los dos modelos coinciden." if coincide else "Los dos modelos asignan clases distintas.")
            for espacio, (codigo, nombre) in zip(st.columns(2), MODELOS.items(), strict=True):
                with espacio, st.container(border=True, key=f"tarjeta_simulacion_{codigo}"):
                    st.markdown(f"**{nombre}**")
                    st.write("Clase Xpert positiva" if resultado[codigo] else "Clase Xpert negativa")

    with st.expander("Cómo leer la simulación", expanded=True):
        st.write(f"Cada modelo aplica su preparación aprendida en Kharitode y asigna la clase positiva "
                 f"si su puntuación interna alcanza el umbral de **{decimal(UMBRAL_V1, 2)}**. "
                 "La pantalla muestra solo la clase. Las puntuaciones carecen de calibración clínica y "
                 "el desempeño de ambos modelos varió entre las cohortes evaluadas.")

