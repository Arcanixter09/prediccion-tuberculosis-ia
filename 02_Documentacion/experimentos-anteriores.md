# Experimentos anteriores · Kharitode y STOMP-TB

> **Etapa experimental anterior.** Este documento corresponde a los experimentos con Kharitode y STOMP-TB. La versión vigente usa R2D2 TB y se describe en la [evaluación por país](Investigacion/evaluacion-r2d2-tb.md).

Estos procedimientos corresponden a V1. Para ejecutar R2D2 TB, consulta el [README](../README.md). Usa un entorno separado para V1.

[Experimento con nueve predictores](Investigacion/experimento-predictores-kharitode.md)

## Preparación del entorno de análisis en Windows

Los siguientes procedimientos corresponden al análisis de datos y la reproducción de los experimentos.

Desde la carpeta principal del proyecto, con Python 3.14 disponible en el lanzador de Windows, ejecuta lo siguiente.

```powershell
py -3.14 -m venv .venv-v1
.\.venv-v1\Scripts\python.exe -m pip install -r .\01_Software\requirements.txt
```

Los comandos de las siguientes secciones se ejecutan desde esa carpeta principal.

## Inventario y análisis exploratorio de datos

1. Descarga individualmente `Kharitodestudy.zip` y `STOMPstudy.zip` desde la sección **Files** de la ficha del repositorio de Johns Hopkins.
2. Guarda ambos archivos con sus nombres originales en `01_Software/datos/originales/`.

[Acceder al Johns Hopkins Research Data Repository](https://archive.data.jhu.edu/dataset.xhtml?persistentId=doi%3A10.7281%2FT1%2FW2AG3A)

Consulta las condiciones de acceso y uso de los datos en su fuente.

Ejecuta el inventario para verificar los MD5 publicados y listar los archivos internos sin extraerlos. El script devuelve código `1` si algún paquete falta o falla la verificación.

```powershell
.\.venv-v1\Scripts\python.exe .\01_Software\eda.py inventario
```

Ejecuta el análisis exploratorio de los dos CSV verificados.

```powershell
.\.venv-v1\Scripts\python.exe .\01_Software\eda_estudios.py
```

Se generan `kharitode.json` y `stomp-tb.json` en `03_Evidencias/EDA/`. La opción `--salida` admite una carpeta alternativa.

Para consultar las opciones del perfil genérico, ejecuta lo siguiente.

```powershell
.\.venv-v1\Scripts\python.exe .\01_Software\eda.py analizar --help
```

El script de ambos estudios aplica las reglas de Xpert, ausencias y dominios descritas en la documentación.

[Consultar la ficha del conjunto de datos y el análisis exploratorio](Investigacion/dataset-y-eda.md)

## Selección y armonización de cohortes

Genera el diccionario y las evidencias agregadas en `03_Evidencias/Armonizacion/`.

```powershell
.\.venv-v1\Scripts\python.exe .\01_Software\armonizar.py
```

Usa `--salida` para indicar otra carpeta.

[Consultar la metodología de selección y armonización](Investigacion/seleccion-y-armonizacion.md)

## Evaluación interna de Kharitode

Los pipelines y resultados de esta evaluación constituyen la **V1 de los modelos**. La revisión de predictores documenta las condiciones para una futura revisión metodológica.

- [Consultar la revisión de predictores](Investigacion/revision-predictores-clinicos.md)
- [Consultar los SHA-256 de los artefactos V1](../03_Evidencias/Revision_Clinica/fuentes-e-integridad.json)

Para reproducir V1, utiliza una carpeta de salida separada.

```powershell
$replicaV1 = Join-Path $env:TEMP ('kharitode-v1-' + [guid]::NewGuid().ToString('N'))
.\.venv-v1\Scripts\python.exe .\01_Software\entrenar_kharitode.py --evidencias (Join-Path $replicaV1 'evidencias') --modelos (Join-Path $replicaV1 'modelos')
```

El comando genera los dos pipelines Joblib y las evidencias agregadas.

[Consultar la partición, los predictores utilizados y las métricas](Investigacion/evaluacion-interna.md)

## Validación externa de V1

La evaluación de STOMP-TB quedó registrada en las evidencias del proyecto.

[Consultar el protocolo, la comparación con Kharitode y las comprobaciones de integridad](Investigacion/validacion-externa.md)

Para verificar los insumos sin volver a puntuar la cohorte, ejecuta lo siguiente con el entorno de V1 preparado.

```powershell
.\.venv-v1\Scripts\python.exe .\01_Software\validar_stomp.py --solo-verificar
```
