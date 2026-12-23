# Tamizaje de tuberculosis pulmonar con aprendizaje automático

![Python](https://img.shields.io/badge/Python-3.13-315C7B) ![scikit-learn](https://img.shields.io/badge/scikit--learn-1.8-087F78) ![Streamlit](https://img.shields.io/badge/Streamlit-Altair-315C7B)

¿Cuánto mejora la clasificación al añadir dos mediciones sanguíneas a un puntaje radiográfico? En cinco países del estudio **R2D2 TB**, la ROC-AUC media pasó de **0,905 a 0,939** al incorporar ambas mediciones. El equipo evaluó cada país con datos de entrenamiento de los otros cuatro.

[Informe final](02_Documentacion/Investigacion/Informe_Final_Tuberculosis.pdf) · [Resultados](#resultados) · [Galería](#galería) · [Ejecución local](#ejecución-local)

![Panel de inicio con indicadores de la validación geográfica](03_Evidencias/Capturas/inicio.png)

> Proyecto académico grupal de la UNMSM. El prototipo carece de validación clínica para diagnosticar pacientes o tomar decisiones asistenciales. Utiliza únicamente ejemplos ficticios en el simulador.

## Resultados

La regresión logística de tres entradas combina el puntaje **CAD4TB v7**, la **proteína C reactiva** y **Xpert TB Host Response**. Esta última prueba mide la respuesta del huésped en sangre. El resultado de esputo se utiliza exclusivamente como referencia.

| Referencia | Registros | Positivos | ROC-AUC media por país | Sensibilidad agregada | Especificidad agregada |
|---|---:|---:|---:|---:|---:|
| Xpert Ultra en esputo | 1 388 | 274 | **0,939** | **89,4 %** | **84,2 %** |
| Xpert Ultra o cultivo | 1 392 | 303 | 0,928 | 89,1 % | 79,7 % |

Cada país pesa lo mismo en la ROC-AUC media. Al reunir las predicciones de las cinco rondas para Xpert Ultra, la **ROC-AUC agregada fue 0,934** y la **exactitud fue 85,2 %**. El modelo identificó 245 de 274 positivos y 938 de 1 114 negativos, con 29 falsos negativos y 176 falsos positivos.

### Aporte de cada conjunto de variables

Comparación sobre los mismos 1 388 registros con Xpert Ultra interpretable.

| Entradas | ROC-AUC media por país | Sensibilidad agregada | Especificidad agregada |
|---|---:|---:|---:|
| Edad, sexo, VIH y diabetes medida | 0,654 | 85,8 % | 26,6 % |
| CAD4TB v7 | 0,905 | 85,8 % | 74,6 % |
| CAD4TB + proteína C reactiva | 0,918 | 87,6 % | 77,4 % |
| CAD4TB + proteína C reactiva + Host Response | 0,939 | 89,4 % | 84,2 % |

**Límite de generalización.** La sensibilidad de la variante completa varió del 72,7 % en Filipinas al 95,7 % en Sudáfrica y Vietnam. Reservar países permite estudiar diferencias geográficas dentro de R2D2 TB. Queda pendiente evaluar el modelo en un estudio independiente.

[Resultados por país y matrices en JSON](03_Evidencias/Exploracion_Clinica/heidata.json) · [Protocolo](03_Evidencias/Exploracion_Clinica/protocolo-heidata.md) · [Análisis técnico](02_Documentacion/Investigacion/evaluacion-r2d2-tb.md)

## Datos y metodología

Crowder et al. publicaron datos de 1 392 participantes de India, Filipinas, Sudáfrica, Uganda y Vietnam en [heiDATA, CC BY 4.0](https://doi.org/10.11588/data/KGVQ4T). Cuatro registros carecen de resultado interpretable para la referencia primaria. [Artículo original](https://doi.org/10.1093/cid/ciae549)

1. **Preparación con pandas y NumPy.** Se verificaron dominios y valores finitos, se codificó el VIH faltante como desconocido y se aplicó `log1p` a la proteína C reactiva.
2. **Modelado con scikit-learn.** Se estandarizaron variables numéricas y se codificaron las categóricas con OneHotEncoder. Las variantes multivariables usan regresión logística. La comparación con CAD4TB solo usa directamente el puntaje publicado, sin procesar imágenes.
3. **Validación geográfica.** En cada ronda, el ajuste de las transformaciones, el modelo y el umbral se hizo con cuatro países. El umbral buscó al menos 90 % de sensibilidad en entrenamiento. El quinto país quedó reservado para evaluar el desempeño.
4. **Visualización e inferencia.** Streamlit y Altair presentan métricas y curvas guardadas. El simulador carga modelos congelados con Joblib y compara las clases de dos y tres entradas para la ronda elegida. El país selecciona la ronda y queda fuera de los predictores.

## Galería

| Exploración por país | Comparación de variantes |
|---|---|
| ![Distribución de resultados de Xpert Ultra](03_Evidencias/Capturas/datos.png) | ![Indicadores de las cuatro variantes](03_Evidencias/Capturas/comparacion.png) |
| **Matriz de confusión** | **Curvas ROC y precisión-sensibilidad** |
| ![Errores de clasificación](03_Evidencias/Capturas/matriz.png) | ![Curvas agregadas de las cinco rondas](03_Evidencias/Capturas/curvas.png) |

<details>
<summary>Ver la simulación académica con el ejemplo ficticio del formulario</summary>

![Comparación de clases estimadas con dos y tres mediciones](03_Evidencias/Capturas/simulacion.png)

</details>

## Ejecución local

Necesitas [Git](https://git-scm.com/downloads) y [Python](https://www.python.org/downloads/) de 64 bits. Las versiones comprobadas son 3.11 a 3.14, en Linux. La aplicación usa las evidencias y los modelos incluidos. No hace falta descargar registros individuales ni entrenar modelos.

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

Curso de Inteligencia Artificial · Facultad de Ingeniería de Sistemas e Informática · Universidad Nacional Mayor de San Marcos, Lima, Perú.
