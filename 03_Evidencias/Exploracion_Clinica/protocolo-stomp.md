# Evaluación externa retrospectiva de la candidata clínica en STOMP-TB

Se evalúan la candidata congelada de nueve predictores y la logística V1 en los mismos 387 registros candidatos, 106 positivos y 281 negativos. Se conserva el umbral de 0,50 y se reproduce la fila V1 original. La ablación es descriptiva y la candidata permanece fija. Se aplica una sola especificación de entradas, sin ajuste, calibración ni selección con resultados de STOMP-TB.

| Entrada | Regla fijada para STOMP-TB |
| --- | --- |
| Edad, sexo y diabetes | Reglas V1. |
| Tos, fiebre y sudoración nocturna | Casillas STOMP-TB con la regla de ausencia del bloque. Fiebre incluye escalofríos y las ventanas difieren de Kharitode. |
| Pérdida de peso | `weight_loss` 0/1, desconocido en los demás casos. Ventana de 12 meses. |
| VIH | `hivcat1` 0/1 consolidado, sin fecha ni fuente por registro. |
| Duración mayor de 14 días | Máximo de las duraciones válidas en semanas de tos, fiebre/escalofríos, sudoración y pérdida de peso, solo si se declaró el síntoma correspondiente. Si una duración supera dos semanas, codificar 1. Si todas las aplicables están presentes y ninguna supera dos semanas, codificar 0. En otro caso, conservar desconocido. Kharitode recoge la duración de un síntoma consignado. |

Se reportarán métricas, matrices y diferencias pareadas de ROC-AUC y PR-AUC con intervalos del 95 % por bootstrap de 2000 réplicas, estratificado por clase y remuestreado por fila. El intervalo no incorpora sesgos de medición o dependencia entre registros. Se añadirá un desglose descriptivo por campos de Xpert con y sin prefijo `com_`, que por sí solos no verifican el mecanismo de captación. El estudio relacionado describe mediciones durante una investigación posterior a la selección comunitaria por Xpert. La prueba es retrospectiva con variables aproximadas y queda pendiente demostrar comparabilidad y disponibilidad pre-Xpert para un uso prospectivo. [Auditoría de armonización](../../02_Documentacion/Investigacion/revision-predictores-clinicos.md) · [Estudio de origen](https://doi.org/10.1371/journal.pmed.1003420) · [Estudio relacionado](https://pmc.ncbi.nlm.nih.gov/articles/PMC10947924/)
