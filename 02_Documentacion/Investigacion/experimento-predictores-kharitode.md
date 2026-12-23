# Resultado de Xpert MTB/RIF con predictores clínicos adicionales

> **Etapa experimental anterior.** Este documento corresponde a los experimentos con Kharitode y STOMP-TB. La versión vigente usa R2D2 TB y se describe en la [evaluación por país](evaluacion-r2d2-tb.md).

**Decisión.** Conservar Kharitode para el desarrollo y la candidata congelada de nueve predictores para investigación. La mejora se observó en la prueba interna reservada y en la evaluación retrospectiva de STOMP-TB con aproximaciones de armonización. La segunda aporta evidencia de transferencia y sigue pendiente demostrar comparabilidad y disponibilidad de las entradas para uso antes de conocer Xpert. [Evidencia de la prueba interna](../../03_Evidencias/Exploracion_Clinica/prueba_interna/resultados.json) · [Evidencia externa](../../03_Evidencias/Exploracion_Clinica/stomp-retrospectivo.json)

## Qué se probó

Se mantuvo la selección de Kharitode y se compararon tres conjuntos sobre los mismos 1124 registros de desarrollo. Se usaron cinco pliegues externos de validación cruzada estratificada por clase y agrupada por coincidencia exacta de campos. Dentro de cada uno, cinco pliegues internos sirvieron para ajustar hiperparámetros. La partición original de prueba de 281 registros quedó fuera de la selección. Los campos que codifican Xpert y el resultado de referencia no fueron entradas. [Resultados agregados por pliegue](../../03_Evidencias/Exploracion_Clinica/kharitode.json)

| Conjunto | Entradas añadidas | Regresión logística, ROC-AUC media | Árbol, ROC-AUC media |
| --- | --- | ---: | ---: |
| 3 predictores | Grupo de edad, sexo registrado y diabetes declarada | 0,619 | 0,610 |
| 7 predictores | Tos, fiebre, sudoración nocturna y pérdida de peso | 0,798 | 0,784 |
| 9 predictores | VIH declarado y duración del síntoma consignado mayor de 14 días | 0,824 | 0,803 |

En Kharitode, las cuatro casillas describen síntomas referidos para el día de la consulta. Se conservan los desconocidos como categoría propia. Para duración se usa el campo correspondiente a la unidad registrada, con umbrales de más de 14 días, más de 2 semanas, o al menos una unidad para meses y años enteros. Códigos sin interpretación y valores ausentes permanecen desconocidos. La documentación del proyecto describe qué se sabe del momento de captura de cada predictor. [Revisión de predictores](revision-predictores-clinicos.md)

## Qué pasó en la prueba interna

Se eligió la regresión logística de nueve predictores con base en la validación cruzada. Se congeló la configuración y se comparó con el Joblib original de la logística V1 en los mismos 281 registros (140 positivos y 141 negativos). Se reprodujo la fila V1 publicada, incluido cada conteo de la matriz. El umbral de clasificación usado para ambos fue 0,50. [Protocolo de prueba](../../03_Evidencias/Exploracion_Clinica/protocolo-prueba-interna.md)

| Resultado | V1, 3 predictores | Candidata, 9 predictores |
| --- | ---: | ---: |
| ROC-AUC | 0,684 | 0,830 |
| PR-AUC | 0,629 | 0,818 |
| Exactitud | 65,5 % | 76,5 % |
| Sensibilidad | 66,4 % | 72,1 % |
| Especificidad | 64,5 % | 80,9 % |
| F1 | 0,657 | 0,754 |
| Verdaderos negativos | 91 | 114 |
| Falsos positivos | 50 | 27 |
| Falsos negativos | 47 | 39 |
| Verdaderos positivos | 93 | 101 |

Los síntomas muestran el mayor incremento en la comparación exploratoria. El conjunto ampliado todavía omitió 39 de 140 positivos en la prueba interna. Kharitode es una muestra retrospectiva de personas sintomáticas y el protocolo original compara casos con controles seleccionados. Los datos no permiten comprobar por completo la secuencia de captación por registro ni agrupar por paciente o establecimiento. Las métricas son de investigación y no establecen utilidad clínica. [Reconstrucción de la cohorte](seleccion-y-armonizacion.md)

## Qué aporta cada predictor

