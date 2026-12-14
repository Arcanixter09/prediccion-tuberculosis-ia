"""Evaluación de V1 y comparación experimental con más predictores."""

import streamlit as st

from tb_app.datos import ErrorEvidencia
from tb_app.graficos import grafico_matriz, grafico_metricas
from tb_app.presentacion import decimal, entero
from tb_app.servicios import METRICAS, MODELOS, celdas_matriz, comparacion_clinica, evaluaciones, metricas_cohorte


COHORTES = {"Kharitode": "Prueba interna · Kharitode", "STOMP-TB": "Validación externa · STOMP-TB"}
CURVAS = {
    "Kharitode": ("Evaluacion_Interna/figura-1-roc.png", "Evaluacion_Interna/figura-2-pr.png"),
    "STOMP-TB": ("Validacion_Externa/figura-4-roc.png", "Validacion_Externa/figura-5-pr.png"),
}
AYUDAS = {
    "accuracy": "Proporción de registros clasificados correctamente.",
    "sensibilidad": "De los Xpert positivos, cuántos identificó el modelo.",
    "especificidad": "De los Xpert negativos, cuántos identificó el modelo.",
    "f1": "Combina la precisión de los positivos asignados y la sensibilidad.",
    "roc_auc": "Mide qué tan bien se ordenan los positivos por encima de los negativos. 0,50 equivale al azar.",
    "pr_auc": "Área bajo la curva de precisión frente a sensibilidad. Depende de la proporción de positivos.",
}


def modelos(repositorio):
    st.title("Modelos y evaluación")
    st.write("Compara ambos modelos en la misma muestra y revisa dónde aciertan o se equivocan.")
    info = evaluaciones(repositorio)
    resultados = info["modelos"]
    cohorte = st.radio("Cohorte de evaluación", tuple(COHORTES), format_func=COHORTES.__getitem__,
                       horizontal=True, key="cohorte_evaluacion")
    muestra = info["prueba"] if cohorte == "Kharitode" else info["validacion"]
    st.caption(f"**{entero(muestra.total)} registros**, con {entero(muestra.positivos)} positivos y "
               f"{entero(muestra.negativos)} negativos según Xpert. Umbral V1 de **{decimal(info['umbral'], 2)}**. "
               f"Modelo principal preespecificado · {info['principal']}.")

    pestanas = ["Métricas V1", "Matrices de confusión V1", "Curvas ROC y PR V1"]
    if cohorte == "Kharitode":
        pestanas.append("Experimento con más predictores")
    comparacion, matrices, curvas, *experimento = st.tabs(pestanas)
    with comparacion:
        mostrar_metricas(resultados, cohorte, muestra)
    with matrices:
        mostrar_matrices(resultados, cohorte)
    with curvas:
        mostrar_curvas(repositorio, cohorte, muestra)
    if experimento:
        with experimento[0]:
            mostrar_experimento(repositorio)

    with st.expander("Tablas técnicas · comparación interna y externa, IC y validación cruzada"):
        tablas_tecnicas(info)


def mostrar_experimento(repositorio):
    st.subheader("¿Cuánto aportan los síntomas y antecedentes?")
    try:
        experimento = comparacion_clinica(repositorio)
    except ErrorEvidencia as error:
        st.warning(str(error))
        return
    st.write(f"Comparamos dos regresiones logísticas sobre los mismos **{entero(experimento['muestra'].total)} "
             "registros** reservados de Kharitode. La candidata agrega tos, fiebre, sudoración nocturna, "
             "pérdida de peso, VIH declarado y duración de síntomas a los tres predictores de V1.")
    nombres = {"base": "V1 · 3 predictores", "candidata": "Candidata · 9 predictores"}
    claves = ("roc_auc", "pr_auc", "accuracy", "sensibilidad", "especificidad")
    orden = [METRICAS[clave] for clave in claves]
    filas = [{"Métrica": fila["Métrica"], "Modelo": nombre, "Valor": fila[clave],
              "Etiqueta": decimal(fila[clave])}
             for fila in experimento["metricas"] if fila["Métrica"] in orden
             for clave, nombre in nombres.items()]
    st.altair_chart(grafico_metricas(filas, orden, list(nombres.values())), width="stretch", theme=None)
    base, candidata = (experimento["matrices"][clave] for clave in nombres)
    with st.container(border=True):
        st.write(f"Con umbral {decimal(0.5, 2)}, los **falsos positivos** pasaron de **{base['FP']} a "
                 f"{candidata['FP']}** y los **falsos negativos**, de **{base['FN']} a {candidata['FN']}**.")
    st.caption("Resultado retrospectivo en Kharitode. La candidata requiere una validación externa con variables "
               "comparables y disponibilidad confirmada antes de Xpert.")


