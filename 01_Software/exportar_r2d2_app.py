"""Exporta simuladores y curvas agregadas con paridad frente a la evidencia R2D2."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import precision_recall_curve, roc_curve

from evaluar_cohorte_heidata import HUELLA, ORIGEN, RAIZ, cargar, evaluar


EVIDENCIA = RAIZ / "03_Evidencias/Exploracion_Clinica/heidata.json"
SIMULADORES = ("cad_pcr", "cad_pcr_hr")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--salida", type=Path, required=True)
    args = cli.parse_args()
    if args.salida.exists():
        cli.error("la salida ya existe, use una carpeta nueva")
    contenido = EVIDENCIA.read_bytes()
    evidencia = json.loads(contenido)
    tabla = cargar(ORIGEN)
    modelos, curvas = {}, {}
    for referencia in ("ultra", "microbiologica"):
        curvas[referencia] = {}

        def registrar(variante, pais, modelo, umbral, y, puntaje):
            fpr, tpr, _ = roc_curve(y, puntaje)
            precision, sensibilidad, _ = precision_recall_curve(y, puntaje)
            curvas[referencia].setdefault(variante, {})[pais] = {
                "roc": [fpr.tolist(), tpr.tolist()], "pr": [sensibilidad.tolist(), precision.tolist()]}
            if referencia == "ultra" and pais != "total" and variante in SIMULADORES:
                modelos.setdefault(pais, {})[variante] = (modelo, umbral)

        if evaluar(tabla, referencia, registrar) != evidencia["resultados"][referencia]:
            raise ValueError(f"La evaluación {referencia} difiere de la evidencia publicada")

    buffer = BytesIO()
    joblib.dump(modelos, buffer, compress=3)
    binario = buffer.getvalue()
    limites = {campo: [float(tabla[campo].min()), float(tabla[campo].max())]
               for campo in ("cad", "host_response")}
    limites["pcr"] = [round(float(np.expm1(extremo)), 8) for extremo in (tabla.pcr.min(), tabla.pcr.max())]
    manifiesto = {"doi": evidencia["doi"], "sha256_datos": HUELLA, "limites": limites,
                  "sha256_evaluacion": sha256(contenido).hexdigest(),
                  "sha256_modelos": sha256(binario).hexdigest(), "curvas": curvas}
    args.salida.mkdir()
    (args.salida / "simuladores.joblib").write_bytes(binario)
    (args.salida / "manifiesto.json").write_text(json.dumps(manifiesto, ensure_ascii=False, allow_nan=False) + "\n",
                                                encoding="utf-8")
    print(f"Paridad con la evidencia verificada. Se guardaron {sum(map(len, modelos.values()))} pipelines.")


if __name__ == "__main__":
    main()
