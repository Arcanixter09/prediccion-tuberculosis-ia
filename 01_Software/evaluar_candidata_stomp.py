"""Evalúa la transferencia de dos pipelines congelados al extracto STOMP-TB."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import auc, precision_recall_curve, roc_auc_score

from armonizar import armonizar, auditar_seleccion, cargar, codificar_objetivo, conteo
from eda_estudios import XPERT_S
from evaluar_predictores_kharitode import (BASE, CONJUNTOS, RAIZ, UMBRAL, cargar_referencias,
                                         leer_json, medir)


CARPETA_MODELO = "03_Evidencias/Exploracion_Clinica/prueba_interna"
DURACIONES = {"cough_weeks": "tos_reportada", "feverchills_weeks": "fiebre_reportada",
              "nightsweats_weeks": "sudoracion_nocturna_reportada", "weightloss_weeks": "perdida_peso_reportada"}
REPLICAS = 2000
SEMILLA = 20261201


def construir_entradas_stomp(tabla):
    x = armonizar(tabla, es_kharitode=False)
    x["perdida_peso_reportada"] = tabla.weight_loss.map({"0": 0, "1": 1}).astype("Int8")
    aplica = pd.DataFrame({campo: x[sintoma].eq(1) for campo, sintoma in DURACIONES.items()})
    semanas = tabla.loc[:, list(DURACIONES)].apply(pd.to_numeric, errors="coerce")
    semanas = semanas.where(aplica.fillna(False) & semanas.ge(0) & semanas.ne(999))
    duracion = pd.Series(pd.NA, index=tabla.index, dtype="Int8")
    completo = (aplica.notna().all(axis=1) & aplica.any(axis=1)
                & semanas.notna().sum(axis=1).eq(aplica.sum(axis=1)))
    duracion.loc[completo] = 0
    duracion.loc[semanas.gt(2).any(axis=1)] = 1
    x["duracion_mayor_14_dias"] = duracion
    return x.loc[:, list(CONJUNTOS["clinico_ampliado"])]


def intervalo_pareado(y, base, candidata):
    rng = np.random.default_rng(SEMILLA)
    negativos, positivos = np.flatnonzero(y == 0), np.flatnonzero(y == 1)
    muestras = np.empty((REPLICAS, 2))
    for i in range(REPLICAS):
        filas = np.r_[rng.choice(negativos, len(negativos)), rng.choice(positivos, len(positivos))]
        real = y[filas]
        b, c = base[filas], candidata[filas]
        pb, sb, _ = precision_recall_curve(real, b)
        pc, sc, _ = precision_recall_curve(real, c)
        muestras[i] = roc_auc_score(real, c) - roc_auc_score(real, b), auc(sc, pc) - auc(sb, pb)
    return dict(zip(("roc_auc", "pr_auc"), np.quantile(muestras, [0.025, 0.975], axis=0).T.tolist(), strict=True))


def cargar_candidata():
    registro = leer_json(f"{CARPETA_MODELO}/resultados.json")
    modelo = registro["modelo"]
    binario = (RAIZ / CARPETA_MODELO / modelo["archivo"]).read_bytes()
    if sha256(binario).hexdigest() != modelo["sha256"]:
        raise ValueError("El SHA-256 del modelo de nueve predictores no coincide")
    pipeline = joblib.load(BytesIO(binario))
    if (tuple(pipeline.feature_names_in_) != CONJUNTOS["clinico_ampliado"]
            or tuple(pipeline.classes_) != (0, 1) or registro["umbral"] != UMBRAL):
        raise ValueError("El esquema, clases o umbral de la candidata no coinciden")
    return pipeline, modelo["sha256"]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--salida", type=Path, required=True)
    args = cli.parse_args()
    if args.salida.exists():
        cli.error("la salida ya existe, use un nombre nuevo")
    v1, huellas = cargar_referencias(leer_json("03_Evidencias/Evaluacion_Interna/resultados.json"))
    candidata, huella = cargar_candidata()
    externa_v1 = leer_json("03_Evidencias/Validacion_Externa/resultados.json")
    tabla, fuente = cargar("STOMPstudy.zip")
    objetivo = codificar_objetivo(tabla, es_kharitode=False)
    seleccion, _ = auditar_seleccion(tabla, objetivo, es_kharitode=False)
    tabla, y = tabla.loc[seleccion], objetivo.loc[seleccion].astype(int)
    if conteo(y) != externa_v1["cohorte"]["registros"]:
        raise ValueError("El extracto no reproduce los casos y controles originales")
    x = construir_entradas_stomp(tabla)
    b = v1["logistica"].predict_proba(x.loc[:, list(BASE)])[:, 1]
    c = candidata.predict_proba(x)[:, 1]
    base = medir(y, b)
    esperado = externa_v1["modelos"]["logistica"]["externa"]
    if base["confusion"] != esperado["confusion"]:
        raise ValueError("La matriz V1 no coincide")
    for metrica in base.keys() - {"confusion"}:
        np.testing.assert_allclose(base[metrica], esperado[metrica], rtol=0, atol=1e-10)
    nuevo = medir(y, c)
    com = tabla[[campo for campo in XPERT_S if campo.startswith("com_")]].ne("NA").any(axis=1)
    reporte = {"alcance": "Evaluación retrospectiva con aproximaciones de armonización",
               "fuente": fuente, "cohorte": conteo(y), "umbral": UMBRAL,
               "sha256": {"v1": huellas["logistica"], "candidata": huella},
               "faltantes": {campo: int(x[campo].isna().sum()) for campo in x},
               "modelos": {"base": base, "candidata": nuevo},
               "deltas": {m: nuevo[m] - base[m] for m in base if m != "confusion"},
               "bootstrap_pareado": {"replicas": REPLICAS, "semilla": SEMILLA,
                                      "ic95_deltas": intervalo_pareado(y.to_numpy(), b, c)},
               "por_campos_xpert": {nombre: {"registros": conteo(y.loc[mascara]),
                                             "base": medir(y.loc[mascara], b[mascara]),
                                             "candidata": medir(y.loc[mascara], c[mascara])}
                                     for nombre, mascara in (("sin_com", ~com), ("con_com", com))}}
    with args.salida.open("x", encoding="utf-8") as archivo:
        archivo.write(json.dumps(reporte, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    for nombre, metricas in reporte["modelos"].items():
        print(nombre, metricas)
    print(reporte["bootstrap_pareado"])


if __name__ == "__main__":
    main()
