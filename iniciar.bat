@echo off
rem Doble clic: prepara y arranca el buscador. "iniciar.bat actualizar" trae cartas nuevas.
setlocal
cd /d "%~dp0"
if not exist manage.py call :descargar
if errorlevel 1 goto fallo

where git >nul 2>nul
if not errorlevel 1 if exist .git git pull --ff-only

set PY=py -3
where py >nul 2>nul
if errorlevel 1 set PY=python
%PY% -c "import sys; sys.exit(sys.version_info < (3, 12))" >nul 2>nul
if errorlevel 1 (
  echo Falta Python 3.13. Instalalo desde https://www.python.org/downloads/ y vuelve a abrir este archivo.
  goto fallo
)

if not exist .venv\Scripts\python.exe %PY% -m venv .venv
if errorlevel 1 goto fallo
.venv\Scripts\python -m pip install -q --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto fallo

set DEBUG=1
.venv\Scripts\python manage.py migrate --verbosity 0
if errorlevel 1 goto fallo

if "%~1"=="actualizar" del .venv\cartas.ok 2>nul
if not exist .venv\cartas.ok (
  echo Descargando cartas de Scryfall. La primera vez tarda bastante, no cierres la ventana.
  .venv\Scripts\python manage.py actualizar_cartas --forzar
  if errorlevel 1 goto fallo
  echo ok> .venv\cartas.ok
)

echo.
echo La web esta en http://localhost:8000 . Para pararla, cierra esta ventana.
start "" /min cmd /c "timeout /t 4 >nul & start http://localhost:8000"
.venv\Scripts\python manage.py runserver
goto fin

:descargar
where git >nul 2>nul
if errorlevel 1 (
  echo Falta Git. Instalalo desde https://git-scm.com/download/win y vuelve a abrir este archivo.
  exit /b 1
)
if not exist buscador-comandantes git clone https://github.com/RaulGuiraoD/buscador-comandantes
if errorlevel 1 exit /b 1
cd buscador-comandantes
exit /b 0

:fallo
echo.
echo No se ha podido arrancar. Copia el texto de esta ventana y pasamelo.
:fin
pause
