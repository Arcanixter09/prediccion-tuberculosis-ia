"""Audita cohortes candidatas y armoniza predictores sin exportar filas clínicas."""

import argparse
import json
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

from eda import ESTUDIOS, ORIGINALES, leer_tabla, verificar_zip
from eda_estudios import DURACIONES_S, EDADES, SINTOMAS_K, UNIDADES, XPERT_S, categoria_xpert_stomp


# Especificación previa al perfil de STOMP-TB. Se basa en el artículo y los diccionarios.
# Cada fila describe los campos de origen, la salida, su significado y su estado de revisión.
BINARIO = {"0": 0, "1": 1}
REGLAS = {
    "grupo_edad": ("age_group", "age_group", {edad: edad for edad in EDADES}, None),
    "sexo_femenino": ("sex", "sex_female", {"1": 0, "2": 1}, None),
    "vih_positivo": ("hiv_status_fac", "hivcat1", {"1": 1, "2": 0}, None),
    "diabetes_declarada": ("other_conditions_fac___3", "medical_conditions___3", BINARIO, "diabetes"),
    "tos_reportada": ("symp_fac___1", "symptoms_past_week___1", BINARIO, "sintomas"),
    "fiebre_reportada": ("symp_fac___2", "symptoms_past_week___3", BINARIO, "sintomas"),
    "sudoracion_nocturna_reportada": ("symp_fac___4", "symptoms_past_week___5", BINARIO, "sintomas"),
}
DETALLES = (
    ("Grupo etario al ingreso", "Categórica ordinal", "Conservar los cinco intervalos textuales del CSV. Otros valores quedan ausentes.", "Candidata pre-Xpert", "Bandas verificadas. [25,35) está mal descrito en ambos diccionarios; el R de STOMP confirma sus límites y que el último grupo es 55+ para STOMP."),
    ("Sexo femenino registrado", "Binaria anulable", "K: 1 masculino → 0, 2 femenino → 1. S: 0 masculino, 1 femenino.", "Candidata pre-Xpert", "Códigos verificados en los diccionarios."),
    ("Estado de VIH registrado", "Binaria anulable", "K: 1 → 1, 2 → 0. 3/99 documentados y 77/88 sin equivalencia confirmada → ausente. S: conservar 1/0 del extracto.", "Candidata condicionada a verificar fuente y momento", "Concepto común. En S el R parte de un VIH consolidado previo al script; queda pendiente su construcción y temporalidad."),
    ("Antecedente de diabetes autoinformado", "Binaria anulable", "Mantener 0/1 solo si K: indicadores ___88 y ___99 en 0; S: ___8 en 0. Si el bloque está ausente o rechazado, queda ausente.", "Candidata por antecedente declarado, sin mezclar pruebas de laboratorio", "Concepto comparable. La definición `db` de los autores depende de datos previos; no se presupone equivalencia con esta regla."),
    ("Tos reportada en la ventana del estudio", "Binaria anulable", "Mantener casilla de tos 0/1 solo si el indicador de ausencia del bloque es 0. No sumar hemoptisis.", "Candidata condicionada a aceptar ventanas distintas", "K: día de consulta. S: día o días previos. El R comenta una alternativa que combina tos y hemoptisis."),
    ("Fiebre reportada en la ventana del estudio", "Binaria anulable", "Mantener casilla 0/1 solo si el indicador de ausencia del bloque es 0.", "Candidata condicionada a aceptar ventanas y redacción distintas", "K: fiebre el día de consulta. S: fiebre inexplicada o escalofríos el día o días previos."),
    ("Sudoración nocturna intensa en la ventana del estudio", "Binaria anulable", "Mantener casilla 0/1 solo si el indicador de ausencia del bloque es 0.", "Candidata condicionada a aceptar ventanas distintas", "Concepto compartido. Ventanas de captación diferentes."),
)
OTRAS = (
    ("symp_fac___3", "weight_loss", "perdida_peso_reportada", "Pérdida de peso >5 kg o ropa holgada", "Binaria", "K: 0/1 en visita. S: 0/1 y 9 desconocido o rechazo, con ventana de 12 meses. Conservar campos originales.", "Ambas", "En revisión por ventana temporal", "Equivalencia parcial. Sin transformación común aplicada."),
    ("symp_fac___5", "symptoms_past_week___7", "dolor_toracico_reportado", "Dolor torácico", "Binaria", "Casilla 0/1 en ventanas diferentes. No incorporar al conjunto inicial del puntaje clínico publicado.", "Ambas", "Reservada para una especificación posterior", "Concepto común con ventana diferente."),
    (("length_symp_unit_fac", *UNIDADES["length_symp_unit_fac"]), tuple(DURACIONES_S), "duracion_sintomas", "Tiempo desde inicio o reconocimiento de síntomas", "Numérica condicionada", "K: unidad 1/2/3/4 para días/semanas/meses/años; 77 y NA sin duración. 999 queda ausente en la auditoría. S: semanas por síntoma, ausencia estructural si no fue reportado. No convertir a duración común.", "Ambas, preguntas distintas", "En revisión por definición y códigos", "R de STOMP comenta máximo por síntoma y advierte diferencia con Kharitode; regla de construcción previa pendiente."),
    ("dx_tb_past_fac", "treated_past", "antecedente_tb", "Diagnóstico previo frente a tratamiento previo al episodio índice", "Binaria", "K: 1 sí, 2 no, 77 desconocido. S: 1 sí, 0 no, 9 desconocido. Mantener por separado.", "Ambas, conceptos distintos", "En revisión por definición clínica", "Diferencia explícita en el R de STOMP."),
    ("smk_fac", ("smoke_tobacco", "smoked_tobacco_in_past"), "tabaquismo", "Tabaquismo actual o previo", "Categórica", "K: 1 actual, 2 previo, 3 nunca, 88/99 ausente. S: 0/1, 9 rechazo; el antecedente pregunta por más de 100 cigarrillos. Conservar por separado.", "Ambas", "En revisión por umbral y saltos de preguntas", "Equivalencia parcial. El R combina las dos preguntas de S para un indicador de alguna vez."),
    ("educ_fac", "highest_grade_education", "educacion", "Nivel educativo", "Ordinal", "K: 0–14, 99 ausente. S: 1–9, 8 desconocido; 9 es educación terciaria. Sin correspondencia directa.", "Ambas", "Excluida del conjunto clínico inicial", "Sistemas educativos distintos."),
    ("on_arvs_fac", (), "tratamiento_antirretroviral", "Tratamiento antirretroviral", "Categórica condicionada", "Conservar NA estructural y códigos sin documentar. Verificar el formulario original.", "Solo K", "Excluida por falta de campo común", "La columna de K no está en su diccionario."),
    ((), "hba1c_informed", "resultado_hba1c_comunicado", "Comunicación de resultado de laboratorio para diabetes", "Binaria condicionada", "Mantener solo como campo de auditoría. Códigos 0/1 y NA.", "Solo S", "Excluida por temporalidad incierta y fuente distinta", "Comunicación de un resultado, no antecedente declarado."),
    ("xpert_status_fac", XPERT_S, "xpert_positivo", "Resultado de referencia del episodio", "Etiqueta binaria anulable", "K: 1 → 1, 2 → 0. S: un único campo válido, 1 de caso o 2 de control. Demás patrones sin etiqueta binaria.", "Ambas", "Solo etiqueta. Excluir campos y patrones de ausencia de X", "Códigos verificados. Criterios de captación y tratamiento requieren datos adicionales."),
    (("consent", "new_suspect_fac", "ic_adult_fac", "ic_adol_fac", "facility_crf_complete"), (), "controles_seleccion", "Consentimiento, selección y estado de formulario", "Categórica administrativa", "Campos para contrastar elegibilidad. El código 2 del formulario queda sin definición verificada.", "Solo K", "Excluir de X por selección y temporalidad", "Los controles de fase de S no están en el CSV."),
    (("symp_fac___11", "symp_fac___99", "other_conditions_fac___1", "other_conditions_fac___88", "other_conditions_fac___99"), ("symptoms_past_week___8", "symptoms_past_week___9", "medical_conditions___8"), "marcas_de_respuesta", "Ninguno, ausencia o rechazo según el bloque", "Indicadores", "Usar como contexto de respuesta. Conservar la ausencia y documentar contradicciones.", "Ambas, marcas distintas", "Excluir como predictores directos", "Disponibilidad y saltos diferentes."),
    ((), ("symptoms_past_week___2", "symptoms_past_week___4", "symptoms_past_week___6", "medical_conditions___2"), "otros_sintomas_y_antecedentes", "Hemoptisis, fatiga, disnea y enfermedad pulmonar obstructiva", "Indicadores", "Conservar casillas originales.", "Solo S", "Excluir del conjunto común", "Sin contraparte en el extracto K."),
    (("seek_care_unit_fac", *UNIDADES["seek_care_unit_fac"]), (), "espera_hipotetica_consulta", "Espera declarada ante una tos leve hipotética", "Numérica condicionada", "Marcar 999 como ausente para el análisis y conservar unidades y razón de ausencia.", "Solo K", "Excluir del conjunto común", "No es duración de síntomas ni una espera observada."),
)


