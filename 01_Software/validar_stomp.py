"""Evalúa una vez los pipelines V1 congelados sobre la cohorte candidata STOMP-TB."""

import argparse
from datetime import datetime, timezone
from hashlib import file_digest
from importlib.metadata import version
import json
import platform

import joblib
import numpy as np
from sklearn.metrics import precision_recall_curve, roc_curve

from armonizar import armonizar, auditar_seleccion, cargar, codificar_objetivo, conteo
from eda import ORIGINALES, verificar_zip
from eda_estudios import EDADES, XPERT_S
from entrenar_kharitode import DISPLAY, METRICAS, PREDICTORES, RAIZ, UMBRAL, medir, plt


DIR_V1 = RAIZ / "01_Software/modelos/evaluacion_interna"
INTERNA = RAIZ / "03_Evidencias/Evaluacion_Interna/resultados.json"
HUELLAS_V1 = RAIZ / "03_Evidencias/Revision_Clinica/fuentes-e-integridad.json"
SALIDA = RAIZ / "03_Evidencias/Validacion_Externa"
PAQUETE = "STOMPstudy.zip"
BOOT_REPLICAS = 5000
BOOT_SEMILLA = 20261119
MATRIZ = ("VN", "FP", "FN", "VP")
ROTULOS = ("Accuracy", "Sensibilidad", "Especificidad", "Precisión", "F1", "ROC-AUC", "PR-AUC")
FUENTES = {"grupo_edad": ["age_group"], "sexo_femenino": ["sex_female"],
           "diabetes_declarada": ["medical_conditions___3", "medical_conditions___8"]}


def cargar_json(ruta):
    return json.loads(ruta.read_text(encoding="utf-8"))


def verificar_v1(esperados):
    observados = {}
    for relativo, esperado in esperados.items():
        with (RAIZ / relativo).open("rb") as archivo:
            observado = file_digest(archivo, "sha256").hexdigest()
        if observado != esperado:
            raise ValueError(f"El SHA-256 de V1 no coincide: {relativo}")
        observados[relativo] = observado
    return observados


def preparar_evaluacion(interna):
    if tuple(interna["predictores"]) != PREDICTORES or interna["umbral"] != UMBRAL:
        raise ValueError("La especificación de predictores o umbral de V1 no coincide")
    tabla, origen = cargar(PAQUETE)
    dominios = {"age_group": set(EDADES), "sex_female": {"0", "1"},
                "medical_conditions___3": {"0", "1"}, "medical_conditions___8": {"0", "1"}}
    for campo, dominio in dominios.items():
        if campo not in tabla or not tabla[campo].isin(dominio | {"NA", ""}).all():
            raise ValueError(f"Campo ausente o con codificación incompatible: {campo}")

    objetivo = codificar_objetivo(tabla, es_kharitode=False)
    mascara, seleccion = auditar_seleccion(tabla, objetivo, es_kharitode=False)
    x = armonizar(tabla.loc[mascara], es_kharitode=False).loc[:, list(PREDICTORES)]
    y = objetivo.loc[mascara].astype(int)
    esperado = {"total": 387, "positivo": 106, "negativo": 281, "sin_clase": 0}
    if (conteo(y) != esperado or not x.index.equals(y.index) or
            tuple(x.columns) != PREDICTORES or x.isna().all(axis=0).any()):
        raise ValueError("La selección externa o las entradas no coinciden con el protocolo")

    campos_com = [campo for campo in XPERT_S if campo.startswith("com_")]
    com = tabla.loc[mascara, campos_com].ne("NA").any(axis=1)
    auditoria = {
        "fuente": {**origen, "doi": "10.7281/T1/W2AG3A", "version": "1.1",
                   "periodo": "mayo de 2018 a diciembre de 2019"},
        "registros": seleccion["candidato"],
        "campos_xpert_sin_com": conteo(y.loc[~com]), "campos_xpert_con_com": conteo(y.loc[com]),
        "duplicados_exactos_excedentes": int(tabla.loc[mascara].duplicated().sum()),
        "columnas_fuente": FUENTES,
        "columnas_modelo": list(x.columns), "etiqueta_separada": y.name,
        "faltantes": {c: int(x[c].isna().sum()) for c in x},
        "diabetes_declarada_positiva": int(x.diabetes_declarada.eq(1).sum()),
    }
    return x, y, auditoria


def cargar_pipelines(interna, esperados):
    modelos = {}
    for nombre in DISPLAY:
        ruta = DIR_V1 / f"{nombre}.joblib"
        archivo_v1 = interna["archivos_modelos"][nombre]
        if (archivo_v1["archivo"] != ruta.name or
                archivo_v1["sha256"] != esperados[ruta.relative_to(RAIZ).as_posix()]):
            raise ValueError(f"Los dos registros de integridad discrepan para {nombre}")
        modelo = joblib.load(ruta)
        if (tuple(modelo.feature_names_in_) != PREDICTORES or
                tuple(modelo.classes_) != (0, 1) or
                modelo.named_steps["modelo"].get_params() != interna["modelos"][nombre]["configuracion_final"]):
            raise ValueError(f"Esquema, clases o parámetros de V1 incompatibles para {nombre}")
        modelos[nombre] = modelo
    return modelos


