"""Inventario y análisis descriptivo de los archivos originales de Johns Hopkins."""

import argparse
import csv
import hashlib
import io
import json
import re
from pathlib import Path
from zipfile import BadZipFile, ZipFile


ORIGINALES = Path(__file__).resolve().parent / "datos" / "originales"
ESTUDIOS = {
    "Kharitodestudy.zip": ("Kharitode", "98c7951b513ebc2d578add6e5971d6fe"),
    "STOMPstudy.zip": ("STOMP-TB", "8fcdbbd3e1bb9774546061fe6c868cc6"),
}
DIAGNOSTICO = re.compile(
    r"xpert|genexpert|mtb.?rif|diagn[oó]s|sputum|esputo|smear|baciloscop|"
    r"culture|cultivo|rifamp|treatment|tratamiento|tb[ _-]?(?:case|status|result)",
    re.IGNORECASE,
)
CLASES = ["positiva", "negativa", "otro código", "faltante"]


def argumentos():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--originales", type=Path, default=ORIGINALES)
    modos = cli.add_subparsers(dest="modo", required=True)
    modos.add_parser("inventario", help="Verifica los ZIP y lista sus miembros sin extraerlos")
    eda = modos.add_parser("analizar", help="Perfila una tabla identificada en el diccionario")
    eda.add_argument("archivo", choices=ESTUDIOS)
    eda.add_argument("miembro", help="Ruta exacta dentro del ZIP, según el inventario")
    eda.add_argument("--objetivo", help="Columna del desenlace documentado")
    eda.add_argument("--positivo", help="Código positivo confirmado")
    eda.add_argument("--negativo", help="Código negativo confirmado")
    eda.add_argument("--grupo", help="Columna documentada de estudio, sede o procedencia")
    eda.add_argument("--clave", help="Columna de identificación para contar repeticiones")
    eda.add_argument("--faltante", nargs=2, action="append", default=[], metavar=("COLUMNA", "CODIGO"),
                     help="Código de ausencia documentado para una columna; opción repetible")
    eda.add_argument("--codificacion", default="utf-8-sig", help="Codificación de tablas de texto")
    eda.add_argument("--separador", help="Separador de texto, por ejemplo ';' o 'tab'")
    eda.add_argument("--salida", type=Path, help="Ruta para un informe JSON nuevo")
    args = cli.parse_args()
    if args.modo == "analizar":
        valores_objetivo = (args.objetivo, args.positivo, args.negativo)
        if any(valor is not None for valor in valores_objetivo) and None in valores_objetivo:
            cli.error("Indica --objetivo, --positivo y --negativo juntos")
        if args.objetivo is not None and args.positivo == args.negativo:
            cli.error("Los códigos positivo y negativo deben ser distintos")
    return cli, args


def verificar_zip(ruta):
    estudio, esperado = ESTUDIOS[ruta.name]
    with ruta.open("rb") as archivo:
        observado = hashlib.file_digest(archivo, "md5").hexdigest()
    if observado != esperado:
        raise ValueError(f"{ruta.name}: MD5 {observado}; Johns Hopkins publica {esperado}")
    return {"archivo": ruta.name, "estudio": estudio, "md5": observado}


def inventario(directorio):
    resultados = []
    for nombre, (estudio, esperado) in ESTUDIOS.items():
        ruta = directorio / nombre
        if not ruta.is_file():
            resultados.append({"archivo": nombre, "estudio": estudio, "md5_esperado": esperado,
                               "estado": "no disponible"})
            continue
        try:
            registro = verificar_zip(ruta)
            with ZipFile(ruta) as archivo:
                registro["miembros"] = [info.filename for info in archivo.infolist() if not info.is_dir()]
            resultados.append({**registro, "estado": "verificado"})
        except (OSError, ValueError, BadZipFile) as error:
            resultados.append({"archivo": nombre, "estudio": estudio, "estado": "error",
                               "detalle": str(error)})
    return resultados


def leer_tabla(archivo, args, pd):
    extension = Path(args.miembro).suffix.lower()
    with archivo.open(args.miembro) as datos:
        if extension == ".dta":
            with pd.io.stata.StataReader(io.BytesIO(datos.read()), convert_categoricals=False) as lector:
                tabla = lector.read()
                return tabla, lector.variable_labels()
        if extension not in {".csv", ".tsv", ".tab", ".txt"}:
            raise ValueError(f"Formato {extension} pendiente de incorporar tras revisar el archivo original")
        separador = args.separador or ("," if extension == ".csv" else "\t")
        if separador == "tab":
            separador = "\t"
        if len(separador) != 1:
            raise ValueError("El separador debe ser un solo carácter o 'tab'")
        with io.TextIOWrapper(datos, encoding=args.codificacion, newline="") as texto:
            filas = csv.reader(texto, delimiter=separador, strict=True)
            encabezado = next(filas, [])
            if not encabezado or any(not nombre.strip() for nombre in encabezado):
                raise ValueError("La tabla requiere un encabezado sin nombres vacíos")
            if len(set(encabezado)) != len(encabezado):
                raise ValueError("El encabezado contiene nombres duplicados")
            registros = []
            for fila in filas:
                if len(fila) != len(encabezado):
                    raise ValueError(f"Línea {filas.line_num}: número de campos distinto del encabezado")
                registros.append(fila)
    # Conservar códigos textuales y ceros iniciales. Los tipos se examinan por separado.
    return pd.DataFrame(registros, columns=encabezado, dtype="string"), {}


