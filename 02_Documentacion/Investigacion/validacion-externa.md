# Validación externa retrospectiva de los modelos V1 en STOMP-TB

> **Etapa experimental anterior.** Este documento corresponde a los experimentos con Kharitode y STOMP-TB. La versión vigente usa R2D2 TB y se describe en la [evaluación por país](evaluacion-r2d2-tb.md).

## Protocolo, compatibilidad y cohortes

La regresión logística V1 fue la candidata principal preespecificada y el árbol de decisión V1 fue el comparador. Se cargaron los pipelines Joblib de Kharitode con sus transformaciones ya ajustadas y se conservó el umbral de 0,50. La regla asigna la clase positiva a puntuaciones mayores o iguales a 0,50. La comprobación previa validó los SHA-256 de V1, las versiones del entorno, el orden de las tres columnas de entrada, las clases `[0, 1]` y los hiperparámetros de cada estimador. [Protocolo y resultados internos V1](evaluacion-interna.md)

**Tabla 5. Compatibilidad de las entradas V1 en STOMP-TB**

| Predictor V1 | Kharitode | STOMP-TB | Comprobación y regla aplicada |
| --- | --- | --- | --- |
| `grupo_edad` | `age_group` | `age_group` | Se conservaron las cinco categorías textuales entrenadas. Los dos diccionarios tienen una errata en la glosa de `[25,35)`. El R de STOMP-TB confirma el intervalo de 25 a 34 años y el uso de `[55,99)` como etiqueta de 55 años o más. |
| `sexo_femenino` | `sex`, 1 masculino y 2 femenino | `sex_female`, 0 masculino y 1 femenino | La armonización de V1 produce el mismo indicador 0/1. El XLSX de STOMP-TB usa el sufijo `.factor` para el nombre del campo. |
| `diabetes_declarada` | `other_conditions_fac___3` | `medical_conditions___3` | Ambos campos representan diabetes declarada. En STOMP-TB se conserva el valor solo con el indicador de rechazo `medical_conditions___8` en 0. La entrada corresponde al antecedente declarado, con independencia de pruebas de HbA1c. |

