# Resultados agregados de la validación externa

**Tabla 6. Métricas de V1 en STOMP-TB con IC del 95 %**

| Métrica | Regresión logística V1 | Árbol de decisión V1 |
| --- | ---: | ---: |
| Accuracy | 0,535 [0,488; 0,581] | 0,592 [0,543; 0,638] |
| Sensibilidad | 0,783 [0,698; 0,858] | 0,708 [0,613; 0,792] |
| Especificidad | 0,441 [0,384; 0,498] | 0,548 [0,491; 0,605] |
| Precisión | 0,346 [0,313; 0,378] | 0,371 [0,329; 0,413] |
| F1 | 0,480 [0,435; 0,521] | 0,487 [0,433; 0,536] |
| ROC-AUC | 0,650 [0,586; 0,710] | 0,646 [0,582; 0,705] |
| PR-AUC | 0,456 [0,389; 0,522] | 0,454 [0,387; 0,521] |

**Tabla 7. Comparación entre prueba interna y validación externa de V1**

Δ = STOMP-TB menos Kharitode, en puntos porcentuales. Diferencia descriptiva.

| Modelo | Métrica | Kharitode | STOMP-TB | Δ (pp) |
| --- | --- | ---: | ---: | ---: |
| Regresión logística | Accuracy | 0,655 | 0,535 | -11,99 |
| Regresión logística | Sensibilidad | 0,664 | 0,783 | +11,87 |
| Regresión logística | Especificidad | 0,645 | 0,441 | -20,41 |
| Regresión logística | Precisión | 0,650 | 0,346 | -30,45 |
| Regresión logística | F1 | 0,657 | 0,480 | -17,75 |
| Regresión logística | ROC-AUC | 0,684 | 0,650 | -3,41 |
| Regresión logística | PR-AUC | 0,629 | 0,456 | -17,34 |
| Árbol de decisión | Accuracy | 0,662 | 0,592 | -7,02 |
| Árbol de decisión | Sensibilidad | 0,600 | 0,708 | +10,75 |
| Árbol de decisión | Especificidad | 0,723 | 0,548 | -17,54 |
| Árbol de decisión | Precisión | 0,683 | 0,371 | -31,16 |
| Árbol de decisión | F1 | 0,639 | 0,487 | -15,18 |
| Árbol de decisión | ROC-AUC | 0,689 | 0,646 | -4,31 |
| Árbol de decisión | PR-AUC | 0,626 | 0,454 | -17,23 |

**Tabla 8. Matrices de confusión a umbral 0,50**

| Modelo | Cohorte | VN | FP | FN | VP |
| --- | --- | ---: | ---: | ---: | ---: |
| Regresión logística | Kharitode | 91 | 50 | 47 | 93 |
| Regresión logística | STOMP-TB | 124 | 157 | 23 | 83 |
| Árbol de decisión | Kharitode | 102 | 39 | 56 | 84 |
| Árbol de decisión | STOMP-TB | 154 | 127 | 31 | 75 |
