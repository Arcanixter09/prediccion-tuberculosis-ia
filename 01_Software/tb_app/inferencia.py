"""Simulación con los pipelines ajustados de V1."""

from io import BytesIO
from warnings import catch_warnings, simplefilter

import pandas as pd

from tb_app.datos import ErrorModelo, leer_modelo_v1
from tb_app.servicios import INTERNA, MODELOS, PREDICTORES, UMBRAL_V1, tasa


# Etiquetas de los dominios armonizados. Las claves son códigos de los encoders V1.
OPCIONES = {
    "grupo_edad": {
        "[15,25)": "15 a 24 años", "[25,35)": "25 a 34 años", "[35,45)": "35 a 44 años",
        "[45,55)": "45 a 54 años", "[55,99)": "55 años o más", "desconocido": "Sin dato",
    },
    "sexo_femenino": {0: "Masculino", 1: "Femenino", -1: "Sin dato"},
    "diabetes_declarada": {0: "No", 1: "Sí", -1: "Sin dato"},
}


class ErrorEntrada(ValueError):
    """La combinación no cumple el contrato de entrada V1."""


def cargar_modelos(repositorio):
    registro = repositorio.leer_json(INTERNA)
    try:
        archivos = registro["archivos_modelos"]
        if registro["umbral"] != UMBRAL_V1 or tuple(registro["predictores"]) != tuple(OPCIONES):
            raise ValueError("Umbral o columnas incompatibles")
        huellas = {codigo: archivos[codigo]["sha256"] for codigo in MODELOS}
        if any(not isinstance(huella, str) or len(huella) != 64 for huella in huellas.values()):
            raise ValueError("Huellas incompletas")
    except (KeyError, TypeError, ValueError) as error:
        raise ErrorModelo("El manifiesto de evaluación interna no describe los pipelines V1 esperados.") from error

    try:
        from joblib import load
        from sklearn.exceptions import InconsistentVersionWarning
    except (ImportError, OSError) as error:
        raise ErrorModelo("Instala las dependencias de requirements-app.txt para cargar los modelos.") from error

    modelos = {}
    for codigo, nombre in MODELOS.items():
        contenido = leer_modelo_v1(codigo, huellas[codigo])
        try:
            with catch_warnings():
                simplefilter("error", InconsistentVersionWarning)
                pipeline = load(BytesIO(contenido))
        except Exception as error:
            raise ErrorModelo(f"No se pudo cargar {nombre}. Comprueba las versiones de requirements-app.txt.") from error
        try:
            transformadores = pipeline.named_steps["preparar"].named_transformers_
            edades, = transformadores["edad"].named_steps["codificar"].categories_
            sexo, diabetes = transformadores["binarias"].named_steps["codificar"].categories_
            if (tuple(pipeline.feature_names_in_) != tuple(OPCIONES) or tuple(pipeline.classes_) != (0, 1)
                    or any(set(categorias) != set(opciones)
                           for categorias, opciones in zip((edades, sexo, diabetes), OPCIONES.values(), strict=True))):
                raise ValueError("Dominio o columnas incompatibles")
        except (AttributeError, KeyError, TypeError, ValueError) as error:
            raise ErrorModelo(f"Las categorías o columnas de {nombre} son incompatibles con el formulario.") from error
        modelos[codigo] = pipeline
    return modelos


def construir_entrada(valores):
    if valores.keys() != OPCIONES.keys():
        raise ErrorEntrada("Completa los tres predictores del formulario.")
    for campo, opciones in OPCIONES.items():
        valor = valores[campo]
        tipo = str if campo == "grupo_edad" else int
        if type(valor) is not tipo or valor not in opciones:
            raise ErrorEntrada(f"Selecciona una categoría válida en «{PREDICTORES[campo]}».")

    edad = valores["grupo_edad"]
    return pd.DataFrame({
        "grupo_edad": pd.Series([pd.NA if edad == "desconocido" else edad], dtype="string"),
        "sexo_femenino": [float("nan") if valores["sexo_femenino"] == -1 else float(valores["sexo_femenino"])],
        "diabetes_declarada": [
            float("nan") if valores["diabetes_declarada"] == -1 else float(valores["diabetes_declarada"])
        ],
    })


def simular(modelos, valores):
    entrada = construir_entrada(valores)
    resultado = {}
    for codigo, nombre in MODELOS.items():
        try:
            puntuacion = tasa(float(modelos[codigo].predict_proba(entrada)[0, 1]))
        except Exception as error:
            raise ErrorModelo(f"{nombre} no devolvió un resultado válido para esta combinación.") from error
        resultado[codigo] = int(puntuacion >= UMBRAL_V1)
    return resultado
