"""Repite la CV anidada omitiendo un predictor por vez en desarrollo."""

import argparse
import json
from pathlib import Path

import numpy as np

from evaluar_predictores_kharitode import (CONJUNTOS, cargar_particiones, cargar_referencias,
                                         construir_entradas, experimento, leer_json, resumir)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--salida", type=Path, required=True)
    args = cli.parse_args()
    if args.salida.exists():
        cli.error("la salida ya existe, use un nombre nuevo")
    manifiesto = leer_json("03_Evidencias/Evaluacion_Interna/resultados.json")
    referencias, _ = cargar_referencias(manifiesto)
    tabla, y, grupos, desarrollo, _, fuente = cargar_particiones(manifiesto)
    x = construir_entradas(tabla.iloc[desarrollo])
    completas = CONJUNTOS["clinico_ampliado"]
    conjuntos = {"base": completas, **{f"sin_{c}": tuple(p for p in completas if p != c) for c in completas}}
    resultados = experimento(x, y.iloc[desarrollo], grupos[desarrollo], manifiesto,
                             {"logistica": referencias["logistica"]}, conjuntos)["logistica"]
    resumen = resumir({"logistica": resultados})["logistica"]
    anterior = leer_json("03_Evidencias/Exploracion_Clinica/kharitode.json")
    np.testing.assert_allclose(resumen["base"]["roc_auc"]["media"],
                               anterior["resumen"]["logistica"]["clinico_ampliado"]["roc_auc"]["media"],
                               rtol=0, atol=1e-10)
    with args.salida.open("x", encoding="utf-8") as archivo:
        json.dump({"fuente": fuente, "n": len(x), "referencia": "base = nueve predictores",
                   "conjuntos": conjuntos, "resumen": resumen, "pliegues": resultados}, archivo,
                  ensure_ascii=False, indent=2, allow_nan=False)
        archivo.write("\n")
    for nombre, metricas in resumen.items():
        auc = metricas["roc_auc"]
        print(f"{nombre:<40} {auc['media']:.3f}  delta {np.mean(auc['diferencias_pareadas_vs_base']):+.3f}")


if __name__ == "__main__":
    main()
