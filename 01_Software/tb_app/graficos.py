"""Gráficos agregados del panel."""

import altair as alt
import pandas as pd

from tb_app.servicios import MODELOS


TINTA = "#122E40"
TURQUESA = "#087F78"
AZUL = "#315C7B"
CLASES = ["Xpert positivo", "Xpert negativo"]
ORDEN_MATRIZ = ["Negativo", "Positivo"]


def estilo_grafico(grafico):
    return (grafico.configure_view(stroke=None)
            .configure_axis(labelColor=TINTA, titleColor=TINTA, labelFontSize=13, titleFontSize=13,
                            gridColor="#DDE8EC", domainColor="#A9BFC8", tickColor="#A9BFC8")
            .configure_legend(labelColor=TINTA, labelFontSize=13, titleColor=TINTA))


def grafico_cohortes(filas, altura=158):
    datos = pd.DataFrame(filas)
    datos["Etiqueta"] = datos["Registros"].map(lambda n: f"{n:,}".replace(",", " "))
    maximo = datos["Registros"].max()
    base = alt.Chart(datos).encode(
        y=alt.Y("Cohorte:N", sort=None, title=None),
        yOffset=alt.YOffset("Clase:N", sort=CLASES),
        x=alt.X("Registros:Q", title="Número de registros", scale=alt.Scale(domain=[0, int(maximo * 1.2)]),
                axis=alt.Axis(format="d", tickMinStep=1, tickCount=6)),
    )
    barras = base.mark_bar(cornerRadiusEnd=4).encode(
        color=alt.Color("Clase:N", scale=alt.Scale(domain=CLASES, range=[TURQUESA, AZUL]),
                        legend=alt.Legend(title=None, orient="top")),
        tooltip=["Cohorte:N", "Clase:N", "Registros:Q", alt.Tooltip("Proporción muestral:Q", format=".1%")],
    )
    etiquetas = base.mark_text(align="left", dx=7, color=TINTA, fontSize=13).encode(text="Etiqueta:N")
    return estilo_grafico((barras + etiquetas).properties(height=altura))


def grafico_metricas(filas, orden, modelos=None):
    if modelos is None:
        modelos = list(MODELOS.values())
    base = alt.Chart(pd.DataFrame(filas)).encode(
        y=alt.Y("Métrica:N", sort=orden, title=None, axis=alt.Axis(labelLimit=150)),
        yOffset=alt.YOffset("Modelo:N", sort=modelos),
        x=alt.X("Valor:Q", title="Puntuación de 0 a 1", scale=alt.Scale(domain=[0, 1]),
                axis=alt.Axis(values=[0, .25, .50, .75, 1], labelExpr="replace(format(datum.value, '.2f'), '.', ',')")),
    )
    barras = base.mark_bar(cornerRadiusEnd=4).encode(
        color=alt.Color("Modelo:N", scale=alt.Scale(domain=modelos,
                        range=[TURQUESA, AZUL, "#685383", "#8B5226"][:len(modelos)]),
                        legend=alt.Legend(title=None, orient="top", columns=1, labelLimit=270)),
        tooltip=["Modelo:N", "Métrica:N", alt.Tooltip("Etiqueta:N", title="Valor")],
    )
    etiquetas = base.mark_text(align="right", dx=-5, color="white", fontSize=13,
                               fontWeight="bold").encode(text="Etiqueta:N")
    altura = 470 if len(modelos) > 2 else 332
    return estilo_grafico((barras + etiquetas).properties(height=altura))


def grafico_matriz(filas, maximo, referencia="Xpert observado"):
    base = alt.Chart(pd.DataFrame(filas)).encode(
        x=alt.X("Clase asignada:N", sort=ORDEN_MATRIZ, axis=alt.Axis(labelAngle=0, titlePadding=9)),
        y=alt.Y("Xpert observado:N", title=referencia, sort=ORDEN_MATRIZ, axis=alt.Axis(titlePadding=9)),
    )
    mapa = base.mark_rect(cornerRadius=5, stroke="#F5F8FA", strokeWidth=4).encode(
        color=alt.Color("Registros:Q", scale=alt.Scale(domain=[0, maximo], range=["#E3F3F0", "#08776F"]),
                        legend=None),
        tooltip=[alt.Tooltip("Xpert observado:N", title=referencia), "Clase asignada:N", "Resultado:N", "Registros:Q"],
    )
    texto = alt.condition(f"datum.Registros >= {maximo * .68}", alt.value("white"), alt.value(TINTA))
    cifras = base.mark_text(dy=-8, fontSize=24, fontWeight="bold").encode(text="Registros:Q", color=texto)
    codigos = base.mark_text(dy=17, fontSize=12, fontWeight="bold").encode(text="Código:N", color=texto)
    return estilo_grafico((mapa + cifras + codigos).properties(height=190))
