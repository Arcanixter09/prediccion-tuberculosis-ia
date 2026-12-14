# Tamizaje de tuberculosis con radiografía y pruebas sanguíneas

La comparación de algoritmos con los mismos nueve predictores de Kharitode produjo ROC-AUC medias de 0,824 con regresión logística, 0,830 con interacciones, 0,823 con bosque aleatorio y 0,826 con boosting. Se usaron los mismos pliegues anidados de desarrollo. La ganancia de 0,0065 de la mejor variante es exploratoria. [Resultados por pliegue](../../03_Evidencias/Exploracion_Clinica/algoritmos.json)

## Datos nuevos y protocolo

El depósito de Crowder et al. contiene 1392 participantes de India, Filipinas, Sudáfrica, Uganda y Vietnam con resultados válidos de las pruebas de tamizaje y la referencia microbiológica. El paquete tabular y su diccionario están en `01_Software/datos/originales/heidata-kgvq4t/` bajo CC BY 4.0. La referencia primaria fue Xpert Ultra en esputo, con 1388 resultados interpretables y 274 positivos. La referencia secundaria combinó Xpert Ultra y cultivo. [Publicación](https://doi.org/10.1093/cid/ciae549) · [Depósito](https://doi.org/10.11588/data/KGVQ4T)

En cada ronda quedó fuera un país completo. Las transformaciones ajustables, los coeficientes y los umbrales se calcularon en los otros cuatro. El umbral por ronda buscó 90 % de sensibilidad en el entrenamiento. Las variables derivadas del Xpert de esputo quedaron fuera de las entradas. Xpert TB Host Response es una prueba de sangre distinta de la referencia en esputo. El puntaje de radiografía es el valor publicado de CAD4TB v7, que el modelo usa como entrada. [Protocolo](../../03_Evidencias/Exploracion_Clinica/protocolo-heidata.md)

## Resultados con Xpert Ultra en esputo como referencia

| Entradas | ROC-AUC media por país | Sensibilidad agregada | Especificidad agregada |
| --- | ---: | ---: | ---: |
| Edad, sexo, VIH y diabetes medida | 0,654 | 85,8 % | 26,6 % |
| Puntaje CAD4TB | 0,905 | 85,8 % | 74,6 % |
| CAD4TB y proteína C reactiva | 0,918 | 87,6 % | 77,4 % |
| CAD4TB, proteína C reactiva y Xpert TB Host Response | **0,939** | **89,4 %** | **84,2 %** |

La última variante obtuvo ROC-AUC agregada de 0,934, PR-AUC agregada de 0,831 y exactitud de 85,2 %. Hubo 245 verdaderos positivos, 29 falsos negativos, 938 verdaderos negativos y 176 falsos positivos. Con la referencia microbiológica compuesta, la ROC-AUC media fue 0,928, la sensibilidad agregada 89,1 % y la especificidad agregada 79,7 %. [Evidencia completa](../../03_Evidencias/Exploracion_Clinica/heidata.json)

La sensibilidad del modelo completo varió por país. Fue 72,7 % en Filipinas y 95,7 % en Sudáfrica y Vietnam. La especificidad en Vietnam fue 68,9 %. El diseño geográfico evalúa la transferencia dentro de un estudio común. Queda pendiente una prueba en un estudio independiente y una evaluación del alcance operativo de las mediciones. Los resultados de STOMP-TB corresponden a otra cohorte, otras entradas y otra versión de Xpert. Para estimar el aporte de las nuevas mediciones, la comparación pertinente es entre las cuatro variantes de R2D2 TB en la tabla.

## Reproducción

Desde la raíz del proyecto, con el entorno de Streamlit ya instalado, usar un nombre de salida nuevo.

```powershell
$copia = Join-Path $env:TEMP ('r2d2-tb-' + [guid]::NewGuid().ToString('N') + '.json')
.\01_Software\.venv-app\Scripts\python.exe .\01_Software\evaluar_cohorte_heidata.py --salida $copia
```