def evaluar(y, puntuacion):
    resultado = medir(y, puntuacion)
    matriz = resultado["confusion"]
    if matriz["VP"] + matriz["FP"] == 0:
        resultado["precision"] = None
    return resultado


def intervalos_bootstrap(y, puntuaciones):
    rng = np.random.default_rng(BOOT_SEMILLA)
    y = y.to_numpy()
    positivos, negativos = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
    replicas = {nombre: np.empty((BOOT_REPLICAS, len(METRICAS))) for nombre in puntuaciones}
    for i in range(BOOT_REPLICAS):
        muestra = np.concatenate((rng.choice(positivos, size=len(positivos), replace=True),
                                  rng.choice(negativos, size=len(negativos), replace=True)))
        for nombre, valores in puntuaciones.items():
            metrics = evaluar(y[muestra], valores[muestra])
            replicas[nombre][i] = [np.nan if metrics[m] is None else metrics[m] for m in METRICAS]

    intervalos = {}
    for nombre, muestra in replicas.items():
        intervalos[nombre] = {}
        for metrica, valores in zip(METRICAS, muestra.T, strict=True):
            validos = valores[np.isfinite(valores)]
            intervalo = np.quantile(validos, [0.025, 0.975]).tolist() if len(validos) else None
            intervalos[nombre][metrica] = {"ic95": intervalo, "replicas_validas": len(validos)}
    return intervalos


def tablas(resultados):
    def formato(x):
        return "—" if x is None else f"{x:.3f}".replace(".", ",")

    lineas = ["# Resultados agregados de la validación externa", "",
              "**Tabla 6. Métricas de V1 en STOMP-TB con IC del 95 %**", "",
              "| Métrica | Regresión logística V1 | Árbol de decisión V1 |", "| --- | ---: | ---: |"]
    for nombre, metrica in zip(ROTULOS, METRICAS, strict=True):
        fila = []
        for r in resultados.values():
            ic = r["bootstrap"][metrica]["ic95"]
            fila.append(f"{formato(r['externa'][metrica])} [{formato(ic[0])}; {formato(ic[1])}]" if ic else "—")
        lineas.append(f"| {nombre} | {' | '.join(fila)} |")
    lineas += ["", "**Tabla 7. Comparación entre prueba interna y validación externa de V1**", "",
               "Δ = STOMP-TB menos Kharitode, en puntos porcentuales. Diferencia descriptiva.", "",
               "| Modelo | Métrica | Kharitode | STOMP-TB | Δ (pp) |", "| --- | --- | ---: | ---: | ---: |"]
    for modelo, r in resultados.items():
        for nombre, metrica in zip(ROTULOS, METRICAS, strict=True):
            delta = r["diferencia_pp"][metrica]
            diferencia = "—" if delta is None else f"{delta:+.2f}".replace(".", ",")
            lineas.append(f"| {DISPLAY[modelo]} | {nombre} | {formato(r['interna'][metrica])} | "
                          f"{formato(r['externa'][metrica])} | {diferencia} |")
    lineas += ["", "**Tabla 8. Matrices de confusión a umbral 0,50**", "",
               "| Modelo | Cohorte | VN | FP | FN | VP |", "| --- | --- | ---: | ---: | ---: | ---: |"]
    for nombre, r in resultados.items():
        for clave, rotulo in (("interna", "Kharitode"), ("externa", "STOMP-TB")):
            celdas = " | ".join(str(r[clave]["confusion"][k]) for k in MATRIZ)
            lineas.append(f"| {DISPLAY[nombre]} | {rotulo} | {celdas} |")
    return "\n".join(lineas) + "\n"


