# Clasificación de registros clínicos relacionados con tuberculosis

Trabajo grupal del curso de Inteligencia Artificial de la Universidad Nacional Mayor de San Marcos (UNMSM).

El prototipo académico estudia cómo dos modelos clasifican el resultado Xpert a partir de tres predictores disponibles antes del resultado microbiológico. La aplicación Streamlit V2 tiene cuatro secciones y utiliza los clasificadores congelados de V1 con fines educativos.

El proyecto también incluye un experimento de investigación con la cohorte multinacional R2D2 TB, que compara un puntaje de radiografía y dos mediciones sanguíneas mediante validación por país.

El uso de la aplicación es exclusivamente académico.

## Informe final

- [Visualizar el informe final en PDF](02_Documentacion/Investigacion/Informe_Final_Tuberculosis.pdf)
- [Descargar el informe final en Word](02_Documentacion/Investigacion/Informe_Final_Tuberculosis.docx)

## Organización del proyecto

| Directorio | Contenido |
| --- | --- |
| `01_Software/` | Aplicación, scripts de análisis y archivos de dependencias. |
| `01_Software/datos/originales/` | Ubicación local para los ZIP originales de Johns Hopkins. Los datos originales se excluyen del repositorio. |
| `01_Software/tb_app/` | Vistas, gráficos, servicios y funciones de inferencia. |
| `01_Software/modelos/evaluacion_interna/` | Pipelines V1 ajustados y guardados con Joblib. |
| `01_Software/modelos/r2d2/` | Artefactos y manifiesto del componente R2D2 TB. |
| `02_Documentacion/Investigacion/` | Informe final, metodología y documentación de los experimentos. |
| `02_Documentacion/Laboratorios/` | Laboratorios del curso y documentación técnica de la aplicación. |
| `03_Evidencias/EDA/` | Informes JSON agregados por estudio. |
| `03_Evidencias/Armonizacion/` | Conciliación, resumen agregado y diccionario de variables candidatas. |
| `03_Evidencias/Evaluacion_Interna/` | Métricas, tablas y figuras de Kharitode. |
| `03_Evidencias/Validacion_Externa/` | Resultados agregados de la evaluación preespecificada de V1 en STOMP-TB. |

## Aplicación Streamlit en Windows

### Requisitos

- Python 3.14 de 64 bits. La aplicación se abrió en la computadora local con Python 3.14.6.
- PowerShell.
- Conexión a Internet para descargar el proyecto e instalar las dependencias.

### Descargar el proyecto

En GitHub, selecciona **Code → Download ZIP** y extrae el archivo.

También puedes clonarlo si tienes Git instalado.

```powershell
git clone https://github.com/Arcanixter09/prediccion-tuberculosis-ia.git
```

Abre una terminal en la carpeta principal del proyecto, donde se encuentra este `README.md`.

### Configuración inicial

Ejecuta los siguientes comandos uno por uno.

```powershell
Set-Location .\01_Software
py -3.14 -m venv .venv-local
.\.venv-local\Scripts\python.exe -m pip install -r requirements-app.txt
```

El entorno de la aplicación fija las versiones de Streamlit, Altair, pandas, NumPy y las dependencias de los pipelines Joblib, incluido scikit-learn 1.8.0.

El entorno virtual se crea en cada computadora a partir del archivo de dependencias.

### Iniciar la aplicación

Desde `01_Software`, ejecuta lo siguiente.

```powershell
.\.venv-local\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8502
```

Abre esta dirección en el navegador.

