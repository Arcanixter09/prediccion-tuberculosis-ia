"""Vista de validación geográfica, errores y curvas de R2D2 TB."""

import altair as alt
import streamlit as st

from tb_app.datos import ErrorEvidencia
from tb_app.graficos import estilo_grafico, grafico_matriz, grafico_metricas
from tb_app.presentacion import decimal, entero
from tb_app.r2d2 import (METRICAS, PAISES, REFERENCIAS, VARIANTES, cargar_evidencia,
                         cargar_manifiesto, conteo)
from tb_app.servicios import celdas_matriz


ALCANCES = {"total": "Todos los países", **PAISES}


def modelos(repositorio):
    evidencia = cargar_evidencia(repositorio)
    st.title("Modelos y evaluación")
    st.write("En cada ronda entrenamos con cuatro países y evaluamos en el quinto. Así comprobamos cómo cambian "
             "los resultados cuando el modelo se enfrenta a datos de otro país del estudio.")
    izquierda, derecha = st.columns(2)
    with izquierda:
        referencia = st.selectbox("Resultado de referencia", tuple(REFERENCIAS), format_func=REFERENCIAS.__getitem__,
                                  key="r2_referencia")
    with derecha:
        alcance = st.selectbox("País mostrado", tuple(ALCANCES), format_func=ALCANCES.__getitem__, key="r2_alcance")
    resultados = evidencia["resultados"][referencia]
    filas = {k: r["total"] if alcance == "total" else r["por_pais"][alcance] for k, r in resultados.items()}
    muestra = conteo(filas["cad"])
    st.caption(f"{entero(muestra.total)} registros evaluados · {entero(muestra.positivos)} positivos · "
               f"{entero(muestra.negativos)} negativos según la referencia seleccionada.")
    comparar, errores, curvas = st.tabs(["Comparación", "Errores por variante", "Curvas ROC y PR"])
    with comparar:
        mostrar_comparacion(resultados, filas, alcance)
    with errores:
        variante = st.selectbox("Variante para analizar", tuple(VARIANTES), index=3,
                                 format_func=VARIANTES.__getitem__, key="r2_variante")
        mostrar_errores(filas[variante], alcance)
    with curvas:
        mostrar_curvas(repositorio, referencia, alcance, filas)
    st.caption("Validación geográfica dentro de R2D2 TB. Queda pendiente comprobar el desempeño en otro estudio independiente.")


def mostrar_comparacion(resultados, filas, alcance):
    st.subheader("Cuánto aporta cada conjunto de mediciones")
    global_ = alcance == "total"
    claves = ("roc_auc", "pr_auc", "sensibilidad", "especificidad")
    rotulos = {metrica: METRICAS[metrica] for metrica in claves}
    if global_:
        rotulos.update({"roc_auc": "ROC-AUC media", "pr_auc": "PR-AUC media"})
    valores = {variante: {m: resultados[variante][f"media_{m}"] if global_ and m in ("roc_auc", "pr_auc") else fila[m]
                          for m in claves} for variante, fila in filas.items()}
    items = [{"Métrica": rotulos[m], "Modelo": VARIANTES[k], "Valor": v, "Etiqueta": decimal(v)}
             for k, mediciones in valores.items() for m, v in mediciones.items()]
    st.altair_chart(grafico_metricas(items, list(rotulos.values()), list(VARIANTES.values())),
                    width="stretch", height=470, theme=None)
    st.caption("ROC-AUC resume qué tan bien se ordenan positivos y negativos. PR-AUC resume el equilibrio entre "
               "detectar positivos y acertar cuando se asigna esa clase. "
               + ("En la vista global, las áreas son promedios simples por país. Sensibilidad y especificidad usan "
                  "los conteos de todos los países." if global_ else "Los valores corresponden al país reservado."))
    with st.expander("Ver métricas completas por variante"):
        st.dataframe([{"Variante": VARIANTES[k], **{rotulo: decimal(fila[m]) for m, rotulo in METRICAS.items()}}
                      for k, fila in filas.items()], hide_index=True, width="stretch")
        if global_:
            st.caption("Las áreas de esta tabla se calculan al juntar los puntajes de todas las rondas.")


def mostrar_errores(fila, alcance):
    medida = fila["matriz"]
    izquierda, derecha = st.columns([1.15, 1])
    with izquierda:
        st.altair_chart(grafico_matriz(celdas_matriz(medida), max(medida.values()), referencia="Resultado observado"),
                        width="stretch", theme=None)
    with derecha:
        st.markdown(f"**{ALCANCES[alcance]}**")
        st.write(f"Detectó **{entero(medida['VP'])} de {entero(fila['positivos'])} positivos** y dejó "
                 f"**{entero(medida['FN'])} falsos negativos**.")
        st.write(f"Identificó **{entero(medida['VN'])} de {entero(fila['n'] - fila['positivos'])} negativos** y produjo "
                 f"**{entero(medida['FP'])} falsos positivos**.")
        st.caption("El umbral de cada ronda se eligió en los países de entrenamiento para alcanzar allí al menos "
                   "90 % de sensibilidad. La sensibilidad observada puede variar en el país reservado.")


def mostrar_curvas(repositorio, referencia, alcance, filas):
    try:
        curvas = cargar_manifiesto(repositorio)["curvas"][referencia]
        for columna, (tipo, x_titulo, y_titulo) in zip(st.columns(2), (
            ("roc", "Tasa de falsos positivos", "Sensibilidad"), ("pr", "Sensibilidad", "Precisión positiva"),
        ), strict=True):
            puntos = [{"x": x, "y": y, "orden": indice, "Variante": VARIANTES[k]}
                      for k in VARIANTES for indice, (x, y) in enumerate(zip(*curvas[k][alcance][tipo], strict=True))]
            lineas = alt.Chart(alt.Data(values=puntos)).mark_line(strokeWidth=2).encode(
                x=alt.X("x:Q", title=x_titulo, scale=alt.Scale(domain=[0, 1])),
                y=alt.Y("y:Q", title=y_titulo, scale=alt.Scale(domain=[0, 1])),
                order="orden:Q", color=alt.Color("Variante:N", sort=list(VARIANTES.values()),
                    scale=alt.Scale(domain=list(VARIANTES.values()), range=["#087F78", "#315C7B", "#685383", "#8B5226"]),
                    legend=alt.Legend(orient="bottom", columns=1, title=None, labelLimit=270)))
            if tipo == "roc":
                guia = alt.Chart(alt.Data(values=[{"x": 0, "y": 0}, {"x": 1, "y": 1}])).mark_line(
                    color="#6b7780", strokeDash=[5, 4]).encode(x="x:Q", y="y:Q")
            else:
                muestra = conteo(filas["cad"])
                guia = alt.Chart(alt.Data(values=[{"y": muestra.positivos / muestra.total}])).mark_rule(
                    color="#6b7780", strokeDash=[5, 4]).encode(y="y:Q")
            with columna:
                st.markdown("**ROC**" if tipo == "roc" else "**Precisión y sensibilidad**")
                st.altair_chart(estilo_grafico((lineas + guia).properties(height=245)), width="stretch", theme=None)
    except (ErrorEvidencia, KeyError, TypeError, ValueError):
        st.warning("No se pudieron verificar las curvas R2D2 para la selección.")
        return
    st.caption("La línea punteada marca el azar en ROC y la fracción positiva observada en PR. "
               + ("Vista global con los puntajes agrupados de las cinco rondas." if alcance == "total"
                  else "Curvas calculadas en el país seleccionado."))