Se repitió la validación cruzada anidada en los 1124 registros de desarrollo, con los mismos pliegues para cada comparación y reajuste de `C` dentro de cada pliegue. Se quitó un predictor por vez. La prueba de 281 registros y STOMP-TB quedaron fuera de esta comparación. [Ablación y diferencias pareadas por pliegue](../../03_Evidencias/Exploracion_Clinica/ablacion.json)

| Predictor omitido | ROC-AUC media | Cambio respecto a los nueve |
| --- | ---: | ---: |
| Ninguno | 0,82364 | — |
| Pérdida de peso | 0,78373 | −0,03990 |
| Duración del síntoma | 0,81036 | −0,01327 |
| VIH declarado | 0,81350 | −0,01014 |
| Sudoración nocturna | 0,81429 | −0,00935 |
| Tos | 0,82147 | −0,00216 |
| Sexo registrado | 0,82200 | −0,00163 |
| Grupo de edad | 0,82260 | −0,00103 |
| Diabetes declarada | 0,82371 | +0,00007 |
| Fiebre | 0,82398 | +0,00034 |

Los descensos al quitar pérdida de peso, duración y sudoración ocurrieron en los cinco pliegues. Quitar VIH bajó el resultado en cuatro. El efecto de cada variable depende de las demás entradas y de esta muestra. Los cambios cercanos a cero no establecen equivalencia y no se acumulan para justificar eliminar varias variables a la vez.

## Evaluación externa retrospectiva en STOMP-TB

Se puntuaron los mismos 387 registros (106 Xpert positivos y 281 negativos) con ambos pipelines congelados y umbral 0,50. Se verificaron las huellas y se reprodujo la fila externa publicada de V1. No se ajustó ningún parámetro con los resultados externos. [Protocolo y mapeo](../../03_Evidencias/Exploracion_Clinica/protocolo-stomp.md) · [Resultados completos](../../03_Evidencias/Exploracion_Clinica/stomp-retrospectivo.json)

| Resultado | V1, 3 predictores | Candidata, 9 predictores |
| --- | ---: | ---: |
| ROC-AUC | 0,650 | 0,777 |
| PR-AUC | 0,456 | 0,561 |
| Exactitud | 53,5 % | 68,5 % |
| Sensibilidad | 78,3 % | 77,4 % |
| Especificidad | 44,1 % | 65,1 % |
| Precisión positiva | 34,6 % | 45,6 % |
| F1 | 0,480 | 0,573 |
| Verdaderos negativos | 124 | 183 |
| Falsos positivos | 157 | 98 |
| Falsos negativos | 23 | 24 |
| Verdaderos positivos | 83 | 82 |

La mejora pareada de ROC-AUC fue **+0,127** (IC 95 % [0,063, 0,191]) y la de PR-AUC **+0,105** (IC 95 % [0,012, 0,206]). La candidata redujo los falsos positivos en 59 con un falso negativo adicional. La ROC-AUC de la candidata fue 0,805 en 282 registros con campos de Xpert sin `com_` y 0,719 en 105 con `com_`. Son desgloses descriptivos por columnas de origen de la etiqueta. El antecedente de pérdida de peso, que produjo la mayor caída en la ablación, tiene una ventana de 12 meses en STOMP-TB. Fiebre incluye escalofríos y el VIH no tiene fecha ni fuente verificadas por fila. Estas diferencias limitan la interpretación del cambio y el resultado requiere comprobación prospectiva o una cohorte independiente con medición comparable. [Auditoría de comparabilidad](revision-predictores-clinicos.md)

## Reproducción

Desde la raíz, con el entorno de la app preparado, elegir rutas nuevas de salida. Los scripts guardan resultados agregados y un pipeline experimental en una carpeta separada. El dashboard muestra la comparación bajo **Modelos y evaluación → Kharitode → Experimento con más predictores**. La simulación sigue consumiendo los pipelines V1.

```powershell
$replica = Join-Path $env:TEMP ('kharitode-clinica-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory $replica | Out-Null
.\01_Software\.venv-app\Scripts\python.exe .\01_Software\evaluar_predictores_kharitode.py --salida (Join-Path $replica 'desarrollo.json')
.\01_Software\.venv-app\Scripts\python.exe .\01_Software\confirmar_candidata_kharitode.py --salida (Join-Path $replica 'prueba')
.\01_Software\.venv-app\Scripts\python.exe .\01_Software\ablacion_kharitode.py --salida (Join-Path $replica 'ablacion.json')
.\01_Software\.venv-app\Scripts\python.exe .\01_Software\evaluar_candidata_stomp.py --salida (Join-Path $replica 'stomp-retrospectivo.json')
```
