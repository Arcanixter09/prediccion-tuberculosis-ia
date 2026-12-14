"""Congela la candidata clínica y la compara con V1 en la prueba interna original."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.model_selection import GridSearchCV

from armonizar import conteo
from evaluar_predictores_kharitode import (BASE, CONJUNTOS, RAIZ, UMBRAL, cargar_particiones,
                                         cargar_referencias, construir_entradas, grupos_cv, leer_json,
                                         medir, rehacer_pipeline)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--salida", type=Path, required=True, help="Carpeta nueva para el modelo y la evidencia")
    args = cli.parse_args()
    if args.salida.exists():
        cli.error("la carpeta de salida ya existe, use un nombre nuevo")
    manifiesto = leer_json("03_Evidencias/Evaluacion_Interna/resultados.json")
    referencias, huellas = cargar_referencias(manifiesto)
    v1 = referencias["logistica"]
    tabla, y, grupos, desarrollo, reserva, fuente = cargar_particiones(manifiesto)

    columnas = list(CONJUNTOS["clinico_ampliado"])
    x_ajuste = construir_entradas(tabla.iloc[desarrollo]).loc[:, columnas]
    y_ajuste = y.iloc[desarrollo]
    pliegues = grupos_cv(x_ajuste, y_ajuste, grupos[desarrollo], manifiesto["semillas"]["cv"])
    grilla = manifiesto["modelos"]["logistica"]["grilla"]
    busqueda = GridSearchCV(rehacer_pipeline(v1, columnas), grilla, scoring="roc_auc", cv=pliegues,
                            error_score="raise")
    busqueda.fit(x_ajuste, y_ajuste)
    candidata = busqueda.best_estimator_
    buffer = BytesIO()
    joblib.dump(candidata, buffer, compress=3)
    artefacto = buffer.getvalue()
    congelada = joblib.load(BytesIO(artefacto))

    x_prueba, y_prueba = construir_entradas(tabla.iloc[reserva]), y.iloc[reserva]
    puntajes_candidata = congelada.predict_proba(x_prueba.loc[:, columnas])[:, 1]
    np.testing.assert_array_equal(puntajes_candidata, candidata.predict_proba(x_prueba.loc[:, columnas])[:, 1])
    resultado_v1 = medir(y_prueba, v1.predict_proba(x_prueba.loc[:, list(BASE)])[:, 1])
    esperado = manifiesto["modelos"]["logistica"]["prueba_interna"]
    if resultado_v1["confusion"] != esperado["confusion"]:
        raise ValueError("La matriz de V1 difiere de la prueba interna original")
    for metrica, valor in resultado_v1.items():
        if metrica != "confusion":
            np.testing.assert_allclose(valor, esperado[metrica], rtol=0, atol=1e-10)
    resultado_candidata = medir(y_prueba, puntajes_candidata)

    nombre = "logistica-clinica.joblib"
    resultados = {"fuente": fuente, "umbral": UMBRAL, "algoritmo": "regresion_logistica",
                  "desarrollo": conteo(y_ajuste), "prueba_interna": conteo(y_prueba),
                  "predictores": columnas, "ajuste": busqueda.best_params_,
                  "modelo": {"archivo": nombre, "sha256": sha256(artefacto).hexdigest()},
                  "sha256_linea_base_v1": huellas["logistica"],
                  "modelos": {"base": resultado_v1, "candidata": resultado_candidata},
                  "diferencias_candidata_menos_base": {k: v - resultado_v1[k]
                      for k, v in resultado_candidata.items() if k != "confusion"}}
    salida = json.dumps(resultados, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    args.salida.mkdir()
    (args.salida / nombre).write_bytes(artefacto)
    (args.salida / "resultados.json").write_text(salida, encoding="utf-8")
    print(salida)


if __name__ == "__main__":
    main()