def tipo_observado(serie, pd):
    presentes = serie.dropna()
    tipo = pd.api.types.infer_dtype(presentes, skipna=True)
    if tipo == "string" and not presentes.str.fullmatch(r"[+-]?0[0-9]+").any():
        if presentes.str.fullmatch(r"[+-]?[0-9]+").all():
            return "texto con formato entero"
        if pd.to_numeric(presentes, errors="coerce").notna().all():
            return "texto con formato numérico"
    return tipo


def distribucion(tabla):
    total = int(tabla.sum())
    return [
        {"valor": None if valor is None else str(valor), "registros": int(n),
         "porcentaje": round(100 * int(n) / total, 2) if total else None}
        for valor, n in tabla.items()
    ]


def perfilar(tabla, etiquetas, args, pd):
    columnas_consultadas = [args.objetivo, args.grupo, args.clave]
    columnas_consultadas.extend(columna for columna, _ in args.faltante)
    for columna in columnas_consultadas:
        if columna is not None and columna not in tabla:
            raise ValueError(f"No existe la columna '{columna}'. Revisa el diccionario y el encabezado")

    faltantes_por_columna = {}
    for columna, codigo in args.faltante:
        faltantes_por_columna.setdefault(columna, set()).add(codigo)

    n_filas, n_columnas = tabla.shape
    examinada = tabla.copy()
    perfiles = []
    for columna, serie in tabla.items():
        texto = serie.astype("string")
        blanco = texto.str.fullmatch(r"\s*").fillna(False)
        codigos = faltantes_por_columna.get(columna, set())
        ausente = serie.isna() | blanco | texto.isin(codigos)
        examinada[columna] = serie.mask(ausente)
        distintos = int(examinada[columna].nunique())
        perfiles.append({
            "columna": columna,
            "etiqueta": etiquetas.get(columna) or None,
            "tipo_lectura": str(serie.dtype),
            "tipo_observado": tipo_observado(examinada[columna], pd),
            "faltantes": int(ausente.sum()),
            "porcentaje_faltante": round(100 * float(ausente.mean()), 2) if n_filas else None,
            "codigos_faltantes_declarados": sorted(codigos),
            "distintos_no_faltantes": distintos,
            "constante_entre_presentes": distintos == 1,
            "totalmente_faltante": n_filas > 0 and distintos == 0,
            "valores_con_espacios_externos": int((~ausente & texto.ne(texto.str.strip())).sum()),
        })

    informe = {
        "registros": n_filas,
        "variables": n_columnas,
        "filas_duplicadas_excedentes": int(tabla.duplicated().sum()),
        "filas_en_grupos_duplicados": int(tabla.duplicated(keep=False).sum()),
        "columnas": perfiles,
        "posible_fuga_por_nombre_o_etiqueta": [
            columna for columna in tabla
            if columna != args.objetivo and DIAGNOSTICO.search(f"{columna} {etiquetas.get(columna, '')}")
        ],
    }
    if args.clave is not None:
        clave = examinada[args.clave].dropna()
        informe["clave"] = {"columna": args.clave, "faltantes": n_filas - len(clave),
                            "filas_con_clave_repetida": int(clave.duplicated(keep=False).sum())}

    if args.grupo is not None:
        grupo = examinada[args.grupo].astype("string").astype(object)
        grupo = grupo.where(grupo.notna(), None)
        informe["grupo"] = {"columna": args.grupo,
                            "distribucion": distribucion(grupo.value_counts(dropna=False))}

    if args.objetivo is not None:
        objetivo = examinada[args.objetivo].astype("string")
        clase = objetivo.map({args.positivo: "positiva", args.negativo: "negativa"})
        clase = clase.fillna("otro código").mask(objetivo.isna(), "faltante")
        informe["objetivo"] = {
            "columna": args.objetivo,
            "codigos": {"positiva": args.positivo, "negativa": args.negativo},
            "distribucion": distribucion(clase.value_counts().reindex(CLASES, fill_value=0)),
        }
        if args.grupo is not None:
            informe["objetivo"]["por_grupo"] = [
                {"grupo": nombre if pd.notna(nombre) else None,
                 "distribucion": distribucion(filas.value_counts().reindex(CLASES, fill_value=0))}
                for nombre, filas in clase.groupby(grupo, dropna=False, sort=False)
            ]
        # Solo señalar columnas binarias que reproducen las dos clases en todas las filas clasificadas.
        clasificadas = clase.isin(["positiva", "negativa"])
        binarias = []
        if clase[clasificadas].nunique() == 2:
            for columna in tabla.drop(columns=args.objetivo):
                valores = examinada.loc[clasificadas, columna]
                if valores.nunique() == 2 and valores.notna().all():
                    pares = pd.crosstab(valores, clase[clasificadas])
                    if (pares.gt(0).sum(axis=1) == 1).all():
                        binarias.append(columna)
        informe["posible_fuga_por_coincidencia_binaria"] = binarias
    return informe


def main():
    cli, args = argumentos()
    try:
        if args.modo == "inventario":
            resultados = inventario(args.originales)
            print(json.dumps(resultados, ensure_ascii=False, indent=2))
            return int(any(item["estado"] != "verificado" for item in resultados))

        ruta = args.originales / args.archivo
        origen = verificar_zip(ruta)
        import pandas as pd

        with ZipFile(ruta) as archivo:
            tabla, etiquetas = leer_tabla(archivo, args, pd)
        informe = {**origen, "miembro": args.miembro, **perfilar(tabla, etiquetas, args, pd)}
        contenido = json.dumps(informe, ensure_ascii=False, indent=2)
        if args.salida:
            with args.salida.open("x", encoding="utf-8") as salida:
                salida.write(contenido + "\n")
        else:
            print(contenido)
        return 0
    except (OSError, ValueError, LookupError, BadZipFile, csv.Error, ImportError) as error:
        cli.exit(2, f"Error: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