def diccionario():
    columnas = ("Kharitode", "STOMP-TB", "Nombre propuesto", "Descripción clínica", "Tipo",
                "Codificación y transformación", "Disponibilidad", "Justificación y uso", "Equivalencia")
    filas = []
    for (nombre, (k, s, _, _)), (descripcion, tipo, regla, uso, equivalencia) in zip(
        REGLAS.items(), DETALLES, strict=True
    ):
        filas.append((k, s, nombre, descripcion, tipo, regla, "Ambas", uso, equivalencia))
    filas.extend(OTRAS)

    def formatear(valor):
        return ", ".join(f"`{v}`" for v in valor) or "—" if isinstance(valor, tuple) else valor

    return "# Diccionario de armonización propuesto\n\n" + "\n".join(
        "| " + " | ".join(map(formatear, fila)) + " |"
        for fila in (columnas, ("---",) * len(columnas), *filas)
    ) + "\n"


def cargar(nombre):
    ruta = ORIGINALES / nombre
    origen = verificar_zip(ruta)
    args = argparse.Namespace(miembro=ruta.stem + ".csv", separador=None, codificacion="utf-8-sig")
    with ZipFile(ruta) as archivo:
        tabla, _ = leer_tabla(archivo, args, pd)
    tabla.index = pd.RangeIndex(1, len(tabla) + 1, name="registro_csv")
    return tabla, {**origen, "miembro": args.miembro}


