"""Compara algoritmos nuevos solo en desarrollo, con el mismo conjunto clínico."""

import argparse
import json
from pathlib import Path

from sklearn.base import clone
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.model_selection import GridSearchCV
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import PolynomialFeatures

from evaluar_predictores_kharitode import (CONJUNTOS, SEMILLA_INTERNA, cargar_particiones, cargar_referencias,
                                         construir_entradas, grupos_cv, leer_json, medir, rehacer_pipeline, resumir)


def alternativas(logistica, grilla, semilla):
    preparar = logistica.named_steps["preparar"]
    interacciones = Pipeline([("preparar", clone(preparar)),
        ("interacciones", PolynomialFeatures(2, interaction_only=True, include_bias=False)),
        *[(nombre, clone(paso)) for nombre, paso in logistica.steps[1:]]])
    bosque = Pipeline([("preparar", clone(preparar)),
                        ("modelo", RandomForestClassifier(n_estimators=120, random_state=semilla))])
    boosting = Pipeline([("preparar", clone(preparar)),
                         ("modelo", HistGradientBoostingClassifier(max_iter=100, random_state=semilla))])
    return {
        "base": (logistica, grilla),
        "logistica_interacciones": (interacciones, grilla),
        "bosque": (bosque, {"modelo__max_depth": [3, 5, 8], "modelo__min_samples_leaf": [10, 25]}),
        "boosting": (boosting, {"modelo__max_leaf_nodes": [4, 8], "modelo__l2_regularization": [1, 5],
                                 "modelo__learning_rate": [0.035, 0.07]}),
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--salida", type=Path, required=True)
    args = cli.parse_args()
    if args.salida.exists():
        cli.error("la salida ya existe, use un nombre nuevo")
    manifiesto = leer_json("03_Evidencias/Evaluacion_Interna/resultados.json")
    referencias, _ = cargar_referencias(manifiesto)
    tabla, etiqueta, grupos, desarrollo, _, _ = cargar_particiones(manifiesto)
    columnas = CONJUNTOS["clinico_ampliado"]
    x = construir_entradas(tabla.iloc[desarrollo]).loc[:, list(columnas)]
    y, grupos = etiqueta.iloc[desarrollo], grupos[desarrollo]
    logistica = rehacer_pipeline(referencias["logistica"], columnas)
    modelos = alternativas(logistica, manifiesto["modelos"]["logistica"]["grilla"],
                            manifiesto["semillas"]["modelos"])
    resultados = {nombre: [] for nombre in modelos}
    exteriores = grupos_cv(x, y, grupos, manifiesto["semillas"]["cv"])
    for numero, (a, b) in enumerate(exteriores, start=1):
        xa, ya = x.iloc[a], y.iloc[a]
        interiores = grupos_cv(xa, ya, grupos[a], SEMILLA_INTERNA + numero)
        for nombre, (pipeline, grilla) in modelos.items():
            ajuste = GridSearchCV(pipeline, grilla, cv=interiores, scoring="roc_auc", error_score="raise")
            ajuste.fit(xa, ya)
            probabilidad = ajuste.predict_proba(x.iloc[b])[:, 1]
            resultados[nombre].append({"pliegue": numero, "hiperparametros": ajuste.best_params_,
                                       "metricas": medir(y.iloc[b], probabilidad)})
    resumen = resumir({"comparacion": resultados})["comparacion"]
    grillas = {nombre: grilla for nombre, (_, grilla) in modelos.items()}
    evidencia = {"n_desarrollo": len(x), "predictores": columnas, "grillas": grillas,
                 "referencia": "base = regresión logística clínica", "resumen": resumen, "pliegues": resultados}
    with args.salida.open("x", encoding="utf-8") as archivo:
        archivo.write(json.dumps(evidencia, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    for nombre, metricas in resumen.items():
        print(f"{nombre:<30} ROC-AUC {metricas['roc_auc']['media']:.4f}  PR-AUC {metricas['pr_auc']['media']:.4f}")


if __name__ == "__main__":
    main()
