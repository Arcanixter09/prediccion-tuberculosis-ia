"""Acceso de solo lectura a los resultados publicados en el proyecto."""

import json
from hashlib import sha256
from pathlib import Path


RAIZ_EVIDENCIAS = Path(__file__).resolve().parents[2] / "03_Evidencias"
RAIZ_MODELOS = Path(__file__).resolve().parents[1] / "modelos" / "evaluacion_interna"


class ErrorEvidencia(Exception):
    """Una evidencia está ausente o no se puede interpretar."""


class ErrorModelo(Exception):
    """Un pipeline congelado no se puede utilizar."""


def leer_modelo_v1(codigo, huella, raiz=RAIZ_MODELOS):
    ruta = Path(raiz) / f"{codigo}.joblib"
    try:
        contenido = ruta.read_bytes()
    except OSError as error:
        raise ErrorModelo(f"No se pudo abrir «{ruta.name}» en modelos/evaluacion_interna.") from error
    if sha256(contenido).hexdigest() != huella:
        raise ErrorModelo(f"«{ruta.name}» no coincide con el SHA-256 de V1.")
    return contenido


class RepositorioEvidencias:
    def __init__(self, raiz=RAIZ_EVIDENCIAS):
        self.raiz = Path(raiz)

    def leer_json(self, relativo):
        ruta = self.raiz / relativo
        try:
            return json.loads(ruta.read_text(encoding="utf-8-sig"))
        except FileNotFoundError as error:
            raise ErrorEvidencia(f"Falta la evidencia «{relativo}».") from error
        except (OSError, UnicodeError, ValueError) as error:
            raise ErrorEvidencia(f"No se pudo leer el JSON «{relativo}».") from error

    def leer_figura(self, relativo):
        try:
            contenido = (self.raiz / relativo).read_bytes()
        except OSError as error:
            raise ErrorEvidencia(f"No se pudo abrir la figura «{relativo}».") from error
        if not contenido.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ErrorEvidencia(f"La figura «{relativo}» tiene un formato inválido.")
        return contenido
