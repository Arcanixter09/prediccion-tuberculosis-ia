# Dataset de tuberculosis y análisis exploratorio

> **Etapa experimental anterior.** Este documento corresponde a los experimentos con Kharitode y STOMP-TB. La versión vigente usa R2D2 TB y se describe en la [evaluación por país](evaluacion-r2d2-tb.md).

La [auditoría de selección y armonización](seleccion-y-armonizacion.md) amplía el EDA con la conciliación de registros y la revisión del código R de los autores, incluida la relación de los campos `com_` con la fase COM de STOMP-TB.

## Fuente e integridad

Baik y Dowdy depositaron datos desidentificados de Kharitode (Limpopo, Sudáfrica, julio de 2016 a enero de 2018) y STOMP-TB (Kampala, Uganda, mayo de 2018 a diciembre de 2019). La ficha muestra la versión 1.1 y su cita sugerida indica V1. El depósito es público y tiene licencia CC BY 4.0. La reutilización requiere atribución e indicar las modificaciones. [Ficha de Johns Hopkins](https://archive.data.jhu.edu/dataset.xhtml?persistentId=doi%3A10.7281%2FT1%2FW2AG3A) · [Licencia CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

| Paquete | Miembros verificados | MD5 calculado y publicado |
| --- | --- | --- |
| [Kharitodestudy.zip](https://archive.data.jhu.edu/file.xhtml?persistentId=doi%3A10.7281%2FT1%2FW2AG3A%2FMDHINH&version=1.1) | `Kharitodestudy.csv`, `Kharitodestudy_readme.xlsx` (`general`, `data-dictionary`) | `98c7951b513ebc2d578add6e5971d6fe` |
| [STOMPstudy.zip](https://archive.data.jhu.edu/file.xhtml?persistentId=doi%3A10.7281%2FT1%2FW2AG3A%2FYMOMPQ&version=1.1) | `STOMPstudy.csv`, `STOMPstudy_readme.xlsx` (`general`, `data_dictionary`) | `8fcdbbd3e1bb9774546061fe6c868cc6` |

Los dos MD5 coinciden. También se comprobó el CRC de los miembros de los ZIP y la lectura de ambos diccionarios. Los CSV se leyeron directamente de los paquetes en UTF-8. Las evidencias contienen estadísticas agregadas por estudio y columna.

## Desenlace y comparación con el artículo

El artículo definió los casos por resultado positivo de Xpert en esputo y seleccionó controles Xpert negativos sin tratamiento para el episodio de TB activa. En Sudáfrica se analizaron personas sintomáticas de 28 centros de atención primaria. En Uganda, los métodos describen la validación en cuatro centros de Kampala. Los positivos se compararon con muestras de negativos seleccionadas por centro y periodo. Xpert tiene sensibilidad imperfecta y los porcentajes reflejan dicho muestreo. [Métodos, resultados y figura 1 del artículo](https://journals.plos.org/plosmedicine/article?id=10.1371/journal.pmed.1003420)

| Cohorte | Registros × variables originales | Xpert + | Xpert − | % positivos | Artículo (+ / −) | Diferencia (+ / −) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Kharitode | 1634 × 34 | 765 | 869 | 46,82 % | 701 / 686 | +64 / +183 |
| STOMP-TB | 387 × 30 | 106 | 281 | 27,39 % | 106 / 281 | 0 / 0 |

- **Kharitode.** `xpert_status_fac` contiene `1` para positivo y `2` para negativo, sin ausencias ni códigos adicionales. El CSV excede en 247 filas la muestra analítica. El artículo excluyó de la cohorte analítica a quienes no reportaron síntomas y también describe exclusiones por Xpert no interpretable o tratamiento pese a un resultado negativo. Como contraste descriptivo, el CSV da 714 positivos y 715 negativos al exigir alguna de las cinco casillas disponibles de síntomas, o 702 y 705 al considerar solo las cuatro clásicas. Estas comprobaciones dejan diferencias y el CSV carece de un indicador explícito de inclusión en la cohorte publicada y de tratamiento del episodio actual. Se conservaron las 1634 filas. [Métodos y figura 1](https://journals.plos.org/plosmedicine/article?id=10.1371/journal.pmed.1003420)
- **STOMP-TB.** La etiqueta del EDA se reconstruyó a partir de cuatro campos. `why_a_case_xpert` y `com_why_a_case_xpert` aportan 72 y 34 positivos con código `1`. `why_a_ctrl_xpert` y `com_why_a_ctrl_xpert` aportan 210 y 71 negativos con código `2`. Cada fila tiene exactamente un campo informado, sin contradicciones, sin desenlaces ausentes y sin otros códigos observados. El diccionario también describe códigos para pruebas no realizadas, pendientes o de resultado desconocido según el campo. Si aparecieran otros patrones, la regla del EDA los dejaría sin clase binaria. El nombre `xpert_reconstituido` pertenece al cálculo en memoria y las 30 variables corresponden al CSV original.
- **Procedencia de STOMP-TB.** El título de la hoja general dice *Community-Wide Screening* y los métodos del artículo describen establecimientos. El diccionario da la misma descripción a cada par con y sin prefijo `com_`. Confirmar qué indica el prefijo y cómo ingresaron ambos grupos en el extracto de validación. La coincidencia de 106 y 281 por sí sola no acredita identidad de participantes ni de selección. Los CSV carecen de identificador de paciente, sede y fecha individual para comprobar emparejamientos o solapamientos. [Métodos del artículo](https://journals.plos.org/plosmedicine/article?id=10.1371/journal.pmed.1003420)

## Calidad de los datos

| Indicador | Kharitode | STOMP-TB |
| --- | ---: | ---: |
| Duraciones numéricas | 8 | 5 |
| Variables categóricas y códigos administrativos | 26 | 25 |
| Celdas con literal `NA` (columnas afectadas) | 12 963 (11) | 2741 (11) |
| Filas duplicadas excedentes | 12 | 4 |
| Filas que participan en grupos de duplicados exactos | 22 | 8 |

La tipificación conserva como categorías los números que representan códigos. El perfil de faltantes cuenta `NA` y códigos declarados de ausencia por variable. La auditoría conserva la frecuencia de cada código original observado. Los duplicados se comparan sobre todas las columnas y se mantienen, porque participantes distintos pueden compartir el mismo patrón de respuestas sin identificador disponible.

### Kharitode

- **Códigos discordantes.** `hiv_status_fac` tiene `77` en 139 filas y `88` en 48 (187/1634, 11,44 %), mientras el diccionario declara `3` desconocido y `99` rechazo. El perfil conserva `77` y `88` como códigos sin resolver. `facility_crf_complete` contiene `2` en las 1634 filas, frente a `0` y `1` documentados. `on_arvs_fac` figura en el CSV y falta en el diccionario. Tiene 1002 valores `NA`, todos en filas cuyo código de VIH difiere de `1`. La categoría `[25,35)` tiene una descripción textual incongruente en ambos diccionarios. Se conservaron los intervalos tal como aparecen en los CSV.
- **Ausencia estructural.** `ic_adol_fac` tiene 1608 `NA`, precisamente cuando aplica el consentimiento adulto. Los campos de duración por unidad se rellenan de forma mutuamente excluyente y sin discordancias con la unidad. Antes de interpretar porcentajes altos por columna, distinguir unidades que no aplican y duraciones sin respuesta. Para duración de síntomas, 203 filas (12,42 %) tienen unidad `NA` o `77` (desconocida).
- **Valores que requieren revisión.** Se observaron 16 valores `999` en 16 filas, distribuidos entre duración de síntomas en meses (5), años (1) y espera hipotética en días (10). El valor de 999 años contradice la escala de vida adulta y el diccionario no explica el código. Se conservó en los agregados de los valores leídos. Dos filas marcan a la vez síntoma y falta de respuesta en el bloque de síntomas. Diabetes, rechazo y ausencia se registran en indicadores distintos, con 11 marcas de rechazo y 30 de ausencia que deben considerarse antes de interpretar `0` como respuesta negativa.

### STOMP-TB

- **Ausencia estructural.** Las cinco duraciones están informadas exactamente cuando se marca el síntoma respectivo, sin discordancias. Los cuatro campos Xpert se llenan de forma mutuamente excluyente. `hba1c_informed` tiene 382 `NA` (98,71 %) y `smoked_tobacco_in_past` tiene 36 (9,30 %). Los sufijos `.factor` del diccionario se corresponden con encabezados sin ese sufijo en el CSV.
- **Dominios y duración.** Los códigos categóricos observados son coherentes con los dominios revisados. Las duraciones son enteras y no negativas. Hay ceros con síntomas reportados y valores superiores a 52 semanas en tos (3), pérdida de peso (2) y sudoración nocturna (1). La pérdida de peso se pregunta para los últimos doce meses, mientras su duración pregunta cuándo se notó por primera vez. Los valores mayores de 52 semanas requieren revisar la interpretación de esa pregunta y los ceros pueden reflejar redondeo. El diccionario no establece un máximo, por lo que se conservaron.
- **Categorías reservadas.** `weight_loss`, `treated_past` y las dos variables de tabaquismo documentan `9` como desconocido o rechazo. En `highest_grade_education`, `8` representa desconocido o rechazo, mientras `9` es una categoría educativa válida. El EDA respeta ese significado por campo.

## Predictores candidatos y fuga de información

| Concepto | Kharitode | STOMP-TB | Comparabilidad preliminar |
| --- | --- | --- | --- |
| Edad | `age_group` | `age_group` | Mismos intervalos observados. Desde 45 años, 676/1634 frente a 73/387 (41,37 % y 18,86 %). |
| Sexo | `sex` | `sex_female` | Kharitode usa `1` masculino y `2` femenino. STOMP usa `0` masculino y `1` femenino. |
| VIH | `hiv_status_fac` | `hivcat1` | Positivo es `1` en ambos. Negativo es `2` y `0`, respectivamente. Aclarar `77` y `88` en Kharitode. |
| Diabetes declarada | `other_conditions_fac___3` | `medical_conditions___3` | 52 y 4 marcas. Revisar rechazos y faltantes del bloque antes de codificar ausencia de diabetes. |
| Tos, fiebre, sudoración nocturna y dolor torácico | `symp_fac___1`, `___2`, `___4`, `___5` | `symptoms_past_week___1`, `___3`, `___5`, `___7` | Kharitode pregunta por el día de la consulta y STOMP por el día o los anteriores. Tos en 1279/1634 y 384/387 (78,27 % y 99,22 %). |
| Pérdida de peso y duración de síntomas | `symp_fac___3`, `length_symp_*` | `weight_loss`, cinco campos de duración en semanas | La ventana de pérdida de peso difiere. Kharitode pregunta la duración de un síntoma y STOMP registra duraciones por síntoma. Se requiere definir una equivalencia antes de usarlas. |
| Antecedente de TB y tabaquismo | `dx_tb_past_fac`, `smk_fac` | `treated_past`, `smoke_tobacco`, `smoked_tobacco_in_past` | Diagnóstico previo y tratamiento previo son conceptos distintos. Revisar equivalencias y disponibilidad en la consulta. |

Los campos de Xpert de ambos estudios y los indicadores de su presencia o ausencia codifican el desenlace y deben quedar fuera de los predictores. También deben quedar fuera los campos administrativos de consentimiento, selección y estado del formulario. `hba1c_informed` registra la comunicación de un resultado de laboratorio. Su alta ausencia, uso exclusivo de STOMP y momento incierto impiden considerarlo un predictor compartido de la evaluación inicial. `treated_past` documenta tratamiento previo a la evaluación índice. Si se considera más adelante, se debe verificar que su uso respete esa definición.

## Viabilidad y decisiones pendientes

**Kharitode para desarrollo y STOMP-TB para validación externa es una estrategia preliminarmente viable para un prototipo académico**, con dos clases observadas en ambos estudios y un conjunto básico de variables clínicas comunes. Para interpretarla como validación externa del protocolo definido, primero se requiere:

1. Fijar los criterios de la cohorte de desarrollo y explicar las diferencias de Kharitode con el artículo. Confirmar la procedencia de los campos `com_` de STOMP-TB y el momento de captación de los predictores.
2. Aprobar una matriz de equivalencia de predictores, el tratamiento de los códigos de VIH y duración, y la distinción entre ausencia estructural, desconocimiento y respuesta negativa. Mantener una lista explícita de predictores definidos antes del resultado.
3. Definir cómo tratar filas idénticas sin identificadores y cómo medir la incertidumbre en una validación con 106 positivos. El muestreo de controles y las diferencias de edad, síntomas, lugar y periodo afectan la interpretación de la calibración y la transferencia a otros contextos.
4. Documentar si será posible evaluar por sede o ajustar por el diseño muestral. Estas opciones requieren información adicional que los CSV depositados no contienen.

## Evidencias y reproducción

Desde la raíz, con el entorno de Python y pandas del [README](../../README.md), ejecuta `python 01_Software/eda_estudios.py`. Los informes incluyen tipos, dominios, ausencias, conteos de duplicados, verificaciones de coherencia y contraste con el artículo.

- [Perfil de Kharitode](../../03_Evidencias/EDA/kharitode.json)
- [Perfil de STOMP-TB](../../03_Evidencias/EDA/stomp-tb.json)

## Referencias

- Baik, Y. y Dowdy, D. W. (2020). *Data associated with the publication*. Johns Hopkins Research Data Repository, V1. [DOI del dataset](https://doi.org/10.7281/T1/W2AG3A)
- Baik, Y., Rickman, H. M., Hanrahan, C. F., et al. (2020). *A clinical score for identifying active tuberculosis while awaiting microbiological results: Development and validation of a multivariable prediction model in sub-Saharan Africa*. PLOS Medicine, 17(11), e1003420. [Artículo](https://doi.org/10.1371/journal.pmed.1003420) · [Código R de los autores](https://github.com/ybaik10/clinicalriskscore)