def mostrar_metricas(resultados, cohorte, muestra):
    valores = {codigo: metricas_cohorte(modelo, cohorte) for codigo, modelo in resultados.items()}
    st.subheader("Comparación de los dos modelos")
    orden = [METRICAS[codigo] for codigo in AYUDAS]
    filas = [{"Modelo": MODELOS[codigo], "Métrica": metrica, "Valor": mediciones[metrica],
              "Etiqueta": decimal(mediciones[metrica])}
             for codigo, mediciones in valores.items() for metrica in orden]
    st.altair_chart(grafico_metricas(filas, orden), width="stretch", theme=None)

    with st.container(key="lectura_evaluacion"):
        st.subheader("Lectura por modelo")
        seleccion = st.selectbox("Modelo para las tarjetas y la interpretación", tuple(MODELOS),
                                 format_func=MODELOS.__getitem__, key="modelo_evaluacion")
        codigos = tuple(AYUDAS)
        for fila in (codigos[:3], codigos[3:]):
            for espacio, codigo in zip(st.columns(3), fila, strict=True):
                rotulo = METRICAS[codigo]
                with espacio:
                    st.metric(rotulo if codigo != "accuracy" else "Exactitud",
                              decimal(valores[seleccion][rotulo]), help=AYUDAS[codigo], border=True)

        matriz = resultados[seleccion][cohorte]
        with st.container(border=True, key="tarjeta_interpretacion"):
            st.markdown(f"**Cómo leer el resultado en {cohorte}**")
            st.write(f"De **{entero(muestra.positivos)} positivos**, el modelo identificó **{entero(matriz['VP'])}** "
                     f"y dejó **{entero(matriz['FN'])} falsos negativos**. De **{entero(muestra.negativos)} negativos**, "
                     f"identificó **{entero(matriz['VN'])}** y generó **{entero(matriz['FP'])} falsos positivos**.")
    st.caption("Las métricas describen estas muestras retrospectivas. La composición de cada muestra influye "
               "en la exactitud, la precisión, F1 y PR-AUC.")


def mostrar_matrices(resultados, cohorte):
    st.subheader(f"Clasificación de los registros en {cohorte}")
    st.write("Lee el resultado Xpert en las filas y la clase del modelo en las columnas. "
             "La intensidad aumenta con el conteo y usa una escala común para los dos modelos.")
    maximo = max(n for modelo in resultados.values() for n in modelo[cohorte].values())
    for espacio, (codigo, nombre) in zip(st.columns(2), MODELOS.items(), strict=True):
        with espacio, st.container(border=True, key=f"tarjeta_matriz_{codigo}"):
            st.markdown(f"**{nombre}**")
            figura = grafico_matriz(celdas_matriz(resultados[codigo][cohorte]), maximo)
            st.altair_chart(figura, width="stretch", theme=None)
    with st.expander("Qué significa cada casilla"):
        st.markdown(
            "- **VN · Verdadero negativo.** Xpert negativo y clase negativa.\n"
            "- **VP · Verdadero positivo.** Xpert positivo y clase positiva.\n"
            "- **FP · Falso positivo.** Xpert negativo y clase positiva.\n"
            "- **FN · Falso negativo.** Xpert positivo y clase negativa."
        )


def mostrar_curvas(repositorio, cohorte, muestra):
    st.subheader(f"Desempeño a través de distintos umbrales en {cohorte}")
    st.caption("Figuras de la evaluación V1. Usa el control de pantalla completa para ampliarlas.")
    textos = (
        ("Curva ROC", "Muestra cómo cambia la detección de positivos al aceptar más falsos positivos. "
         "Una curva más cercana a la esquina superior izquierda separa mejor las clases."),
        ("Curva precisión–sensibilidad", "Muestra qué proporción de las asignaciones positivas es correcta mientras "
         "cambia la detección de positivos. La línea horizontal marca la fracción positiva de la muestra "
         f"({decimal(100 * muestra.positivos / muestra.total, 1)} %)."),
    )
    with st.container(key="curvas_evaluacion"):
        for espacio, ruta, (titulo, texto) in zip(st.columns(2), CURVAS[cohorte], textos, strict=True):
            with espacio, st.container(border=True):
                st.markdown(f"**{titulo}**")
                try:
                    st.image(repositorio.leer_figura(ruta), width="stretch")
                except (ErrorEvidencia, OSError, ValueError):
                    st.warning(f"No se pudo mostrar la figura «{ruta}».")
                st.caption(texto)


def tablas_tecnicas(info):
    st.caption(f"IC del 95 % externos con {entero(info['replicas'])} réplicas bootstrap estratificadas. "
               "Δ es STOMP-TB menos Kharitode en puntos porcentuales.")
    configuracion = {c: st.column_config.NumberColumn(format="%.3f") for c in (
        "Kharitode", "STOMP-TB", "IC externo inferior", "IC externo superior")}
    configuracion["Δ externo − interno (pp)"] = st.column_config.NumberColumn(format="%+.2f")
    for codigo, nombre in MODELOS.items():
        st.markdown(f"**{nombre}**")
        st.dataframe(info["modelos"][codigo]["comparacion"], hide_index=True, width="stretch",
                     column_config=configuracion)
    st.markdown("**Validación cruzada ajustada en Kharitode**")
    st.caption("Media y desviación estándar entre los pliegues de la búsqueda de hiperparámetros. "
               "Como la búsqueda usa los mismos pliegues, el desempeño estimado puede ser optimista.")
    for codigo, nombre in MODELOS.items():
        st.markdown(f"**{nombre}**")
        st.dataframe(info["modelos"][codigo]["cv"], hide_index=True, width="stretch", column_config={
            "Media": st.column_config.NumberColumn(format="%.3f"),
            "DE": st.column_config.NumberColumn(format="%.3f"),
        })
