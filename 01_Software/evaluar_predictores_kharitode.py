"""Compara predictores en desarrollo de Kharitode mediante CV anidada y pareada."""

import argparse
from hashlib import file_digest
from importlib.metadata import version
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import (accuracy_score, auc, confusion_matrix, f1_score,
                             precision_recall_curve, precision_score, roc_auc_score)
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold

from armonizar import armonizar, auditar_seleccion, cargar, codificar_objetivo, conteo


RAIZ = Path(__file__).resolve().parents[1]
BASE = ("grupo_edad", "sexo_femenino", "diabetes_declarada")
SINTOMAS = ("tos_reportada", "fiebre_reportada", "sudoracion_nocturna_reportada",
            "perdida_peso_reportada")
CONJUNTOS = {"base": BASE, "sintomas": BASE + SINTOMAS,
             "clinico_ampliado": BASE + SINTOMAS + ("vih_positivo", "duracion_mayor_14_dias")}
UMBRAL = 0.50
SEMILLA_INTERNA = 142


def leer_json(relativo):
    return json.loads((RAIZ / relativo).read_text(encoding="utf-8"))


def sha256(ruta):
    with ruta.open("rb") as archivo:
        return file_digest(archivo, "sha256").hexdigest()


def construir_entradas(tabla):
    x = armonizar(tabla, es_kharitode=True)
    x["perdida_peso_reportada"] = tabla.symp_fac___3.map({"0": 0, "1": 1}).where(
        tabla.symp_fac___99.eq("0")
    ).astype("Int8")
    unidad = tabla.length_symp_unit_fac
    duracion = pd.Series(pd.NA, index=tabla.index, dtype="Int8")
    for codigo, sufijo, limite in (("1", "days", 14), ("2", "wk", 2),
                                  ("3", "mnt", 0), ("4", "yr", 0)):
        valor = pd.to_numeric(tabla[f"length_symp_{sufijo}_fac"], errors="coerce")
        validos = unidad.eq(codigo) & valor.ge(0) & valor.ne(999)
        duracion.loc[validos] = valor.loc[validos].gt(limite).astype("Int8")
    x["duracion_mayor_14_dias"] = duracion
    return x.loc[:, list(CONJUNTOS["clinico_ampliado"])]


def grupos_cv(x, y, grupos, semilla):
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=semilla)
    pliegues = list(cv.split(x, y, grupos))
    for ajuste, evaluacion in pliegues:
        if np.intersect1d(grupos[ajuste], grupos[evaluacion]).size:
            raise ValueError("Se encontraron grupos compartidos entre ajuste y evaluación")
    np.testing.assert_array_equal(np.sort(np.concatenate([b for _, b in pliegues])), np.arange(len(y)))
    return pliegues


def cargar_particiones(manifiesto):
    tabla, fuente = cargar("Kharitodestudy.zip")
    etiqueta = codificar_objetivo(tabla, es_kharitode=True)
    elegibles, _ = auditar_seleccion(tabla, etiqueta, es_kharitode=True)
    tabla, y = tabla.loc[elegibles], etiqueta.loc[elegibles].astype(int)
    if conteo(y) != manifiesto["fuente"]["cohorte_candidata"]:
        raise ValueError("La selección Kharitode difiere de la evaluación original")
    originales = tabla.drop(columns="xpert_status_fac")
    grupos = originales.groupby(list(originales.columns), sort=False, dropna=False).ngroup().to_numpy()
    desarrollo, reserva = grupos_cv(tabla, y, grupos, manifiesto["semillas"]["division"])[0]
    if (conteo(y.iloc[desarrollo]) != manifiesto["division"]["entrenamiento"]
            or conteo(y.iloc[reserva]) != manifiesto["division"]["prueba_interna"]):
        raise ValueError("No se pudo reproducir la partición original")
    return tabla, y, grupos, desarrollo, reserva, fuente


def cargar_referencias(manifiesto):
    referencias, huellas = {}, {}
    for nombre, archivo in manifiesto["archivos_modelos"].items():
        ruta = RAIZ / "01_Software/modelos/evaluacion_interna" / archivo["archivo"]
        huellas[nombre] = sha256(ruta)
        if huellas[nombre] != archivo["sha256"]:
            raise ValueError(f"El SHA-256 de {nombre} difiere del manifiesto V1")
        modelo = joblib.load(ruta)
        if tuple(modelo.feature_names_in_) != BASE:
            raise ValueError(f"El esquema de {nombre} difiere de V1")
        referencias[nombre] = modelo
    return referencias, huellas