def armonizar(tabla, es_kharitode):
    """Devuelve solo predictores candidatos. El índice identifica el registro dentro del CSV."""
    if es_kharitode:
        respuesta = {"diabetes": tabla.other_conditions_fac___88.eq("0") & tabla.other_conditions_fac___99.eq("0"),
                     "sintomas": tabla.symp_fac___99.eq("0")}
    else:
        respuesta = {"diabetes": tabla.medical_conditions___8.eq("0"),
                     "sintomas": tabla.symptoms_past_week___9.eq("0")}

    armonizada = pd.DataFrame(index=tabla.index)
    for nombre, (k, s, codigos_k, bloque) in REGLAS.items():
        codigos = codigos_k if es_kharitode or nombre == "grupo_edad" else BINARIO
        valores = tabla[k if es_kharitode else s].map(codigos)
        if bloque is not None:
            valores = valores.where(respuesta[bloque])
        armonizada[nombre] = valores.astype("string" if nombre == "grupo_edad" else "Int8")
    return armonizada


def conteo(objetivo):
    return {"total": len(objetivo), "positivo": int(objetivo.eq(1).sum()),
            "negativo": int(objetivo.eq(0).sum()), "sin_clase": int(objetivo.isna().sum())}


def codificar_objetivo(tabla, es_kharitode):
    xpert = tabla.xpert_status_fac if es_kharitode else categoria_xpert_stomp(tabla)
    return xpert.map({"1": 1, "2": 0}).astype("Int8").rename("xpert_positivo")


def auditar_seleccion(tabla, objetivo, es_kharitode):
    pasos = []
    original = pd.Series(True, index=tabla.index)

    def registrar(nombre, antes, despues, estado):
        previo = conteo(objetivo.loc[antes])
        final = conteo(objetivo.loc[despues]) if despues is not None else None
        pasos.append({"criterio": nombre, "estado": estado, "antes": previo, "despues": final,
                      "excluidos": {k: previo[k] - final[k] for k in previo} if final else None})

    registrar("Registros depositados", original, original, "origen")
    base = objetivo.notna()
    registrar("Xpert con etiqueta interpretable en el extracto", original, base, "verificable")
    edad = tabla.age_group.isin(EDADES)
    registrar("Grupo etario admitido de 15+", base, base & edad, "parcial: K no distingue 15 exactos" if es_kharitode else "verificable por bandas")
    base &= edad
    if es_kharitode:
        consentimiento = tabla.consent.eq("1") & (
            tabla.ic_adult_fac.eq("1") | (tabla.ic_adult_fac.eq("77") & tabla.ic_adol_fac.eq("1"))
        )
        registrar("Consentimiento y asentimiento según corresponda", base, base & consentimiento, "verificable por indicadores")
        base &= consentimiento
        prueba_reciente = tabla.new_suspect_fac.eq("1")
        registrar("Consulta con prueba reciente", base, base & prueba_reciente, "verificable por indicador")
        base &= prueba_reciente
        cualquier_casilla = tabla[SINTOMAS_K].eq("1").any(axis=1)
        clasico = tabla[SINTOMAS_K[:4]].eq("1").any(axis=1)
        registrar("Al menos una de cinco casillas de síntomas", base, base & cualquier_casilla, "escenario alternativo")
        registrar("Al menos un síntoma clásico marcado", base, base & clasico, "aproximación a n_tbsymp > 0")
        candidato = base & clasico & tabla.symp_fac___99.eq("0")
        registrar("Bloque de síntomas sin marca de ausencia", base & clasico, candidato, "regla conservadora del proyecto")
        publicado = {"total": 1387, "positivo": 701, "negativo": 686}
    else:
        candidato = base
        campos_com = [campo for campo in XPERT_S if campo.startswith("com_")]
        resultado_com = tabla[campos_com].ne("NA").any(axis=1)
        registrar("Campos Xpert sin prefijo com_", base, base & ~resultado_com, "subgrupo descriptivo, no filtro")
        registrar("Campos Xpert con prefijo com_", base, base & resultado_com, "subgrupo descriptivo, no filtro")
        registrar("Criterios de fase, método de captación y tipo de control del R", base, None, "campos ausentes")
        registrar("Participante con datos faltantes excluido según Métodos", base, None, "participante y regla exacta sin identificar")
        publicado = {"total": 387, "positivo": 106, "negativo": 281}

    registrar("Sede, fecha individual y controles emparejados", candidato, None, "campos ausentes")
    registrar("Excluir negativos tratados por el episodio índice", candidato, None, "campo ausente")
    final = conteo(objetivo.loc[candidato])
    return candidato, {"pasos": pasos, "publicado": publicado, "candidato": final,
                       "diferencia_candidato_menos_publicado": {k: final[k] - n for k, n in publicado.items()}}


