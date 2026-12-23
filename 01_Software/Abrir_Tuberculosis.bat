@echo off
setlocal
cd /d "%~dp0"

rem Primero .venv en la carpeta principal. Despues .venv-local, de instalaciones anteriores.
set "PYTHON=%~dp0..\.venv\Scripts\python.exe"
if not exist "%PYTHON%" set "PYTHON=%~dp0.venv-local\Scripts\python.exe"

if not exist "%PYTHON%" (
    echo No se encontro un entorno virtual para la aplicacion.
    echo.
    echo Abre PowerShell en la carpeta principal del proyecto y ejecuta:
    echo   python -m venv .venv
    echo   .\.venv\Scripts\python.exe -m pip install -r .\01_Software\requirements-app.txt
    echo.
    echo Despues, vuelve a abrir este archivo.
    pause
    exit /b 1
)

"%PYTHON%" -m streamlit run app.py --server.address 127.0.0.1 --server.port 8502 --server.headless false
if errorlevel 1 (
    echo.
    echo La aplicacion no pudo iniciarse. Revisa el mensaje anterior.
)
pause
