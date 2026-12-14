"""Acceso a resultados R2D2 y ejecución de simuladores congelados."""

from hashlib import sha256
from io import BytesIO
import json
from math import isfinite, log1p
from pathlib import Path
from warnings import catch_warnings, simplefilter

import joblib
import pandas as pd
from sklearn.exceptions import InconsistentVersionWarning

from tb_app.datos import ErrorEvidencia, ErrorModelo
from tb_app.servicios import Conteo, matriz, tasa


EVIDENCIA = "Exploracion_Clinica/heidata.json"
MODELOS_R2D2 = Path(__file__).resolve().parents[1] / "modelos" / "r2d2"
REFERENCIAS = {"ultra": "Xpert Ultra en esputo", "microbiologica": "Xpert Ultra o cultivo"}
PAISES = {"India": "India", "Philippines": "Filipinas", "South Africa": "Sudáfrica",
          "Uganda": "Uganda", "Vietnam": "Vietnam"}
VARIANTES = {"clinica": "Datos clínicos básicos", "cad": "Solo CAD4TB", "cad_pcr": "CAD4TB + PCR",
             "cad_pcr_hr": "CAD4TB + PCR + Host Response"}
CAMPOS = {"cad": "Puntaje CAD4TB", "pcr": "Proteína C reactiva (mg/L)",
          "host_response": "Puntaje Xpert TB Host Response"}
ENTRADAS = {"cad_pcr": ("cad", "pcr"), "cad_pcr_hr": tuple(CAMPOS)}
METRICAS = {"roc_auc": "ROC-AUC", "pr_auc": "PR-AUC", "sensibilidad": "Sensibilidad",
            "especificidad": "Especificidad", "exactitud": "Exactitud", "precision": "Precisión positiva", "f1": "F1"}


class EntradaInvalida(ValueError):
    """La simulación recibió valores ajenos a su dominio documentado."""


def conteo(fila):
    return Conteo(fila["n"], fila["positivos"], fila["n"] - fila["positivos"])


def cargar_evidencia(repositorio):
    datos = repositorio.leer_json(EVIDENCIA)
    try:
        for objetivo in REFERENCIAS:
            variantes = datos["resultados"][objetivo]
            referencia = variantes["cad"]["total"]
            for variante in VARIANTES:
                resultado = variantes[variante]
                filas = [resultado["total"], *(resultado["por_pais"][pais] for pais in PAISES)]
                clases = conteo(filas[0])
                if (clases != conteo(referencia) or sum(f["n"] for f in filas[1:]) != clases.total
                        or sum(f["positivos"] for f in filas[1:]) != clases.positivos):
                    raise ValueError("Los conteos por país no coinciden")
                for fila in filas:
                    matriz(fila["matriz"], conteo(fila))
                    for metrica in METRICAS:
                        tasa(fila[metrica])
                tasa(resultado["media_roc_auc"])
                tasa(resultado["media_pr_auc"])
        return datos
    except (KeyError, TypeError, ValueError) as error:
        raise ErrorEvidencia("Los resultados de R2D2 TB están incompletos o son incoherentes.") from error


def cargar_manifiesto(repositorio, raiz=MODELOS_R2D2):
    try:
        manifiesto = json.loads((raiz / "manifiesto.json").read_bytes())
        if sha256((repositorio.raiz / EVIDENCIA).read_bytes()).hexdigest() != manifiesto["sha256_evaluacion"]:
            raise ValueError("La evidencia cambió desde la exportación")
        for campo in CAMPOS:
            inferior, superior = manifiesto["limites"][campo]
            if not (isfinite(inferior) and isfinite(superior) and inferior < superior):
                raise ValueError("Rangos incompatibles")
        return manifiesto
    except (OSError, KeyError, TypeError, ValueError) as error:
        raise ErrorEvidencia("No se pudo verificar el manifiesto R2D2 en 01_Software/modelos/r2d2.") from error


def cargar_simuladores(manifiesto, raiz=MODELOS_R2D2):
    try:
        contenido = (raiz / "simuladores.joblib").read_bytes()
        if sha256(contenido).hexdigest() != manifiesto["sha256_modelos"]:
            raise ValueError("La huella de los modelos no coincide")
        with catch_warnings():
            simplefilter("error", InconsistentVersionWarning)
            modelos = joblib.load(BytesIO(contenido))
        for pais in PAISES:
            for variante, columnas in ENTRADAS.items():
                modelo, umbral = modelos[pais][variante]
                if tuple(modelo.feature_names_in_) != columnas or tuple(modelo.classes_) != (0, 1):
                    raise ValueError("El esquema del modelo no coincide")
                tasa(umbral)
        return modelos
    except Exception as error:
        raise ErrorModelo("No se pudieron verificar los modelos R2D2. Comprueba el paquete de modelos y "
                          "las versiones de requirements-app.txt.") from error


def simular(modelos, manifiesto, pais, valores):
    if pais not in PAISES or valores.keys() != CAMPOS.keys():
        raise EntradaInvalida("Selecciona un país y completa las tres mediciones del ejemplo.")
    for campo, valor in valores.items():
        inferior, superior = manifiesto["limites"][campo]
        if type(valor) not in (float, int) or not isfinite(valor) or not inferior <= valor <= superior:
            raise EntradaInvalida(f"«{CAMPOS[campo]}» debe estar dentro del intervalo observado.")
    entrada = pd.DataFrame([{**valores, "pcr": log1p(valores["pcr"])}])
    resultados = {}
    for variante, columnas in ENTRADAS.items():
        modelo, umbral = modelos[pais][variante]
        try:
            puntaje = tasa(float(modelo.predict_proba(entrada[list(columnas)])[0, 1]))
        except Exception as error:
            raise ErrorModelo("El modelo R2D2 no devolvió un resultado válido.") from error
        resultados[variante] = puntaje >= umbral
    return resultados