def figuras(y, puntuaciones, resultados):
    colores = {"logistica": "#176687", "arbol": "#A64716"}
    for es_roc in (True, False):
        fig, eje = plt.subplots(figsize=(7.4, 4.8), layout="constrained")
        for nombre, valores in puntuaciones.items():
            if es_roc:
                abscisa, ordenada, _ = roc_curve(y, valores)
                area = resultados[nombre]["externa"]["roc_auc"]
            else:
                ordenada, abscisa, _ = precision_recall_curve(y, valores)
                area = resultados[nombre]["externa"]["pr_auc"]
            eje.plot(abscisa, ordenada, color=colores[nombre], linewidth=2,
                     label=f"{DISPLAY[nombre]} (AUC {area:.3f})")
        if es_roc:
            eje.plot([0, 1], [0, 1], "--", color="#657580", label="Azar")
        else:
            eje.axhline(y.mean(), linestyle="--", color="#657580", label="Fracción positiva de la muestra")
        titulo = "Figura 4. Curvas ROC" if es_roc else "Figura 5. Curvas precisión–sensibilidad"
        eje.set(title=f"{titulo} en STOMP-TB (n = {len(y)})",
                xlabel="Tasa de falsos positivos" if es_roc else "Sensibilidad",
                ylabel="Sensibilidad" if es_roc else "Precisión", xlim=(-0.015, 1.015), ylim=(-0.015, 1.025))
        eje.legend(loc="lower right")
        eje.grid(alpha=0.2)
        fig.savefig(SALIDA / ("figura-4-roc.png" if es_roc else "figura-5-pr.png"), dpi=170)
        plt.close(fig)

    fig, ejes = plt.subplots(1, 2, figsize=(8.6, 4.1), layout="constrained")
    fig.suptitle("Figura 6. Matrices de confusión en STOMP-TB (umbral 0,50)")
    vmax = int(y.value_counts().max())
    for eje, (nombre, r) in zip(ejes, resultados.items(), strict=True):
        matriz = np.array([r["externa"]["confusion"][k] for k in MATRIZ]).reshape(2, 2)
        eje.imshow(matriz, cmap="Blues", vmin=0, vmax=vmax)
        for (i, j), valor in np.ndenumerate(matriz):
            eje.text(j, i, str(valor), ha="center", va="center", fontsize=15,
                     color="white" if valor > 0.62 * vmax else "#142634")
        eje.set_title(DISPLAY[nombre])
        eje.set_xticks([0, 1], ["Negativo", "Positivo"])
        eje.set_yticks([0, 1], ["Negativo", "Positivo"])
        eje.set(xlabel="Clase asignada", ylabel="Xpert observado")
    fig.savefig(SALIDA / "figura-6-matrices.png", dpi=170)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--solo-verificar", action="store_true", help="Comprueba entradas sin obtener puntuaciones")
    args = parser.parse_args()
    esperados = cargar_json(HUELLAS_V1)["sha256_v1"]
    antes = verificar_v1(esperados)
    interna = cargar_json(INTERNA)
    versiones = {k: platform.python_version() if k == "python" else version(k) for k in interna["versiones"]}
    if versiones != interna["versiones"]:
        raise ValueError("El entorno debe coincidir con las versiones registradas para V1")
    x, y, auditoria = preparar_evaluacion(interna)
    modelos = cargar_pipelines(interna, esperados)
    if args.solo_verificar:
        print(json.dumps(auditoria, ensure_ascii=False, indent=2))
        return

    # Una carpeta existente señala que la ejecución ya se inició. No volver a puntuar ni sobreescribirla.
    SALIDA.mkdir(parents=True, exist_ok=False)
    try:
        puntuaciones = {nombre: modelo.predict_proba(x)[:, 1] for nombre, modelo in modelos.items()}
        if not all(np.isfinite(v).all() and ((v >= 0) & (v <= 1)).all() for v in puntuaciones.values()):
            raise ValueError("El pipeline generó puntuaciones inválidas")
        intervalos = intervalos_bootstrap(y, puntuaciones)
        resultados = {}
        for nombre, puntuacion in puntuaciones.items():
            prueba = interna["modelos"][nombre]["prueba_interna"]
            externa = evaluar(y, puntuacion)
            resultados[nombre] = {
                "interna": prueba, "externa": externa, "bootstrap": intervalos[nombre],
                "diferencia_pp": {m: None if externa[m] is None else 100 * (externa[m] - prueba[m])
                                  for m in METRICAS},
            }
        (SALIDA / "tablas.md").write_text(tablas(resultados), encoding="utf-8")
        figuras(y, puntuaciones, resultados)
    finally:
        despues = verificar_v1(esperados)
        if verificar_zip(ORIGINALES / PAQUETE)["md5"] != auditoria["fuente"]["md5"]:
            raise ValueError("El ZIP de STOMP-TB cambió durante la evaluación")

    informe = {
        "ejecutado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "versiones": versiones, "umbral": UMBRAL, "modelo_principal": "logistica", "comparador": "arbol",
        "cohorte": auditoria, "prueba_interna_n": interna["division"]["prueba_interna"],
        "bootstrap": {"replicas": BOOT_REPLICAS, "semilla": BOOT_SEMILLA,
                      "metodo": "Percentiles 2,5 y 97,5. Filas con reemplazo dentro de cada clase. Réplicas comunes a los modelos.",
                      "limite": "Condicional a la fracción muestral y a V1 fijo. Sin claves de paciente, centro o emparejamiento."},
        "solamente_inferencia": True, "sha256_v1_antes": antes, "sha256_v1_despues": despues,
        "modelos": resultados,
    }
    (SALIDA / "resultados.json").write_text(json.dumps(informe, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                                           encoding="utf-8")
    print(SALIDA / "tablas.md")


if __name__ == "__main__":
    main()
