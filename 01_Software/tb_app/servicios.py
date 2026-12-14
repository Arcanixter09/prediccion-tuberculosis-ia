"""Adapta los esquemas de las evidencias a datos de presentación."""

from dataclasses import dataclass
from math import isclose, isfinite

from tb_app.datos import ErrorEvidencia


INTERNA = "Evaluacion_Interna/resultados.json"
EXTERNA = "Validacion_Externa/resultados.json"
CLINICA = "Exploracion_Clinica/prueba_interna/resultados.json"
SELECCION = "Armonizacion/seleccion.json"
MODELOS = {"logistica": "Regresión logística V1", "arbol": "Árbol de decisión V1"}
METRICAS = {
    "accuracy": "Exactitud (accuracy)", "sensibilidad": "Sensibilidad",
    "especificidad": "Especificidad", "precision": "Precisión positiva", "f1": "F1",
    "roc_auc": "ROC-AUC", "pr_auc": "PR-AUC",
}
PREDICTORES = {"grupo_edad": "Grupo de edad", "sexo_femenino": "Sexo registrado",
               "diabetes_declarada": "Diabetes declarada"}
UMBRAL_V1 = 0.50
CELDAS = (
    ("Negativo", "Negativo", "VN", "Verdadero negativo"),
    ("Negativo", "Positivo", "FP", "Falso positivo"),
    ("Positivo", "Negativo", "FN", "Falso negativo"),
    ("Positivo", "Positivo", "VP", "Verdadero positivo"),
)


@dataclass(frozen=True)
class Conteo:
    total: int
    positivos: int
    negativos: int

    def __post_init__(self):
        if any(type(n) is not int or n < 0 for n in (self.total, self.positivos, self.negativos)):
            raise ValueError("Los conteos deben ser enteros no negativos")
        if self.total == 0 or self.positivos + self.negativos != self.total:
            raise ValueError("Los conteos de clase no coinciden con el total")


@dataclass(frozen=True)
class Cohorte:
    nombre: str
    lugar: str
    periodo: str
    rol: str
    original: Conteo
    candidata: Conteo
    publicado: Conteo
    variables: int
    duplicados_excedentes: int
    proporcion_45_o_mas: float


def conteo(datos):
    return Conteo(datos["total"], datos["positivo"], datos["negativo"])


def cohortes(repositorio):
    seleccion = repositorio.leer_json(SELECCION)
    fichas = (
        ("kharitode", "Limpopo, Sudáfrica", "Julio de 2016 a enero de 2018", "Desarrollo y prueba interna"),
        ("stomp-tb", "Kampala, Uganda", "Mayo de 2018 a diciembre de 2019", "Validación externa"),
    )
    resultado = []
    for archivo, lugar, periodo, rol in fichas:
        ruta = f"EDA/{archivo}.json"
        eda = repositorio.leer_json(ruta)
        try:
            fila = next(item for item in seleccion if item["estudio"] == eda["estudio"])
            clases = {item["valor"]: item["registros"] for item in eda["objetivo"]["distribucion"]}
            original = Conteo(eda["registros"], clases["positiva"], clases["negativa"])
            edades = {item["valor"]: item["registros"]
                      for item in eda["auditoria_columnas"]["age_group"]["distribucion_observada"]}
            mayores = edades["[45,55)"] + edades["[55,99)"]
            proporcion = tasa(mayores / original.total)
            resultado.append(Cohorte(
                eda["estudio"], lugar, periodo, rol, original, conteo(fila["candidato"]),
                conteo(fila["publicado"]), eda["variables"], eda["filas_duplicadas_excedentes"], proporcion,
            ))
        except (KeyError, TypeError, ValueError, StopIteration) as error:
            raise ErrorEvidencia(f"El esquema de «{ruta}» o «{SELECCION}» es incompatible.") from error
    return resultado


def predictores(repositorio):
    registro = repositorio.leer_json(INTERNA)
    try:
        codigos = registro["predictores"]
        if not isinstance(codigos, list) or set(codigos) != PREDICTORES.keys() or len(codigos) != len(PREDICTORES):
            raise ValueError("Lista de predictores incompatible")
        return [PREDICTORES[campo] for campo in codigos]
    except (KeyError, TypeError, ValueError) as error:
        raise ErrorEvidencia(f"Los predictores de «{INTERNA}» son incompatibles.") from error


def exclusiones(repositorio):
    registro = repositorio.leer_json(INTERNA)
    rotulos = {"vih_positivo": "VIH", "tos_reportada": "Tos", "fiebre_reportada": "Fiebre",
               "sudoracion_nocturna_reportada": "Sudoración nocturna"}
    try:
        motivos = {rotulo: registro["candidatas_excluidas"][codigo] for codigo, rotulo in rotulos.items()}
        if any(not isinstance(motivo, str) or not motivo.strip() for motivo in motivos.values()):
            raise ValueError("Motivos incompletos")
        return motivos
    except (KeyError, TypeError, ValueError) as error:
        raise ErrorEvidencia(f"Faltan los motivos de exclusión en «{INTERNA}».") from error


def tasa(valor):
    if isinstance(valor, bool) or not isinstance(valor, (float, int)) or not isfinite(valor) or not 0 <= valor <= 1:
        raise ValueError("La métrica debe estar entre cero y uno")
    return valor