def rehacer_pipeline(original, columnas):
    pipeline = clone(original)
    edad, binarias = pipeline.named_steps["preparar"].transformers
    campos_binarios = [campo for campo in columnas if campo != "grupo_edad"]
    transformador = binarias[1].set_params(codificar__categories=[[-1, 0, 1] for _ in campos_binarios])
    transformaciones = [edad] if "grupo_edad" in columnas else []
    pipeline.set_params(preparar__transformers=[*transformaciones, ("binarias", transformador, campos_binarios)])
    return pipeline


def medir(y, puntajes):
    pred = puntajes >= UMBRAL
    vn, fp, fn, vp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    precision, sensibilidad, _ = precision_recall_curve(y, puntajes)
    return {"roc_auc": roc_auc_score(y, puntajes), "pr_auc": auc(sensibilidad, precision),
            "accuracy": accuracy_score(y, pred), "sensibilidad": float(vp / (vp + fn)),
            "especificidad": float(vn / (vn + fp)), "precision": precision_score(y, pred, zero_division=0),
            "f1": f1_score(y, pred, zero_division=0),
            "confusion": {clave: int(valor) for clave, valor in zip(("VN", "FP", "FN", "VP"), (vn, fp, fn, vp))}}


def experimento(x, y, grupos, manifiesto, referencias, conjuntos=CONJUNTOS):
    resultados = {nombre: {clave: [] for clave in conjuntos} for nombre in referencias}
    exteriores = grupos_cv(x, y, grupos, manifiesto["semillas"]["cv"])
    for numero, (a, b) in enumerate(exteriores, start=1):
        y_ajuste, y_evaluacion = y.iloc[a], y.iloc[b]
        interiores = grupos_cv(x.iloc[a], y_ajuste, grupos[a], SEMILLA_INTERNA + numero)
        for nombre, original in referencias.items():
            for clave, columnas in conjuntos.items():
                entradas = x.loc[:, list(columnas)]
                modelo = rehacer_pipeline(original, columnas)
                grilla = manifiesto["modelos"][nombre]["grilla"]
                busqueda = GridSearchCV(modelo, grilla, scoring="roc_auc", cv=interiores, error_score="raise")
                busqueda.fit(entradas.iloc[a], y_ajuste)
                puntajes = busqueda.predict_proba(entradas.iloc[b])[:, 1]
                resultados[nombre][clave].append({"pliegue": numero, "evaluacion": conteo(y_evaluacion),
                    "hiperparametros": busqueda.best_params_, "metricas": medir(y_evaluacion, puntajes)})
    return resultados


def resumir(resultados):
    resumen = {}
    for nombre, conjuntos in resultados.items():
        resumen[nombre] = {}
        base = [p["metricas"] for p in conjuntos["base"]]
        for clave, pliegues in conjuntos.items():
            metricas = [p["metricas"] for p in pliegues]
            resumen[nombre][clave] = {
                metrica: {"media": float(np.mean(valores)), "de": float(np.std(valores, ddof=1)),
                          "diferencias_pareadas_vs_base": (valores - [p[metrica] for p in base]).tolist()}
                for metrica in base[0] if metrica != "confusion"
                for valores in [np.array([p[metrica] for p in metricas])]
            }
    return resumen


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--salida", type=Path, required=True, help="Ruta nueva para los resultados agregados JSON")
    args = cli.parse_args()
    if args.salida.exists():
        cli.error("la salida ya existe, use un nombre nuevo")
    manifiesto = leer_json("03_Evidencias/Evaluacion_Interna/resultados.json")
    referencias, huellas = cargar_referencias(manifiesto)
    tabla, etiqueta, grupos, desarrollo, _, fuente = cargar_particiones(manifiesto)
    x, y = construir_entradas(tabla.iloc[desarrollo]), etiqueta.iloc[desarrollo]
    resultados = experimento(x, y, grupos[desarrollo], manifiesto, referencias)
    resumen = resumir(resultados)
    reporte = {
        "diseno": "Exploratorio en desarrollo de Kharitode; 5 pliegues exteriores y 5 interiores agrupados y pareados",
        "fuente": fuente, "desarrollo": conteo(y), "sha256_referencias_v1": huellas,
        "versiones": {paquete: version(paquete) for paquete in ("pandas", "numpy", "scikit-learn", "joblib")},
        "predictores": CONJUNTOS, "faltantes": {c: int(x[c].isna().sum()) for c in x},
        "umbrales": {"clasificacion": UMBRAL}, "semillas": {**manifiesto["semillas"], "cv_interior_base": SEMILLA_INTERNA},
        "resumen": resumen, "pliegues": resultados,
    }
    with args.salida.open("x", encoding="utf-8") as destino:
        destino.write(json.dumps(reporte, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    for nombre, conjuntos in resumen.items():
        for clave, metricas in conjuntos.items():
            detalle = ", ".join(f"{m}={v['media']:.3f}" for m, v in metricas.items())
            print(f"{nombre} | {clave}: {detalle}")


if __name__ == "__main__":
    main()
