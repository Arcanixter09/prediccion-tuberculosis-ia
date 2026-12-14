"""Genera el EDA agregado de los dos CSV originales de Johns Hopkins."""

import argparse
import json
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

from eda import ESTUDIOS, ORIGINALES, distribucion, leer_tabla, perfilar, verificar_zip


EDADES = ("[15,25)", "[25,35)", "[35,45)", "[45,55)", "[55,99)")
UNIDADES = {
    "length_symp_unit_fac": ("length_symp_days_fac", "length_symp_wk_fac",
                             "length_symp_mnt_fac", "length_symp_yr_fac"),
    "seek_care_unit_fac": ("seek_care_days_fac", "seek_care_wks_fac",
                          "seek_care_mth_fac", "seek_care_yr_fac"),
}
SINTOMAS_K = [f"symp_fac___{codigo}" for codigo in (1, 2, 3, 4, 5)]
XPERT_S = ("why_a_case_xpert", "com_why_a_case_xpert", "why_a_ctrl_xpert", "com_why_a_ctrl_xpert")
DURACIONES_S = {
    "cough_weeks": "symptoms_past_week___1",
    "hemoptysis_weeks": "symptoms_past_week___2",
    "weightloss_weeks": "weight_loss",
    "nightsweats_weeks": "symptoms_past_week___5",
    "feverchills_weeks": "symptoms_past_week___3",
}
DOMINIOS_K = {
    "consent": tuple(range(1, 8)), "new_suspect_fac": (1, 2), "ic_adult_fac": (1, 2, 77),
    "ic_adol_fac": (1, 2), "facility_crf_complete": (0, 1), "xpert_status_fac": (1, 2),
    "age_group": EDADES, "sex": (1, 2), "hiv_status_fac": (1, 2, 3, 99),
    "length_symp_unit_fac": (1, 2, 3, 4, 77), "educ_fac": (*range(15), 99),
    "dx_tb_past_fac": (1, 2, 77), "smk_fac": (1, 2, 3, 88, 99),
    "seek_care_unit_fac": (1, 2, 3, 4, 77),
}
DOMINIOS_S = {
    "age_group": EDADES, "sex_female": (0, 1), "hivcat1": (0, 1), "hba1c_informed": (0, 1),
    "weight_loss": (0, 1, 9), "highest_grade_education": tuple(range(1, 10)),
    "treated_past": (0, 1, 9), "smoked_tobacco_in_past": (0, 1, 9), "smoke_tobacco": (0, 1, 9),
    **dict.fromkeys(XPERT_S[:2], (1, 2, 3, 4, 9)),
    **dict.fromkeys(XPERT_S[2:], (2, 3, 4)),
}
AUSENCIAS_K = {
    "hiv_status_fac": (3, 99), "length_symp_unit_fac": (77,), "educ_fac": (99,),
    "dx_tb_past_fac": (77,), "smk_fac": (88, 99), "seek_care_unit_fac": (77,),
}
AUSENCIAS_S = {
    "weight_loss": (9,), "highest_grade_education": (8,), "treated_past": (9,),
    "smoked_tobacco_in_past": (9,), "smoke_tobacco": (9,),
}


def categoria_xpert_stomp(tabla):
    """Asigna una clase solo con evidencia documentada y perfiles coherentes."""
    xpert = tabla[list(XPERT_S)]
    positivos = xpert[list(XPERT_S[:2])].eq("1").sum(axis=1)
    negativos = xpert[list(XPERT_S[2:])].eq("2").sum(axis=1)
    informados = xpert.ne("NA").sum(axis=1)
    resultado = pd.Series("otro código", index=tabla.index, dtype="string")
    resultado = resultado.mask(informados.eq(0), "NA")
    resultado = resultado.mask(informados.eq(1) & positivos.eq(1), "1")
    return resultado.mask(informados.eq(1) & negativos.eq(1), "2")


def por_codigo(serie):
    return distribucion(serie.value_counts().sort_index())


def auditar_columnas(tabla, dominios, numericas, codigos_ausencia):
    resultados = {}
    for columna, serie in tabla.items():
        observados = serie[serie.ne("NA")]
        if columna in numericas:
            numero = pd.to_numeric(observados, errors="coerce")
            validos = numero.dropna()
            resultados[columna] = {
                "tipo_semantico": "duración numérica",
                "no_numericos": int(numero.isna().sum()),
                "negativos": int(validos.lt(0).sum()),
                "ceros": int(validos.eq(0).sum()),
                "no_enteros": int(validos.mod(1).ne(0).sum()),
                "minimo": float(validos.min()) if not validos.empty else None,
                "mediana": float(validos.median()) if not validos.empty else None,
                "maximo": float(validos.max()) if not validos.empty else None,
                "codigo_999_sin_documentar": int(observados.eq("999").sum()),
            }
        else:
            dominio = dominios.get(columna)
            if "___" in columna:
                dominio = (0, 1)  # Convención observada para los indicadores de selección múltiple.
            permitidos = list(map(str, dominio)) if dominio is not None else None
            resultados[columna] = {
                "tipo_semantico": "categórica codificada",
                "dominio": permitidos,
                "fuente_del_dominio": ("observado" if "___" in columna else "diccionario") if permitidos else None,
                "distribucion_observada": por_codigo(serie),
                "codigos_ausencia_documentados": list(codigos_ausencia.get(columna, ())),
                "fuera_de_dominio": (
                    por_codigo(observados[~observados.isin(permitidos)]) if permitidos else None
                ),
            }
    return resultados


