# Artefacto Streamlit V2

El artefacto del Trabajo Grupal de Inteligencia Artificial de la UNMSM consulta evidencias agregadas de Kharitode y STOMP-TB y permite ejecutar los dos clasificadores ajustados de V1 con entradas de ejemplo. El desenlace es la clase del resultado Xpert. La aplicación tiene fines académicos.

## Arquitectura

| Componente | Responsabilidad |
| --- | --- |
| `01_Software/app.py` | Configura Streamlit, enruta las cuatro secciones y presenta errores de evidencias o modelos. |
| `tb_app/presentacion.py` | Implementa Inicio, Datos y Simulación académica con los controles nativos de Streamlit y los estilos compartidos. |
| `tb_app/evaluacion.py` | Vincula la cohorte activa a las métricas, las matrices y las curvas. El selector de modelo gobierna las tarjetas y la explicación de aciertos y errores. |
| `tb_app/graficos.py` | Construye gráficos Altair sobre los conteos y métricas leídos de las evidencias. Los mapas de calor comparten escala entre modelos de la misma cohorte. |
| `tb_app/servicios.py` | Concilia esquemas de las evidencias, valida totales, métricas, diferencias e intervalos y prepara las celdas de cada matriz. |
| `tb_app/datos.py` | Lee JSON y PNG agregados de `03_Evidencias` y verifica el SHA-256 del contenido de cada Joblib. |
| `tb_app/inferencia.py` | Carga los pipelines verificados, comprueba su esquema, valida el formulario y aplica el umbral de V1. |

## Módulos

| Sección | Contenido y controles |
| --- | --- |
| Inicio | Objetivo académico, aviso de uso, indicadores de las cohortes candidatas, modelos y predictores, flujo del trabajo y comparación de los hallazgos principales. |
| Datos | Selector de extracto original o selección candidata, conteos agregados de positivos y negativos, procedencia, periodo, uso experimental, predictores y motivos de exclusión. Las proporciones describen las muestras seleccionadas. |
| Modelos y evaluación | Selector común entre la prueba interna de Kharitode y la validación externa de STOMP-TB. Compara exactitud, sensibilidad, especificidad, F1, ROC-AUC y PR-AUC en escala de 0 a 1. Las matrices ubican el Xpert observado en filas y la clase asignada en columnas. Presenta las curvas PNG originales y deja disponibles el detalle de métricas, la precisión positiva, diferencias, IC externos y validación cruzada. |
| Simulación académica | Tres selectores, botón de ejecución y clase Xpert asignada por cada pipeline. Señala si las clases coinciden. El formulario usa ejemplos y carece de campos de identificación o almacenamiento de resultados. |

## Inferencia V1

`logistica.joblib` y `arbol.joblib` se leen desde `01_Software/modelos/evaluacion_interna`. Antes de deserializar, se compara el SHA-256 de los bytes con el manifiesto de evaluación interna. El servicio verifica el orden de las columnas, las clases `[0, 1]` y el dominio de los codificadores ajustados de ambos pipelines.

| Columna en orden V1 | Dominio y entrada para ausencias |
| --- | --- |
| `grupo_edad` | `[15,25)`, `[25,35)`, `[35,45)`, `[45,55)`, `[55,99)`. «Sin dato» se envía como `pd.NA` y el pipeline lo convierte en `desconocido`. |
| `sexo_femenino` | `0` masculino, `1` femenino. «Sin dato» se envía como `NaN` y el pipeline lo convierte en `-1`. |
| `diabetes_declarada` | `0` no, `1` sí. «Sin dato» se envía como `NaN` y el pipeline lo convierte en `-1`. |

La etiqueta `[55,99)` se muestra como «55 años o más» según la equivalencia documentada en el estudio. [Protocolo de validación externa](../Investigacion/validacion-externa.md)

El formulario valida los códigos antes de construir un DataFrame de una fila. Cada pipeline aplica su preparación ajustada y `predict_proba`. Se asigna la clase positiva cuando la puntuación para la clase `1` es mayor o igual a `0,50`. La interfaz comunica la clase, con una advertencia educativa. Las puntuaciones carecen de calibración clínica.

## Entorno y verificación

`01_Software/requirements-app.txt` fija las versiones de Streamlit, Altair, pandas y NumPy y las dependencias necesarias para cargar los pipelines, como scikit-learn 1.8.0 y Joblib 1.6.0. La versión local se ejecuta con CPython 3.14.6 de 64 bits. El README incluye instalación, arranque en `127.0.0.1:8502` y ejecución de las pruebas.

Las pruebas comprueban la navegación, cambios de extracto y cohorte, concordancia de métricas y matrices con los JSON, selección de las curvas, interpretaciones dinámicas, integridad de V1 y errores de lectura o de entrada. La inferencia se prueba con las 54 combinaciones de las categorías de los codificadores.

La ejecución local completó 14 pruebas. El servidor respondió a la comprobación HTTP en el puerto 8502. Se revisaron las cuatro pantallas en Chrome de escritorio y se ejecutó un ejemplo de simulación desde el formulario. Los SHA-256 de 21 archivos de evidencias, modelos y datos originales coincidieron antes y después del trabajo.

## Alcance y pendientes

V2 designa la interfaz y la simulación. La evaluación interna, la validación externa, los datos originales y los clasificadores corresponden a V1. La persistencia SQLite y la exportación a PDF quedan fuera de esta etapa.

