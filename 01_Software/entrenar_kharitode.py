"""Entrena dos modelos y evalúa su desempeño interno sobre Kharitode."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform

import joblib
import matplotlib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, auc, confusion_matrix, f1_score,
                             precision_recall_curve, precision_score, recall_score,
                             roc_auc_score, roc_curve)
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

from armonizar import armonizar, auditar_seleccion, cargar, codificar_objetivo, conteo
from eda_estudios import EDADES

matplotlib.use("Agg")
import matplotlib.pyplot as plt


RAIZ = Path(__file__).resolve().parents[1]
SEMILLA_DIVISION = 42
SEMILLA_CV = 43
SEMILLA_MODELOS = 44
UMBRAL = 0.50
PREDICTORES = ("grupo_edad", "sexo_femenino", "diabetes_declarada")
EXCLUSIONES = {
    "vih_positivo": "Origen y disponibilidad temporal de la medida consolidada por verificar.",
    "tos_reportada": "Día de consulta frente al día o días previos en STOMP-TB.",
    "fiebre_reportada": "Ventanas diferentes y la pregunta de STOMP-TB incluye escalofríos.",
    "sudoracion_nocturna_reportada": "Ventanas de captación diferentes.",
}
METRICAS = ("accuracy", "sensibilidad", "especificidad", "precision", "f1", "roc_auc", "pr_auc")
DISPLAY = {"logistica": "Regresión logística", "arbol": "Árbol de decisión"}


def cargar_desarrollo():
    tabla, fuente = cargar("Kharitodestudy.zip")
    objetivo = codificar_objetivo(tabla, es_kharitode=True)
    seleccion, auditoria = auditar_seleccion(tabla, objetivo, es_kharitode=True)
    datos = tabla.loc[seleccion]
    y = objetivo.loc[seleccion].astype(int)
    if conteo(y) != {"total": 1405, "positivo": 701, "negativo": 704, "sin_clase": 0}:
        raise ValueError("La cohorte de desarrollo no coincide con la selección aprobada")
    x = armonizar(datos, es_kharitode=True).loc[:, list(PREDICTORES)]
    originales = datos.drop(columns="xpert_status_fac")
    # La coincidencia de campos originales mantiene juntas las filas incluso si difieren en la etiqueta.
    grupos = originales.groupby(list(originales.columns), sort=False, dropna=False).ngroup().to_numpy()
    return x, y, grupos, fuente, auditoria


def validar_particion(grupos, a, b):
    if np.intersect1d(grupos[a], grupos[b]).size:
        raise ValueError("Una familia de registros coincidentes cruza las particiones")


def particiones(x, y, grupos):
    iterador = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEMILLA_DIVISION)
    train, test = next(iterador.split(x, y, groups=grupos))
    validar_particion(grupos, train, test)
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEMILLA_CV)
    pliegues = list(cv.split(x.iloc[train], y.iloc[train], groups=grupos[train]))
    for a, b in pliegues:
        validar_particion(grupos[train], a, b)
    naive_train, naive_test = train_test_split(
        np.arange(len(y)), test_size=0.2, stratify=y, random_state=SEMILLA_DIVISION
    )
    grupos_cruzados = np.intersect1d(grupos[naive_train], grupos[naive_test])
    auditoria = {
        "entrenamiento": conteo(y.iloc[train]), "prueba_interna": conteo(y.iloc[test]),
        "porcentaje_prueba": round(100 * len(test) / len(y), 4),
        "grupos_coincidentes_entre_entrenamiento_y_prueba": 0,
        "grupos_repetidos_en_cohorte": int((pd.Series(grupos).value_counts() > 1).sum()),
        "grupos_que_cruzarian_con_division_ordinaria": int(grupos_cruzados.size),
        "filas_en_esos_grupos": int(np.isin(grupos, grupos_cruzados).sum()),
        "faltantes": {k: {nombre: int(n) for nombre, n in x.iloc[idx].isna().sum().items()}
                      for k, idx in (("entrenamiento", train), ("prueba_interna", test))},
        "pliegues_cv": [{"entrenamiento": conteo(y.iloc[train[a]]), "validacion": conteo(y.iloc[train[b]]),
                         "grupos_cruzados": 0} for a, b in pliegues],
    }
    return train, test, pliegues, auditoria


def preprocesamiento():
    edad = Pipeline([
        ("imputar", SimpleImputer(missing_values=pd.NA, strategy="constant", fill_value="desconocido")),
        ("codificar", OneHotEncoder(categories=[[*EDADES, "desconocido"]], sparse_output=False)),
    ])
    binarias = Pipeline([
        ("imputar", SimpleImputer(strategy="constant", fill_value=-1)),
        ("codificar", OneHotEncoder(categories=[[-1, 0, 1], [-1, 0, 1]], sparse_output=False)),
    ])
    return ColumnTransformer([("edad", edad, ["grupo_edad"]),
                              ("binarias", binarias, ["sexo_femenino", "diabetes_declarada"])])


def modelos():
    logistica = Pipeline([
        ("preparar", preprocesamiento()), ("escalar", StandardScaler()),
        ("modelo", LogisticRegression(solver="lbfgs", max_iter=1000, random_state=SEMILLA_MODELOS)),
    ])
    arbol = Pipeline([
        ("preparar", preprocesamiento()), ("modelo", DecisionTreeClassifier(random_state=SEMILLA_MODELOS)),
    ])
    return {
        "logistica": (logistica, {"modelo__C": [0.01, 0.1, 1, 10]}),
        "arbol": (arbol, {"modelo__criterion": ["gini", "entropy"],
                          "modelo__max_depth": [2, 3, 4, 5], "modelo__min_samples_leaf": [40, 20, 10]}),
    }


def medir(y, puntaje):
    pred = puntaje >= UMBRAL
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    precision, recall, _ = precision_recall_curve(y, puntaje)
    return {
        "accuracy": accuracy_score(y, pred), "sensibilidad": recall_score(y, pred),
        "especificidad": float(tn / (tn + fp)), "precision": precision_score(y, pred, zero_division=0),
        "f1": f1_score(y, pred, zero_division=0), "roc_auc": roc_auc_score(y, puntaje),
        "pr_auc": auc(recall, precision),
        "confusion": {k: int(v) for k, v in zip(("VN", "FP", "FN", "VP"), (tn, fp, fn, tp), strict=True)},
    }


def evaluar_cv(pipeline, x, y, pliegues):
    por_pliegue = []
    puntajes = np.full(len(y), np.nan)
    for a, b in pliegues:
        modelo = clone(pipeline).fit(x.iloc[a], y.iloc[a])
        puntajes[b] = modelo.predict_proba(x.iloc[b])[:, 1]
        por_pliegue.append(medir(y.iloc[b], puntajes[b]))
    if np.isnan(puntajes).any():
        raise ValueError("La validación cruzada no cubrió todo el entrenamiento")
    return {
        "promedio": {m: float(np.mean([p[m] for p in por_pliegue])) for m in METRICAS},
        "de_muestral": {m: float(np.std([p[m] for p in por_pliegue], ddof=1)) for m in METRICAS},
        "matriz_acumulada_fuera_de_pliegue": medir(y, puntajes)["confusion"],
        "por_pliegue": por_pliegue,
    }


def entrenar(x, y, pliegues):
    resultados, ajustados = {}, {}
    for nombre, (base, grilla) in modelos().items():
        busqueda = GridSearchCV(base, grilla, cv=pliegues, scoring="roc_auc", error_score="raise")
        busqueda.fit(x, y)
        mejor = busqueda.best_estimator_
        ajustados[nombre] = mejor
        resultados[nombre] = {
            "configuracion_base": base.named_steps["modelo"].get_params(), "grilla": grilla,
            "mejores_hiperparametros": busqueda.best_params_,
            "configuracion_final": mejor.named_steps["modelo"].get_params(),
            "busqueda_cv": [
                {"parametros": p, "roc_auc_promedio": float(media), "rango": int(rango)}
                for p, media, rango in zip(busqueda.cv_results_["params"], busqueda.cv_results_["mean_test_score"],
                                           busqueda.cv_results_["rank_test_score"], strict=True)
            ],
            "cv_base": evaluar_cv(base, x, y, pliegues),
            "cv_ajustada": evaluar_cv(mejor, x, y, pliegues),
        }
    return resultados, ajustados


def figuras(directorio, y, puntajes, resultados):
    colores = {"logistica": "#176687", "arbol": "#A64716"}
    for numero, tipo, x_label, y_label in (
        (1, "ROC", "Tasa de falsos positivos", "Sensibilidad"),
        (2, "precisión–sensibilidad", "Sensibilidad", "Precisión"),
    ):
        figura, eje = plt.subplots(figsize=(7.3, 5), layout="constrained")
        for nombre, valores in puntajes.items():
            if numero == 1:
                abscisa, ordenada, _ = roc_curve(y, valores)
                metrica = "roc_auc"
            else:
                ordenada, abscisa, _ = precision_recall_curve(y, valores)
                metrica = "pr_auc"
            area = resultados[nombre]["prueba_interna"][metrica]
            label = f"{DISPLAY[nombre]} (AUC {area:.3f})"
            eje.plot(abscisa, ordenada, label=label, color=colores[nombre], linewidth=2)
        if numero == 1:
            eje.plot([0, 1], [0, 1], "--", color="#657580", label="Azar")
        else:
            eje.axhline(y.mean(), linestyle="--", color="#657580", label="Fracción positiva de la prueba")
        eje.set(xlabel=x_label, ylabel=y_label, xlim=(-0.015, 1.015), ylim=(-0.015, 1.025),
                title=f"Figura {numero}. Curvas {tipo} en la prueba interna\nKharitode, n = {len(y)}")
        eje.legend(loc="lower right")
        eje.grid(alpha=0.22)
        figura.savefig(directorio / f"figura-{numero}-{'roc' if numero == 1 else 'pr'}.png", dpi=170)
        plt.close(figura)

    figura, ejes = plt.subplots(1, 2, figsize=(8.4, 4.1), layout="constrained")
    figura.suptitle("Figura 3. Matrices de confusión de la prueba interna (umbral 0,50)")
    for eje, (nombre, datos) in zip(ejes, resultados.items(), strict=True):
        c = datos["prueba_interna"]["confusion"]
        matriz = [[c["VN"], c["FP"]], [c["FN"], c["VP"]]]
        eje.imshow(matriz, cmap="Blues", vmin=0, vmax=int(y.value_counts().max()))
        for i, fila in enumerate(matriz):
            for j, valor in enumerate(fila):
                eje.text(j, i, str(valor), ha="center", va="center", fontsize=15,
                         color="white" if valor > y.value_counts().max() * 0.64 else "#101F2B")
        eje.set_title(DISPLAY[nombre])
        eje.set_xticks([0, 1], ["Negativo", "Positivo"])
        eje.set_yticks([0, 1], ["Negativo", "Positivo"])
        eje.set(xlabel="Clase asignada", ylabel="Xpert observado")
    figura.savefig(directorio / "figura-3-matrices.png", dpi=170)
    plt.close(figura)


def tabla_metricas(resultados):
    lineas = ["# Resultados agregados de evaluación interna", "",
              "**Tabla 3. Métricas en validación cruzada y prueba interna de Kharitode**", "",
              "En CV se presenta media ± DE muestral entre los cinco pliegues. Umbral 0,50.", "",
              "| Modelo | Evaluación | Accuracy | Sensibilidad | Especificidad | Precisión | F1 | ROC-AUC | PR-AUC |",
              "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    matrices = []
    for nombre, modelo in resultados.items():
        for clave, etiqueta in (("cv_base", "CV base"), ("cv_ajustada", "CV ajustada"),
                               ("prueba_interna", "Prueba interna ajustada")):
            datos = modelo[clave]
            if clave == "prueba_interna":
                celdas = [f"{datos[m]:.3f}" for m in METRICAS]
                matriz = datos["confusion"]
            else:
                celdas = [f"{datos['promedio'][m]:.3f} ± {datos['de_muestral'][m]:.3f}" for m in METRICAS]
                matriz = datos["matriz_acumulada_fuera_de_pliegue"]
            lineas.append("| " + " | ".join((DISPLAY[nombre], etiqueta, *celdas)) + " |")
            matrices.append("| " + " | ".join((DISPLAY[nombre], etiqueta, *map(str, matriz.values()))) + " |")
    lineas.extend(["", "**Tabla 4. Matrices de confusión de Kharitode**", "",
                   "En CV se suman las predicciones de validación de los cinco pliegues.", "",
                   "| Modelo | Evaluación | VN | FP | FN | VP |", "| --- | --- | ---: | ---: | ---: | ---: |",
                   *matrices, ""])
    return "\n".join(lineas)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--evidencias", type=Path, default=RAIZ / "03_Evidencias" / "Evaluacion_Interna")
    cli.add_argument("--modelos", type=Path, default=RAIZ / "01_Software" / "modelos" / "evaluacion_interna")
    args = cli.parse_args()
    x, y, grupos, fuente, seleccion = cargar_desarrollo()
    train, test, pliegues, division = particiones(x, y, grupos)
    resultados, ajustados = entrenar(x.iloc[train], y.iloc[train], pliegues)
    x_test, y_test = x.iloc[test], y.iloc[test]
    puntajes, archivos_modelos = {}, {}
    args.evidencias.mkdir(parents=True, exist_ok=True)
    args.modelos.mkdir(parents=True, exist_ok=True)
    for nombre, modelo in ajustados.items():
        puntajes[nombre] = modelo.predict_proba(x_test)[:, 1]
        resultados[nombre]["prueba_interna"] = medir(y_test, puntajes[nombre])
        destino = args.modelos / f"{nombre}.joblib"
        joblib.dump(modelo, destino, compress=3)
        np.testing.assert_array_equal(joblib.load(destino).predict_proba(x_test)[:, 1], puntajes[nombre])
        archivos_modelos[nombre] = {"archivo": destino.name, "sha256": sha256(destino.read_bytes()).hexdigest()}
    manifiesto = {
        "ejecutado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "fuente": {**fuente, "doi": "10.7281/T1/W2AG3A", "version_deposito": "1.1", "publicado": "2020-11-12",
                   "periodo": "julio 2016 a enero 2018", "cohorte_candidata": seleccion["candidato"],
                   "cohorte_publicada": seleccion["publicado"],
                   "diferencia_vs_publicado": seleccion["diferencia_candidato_menos_publicado"]},
        "versiones": {"python": platform.python_version(), **{pkg: version(pkg) for pkg in (
            "pandas", "numpy", "scipy", "scikit-learn", "joblib", "matplotlib", "threadpoolctl", "cloudpickle")}},
        "semillas": {"division": SEMILLA_DIVISION, "cv": SEMILLA_CV, "modelos": SEMILLA_MODELOS},
        "predictores": list(PREDICTORES), "candidatas_excluidas": EXCLUSIONES,
        "estrategia_division": "Primer pliegue de StratifiedGroupKFold (5) como prueba interna; restantes entrenamiento.",
        "agrupacion": "Coincidencia exacta de campos originales excepto xpert_status_fac; no identifica pacientes.",
        "cv": {"divisor": "StratifiedGroupKFold", "pliegues": 5, "criterio_busqueda": "ROC-AUC promedio",
               "optimismo": "Los resultados CV ajustados usan los mismos pliegues que la búsqueda."},
        "preprocesamiento": {"categorias": "One-hot con dominio documentado y una categoría de ausencia",
                              "imputacion": "Categoría desconocido para edad, -1 para binarias, sin asumir 0",
                              "escalado": "StandardScaler solo para regresión logística"},
        "umbral": UMBRAL, "metodo_pr_auc": "Área trapezoidal bajo la curva precisión–sensibilidad",
        "division": division, "modelos": resultados, "archivos_modelos": archivos_modelos,
        "limitaciones": ["Kharitode provisional con 18 negativos adicionales respecto a la publicación.",
                         "Muestreo de controles y selección de sintomáticos.",
                         "Sin identificadores para verificar repeticiones de pacientes no idénticas ni agrupar por sede.",
                         "Evaluación exclusivamente interna; puntajes sin calibración clínica."],
    }
    for archivo, contenido in (("resultados.json", json.dumps(manifiesto, ensure_ascii=False, indent=2, allow_nan=False) + "\n"),
                               ("tablas.md", tabla_metricas(resultados))):
        (args.evidencias / archivo).write_text(contenido, encoding="utf-8")
    figuras(args.evidencias, y.iloc[test], puntajes, resultados)
    print(args.evidencias / "tablas.md")


if __name__ == "__main__":
    main()