def matriz(datos, clases):
    valores = {k: datos[k] for k in ("VN", "FP", "FN", "VP")}
    if any(type(n) is not int or n < 0 for n in valores.values()):
        raise ValueError("La matriz debe contener enteros no negativos")
    if valores["VN"] + valores["FP"] != clases.negativos or valores["FN"] + valores["VP"] != clases.positivos:
        raise ValueError("La matriz de confusión no coincide con el número de casos y controles")
    return valores


def celdas_matriz(valores):
    return [{"Xpert observado": observado, "Clase asignada": asignada, "Código": codigo,
             "Resultado": nombre, "Registros": valores[codigo]}
            for observado, asignada, codigo, nombre in CELDAS]


def metricas_cohorte(modelo, cohorte):
    return {fila["Métrica"]: fila[cohorte] for fila in modelo["comparacion"]}


def comparacion_clinica(repositorio):
    registro = repositorio.leer_json(CLINICA)
    interna = repositorio.leer_json(INTERNA)
    try:
        prueba = conteo(registro["prueba_interna"])
        base = registro["modelos"]["base"]
        candidata = registro["modelos"]["candidata"]
        v1 = interna["modelos"]["logistica"]["prueba_interna"]
        if (prueba != conteo(interna["division"]["prueba_interna"]) or registro["umbral"] != UMBRAL_V1
                or not all(isclose(base[m], v1[m], abs_tol=1e-10) for m in METRICAS)
                or base["confusion"] != v1["confusion"]):
            raise ValueError("La línea base no coincide con V1")
        return {"muestra": prueba, "metricas": [{"Métrica": rotulo, "base": tasa(base[m]),
                  "candidata": tasa(candidata[m])} for m, rotulo in METRICAS.items()],
                "matrices": {k: matriz(registro["modelos"][k]["confusion"], prueba)
                             for k in ("base", "candidata")}}
    except (KeyError, TypeError, ValueError) as error:
        raise ErrorEvidencia(f"La evidencia «{CLINICA}» es incompatible o discrepa con V1.") from error


def evaluaciones(repositorio):
    interna = repositorio.leer_json(INTERNA)
    externa = repositorio.leer_json(EXTERNA)
    try:
        prueba = conteo(interna["division"]["prueba_interna"])
        validacion = conteo(externa["cohorte"]["registros"])
        umbral = tasa(interna["umbral"])
        if (umbral != UMBRAL_V1 or umbral != externa["umbral"] or
                externa["cohorte"]["columnas_modelo"] != interna["predictores"] or
                externa["prueba_interna_n"] != interna["division"]["prueba_interna"]):
            raise ValueError("Las evidencias de evaluación no corresponden a la misma versión")

        resultados = {}
        for codigo in MODELOS:
            registro_i = interna["modelos"][codigo]
            registro_e = externa["modelos"][codigo]
            valores_i = registro_i["prueba_interna"]
            valores_e = registro_e["externa"]
            if valores_i != registro_e["interna"]:
                raise ValueError("Los dos archivos discrepan sobre la prueba interna")
            filas, cv = [], []
            for metrica, rotulo in METRICAS.items():
                i, e = tasa(valores_i[metrica]), tasa(valores_e[metrica])
                inferior, superior = map(tasa, registro_e["bootstrap"][metrica]["ic95"])
                delta = registro_e["diferencia_pp"][metrica]
                if inferior > superior or not isclose(delta, 100 * (e - i), abs_tol=1e-9):
                    raise ValueError("Los intervalos o las diferencias son incoherentes")
                filas.append({"Métrica": rotulo, "Kharitode": i, "STOMP-TB": e,
                              "Δ externo − interno (pp)": delta, "IC externo inferior": inferior,
                              "IC externo superior": superior})
                validacion_cruzada = registro_i["cv_ajustada"]
                cv.append({"Métrica": rotulo, "Media": tasa(validacion_cruzada["promedio"][metrica]),
                           "DE": tasa(validacion_cruzada["de_muestral"][metrica])})
            resultados[codigo] = {"comparacion": filas, "cv": cv, "Kharitode": matriz(valores_i["confusion"], prueba),
                                  "STOMP-TB": matriz(valores_e["confusion"], validacion)}
        return {"umbral": umbral, "prueba": prueba, "validacion": validacion, "modelos": resultados,
                "replicas": externa["bootstrap"]["replicas"], "principal": MODELOS[externa["modelo_principal"]]}
    except (KeyError, TypeError, ValueError) as error:
        raise ErrorEvidencia(f"Los archivos «{INTERNA}» y «{EXTERNA}» tienen un esquema incompatible o discrepan.") from error


def distribucion(cohortes_disponibles, seleccion_candidata):
    filas = []
    for cohorte in cohortes_disponibles:
        datos = cohorte.candidata if seleccion_candidata else cohorte.original
        for clase, cantidad in (("Xpert positivo", datos.positivos), ("Xpert negativo", datos.negativos)):
            filas.append({"Cohorte": cohorte.nombre, "Clase": clase, "Registros": cantidad,
                          "Proporción muestral": cantidad / datos.total})
    return filas