Se comprobaron las definiciones en los diccionarios del ZIP y los dominios observados antes de puntuar. Las tres columnas armonizadas carecían de faltantes. Cuatro registros marcaron diabetes declarada, por lo que este extracto ofrece poca información sobre el comportamiento del modelo cuando ese antecedente está presente. La etiqueta `xpert_positivo` se reconstruyó con la regla existente de cuatro campos y quedó separada de los predictores. El pipeline aplicó la codificación, la imputación por categoría y, en la logística, el escalado ajustado con Kharitode. [Diccionario y reglas de armonización](seleccion-y-armonizacion.md) · [R de STOMP-TB](https://github.com/ybaik10/clinicalriskscore/blob/master/revision_STOMP_External_Xpertcase.R)

Se evaluaron los **387 registros candidatos** de Kampala, Uganda, recolectados entre mayo de 2018 y diciembre de 2019. Hay 106 Xpert positivos y 281 negativos. Los campos Xpert sin `com_` aportan 282 registros (72 positivos y 210 negativos), y los campos con `com_` aportan 105 (34 positivos y 71 negativos). El R de los autores distingue las fases CC y COM y aplica criterios de captación y de tipo de control que no se pueden comprobar por fila en el CSV. El extracto tampoco permite verificar el tratamiento del episodio índice, la sede, la fecha individual o el emparejamiento. La coincidencia del conteo publicado acredita una concordancia agregada. Los cuatro duplicados exactos excedentes se conservaron conforme a la auditoría. [Depósito original](https://archive.data.jhu.edu/file.xhtml?persistentId=doi%3A10.7281%2FT1%2FW2AG3A%2FYMOMPQ&version=1.1) · [Auditoría de cohortes](seleccion-y-armonizacion.md) · [R de STOMP-TB](https://github.com/ybaik10/clinicalriskscore/blob/master/revision_STOMP_External_Xpertcase.R)

## Métricas e incertidumbre

Se calcularon accuracy, sensibilidad, especificidad, precisión, F1, ROC-AUC y PR-AUC, además de la matriz de confusión. PR-AUC usa la integración trapezoidal de la curva precisión–sensibilidad, igual que en la prueba interna. Las diferencias son STOMP-TB menos Kharitode en puntos porcentuales y se interpretan de forma descriptiva. Las métricas internas proceden del archivo V1 y corresponden a sus 281 filas de prueba (140 positivas y 141 negativas).

Los intervalos del 95 % se estimaron mediante **5000 réplicas bootstrap estratificadas por clase**, con reemplazo y semilla `20261119`. Cada réplica mantiene 106 positivos y 281 negativos. Los dos modelos usan las mismas filas remuestreadas en cada réplica. Se reutilizan sus puntuaciones fijas y los límites son los percentiles 2,5 y 97,5. El procedimiento cuantifica incertidumbre entre filas condicionada a los modelos ajustados y a la fracción muestral de clases. La ausencia de identificadores impide incorporar agrupación por paciente, centro o pareja de muestreo. Los intervalos pueden subestimar la incertidumbre si existen dependencias. Tampoco incluyen la variabilidad de volver a entrenar ni son intervalos de las diferencias entre países. [Robin et al., método bootstrap estratificado](https://pmc.ncbi.nlm.nih.gov/articles/PMC3068975/)

## Resultados y generalización

Las [tablas 6 a 8](../../03_Evidencias/Validacion_Externa/tablas.md) presentan las métricas externas con intervalos, la comparación con la prueba interna y las matrices de confusión. El [registro de la ejecución](../../03_Evidencias/Validacion_Externa/resultados.json) conserva las métricas sin redondear, los parámetros del bootstrap, el origen del ZIP y las huellas de V1 antes y después.

- **Regresión logística V1.** La sensibilidad aumentó de 0,664 a 0,783 (+11,87 pp), mientras la especificidad cayó de 0,645 a 0,441 (−20,41 pp). En STOMP-TB dejó 23 falsos negativos de 106 positivos (21,70 %) y 157 falsos positivos de 281 negativos (55,87 %). En Kharitode los falsos negativos fueron 47 de 140 (33,57 %). La ROC-AUC bajó de 0,684 a 0,650 (−3,41 pp, IC externo 0,586–0,710).
- **Árbol de decisión V1.** La sensibilidad aumentó de 0,600 a 0,708 (+10,75 pp) y la especificidad cayó de 0,723 a 0,548 (−17,54 pp). En STOMP-TB dejó 31 falsos negativos de 106 positivos (29,25 %) y 127 falsos positivos de 281 negativos (45,20 %). En Kharitode los falsos negativos fueron 56 de 140 (40,00 %). La ROC-AUC bajó de 0,689 a 0,646 (−4,31 pp, IC externo 0,582–0,705).

La caída de especificidad con el mismo umbral y la menor ROC-AUC en ambos modelos muestran un cambio de desempeño entre las dos muestras. Los dos modelos conservan una discriminación modesta en STOMP-TB. Al umbral fijado, la logística detecta ocho positivos adicionales respecto al árbol y produce 30 falsos positivos más. La diferencia pequeña entre ROC-AUC externas y los intervalos amplios no permiten establecer superioridad. Las diferencias con Kharitode son descriptivas. La logística permanece como modelo principal preespecificado. Se obtuvieron 5000 réplicas válidas para cada métrica de ambos modelos.

![Figura 4. Curvas ROC en STOMP-TB](../../03_Evidencias/Validacion_Externa/figura-4-roc.png)

![Figura 5. Curvas precisión–sensibilidad en STOMP-TB](../../03_Evidencias/Validacion_Externa/figura-5-pr.png)

![Figura 6. Matrices de confusión en STOMP-TB](../../03_Evidencias/Validacion_Externa/figura-6-matrices.png)

## Alcance e integridad

La selección de casos y controles condiciona la fracción positiva de cada conjunto, 49,82 % en la prueba interna y 27,39 % en STOMP-TB. Accuracy, precisión, F1 y PR-AUC dependen de la composición de la muestra. Las puntuaciones de los clasificadores dependen del muestreo y del ajuste de Kharitode y carecen de calibración clínica. Sensibilidad, especificidad y ROC-AUC también pueden cambiar si cambia el espectro clínico dentro de cada clase. La evaluación retrospectiva en estos extractos no demuestra seguridad, utilidad clínica ni desempeño en población peruana. [Diseño muestral y limitaciones del estudio original](https://journals.plos.org/plosmedicine/article?id=10.1371/journal.pmed.1003420)

La ejecución usó inferencia con cada pipeline congelado y no incluyó operaciones de ajuste. Los SHA-256 de los 12 archivos V1 y el MD5 del ZIP STOMP-TB se comprobaron antes y después. Las evidencias contienen métricas, matrices y curvas agregadas. La única ejecución se realizó con `python 01_Software/validar_stomp.py`, que protege la carpeta de resultados contra una nueva ejecución. La opción `--solo-verificar` comprueba insumos y pipelines sin obtener puntuaciones.
