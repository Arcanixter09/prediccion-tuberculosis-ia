"""Registra las fuentes de la revisión clínica y los hashes de los artefactos V1."""

import argparse
from csv import reader
from hashlib import file_digest
from io import BytesIO, TextIOWrapper
import json
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

from eda import ORIGINALES, verificar_zip


RAIZ = Path(__file__).resolve().parents[1]
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
ESQUEMAS = {
    "Kharitodestudy.zip": ("data-dictionary", (
        "hiv_status_fac", "symp_fac___1", "symp_fac___2", "symp_fac___3", "symp_fac___4",
        "symp_fac___11", "symp_fac___99", "length_symp_unit_fac", "length_symp_days_fac",
        "length_symp_wk_fac", "length_symp_mnt_fac", "length_symp_yr_fac",
    )),
    "STOMPstudy.zip": ("data_dictionary", (
        "hivcat1", "symptoms_past_week___1", "symptoms_past_week___2", "symptoms_past_week___3",
        "symptoms_past_week___5", "symptoms_past_week___8", "symptoms_past_week___9", "weight_loss",
        "cough_weeks", "hemoptysis_weeks", "weightloss_weeks", "nightsweats_weeks", "feverchills_weeks",
    )),
}
ARCHIVOS_V1 = (
    "01_Software/entrenar_kharitode.py", "01_Software/armonizar.py", "01_Software/eda.py",
    "01_Software/eda_estudios.py", "01_Software/requirements.txt",
    "01_Software/modelos/evaluacion_interna/logistica.joblib",
    "01_Software/modelos/evaluacion_interna/arbol.joblib",
    "03_Evidencias/Evaluacion_Interna/resultados.json", "03_Evidencias/Evaluacion_Interna/tablas.md",
    "03_Evidencias/Evaluacion_Interna/figura-1-roc.png", "03_Evidencias/Evaluacion_Interna/figura-2-pr.png",
    "03_Evidencias/Evaluacion_Interna/figura-3-matrices.png",
)


def textos(elemento):
    return "".join(nodo.text or "" for nodo in elemento.findall(".//m:t", NS))


def revisar_esquema(nombre, hoja, campos):
    ruta = ORIGINALES / nombre
    origen = verificar_zip(ruta)
    csv = ruta.stem + ".csv"
    diccionario = ruta.stem + "_readme.xlsx"
    with ZipFile(ruta) as paquete:
        with TextIOWrapper(paquete.open(csv), encoding="utf-8-sig", newline="") as archivo:
            encabezado = set(next(reader(archivo)))  # No se procesan registros clínicos.
        with ZipFile(BytesIO(paquete.read(diccionario))) as libro:
            # Los dos diccionarios verificados por MD5 usan cadenas compartidas y sheet2.xml.
            cadenas = [textos(nodo) for nodo in ElementTree.fromstring(libro.read("xl/sharedStrings.xml"))]
            filas = ElementTree.fromstring(libro.read("xl/worksheets/sheet2.xml")).findall(".//m:row", NS)

    entradas = {}
    for fila in filas:
        celdas = {}
        for celda in fila.findall("m:c", NS):
            valor = celda.findtext("m:v", default="", namespaces=NS)
            if celda.get("t") == "s":
                valor = cadenas[int(valor)]
            celdas[celda.attrib["r"].rstrip("0123456789")] = valor.strip()
        campo = celdas.get("A")
        if campo in campos:
            entradas[campo] = {"celdas": f"A{fila.attrib['r']}:C{fila.attrib['r']}",
                               "definicion": celdas.get("B") or None, "codigos": celdas.get("C") or None}
    if not set(campos) <= encabezado or set(campos) != entradas.keys():
        raise ValueError(f"{nombre}: no se localizaron todos los campos en el CSV y en el diccionario")
    return {**origen, "miembro_csv": csv, "diccionario": diccionario, "hoja": hoja, "campos": entradas}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path,
                        default=RAIZ / "03_Evidencias" / "Revision_Clinica" / "fuentes-e-integridad.json")
    args = parser.parse_args()
    huellas = {}
    for ruta in ARCHIVOS_V1:
        with (RAIZ / ruta).open("rb") as archivo:
            huellas[ruta] = file_digest(archivo, "sha256").hexdigest()
    evidencia = {
        "alcance": "Encabezados CSV y diccionarios originales. Sin valores clínicos ni etiquetas por fila.",
        "fuentes": [revisar_esquema(nombre, hoja, campos) for nombre, (hoja, campos) in ESQUEMAS.items()],
        "sha256_v1": huellas,
    }
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    with args.salida.open("x", encoding="utf-8") as salida:
        salida.write(json.dumps(evidencia, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
