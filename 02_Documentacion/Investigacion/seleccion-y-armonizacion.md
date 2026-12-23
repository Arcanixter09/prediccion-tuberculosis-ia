# Selección de cohortes y armonización clínica

> **Etapa experimental anterior.** Este documento corresponde a los experimentos con Kharitode y STOMP-TB. La versión vigente usa R2D2 TB y se describe en la [evaluación por país](evaluacion-r2d2-tb.md).

## Metodología comprobada

- **Kharitode.** El artículo incluyó personas sintomáticas con consentimiento, atendidas en 28 establecimientos del brazo de detección pasiva de Limpopo entre julio de 2016 y enero de 2018. Describe edad superior a 15 años. Los casos tenían Xpert positivo en esputo y los controles eran una muestra de personas Xpert negativas seleccionadas por establecimiento y periodo. Se excluyeron resultados no interpretables y negativos tratados para el episodio índice. El script R accesible parte de `fddata` y usa `n_tbsymp > 0` en resúmenes. Eso respalda evaluar una condición de síntomas clásicos. La construcción previa de `fddata` y el filtro exacto que produjo las 1387 filas siguen sin verificarse. [Artículo y figura 1](https://journals.plos.org/plosmedicine/article?id=10.1371/journal.pmed.1003420) · [Script R de Kharitode](https://github.com/ybaik10/clinicalriskscore/blob/master/kharitode_new_data_management%28add_crf_clinic%29.R)
- **STOMP-TB.** El artículo describe cuatro establecimientos de Kampala, participantes de 15 años o más y controles sintomáticos Xpert negativos sin tratamiento para TB activa. El R confirma el uso de las fases CC y COM. En COM exige código `1` en `com_screening_method_case` para casos o en `com_ctrl_type` para controles, además de la categoría de caso o control y el Xpert correspondiente. `case.control` y esos dos campos no se incluyen en el CSV. Los 105 registros con un campo `com_` informado cuentan para la validación candidata. Su pertenencia al componente de captación exigido por el código sigue sin verificarse por fila. Los métodos mencionan una exclusión por datos faltantes y el extracto carece de un indicador para identificarla. [Artículo](https://journals.plos.org/plosmedicine/article?id=10.1371/journal.pmed.1003420) · [Script R de STOMP-TB](https://github.com/ybaik10/clinicalriskscore/blob/master/revision_STOMP_External_Xpertcase.R)
- **Variables.** El puntaje publicado utiliza edad, sexo, VIH, diabetes declarada, cuatro síntomas clásicos y duración superior a dos semanas. El R de STOMP-TB utiliza variables de VIH, diabetes y síntomas ya construidas. Los comentarios sugieren alternativas de consolidación de VIH, uso de HbA1c, combinación de tos y hemoptisis y duración máxima entre síntomas, pero no confirman su aplicación a cada campo depositado. El artículo describe imputación múltiple y un análisis secundario con imputación simple. El procedimiento del proyecto conserva los desconocidos. Las consultas a `revision_final.R`, `revision_actualsymptom.R` y `revision_lasso_1.R` no devolvieron su contenido. [Métodos y tabla 2](https://journals.plos.org/plosmedicine/article?id=10.1371/journal.pmed.1003420) · [Repositorio R](https://github.com/ybaik10/clinicalriskscore)

## Conciliación de registros

Cada celda indica **total (Xpert positivos / negativos)**. Las reglas de cinco y cuatro casillas son escenarios alternativos calculados desde la misma base. El último filtro de Kharitode es una regla conservadora propuesta por el proyecto.

| Cohorte | Criterio | Antes | Después |
| --- | --- | ---: | ---: |
| Kharitode | Etiqueta Xpert interpretable | 1634 (765 / 869) | 1634 (765 / 869) |
| Kharitode | Banda etaria de 15+ disponible | 1634 (765 / 869) | 1634 (765 / 869) |
| Kharitode | Consentimiento y asentimiento según el formulario | 1634 (765 / 869) | 1634 (765 / 869) |
| Kharitode | Indicador de prueba reciente | 1634 (765 / 869) | 1634 (765 / 869) |
| Kharitode | Alguna de cinco casillas, incluido dolor torácico | 1634 (765 / 869) | 1429 (714 / 715) |
| Kharitode | Alguna de las cuatro casillas clásicas | 1634 (765 / 869) | 1407 (702 / 705) |
| Kharitode | Además, bloque de síntomas sin marca de ausencia | 1407 (702 / 705) | **1405 (701 / 704)** |
| Kharitode | Referencia publicada | — | 1387 (701 / 686) |
| STOMP-TB | Un único campo interpretable de caso o control | 387 (106 / 281) | 387 (106 / 281) |
| STOMP-TB | Banda etaria de 15+ disponible | 387 (106 / 281) | **387 (106 / 281)** |
| STOMP-TB | Subgrupo con resultado en campos sin `com_` | 387 (106 / 281) | 282 (72 / 210) |
| STOMP-TB | Subgrupo con resultado en campos con `com_` | 387 (106 / 281) | 105 (34 / 71) |
| STOMP-TB | Referencia publicada | — | 387 (106 / 281) |

La regla candidata de Kharitode deja 229 filas fuera de esa selección provisional, 64 positivas y 165 negativas. **Quedan 18 negativas de diferencia sin explicar** frente al artículo. La banda inferior agrupa de 15 a 24 años y no permite comprobar la edad estrictamente superior a 15. También faltan sede, fecha individual, tratamiento del episodio índice y datos para reproducir el muestreo de controles. La coincidencia del número de positivos no verifica identidad por fila. Para STOMP-TB coinciden los conteos y quedan por comprobar los criterios de captación. El JSON deja vacío el conteo posterior de las reglas no verificables.

## Armonización e inconsistencias

El [diccionario generado](../../03_Evidencias/Armonizacion/diccionario-armonizado.md) especifica origen, significado, tipo, códigos, transformación, disponibilidad, justificación y equivalencia. La lista candidata se definió a partir del artículo y las definiciones de los diccionarios. El resumen de STOMP-TB comprueba la aplicación de esas reglas al extracto.

| Problema | Regla y efecto observado |
| --- | --- |
| VIH en Kharitode | Solo `1` y `2` se traducen a positivo y negativo. Los 139 códigos `77` y 48 códigos `88` quedan ausentes sin asignarles significado específico. Quedan 157 ausencias en la selección candidata. En STOMP-TB, el origen y momento de disponibilidad del `0/1` consolidado deben verificarse. |
| `999` en Kharitode | Tratar esos valores como duración no interpretable en la auditoría, conservando el original. Son cinco en meses y uno en años de síntomas, y diez en días de espera hipotética para consultar. El ejemplo del R con `999` afecta ingresos y no permite verificar su significado en duración. |
| Duplicados exactos | Conservar las filas. Hay 12 y 4 duplicados excedentes en los extractos y 8 y 4 en las selecciones candidatas. El ordinal identifica registros, no pacientes. Evaluar sensibilidad a los duplicados en desarrollo si persiste la falta de identificador. |
| Ausencias condicionadas | Distinguir campo que no aplica, unidad o síntoma sin confirmar y pregunta aplicable sin duración válida. En Kharitode solo aplica el campo de la unidad seleccionada. En STOMP-TB la duración depende de la respuesta sobre el síntoma. Se conservan los ceros observados de STOMP-TB en su escala original. |
| Síntomas y pérdida de peso | Mantener tos, fiebre y sudoración como casillas separadas cuando el bloque está informado. Un bloque marcado ausente o rechazado deja sus casillas ausentes. Kharitode pregunta por el día de consulta y STOMP-TB admite días previos. Su pregunta de fiebre incluye escalofríos. La ventana de pérdida de peso de doce meses en STOMP-TB y las distintas mediciones de duración requieren revisión antes de armonizarse. |
| Diabetes y antecedentes | Usar diabetes declarada si el bloque está informado, con 32 valores ausentes en la selección candidata de Kharitode. Mantener diagnóstico previo de TB y tratamiento previo como conceptos distintos. La comunicación de HbA1c queda fuera por origen y temporalidad. |

Los **siete predictores candidatos** son grupo de edad, sexo femenino registrado, estado de VIH, diabetes declarada, tos, fiebre y sudoración nocturna. El conjunto se construye mediante una lista explícita. La etiqueta `xpert_positivo` se devuelve por separado. Los campos Xpert, su patrón de ausencias, las variables de selección y el ordinal de procedencia quedan fuera de los predictores.

## Recomendación y decisiones pendientes

Kharitode para desarrollo y STOMP-TB para validación externa es viable para un **prototipo académico condicionado**. Aprobar primero la población objetivo y el criterio de síntomas. La selección de Kharitode restringe el espectro clínico y puede afectar su comparación con STOMP-TB. También deben aclararse la captación de la fase COM, la temporalidad de VIH y el tratamiento del episodio índice. El muestreo de controles limita la interpretación de las proporciones observadas como prevalencia y la calibración en otras poblaciones.

Fijar predictores, reglas de faltantes y criterios de evaluación antes de consultar el desempeño externo. Si se adopta imputación, ajustarla solo en las particiones de entrenamiento de Kharitode y aplicar sus parámetros congelados a STOMP-TB. Reservar STOMP-TB para evaluación externa sin usar sus datos para ajustar características, reglas, hiperparámetros ni umbrales.

## Reproducción y trazabilidad

Ejecuta `python 01_Software/armonizar.py` desde la raíz con el entorno descrito en el [README](../../README.md). Para rastrear una transformación en memoria, usa el **MD5 del ZIP, el miembro CSV y el ordinal del registro a partir de 1, excluido el encabezado**. El ordinal se conserva al seleccionar filas. Solo se escriben el [informe de selección](../../03_Evidencias/Armonizacion/seleccion.json), el [resumen agregado](../../03_Evidencias/Armonizacion/resumen.json), el [diccionario](../../03_Evidencias/Armonizacion/diccionario-armonizado.md) y la [lista candidata](../../03_Evidencias/Armonizacion/predictores_candidatos.json).
