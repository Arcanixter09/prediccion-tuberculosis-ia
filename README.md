# Tamizaje de tuberculosis pulmonar con aprendizaje automático

¿Cuánto mejora la clasificación al sumar dos pruebas de sangre al puntaje de una radiografía? Al evaluar cinco países del estudio **R2D2 TB**, la ROC-AUC media pasó de **0,905 a 0,939**. Cada país se evaluó con un modelo entrenado en los otros cuatro.

<p>
  <picture>
    <source media="(max-width: 600px)" srcset="03_Evidencias/Graficos/roc-por-pais-movil.svg">
    <img src="03_Evidencias/Graficos/roc-por-pais.svg" width="100%" alt="ROC-AUC por país. India: de 0,904 a 0,952. Sudáfrica: de 0,919 a 0,950. Vietnam: de 0,907 a 0,948. Uganda: de 0,888 a 0,931. Filipinas: de 0,905 a 0,915. Media: de 0,905 a 0,939">
  </picture>
</p>

> Proyecto académico grupal de la UNMSM. El prototipo carece de validación clínica para diagnosticar pacientes o tomar decisiones asistenciales. Utiliza únicamente ejemplos ficticios en el simulador.

[Resultados](#resultados) · [Metodología](#datos-y-metodología) · [Aplicación](#la-aplicación) · [Mi contribución](#mi-contribución) · [Ejecución local](#ejecución-local) · [Informe final](02_Documentacion/Investigacion/Informe_Final_Tuberculosis.pdf)

## En pocas palabras

- **Problema.** El tamizaje selecciona a quién hacer una prueba confirmatoria. Un puntaje de radiografía ayuda, pero deja casos sin detectar y genera falsos positivos.
- **Propuesta.** Una regresión logística combina el puntaje de radiografía **CAD4TB v7** con dos pruebas de sangre: **proteína C reactiva** y **Xpert TB Host Response**.
- **Objetivo.** Medir cuánto aporta cada medición y si el resultado se mantiene en países que el modelo no vio al entrenar.
- **Resultado.** Entre las mismas 1 388 personas, **10 casos más detectados y 107 falsos positivos menos** que con solo la radiografía, con la misma regla para fijar el umbral.
- **Tecnologías.** Python · pandas · NumPy · scikit-learn 1.8 · Streamlit · Altair

## Resultados

Comparación sobre los mismos 1 388 registros, 274 de ellos positivos según Xpert Ultra en esputo. Las dos últimas filas suman una prueba de sangre a la fila anterior.

| Entradas | ROC-AUC media | Casos detectados | Falsos positivos | Sensibilidad | Especificidad |
|---|---:|---:|---:|---:|---:|
| Edad, sexo, VIH y diabetes medida | 0,654 | 235 | 818 | 85,8 % | 26,6 % |
| Radiografía (CAD4TB v7) | 0,905 | 235 | 283 | 85,8 % | 74,6 % |
| + proteína C reactiva | 0,918 | 240 | 252 | 87,6 % | 77,4 % |
| **+ Host Response** | **0,939** | **245** | **176** | **89,4 %** | **84,2 %** |

Cada país pesa lo mismo en la ROC-AUC media. Los demás valores reúnen las predicciones de las cinco rondas. El resultado de esputo se utiliza exclusivamente como referencia.

**Cómo se fijó el umbral.** Cada variante tiene el suyo en cada ronda: el mayor que alcanza al menos 90 % de sensibilidad en los cuatro países de entrenamiento. El país evaluado no interviene en esa elección.

**La mejora no fue igual en todos los países.** La ROC-AUC subió en los cinco, pero los casos detectados aumentaron en Uganda (de 61 a 75 de 90), se mantuvieron en India y Sudáfrica, y bajaron en Vietnam (de 92 a 89 de 93) y Filipinas (de 17 a 16 de 22).

<details>
<summary><b>Más métricas y segunda referencia</b></summary>

| Referencia | Registros | Positivos | ROC-AUC media por país | Sensibilidad agregada | Especificidad agregada |
|---|---:|---:|---:|---:|---:|
| Xpert Ultra en esputo | 1 388 | 274 | **0,939** | **89,4 %** | **84,2 %** |
| Xpert Ultra o cultivo | 1 392 | 303 | 0,928 | 89,1 % | 79,7 % |

Al reunir las predicciones de las cinco rondas para Xpert Ultra, la **ROC-AUC agregada fue 0,934** y la **exactitud fue 85,2 %**. El modelo identificó 245 de 274 positivos y 938 de 1 114 negativos, con 29 falsos negativos y 176 falsos positivos.

</details>

[Resultados por país y matrices en JSON](03_Evidencias/Exploracion_Clinica/heidata.json) · [Protocolo](03_Evidencias/Exploracion_Clinica/protocolo-heidata.md) · [Análisis técnico](02_Documentacion/Investigacion/evaluacion-r2d2-tb.md)

## Datos y metodología

<p>
  <picture>
    <source media="(max-width: 600px)" srcset="03_Evidencias/Graficos/metodologia-movil.svg">
    <img src="03_Evidencias/Graficos/metodologia.svg" width="100%" alt="Validación por país. Los datos de R2D2 TB, con cinco países, se usan para entrenar con cuatro y evaluar en el quinto. El proceso se repite en cinco rondas, con un país distinto en cada una, y produce las métricas y la aplicación">
  </picture>
</p>

Crowder et al. publicaron datos de 1 392 participantes de India, Filipinas, Sudáfrica, Uganda y Vietnam en [heiDATA, CC BY 4.0](https://doi.org/10.11588/data/KGVQ4T). Cuatro registros carecen de resultado interpretable para la referencia primaria. [Artículo original](https://doi.org/10.1093/cid/ciae549)

1. **Preparación con pandas y NumPy.** Se verificaron dominios y valores finitos, se codificó el VIH faltante como desconocido y se aplicó `log1p` a la proteína C reactiva.
2. **Modelado con scikit-learn.** Se estandarizaron variables numéricas y se codificaron las categóricas con OneHotEncoder. Las variantes multivariables usan regresión logística. La comparación con CAD4TB solo usa directamente el puntaje publicado, sin procesar imágenes.
3. **Validación geográfica.** En cada ronda, el ajuste de las transformaciones, el modelo y el umbral se hizo con cuatro países. El umbral buscó al menos 90 % de sensibilidad en entrenamiento. El quinto país quedó reservado para evaluar el desempeño.
4. **Visualización e inferencia.** Streamlit y Altair presentan métricas y curvas guardadas. El simulador carga modelos congelados con Joblib y compara las clases de dos y tres entradas para la ronda elegida. El país selecciona la ronda y queda fuera de los predictores.

## La aplicación

La aplicación presenta los datos, la comparación de variantes, los errores por país y un simulador con ejemplos ficticios.

[![Panel de inicio con indicadores de la validación geográfica](03_Evidencias/Capturas/inicio.png)](03_Evidencias/Capturas/inicio.png)

| Comparación de variantes | Curvas ROC y precisión-sensibilidad |
|---|---|
| ![Indicadores de las cuatro variantes](03_Evidencias/Capturas/comparacion.png) | ![Curvas agregadas de las cinco rondas](03_Evidencias/Capturas/curvas.png) |

<details>
<summary><b>Ver exploración por país, matriz de confusión y simulador</b></summary>

| Exploración por país | Matriz de confusión |
|---|---|
| ![Distribución de resultados de Xpert Ultra](03_Evidencias/Capturas/datos.png) | ![Errores de clasificación](03_Evidencias/Capturas/matriz.png) |

![Comparación de clases estimadas con dos y tres mediciones](03_Evidencias/Capturas/simulacion.png)

</details>

## Mi contribución

**Miguel Sanchez Azaña.** Participé en la formulación de la propuesta y desarrollé la primera versión demostrativa del software, punto de partida del trabajo conjunto. También participé en la revisión de resultados y la exposición final.

La versión publicada es resultado del trabajo de tres integrantes.

## Limitaciones

- **Sensibilidad desigual.** Varió del 72,7 % en Filipinas al 95,7 % en Sudáfrica y Vietnam.
- **Un solo estudio.** Reservar países mide diferencias geográficas dentro de R2D2 TB. Falta evaluar el modelo en un estudio independiente.
- **Sin uso clínico.** Los resultados no permiten diagnosticar pacientes.

## Ejecución local

**Requisitos:** [Git](https://git-scm.com/downloads) y [Python](https://www.python.org/downloads/) de 64 bits, versiones 3.11 a 3.14. Se recomienda Python 3.13. Las pruebas se ejecutaron en Linux con esas cuatro versiones. La compatibilidad con versiones posteriores todavía no ha sido verificada.

> En Windows, las versiones fijadas de pandas, NumPy, SciPy y scikit-learn no ofrecen paquetes precompilados para Python 3.15.

La aplicación usa las evidencias y los modelos incluidos. No hace falta descargar registros individuales ni entrenar modelos.

### Windows

En PowerShell:

```powershell
git clone https://github.com/Arcanixter09/prediccion-tuberculosis-ia.git
cd prediccion-tuberculosis-ia
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\01_Software\requirements-app.txt
cd 01_Software
..\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8502 --server.headless true
```

Con el entorno ya creado, también puedes abrir `01_Software\Abrir_Tuberculosis.bat` con doble clic. El lanzador busca primero `.venv` en la carpeta principal y después `01_Software\.venv-local`, el entorno de instalaciones anteriores.

### Linux y macOS

En una terminal:

```bash
git clone https://github.com/Arcanixter09/prediccion-tuberculosis-ia.git
cd prediccion-tuberculosis-ia
python3 -m venv .venv
.venv/bin/python -m pip install -r 01_Software/requirements-app.txt
cd 01_Software
../.venv/bin/python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8502 --server.headless true
```

En Debian y Ubuntu puede hacer falta instalar antes el paquete `python3-venv`.

### Abrir y comprobar

Abre [localhost en el puerto 8502](http://127.0.0.1:8502). Para detener el servidor pulsa `Ctrl+C`. Las 15 pruebas se ejecutan desde `01_Software` con el mismo entorno.

```powershell
# Windows
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

```bash
# Linux y macOS
../.venv/bin/python -m unittest discover -s tests -v
```

Las instrucciones de macOS no se han comprobado en un equipo real.

## Código y documentación

| Carpeta | Contenido |
|---|---|
| [01_Software](01_Software/) | [Evaluación por país](01_Software/evaluar_cohorte_heidata.py), [aplicación](01_Software/app.py), [vistas y servicios](01_Software/tb_app/), [modelos y curvas](01_Software/modelos/r2d2/) y pruebas. |
| [02_Documentacion](02_Documentacion/) | [Informe en PDF](02_Documentacion/Investigacion/Informe_Final_Tuberculosis.pdf), [original en Word](02_Documentacion/Investigacion/Informe_Final_Tuberculosis.docx), evaluación vigente y documentación de los experimentos anteriores. |
| [03_Evidencias](03_Evidencias/) | Análisis exploratorio, armonización, resultados agregados, figuras y [capturas](03_Evidencias/Capturas/). |

La [guía de experimentos anteriores](02_Documentacion/experimentos-anteriores.md) conserva las instrucciones para Kharitode y STOMP-TB. Esas cohortes corresponden a otros predictores y modelos. Sus métricas se documentan por separado.

## Créditos

**Miguel Angel Sanchez Azaña, Richard Alberto Carrasco Curi y Sebastian Alonso Flores**

Docente: David Mauricio

Curso de Inteligencia Artificial · Facultad de Ingeniería de Sistemas e Informática · Universidad Nacional Mayor de San Marcos, Lima, Perú.
