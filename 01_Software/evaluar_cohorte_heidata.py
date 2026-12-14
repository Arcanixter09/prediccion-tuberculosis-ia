"""Compara señales de tamizaje en R2D2 TB dejando un país completo fuera cada vez."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, auc, confusion_matrix, f1_score, precision_recall_curve,
                             precision_score, roc_auc_score)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from evaluar_predictores_kharitode import RAIZ, sha256


ORIGEN = RAIZ / "01_Software/datos/originales/heidata-kgvq4t/CXR_HR_CRP_dataset.tab"
HUELLA = "a58f0968985ae8c98ac4e82b2e5e19e18ad2b582a4be41db2624477ffc191b09"
COLUMNAS = {
    "Country(SA=SouthAfrica;PH=thePhilippines;VN=Vietnam;UG=Uganda;IN=Indi": "pais",
    "Age(years)": "edad", "Sex": "sexo", "HIVStatus": "vih", "DiabetesStatus": "diabetes",
    "Microbiologicreferencestandard": "microbiologica", "SputumXpertUltraReferenceStandard": "ultra",
    "XpertHRTBScore": "host_response", "POCCRPresult(mg/L):": "pcr", "CAD4TBScore": "cad",
}
CONJUNTOS = {
    "clinica": (["edad"], ["sexo", "vih", "diabetes"]),
    "cad": (["cad"], []),
    "cad_pcr": (["cad", "pcr"], []),
    "cad_pcr_hr": (["cad", "pcr", "host_response"], []),
}
PAISES = {"South Africa", "India", "Philippines", "Uganda", "Vietnam"}
ETIQUETAS = {"TB Negative": 0, "TB Positive": 1}


def cargar(ruta):
    if sha256(ruta) != HUELLA:
        raise ValueError("La huella del extracto tabular difiere de la copia archivada")
    tabla = pd.read_csv(ruta, sep="\t", usecols=list(COLUMNAS)).rename(columns=COLUMNAS)
    if len(tabla) != 1392 or set(tabla.pais) != PAISES:
        raise ValueError("El tamaño o los países difieren de la cohorte publicada")
    if (not tabla.ultra.isin([*ETIQUETAS, "Indeterminate"]).all()
            or not tabla.microbiologica.isin(ETIQUETAS).all()):
        raise ValueError("Hay etiquetas desconocidas")
    if not np.isfinite(tabla[["edad", "cad", "pcr", "host_response"]].to_numpy()).all():
        raise ValueError("Hay mediciones no numéricas o faltantes")
    if not tabla.cad.between(0, 100).all() or (tabla.pcr < 0).any():
        raise ValueError("Hay puntajes fuera de dominio")
    tabla["vih"] = tabla.vih.fillna("Desconocido")
    tabla["pcr"] = np.log1p(tabla.pcr)
    return tabla


def ajustar(nombre, entrenamiento, y):
    numericas, categoricas = CONJUNTOS[nombre]
    if nombre == "cad":
        return None
    columnas = [("escala", StandardScaler(), numericas)]
    if categoricas:
        columnas.append(("categorias", OneHotEncoder(handle_unknown="ignore"), categoricas))
    modelo = Pipeline([("preprocesar", ColumnTransformer(columnas)),
                       ("logistica", LogisticRegression(C=1, max_iter=1000))])
    return modelo.fit(entrenamiento[numericas + categoricas], y)


def puntuar(nombre, modelo, tabla):
    if modelo is None:
        return tabla.cad.to_numpy()
    numericas, categoricas = CONJUNTOS[nombre]
    return modelo.predict_proba(tabla[numericas + categoricas])[:, 1]


def medir(y, puntaje, pred):
    vn, fp, fn, vp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    precision, recall, _ = precision_recall_curve(y, puntaje)
    return {"n": len(y), "positivos": int(sum(y)), "roc_auc": roc_auc_score(y, puntaje),
            "pr_auc": auc(recall, precision), "exactitud": accuracy_score(y, pred),
            "sensibilidad": float(vp / (vp + fn)), "especificidad": float(vn / (vn + fp)),
            "precision": precision_score(y, pred, zero_division=0), "f1": f1_score(y, pred, zero_division=0),
            "matriz": dict(zip(("VN", "FP", "FN", "VP"), map(int, (vn, fp, fn, vp)), strict=True))}


def evaluar(tabla, objetivo, registrar=None):
    muestra = tabla.loc[tabla[objetivo].isin(ETIQUETAS)]
    y = muestra[objetivo].map(ETIQUETAS).to_numpy()
    resultados = {}
    for nombre in CONJUNTOS:
        paises, puntajes, clases = {}, np.empty(len(y)), np.empty(len(y), dtype=bool)
        for pais in sorted(PAISES):
            prueba = muestra.pais.eq(pais).to_numpy()
            ajuste = ~prueba
            entrenamiento = muestra.iloc[ajuste]
            modelo = ajustar(nombre, entrenamiento, y[ajuste])
            interno = puntuar(nombre, modelo, entrenamiento)
            externo = puntuar(nombre, modelo, muestra.iloc[prueba])
            positivos = np.sort(interno[y[ajuste] == 1])[::-1]
            umbral = positivos[int(np.ceil(0.90 * len(positivos))) - 1]
            puntajes[prueba], clases[prueba] = externo, externo >= umbral
            paises[pais] = {"umbral": float(umbral), **medir(y[prueba], externo, clases[prueba])}
            if registrar is not None:
                registrar(nombre, pais, modelo, float(umbral), y[prueba], externo)
        resultados[nombre] = {"por_pais": paises, "total": medir(y, puntajes, clases),
                              "media_roc_auc": float(np.mean([p["roc_auc"] for p in paises.values()])),
                              "media_pr_auc": float(np.mean([p["pr_auc"] for p in paises.values()]))}
        if registrar is not None:
            registrar(nombre, "total", None, None, y, puntajes)
    return resultados


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--datos", type=Path, default=ORIGEN)
    cli.add_argument("--salida", type=Path, required=True)
    args = cli.parse_args()
    if args.salida.exists():
        cli.error("la salida ya existe, use un nombre nuevo")
    tabla = cargar(args.datos)
    resultados = {objetivo: evaluar(tabla, objetivo) for objetivo in ("ultra", "microbiologica")}
    evidencia = {"doi": "10.11588/data/KGVQ4T", "sha256": HUELLA, "n_original": len(tabla),
                 "variantes": CONJUNTOS, "resultados": resultados}
    with args.salida.open("x", encoding="utf-8") as archivo:
        archivo.write(json.dumps(evidencia, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    for etiqueta, variantes in resultados.items():
        for nombre, r in variantes.items():
            t = r["total"]
            print(f"{etiqueta:<15} {nombre:<12} ROC-AUC media {r['media_roc_auc']:.3f} | "
                  f"Sensibilidad {t['sensibilidad']:.3f} | Especificidad {t['especificidad']:.3f}")


if __name__ == "__main__":
    main()
