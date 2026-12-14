# Clasificación de registros clínicos relacionados con tuberculosis

Trabajo grupal del curso de Inteligencia Artificial de la Universidad Nacional Mayor de San Marcos (UNMSM). El prototipo académico estudia cómo dos modelos clasifican el resultado Xpert a partir de tres predictores disponibles antes del resultado microbiológico. La aplicación Streamlit V2 tiene cuatro secciones y utiliza los clasificadores congelados de V1 con fines educativos.

| Directorio | Contenido |
| --- | --- |
| `01_Software/` | Scripts de EDA, dependencias y carpeta `datos/originales/` para los ZIP de Johns Hopkins. |
| `02_Documentacion/Investigacion/` | [Ficha y EDA](02_Documentacion/Investigacion/dataset-y-eda.md) y [selección y armonización](02_Documentacion/Investigacion/seleccion-y-armonizacion.md). |
| `02_Documentacion/Laboratorios/` | Laboratorios del curso y [documentación técnica del artefacto](02_Documentacion/Laboratorios/artefacto-streamlit.md). |
| `01_Software/tb_app/` | Vistas, gráficos, servicios, inferencia V1 y acceso de solo lectura a evidencias y Joblib. |
| `03_Evidencias/EDA/` | Informes JSON agregados por estudio. |
| `03_Evidencias/Armonizacion/` | Conciliación, resumen agregado y diccionario de variables candidatas. |
| `03_Evidencias/Evaluacion_Interna/` | Métricas, tablas y figuras numeradas de Kharitode. |
| `03_Evidencias/Validacion_Externa/` | Resultados agregados de la evaluación preespecificada de V1 en STOMP-TB. |
| `01_Software/modelos/evaluacion_interna/` | Pipelines ajustados guardados con Joblib. |

## Aplicación Streamlit en Windows

Desde la raíz del proyecto, con el entorno de esta máquina ya preparado, ejecuta:

```powershell
Set-Location .\01_Software
.\.venv-app\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8502
```

Abre la aplicación local en el puerto 8502. Si la aplicación ya está activa, reutiliza esa pestaña. Puedes detener el servidor que iniciaste en tu terminal con `Ctrl+C`. [Abrir la aplicación](http://127.0.0.1:8502)

Para instalar las dependencias en otra máquina, parte de `01_Software` con **CPython 3.14 de 64 bits** disponible en el lanzador de Windows. Se verificó la versión 3.14.6.

```powershell
py -3.14 -m venv .venv-app
.\.venv-app\Scripts\python.exe -m pip install -r requirements-app.txt
.\.venv-app\Scripts\python.exe -m unittest discover -s tests -v
```

El entorno de la app fija las versiones de Streamlit, Altair, pandas, NumPy y las dependencias de los pipelines Joblib, incluido scikit-learn 1.8.0.

| Sección | Contenido |
| --- | --- |
| Inicio | Objetivo, flujo del proyecto y hallazgos de los dos modelos. |
| Datos | Procedencia, composición de las muestras y predictores. Se puede alternar entre el extracto original y la selección candidata. |
| Modelos y evaluación | Comparación de los dos modelos, matrices, curvas originales y lectura en lenguaje sencillo según la cohorte activa. |
| Simulación académica | Compara la clase Xpert que asignan los dos pipelines V1 al mismo ejemplo, con umbral de 0,50. El uso es exclusivamente educativo. |

La aplicación lee las evidencias agregadas de `03_Evidencias`. La documentación técnica describe el esquema del formulario, la carga de los modelos y las funciones implementadas. [Arquitectura y alcance](02_Documentacion/Laboratorios/artefacto-streamlit.md)

En **Modelos y evaluación → Kharitode → Experimento con más predictores** se muestra la comparación de la logística V1 con una candidata de nueve predictores en la prueba interna reservada. El experimento tiene scripts, evidencia y un pipeline propios. [Metodología, resultados y reproducción](02_Documentacion/Investigacion/experimento-predictores-kharitode.md)

El experimento de investigación en la cohorte multinacional R2D2 TB compara la señal de un puntaje de radiografía y dos mediciones sanguíneas mediante validación por país. [Datos, protocolo y resultados](02_Documentacion/Investigacion/evaluacion-r2d2-tb.md)

## Preparación en Windows

Desde la raíz, con Python 3.14 disponible en el lanzador de Windows:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\01_Software\requirements.txt
```

## Inventario y EDA

1. Descarga individualmente `Kharitodestudy.zip` y `STOMPstudy.zip` desde la sección **Files** de la ficha. Guarda ambos con sus nombres originales en `01_Software/datos/originales/`. [Johns Hopkins Research Data Repository](https://archive.data.jhu.edu/dataset.xhtml?persistentId=doi%3A10.7281%2FT1%2FW2AG3A)
2. Ejecuta el inventario. El script verifica los MD5 publicados y lista los archivos internos sin extraerlos. Devuelve código `1` si algún paquete falta o falla la verificación.

   ```powershell
   .\.venv\Scripts\python.exe .\01_Software\eda.py inventario
   ```

3. Ejecuta el EDA de los dos CSV verificados. Se generan `kharitode.json` y `stomp-tb.json` en `03_Evidencias/EDA/`. La opción `--salida` admite una carpeta alternativa.

   ```powershell
   .\.venv\Scripts\python.exe .\01_Software\eda_estudios.py
   ```

Para consultar las opciones del perfil genérico, ejecuta `python 01_Software/eda.py analizar --help`. El script de ambos estudios aplica las reglas de Xpert, ausencias y dominios descritas en el [informe](02_Documentacion/Investigacion/dataset-y-eda.md).

## Selección y armonización de cohortes

Desde la raíz, genera el diccionario y las evidencias agregadas en `03_Evidencias/Armonizacion/`:

```powershell
.\.venv\Scripts\python.exe .\01_Software\armonizar.py
```

Usa `--salida` para indicar otra carpeta. La [metodología de selección y armonización](02_Documentacion/Investigacion/seleccion-y-armonizacion.md) detalla las reglas comprobadas y las decisiones pendientes.

## Evaluación interna de Kharitode

Los pipelines y resultados de esta evaluación constituyen la **V1 de los modelos**. La revisión de predictores documenta las condiciones para una futura revisión metodológica. Para reproducir V1, usa una carpeta de salida separada. [Revisión de predictores](02_Documentacion/Investigacion/revision-predictores-clinicos.md) · [SHA-256 de los artefactos V1](03_Evidencias/Revision_Clinica/fuentes-e-integridad.json)

```powershell
$replicaV1 = Join-Path $env:TEMP ('kharitode-v1-' + [guid]::NewGuid().ToString('N'))
.\.venv\Scripts\python.exe .\01_Software\entrenar_kharitode.py --evidencias (Join-Path $replicaV1 'evidencias') --modelos (Join-Path $replicaV1 'modelos')
```

El comando genera los dos pipelines Joblib y las evidencias agregadas. Consulta el [informe de evaluación interna](02_Documentacion/Investigacion/evaluacion-interna.md) para revisar la partición, los predictores utilizados y las métricas.

## Validación externa de V1

La evaluación de STOMP-TB ya quedó registrada. El [informe de validación externa](02_Documentacion/Investigacion/validacion-externa.md) reúne el protocolo, la comparación con Kharitode y las comprobaciones de integridad. Para verificar los insumos sin volver a puntuar la cohorte, ejecuta `python 01_Software/validar_stomp.py --solo-verificar` con el entorno de V1.
