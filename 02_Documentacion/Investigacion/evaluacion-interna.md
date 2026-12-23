# Evaluación interna de los primeros modelos en Kharitode

> **Etapa experimental anterior.** Este documento corresponde a los experimentos con Kharitode y STOMP-TB. La versión vigente usa R2D2 TB y se describe en la [evaluación por país](evaluacion-r2d2-tb.md).

## Cohorte y predictores

Se usaron los 1405 registros de la selección provisional de Kharitode, con 701 Xpert positivos y 704 negativos. La cohorte conserva 18 negativos adicionales respecto a los 1387 registros analizados en la publicación. El desenlace es `xpert_status_fac`, recodificado como `1` positivo y `0` negativo con la transformación de la etapa anterior. El archivo procede de Limpopo, Sudáfrica (julio de 2016 a enero de 2018). El paquete publicado el 12 de noviembre de 2020 fue verificado por MD5. [Selección y armonización](seleccion-y-armonizacion.md) · [Depósito original](https://archive.data.jhu.edu/file.xhtml?persistentId=doi%3A10.7281%2FT1%2FW2AG3A%2FMDHINH&version=1.1) · [Baik et al. (2020)](https://journals.plos.org/plosmedicine/article?id=10.1371/journal.pmed.1003420)

Los predictores fueron `grupo_edad`, `sexo_femenino` y `diabetes_declarada`. Se conservaron las cinco bandas de edad del diccionario y se usó el antecedente declarado de diabetes, con ausencia si el bloque presenta rechazo o respuesta faltante. Quedaron fuera todos los campos de Xpert y sus derivados, las marcas de selección y la información posterior al resultado. Entre las siete candidatas, se excluyó provisionalmente VIH porque sigue pendiente el momento de disponibilidad del estado consolidado en STOMP-TB. Sus códigos ambiguos en Kharitode conservan el tratamiento de ausentes en la armonización. Tos, fiebre y sudoración nocturna quedaron fuera por diferencias de ventana de captación. La pregunta de fiebre de STOMP-TB también incluye escalofríos. Pérdida de peso y duración de síntomas siguen pendientes de armonización. Estas decisiones se basaron en las definiciones documentadas. El procedimiento abre exclusivamente el ZIP de Kharitode. [Diccionario armonizado](../../03_Evidencias/Armonizacion/diccionario-armonizado.md)

## Partición y control de duplicados

**Tabla 1. Distribución de clases y faltantes por partición de Kharitode**

| Partición | Registros | Xpert positivos | Xpert negativos | Diabetes declarada ausente |
| --- | ---: | ---: | ---: | ---: |
| Entrenamiento (80 %) | 1124 | 561 | 563 | 23 |
| Prueba interna (20 %) | 281 | 140 | 141 | 9 |
| Total | 1405 | 701 | 704 | 32 |

Se usó el primer pliegue de `StratifiedGroupKFold` con cinco pliegues, mezcla y semilla 42 como prueba interna. Se agruparon coincidencias exactas de campos originales excluyendo `xpert_status_fac`. Esto conserva incluso coincidencias de campos con etiquetas diferentes en un mismo grupo. La división ordinaria estratificada con la misma semilla habría separado un grupo de dos filas. La división elegida dejó cero grupos cruzados y retuvo todas las filas. La validación cruzada sobre el entrenamiento se realizó con cinco pliegues agrupados y estratificados, semilla 43 y entre 224 y 226 filas de validación por pliegue. También se verificó la ausencia de grupos cruzados en los cinco pliegues. Sin identificadores, este control detecta coincidencias de registros. Las repeticiones no idénticas de un mismo paciente y el solapamiento de sedes no pueden comprobarse. [Documentación de StratifiedGroupKFold](https://scikit-learn.org/1.8/modules/generated/sklearn.model_selection.StratifiedGroupKFold.html)

## Pipelines y validación cruzada

Cada pipeline usa una categoría explícita de ausencia (`desconocido` para edad y `-1` para las binarias), seguida de codificación one-hot con categorías documentadas. Las características no se imputan por la moda ni se convierten los faltantes en negativos. La regresión logística incluye `StandardScaler` sobre la matriz codificada. El árbol conserva la escala de los indicadores. Los pasos de preprocesamiento se ajustan con las filas de entrenamiento de cada pliegue y se reajustan sobre las 1124 filas de entrenamiento al fijar los hiperparámetros finales.

**Tabla 2. Configuraciones base, búsqueda y parámetros elegidos**

| Modelo | Configuración base | Búsqueda en CV de entrenamiento | Configuración elegida |
| --- | --- | --- | --- |
| Regresión logística | L2, `lbfgs`, `C=1`, máximo 1000 iteraciones | `C`: 0,01; 0,1; 1; 10 (4 combinaciones) | `C=0.01`, resto igual |
| Árbol de decisión | `gini`, profundidad libre, mínimo 1 por hoja, divisor `best` | `criterion`: `gini` o `entropy`. Profundidad: 2, 3, 4 o 5. Mínimo por hoja: 40, 20 o 10 (24 combinaciones) | `gini`, profundidad máxima 5 y mínimo 40 por hoja |

La semilla del estimador fue 44 en ambos casos. Se maximizó la ROC-AUC media de validación cruzada, con el orden fijo de la grilla como desempate. Las métricas CV del modelo ajustado se calcularon en los mismos pliegues utilizados para seleccionar hiperparámetros, por lo que pueden ser optimistas. La prueba interna se evaluó con ambos modelos ya ajustados. PR-AUC es el área trapezoidal bajo la curva precisión–sensibilidad. Las métricas de clasificación y las matrices usan un umbral fijo de 0,50. El umbral convencional facilita una primera comparación y no representa un punto de decisión clínica ni se optimizó en esta etapa.

## Resultados

Las [tablas 3 y 4](../../03_Evidencias/Evaluacion_Interna/tablas.md) presentan las siete métricas y la matriz de confusión de cada modelo base en CV y de cada modelo ajustado en CV y prueba interna. La CV muestra media y desviación estándar muestral por pliegue. En su matriz se suman las predicciones fuera de pliegue. El [registro de ejecución](../../03_Evidencias/Evaluacion_Interna/resultados.json) contiene también las métricas de cada pliegue, la grilla completa, los hashes de los pipelines, la fecha UTC y las versiones.

En prueba interna, las ROC-AUC de regresión logística y árbol fueron 0,684 y 0,689. En CV ajustada el orden se invirtió, con 0,620 y 0,612. El árbol base obtuvo 0,620 en CV y quedó fuera de la grilla de árboles restringidos. La búsqueda no mostró una mejora de ROC-AUC en CV respecto al árbol base. Las diferencias en AUC son pequeñas y los resultados de los pliegues varían.

Al umbral de 0,50, la logística detectó 93 de 140 positivos y asignó positivo a 50 de 141 negativos (sensibilidad 0,664 y especificidad 0,645). El árbol detectó 84 positivos y asignó positivo a 39 negativos (sensibilidad 0,600 y especificidad 0,723). La logística es la candidata preferente si se prioriza un balance entre sensibilidad y especificidad en esta prueba y una PR-AUC ligeramente mayor (0,629 frente a 0,626). El árbol conserva interés si se prioriza reducir falsos positivos. El intercambio observado es de nueve positivos detectados adicionales y once falsos positivos adicionales para la logística. La CV ajustada no reproduce la ventaja de sensibilidad de la logística. La preferencia es preliminar y depende del objetivo de evaluación.

![Figura 1. Curvas ROC en la prueba interna](../../03_Evidencias/Evaluacion_Interna/figura-1-roc.png)

![Figura 2. Curvas precisión–sensibilidad en la prueba interna](../../03_Evidencias/Evaluacion_Interna/figura-2-pr.png)

![Figura 3. Matrices de confusión en la prueba interna](../../03_Evidencias/Evaluacion_Interna/figura-3-matrices.png)

## Limitaciones y reproducción

Los modelos se evaluaron dentro de una cohorte provisional de consultantes sintomáticos y controles muestreados. Los resultados dependen de la selección, el conjunto reducido de predictores y una sola partición interna. La fracción de positivos de la muestra condiciona la interpretación de precisión y PR-AUC. Los puntajes de los modelos carecen de calibración clínica y esta evaluación no establece utilidad diagnóstica. STOMP-TB queda reservada para una futura validación externa.

Desde la raíz, instala las versiones declaradas en `01_Software/requirements.txt` y ejecuta `python 01_Software/entrenar_kharitode.py`. Los pipelines completos son [Regresión logística](../../01_Software/modelos/evaluacion_interna/logistica.joblib) y [Árbol de decisión](../../01_Software/modelos/evaluacion_interna/arbol.joblib). El script recarga los dos archivos y comprueba igualdad de puntajes con los obtenidos antes de guardarlos. Las evidencias contienen resultados agregados.