[http://127.0.0.1:8502](http://127.0.0.1:8502)

Mantén abierta la terminal mientras utilizas la aplicación. Para detener el servidor, pulsa `Ctrl + C`.

### Abrirla en las siguientes ocasiones

Después de completar la configuración inicial, abre la carpeta `01_Software` en el Explorador de archivos y haz doble clic en `Abrir_Tuberculosis.bat`.

El archivo utiliza el entorno `.venv-local` e inicia la aplicación en el puerto 8502. Si el navegador no abre la pestaña, entra en la dirección local indicada anteriormente.

Si el servidor ya está activo, reutiliza su pestaña.

### Comprobar la aplicación con las pruebas disponibles

Desde `01_Software`, ejecuta lo siguiente.

```powershell
.\.venv-local\Scripts\python.exe -m unittest discover -s tests -v
```

### Reparar dependencias si aparece un error de instalación

Si una dependencia presenta errores de importación, detén el servidor con `Ctrl + C` y reinstala los paquetes desde `01_Software`.

```powershell
.\.venv-local\Scripts\python.exe -m pip install --force-reinstall --no-cache-dir -r requirements-app.txt
```

Después vuelve a ejecutar el comando de inicio de la aplicación.

## Secciones de la aplicación

| Sección | Contenido |
| --- | --- |
| Inicio | Objetivo, flujo del proyecto y hallazgos de los dos modelos. |
| Datos | Procedencia, composición de las muestras y predictores. Permite alternar entre el extracto original y la selección candidata. |
| Modelos y evaluación | Comparación de los dos modelos, matrices, curvas originales y explicación según la cohorte activa. |
| Simulación académica | Comparación de la clase Xpert asignada por los dos pipelines V1 al mismo ejemplo, con umbral de 0,50. |

La aplicación lee las evidencias agregadas de `03_Evidencias`. La documentación técnica describe el esquema del formulario, la carga de los modelos y las funciones implementadas.

[Consultar la arquitectura y el alcance](02_Documentacion/Laboratorios/artefacto-streamlit.md)

## Experimentos adicionales

En **Modelos y evaluación → Kharitode → Experimento con más predictores** se muestra la comparación de la logística V1 con una candidata de nueve predictores en la prueba interna reservada.

El experimento tiene scripts, evidencia y un pipeline propios.

[Consultar la metodología, los resultados y la reproducción del experimento](02_Documentacion/Investigacion/experimento-predictores-kharitode.md)

El experimento de investigación en la cohorte multinacional R2D2 TB compara la señal de un puntaje de radiografía y dos mediciones sanguíneas mediante validación por país.

[Consultar los datos, el protocolo y los resultados de R2D2 TB](02_Documentacion/Investigacion/evaluacion-r2d2-tb.md)

## Preparación del entorno de análisis en Windows

Los siguientes procedimientos corresponden al análisis de datos y la reproducción de los experimentos.

Desde la carpeta principal del proyecto, con Python 3.14 disponible en el lanzador de Windows, ejecuta lo siguiente.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\01_Software\requirements.txt
```

Los comandos de las siguientes secciones se ejecutan desde esa carpeta principal.

## Inventario y análisis exploratorio de datos

1. Descarga individualmente `Kharitodestudy.zip` y `STOMPstudy.zip` desde la sección **Files** de la ficha del repositorio de Johns Hopkins.
2. Guarda ambos archivos con sus nombres originales en `01_Software/datos/originales/`.

[Acceder al Johns Hopkins Research Data Repository](https://archive.data.jhu.edu/dataset.xhtml?persistentId=doi%3A10.7281%2FT1%2FW2AG3A)

Consulta las condiciones de acceso y uso de los datos en su fuente.

Ejecuta el inventario para verificar los MD5 publicados y listar los archivos internos sin extraerlos. El script devuelve código `1` si algún paquete falta o falla la verificación.

```powershell
.\.venv\Scripts\python.exe .\01_Software\eda.py inventario
```

Ejecuta el análisis exploratorio de los dos CSV verificados.

```powershell
.\.venv\Scripts\python.exe .\01_Software\eda_estudios.py
```

Se generan `kharitode.json` y `stomp-tb.json` en `03_Evidencias/EDA/`. La opción `--salida` admite una carpeta alternativa.

Para consultar las opciones del perfil genérico, ejecuta lo siguiente.

```powershell
.\.venv\Scripts\python.exe .\01_Software\eda.py analizar --help
```

El script de ambos estudios aplica las reglas de Xpert, ausencias y dominios descritas en la documentación.

[Consultar la ficha del conjunto de datos y el análisis exploratorio](02_Documentacion/Investigacion/dataset-y-eda.md)

## Selección y armonización de cohortes

Genera el diccionario y las evidencias agregadas en `03_Evidencias/Armonizacion/`.

```powershell
.\.venv\Scripts\python.exe .\01_Software\armonizar.py
```

Usa `--salida` para indicar otra carpeta.

[Consultar la metodología de selección y armonización](02_Documentacion/Investigacion/seleccion-y-armonizacion.md)

## Evaluación interna de Kharitode

Los pipelines y resultados de esta evaluación constituyen la **V1 de los modelos**. La revisión de predictores documenta las condiciones para una futura revisión metodológica.

- [Consultar la revisión de predictores](02_Documentacion/Investigacion/revision-predictores-clinicos.md)
- [Consultar los SHA-256 de los artefactos V1](03_Evidencias/Revision_Clinica/fuentes-e-integridad.json)

Para reproducir V1, utiliza una carpeta de salida separada.

```powershell
$replicaV1 = Join-Path $env:TEMP ('kharitode-v1-' + [guid]::NewGuid().ToString('N'))
.\.venv\Scripts\python.exe .\01_Software\entrenar_kharitode.py --evidencias (Join-Path $replicaV1 'evidencias') --modelos (Join-Path $replicaV1 'modelos')
```

El comando genera los dos pipelines Joblib y las evidencias agregadas.

[Consultar la partición, los predictores utilizados y las métricas](02_Documentacion/Investigacion/evaluacion-interna.md)

## Validación externa de V1

La evaluación de STOMP-TB quedó registrada en las evidencias del proyecto.

[Consultar el protocolo, la comparación con Kharitode y las comprobaciones de integridad](02_Documentacion/Investigacion/validacion-externa.md)

Para verificar los insumos sin volver a puntuar la cohorte, ejecuta lo siguiente con el entorno de V1 preparado.

```powershell
.\.venv\Scripts\python.exe .\01_Software\validar_stomp.py --solo-verificar
```