def auditar_duraciones(tabla, es_kharitode):
    resultados = {}
    if es_kharitode:
        for unidad, columnas in UNIDADES.items():
            for i, campo in enumerate(columnas, 1):
                aplica = tabla[unidad].eq(str(i))
                sin_unidad = ~tabla[unidad].isin(["1", "2", "3", "4"])
                valores = tabla[campo]
                codigo_pendiente = valores.eq("999")
                resultados[campo] = estado_duracion(valores.mask(codigo_pendiente), aplica, sin_unidad)
                resultados[campo]["codigo_999_en_origen"] = int(codigo_pendiente.sum())
    else:
        for campo, sintoma in DURACIONES_S.items():
            sin_respuesta = ~tabla[sintoma].isin(["0", "1"])
            if sintoma != "weight_loss":
                sin_respuesta |= tabla.symptoms_past_week___9.ne("0")
            resultados[campo] = estado_duracion(tabla[campo], tabla[sintoma].eq("1") & ~sin_respuesta, sin_respuesta)
    return resultados


def estado_duracion(valores, aplica, sin_respuesta):
    numero = pd.to_numeric(valores, errors="coerce")
    disponible = aplica & numero.ge(0).fillna(False)
    return {"otras_unidades_o_salto": int((~aplica & ~sin_respuesta).sum()),
            "unidad_o_sintoma_sin_confirmar": int(sin_respuesta.sum()),
            "aplica_sin_duracion_valida": int((aplica & ~disponible).sum()),
            "duraciones_disponibles": int(disponible.sum())}


def preparar(nombre):
    tabla, origen = cargar(nombre)
    es_kharitode = origen["estudio"] == "Kharitode"
    objetivo = codificar_objetivo(tabla, es_kharitode)
    mascara, seleccion = auditar_seleccion(tabla, objetivo, es_kharitode)
    armonizada = armonizar(tabla, es_kharitode)
    seleccion["duplicados_exactos_excedentes_en_original"] = int(tabla.duplicated().sum())
    seleccion["duplicados_exactos_excedentes_en_candidato"] = int(tabla.loc[mascara].duplicated().sum())
    resumen = {}
    for nombre_grupo, datos in (("extracto_completo", armonizada), ("candidato", armonizada.loc[mascara])):
        n = len(datos)
        resumen[nombre_grupo] = {
            "clases": conteo(objetivo.loc[datos.index]),
            "faltantes": {c: {"n": int(datos[c].isna().sum()),
                              "porcentaje": round(100 * datos[c].isna().mean(), 2) if n else None}
                          for c in datos},
            "filas_con_todos_los_predictores_informados": int(datos.notna().all(axis=1).sum()),
        }
    resumen["duraciones_en_extracto_completo"] = auditar_duraciones(tabla, es_kharitode)
    return origen, armonizada.loc[mascara], objetivo.loc[mascara], seleccion, resumen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, default=ORIGINALES.parents[2] / "03_Evidencias" / "Armonizacion")
    args = parser.parse_args()
    seleccion, resumen = [], []
    for nombre in ESTUDIOS:
        origen, _, _, auditoria, perfiles = preparar(nombre)
        seleccion.append({**origen, **auditoria})
        resumen.append({**origen, **perfiles})
    args.salida.mkdir(parents=True, exist_ok=True)
    for nombre, datos in {"seleccion": seleccion, "resumen": resumen,
                          "predictores_candidatos": {"estado": "provisional", "columnas": list(REGLAS)}}.items():
        (args.salida / f"{nombre}.json").write_text(
            json.dumps(datos, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
    (args.salida / "diccionario-armonizado.md").write_text(diccionario(), encoding="utf-8")


if __name__ == "__main__":
    main()