def perfil_estudio(nombre):
    ruta = ORIGINALES / nombre
    origen = verificar_zip(ruta)
    miembro = ruta.stem + ".csv"
    args = argparse.Namespace(miembro=miembro, separador=None, codificacion="utf-8-sig",
                              grupo=None, clave=None, positivo="1", negativo="2")
    with ZipFile(ruta) as archivo:
        miembro_corrupto = archivo.testzip()
        if miembro_corrupto is not None:
            raise ValueError(f"Miembro corrupto en {nombre}: {miembro_corrupto}")
        miembros = archivo.namelist()
        tabla, etiquetas = leer_tabla(archivo, args, pd)

    if origen["estudio"] == "Kharitode":
        args.objetivo = "xpert_status_fac"
        dominios, ausencias = DOMINIOS_K, AUSENCIAS_K
        numericas = [columna for columnas in UNIDADES.values() for columna in columnas]
        comparadas = tabla
        publicado = {"positiva": 701, "negativa": 686}
        sintomas = tabla[SINTOMAS_K].eq("1")
        controles = {
            "xpert_con_al_menos_un_sintoma_en_las_cinco_casillas": por_codigo(tabla.loc[sintomas.any(axis=1), args.objetivo]),
            "xpert_con_al_menos_un_sintoma_clasico": por_codigo(tabla.loc[sintomas.iloc[:, :4].any(axis=1), args.objetivo]),
            "xpert_con_marca_sin_sintomas": por_codigo(tabla.loc[tabla.symp_fac___11.eq("1"), args.objetivo]),
            "marca_faltante_de_sintomas_con_sintoma_marcado": int((tabla.symp_fac___99.eq("1") & sintomas.any(axis=1)).sum()),
            "discordancias_unidad_y_campo_de_duracion": {
                unidad: int(pd.DataFrame({c: tabla[unidad].eq(str(i)).ne(tabla[c].ne("NA"))
                                          for i, c in enumerate(columnas, 1)}).any(axis=1).sum())
                for unidad, columnas in UNIDADES.items()
            },
        }
    else:
        args.objetivo = "xpert_reconstituido"
        dominios, ausencias = DOMINIOS_S, AUSENCIAS_S
        numericas = list(DURACIONES_S)
        comparadas = tabla.assign(xpert_reconstituido=categoria_xpert_stomp(tabla))
        publicado = {"positiva": 106, "negativa": 281}
        controles = {
            "regla_xpert": "Se exige un único campo informado: 1 en los dos campos de caso o 2 en los dos de control",
            "campos_fuente_xpert": list(XPERT_S),
            "campos_xpert_informados_por_fila": por_codigo(tabla[list(XPERT_S)].ne("NA").sum(axis=1)),
            "discordancias_sintoma_y_campo_duracion": {
                duracion: int(tabla[duracion].ne("NA").ne(tabla[sintoma].eq("1")).sum())
                for duracion, sintoma in DURACIONES_S.items()
            },
            "duraciones_mayores_de_52_semanas_para_revision": {
                columna: int(pd.to_numeric(tabla[columna], errors="coerce").gt(52).sum())
                for columna in numericas
            },
        }

    args.faltante = [(columna, "NA") for columna in comparadas]
    args.faltante += [(columna, str(codigo)) for columna, codigos in ausencias.items() for codigo in codigos]
    perfil = perfilar(comparadas, etiquetas, args, pd)
    perfil["variables"] = tabla.shape[1]
    perfil["columnas"] = [item for item in perfil["columnas"] if item["columna"] in tabla]
    observados = {fila["valor"]: fila["registros"] for fila in perfil["objetivo"]["distribucion"]}
    return {
        **origen, "miembro": miembro, "miembros_crc_verificado": miembros, **perfil,
        "literales_NA": int(tabla.eq("NA").sum().sum()),
        "variables_con_NA": int(tabla.eq("NA").any().sum()),
        "tipos_semanticos": {"numericas": numericas, "categoricas": [c for c in tabla if c not in numericas]},
        "auditoria_columnas": auditar_columnas(tabla, dominios, numericas, ausencias),
        "controles_de_coherencia": controles,
        "conteos_publicados": publicado,
        "diferencia_frente_al_articulo": {clase: observados[clase] - n for clase, n in publicado.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    carpeta = ORIGINALES.parents[2] / "03_Evidencias" / "EDA"
    parser.add_argument("--salida", type=Path, default=carpeta)
    args = parser.parse_args()
    informes = [perfil_estudio(nombre) for nombre in ESTUDIOS]
    args.salida.mkdir(parents=True, exist_ok=True)
    for informe in informes:
        destino = args.salida / f"{informe['estudio'].lower()}.json"
        destino.write_text(json.dumps(informe, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        print(destino)


if __name__ == "__main__":
    main()
