# Resultados agregados de evaluación interna

**Tabla 3. Métricas en validación cruzada y prueba interna de Kharitode**

En CV se presenta media ± DE muestral entre los cinco pliegues. Umbral 0,50.

| Modelo | Evaluación | Accuracy | Sensibilidad | Especificidad | Precisión | F1 | ROC-AUC | PR-AUC |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Regresión logística | CV base | 0.592 ± 0.046 | 0.608 ± 0.096 | 0.577 ± 0.115 | 0.592 ± 0.050 | 0.596 ± 0.056 | 0.620 ± 0.051 | 0.626 ± 0.032 |
| Regresión logística | CV ajustada | 0.579 ± 0.056 | 0.553 ± 0.093 | 0.606 ± 0.089 | 0.584 ± 0.058 | 0.565 ± 0.069 | 0.620 ± 0.057 | 0.627 ± 0.035 |
| Regresión logística | Prueba interna ajustada | 0.655 | 0.664 | 0.645 | 0.650 | 0.657 | 0.684 | 0.629 |
| Árbol de decisión | CV base | 0.609 ± 0.040 | 0.567 ± 0.075 | 0.652 ± 0.048 | 0.618 ± 0.039 | 0.590 ± 0.056 | 0.620 ± 0.041 | 0.615 ± 0.034 |
| Árbol de decisión | CV ajustada | 0.604 ± 0.036 | 0.567 ± 0.074 | 0.641 ± 0.041 | 0.611 ± 0.032 | 0.587 ± 0.053 | 0.612 ± 0.045 | 0.616 ± 0.036 |
| Árbol de decisión | Prueba interna ajustada | 0.662 | 0.600 | 0.723 | 0.683 | 0.639 | 0.689 | 0.626 |

**Tabla 4. Matrices de confusión de Kharitode**

En CV se suman las predicciones de validación de los cinco pliegues.

| Modelo | Evaluación | VN | FP | FN | VP |
| --- | --- | ---: | ---: | ---: | ---: |
| Regresión logística | CV base | 325 | 238 | 220 | 341 |
| Regresión logística | CV ajustada | 341 | 222 | 251 | 310 |
| Regresión logística | Prueba interna ajustada | 91 | 50 | 47 | 93 |
| Árbol de decisión | CV base | 367 | 196 | 243 | 318 |
| Árbol de decisión | CV ajustada | 361 | 202 | 243 | 318 |
| Árbol de decisión | Prueba interna ajustada | 102 | 39 | 56 | 84 |
