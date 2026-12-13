@echo off
setlocal
cd /d "%~dp0"

echo ============================================
echo GenshinRichPresence - compilacion para Windows
echo ============================================
echo.

where py >nul 2>nul
if errorlevel 1 goto no_python

set "PYVER="
py -3.13 --version >nul 2>nul
if not errorlevel 1 goto use_313

py -3.12 --version >nul 2>nul
if not errorlevel 1 goto use_312

goto no_supported_python

:use_313
set "PYVER=3.13"
goto setup

:use_312
set "PYVER=3.12"
goto setup

:setup
echo Usando Python %PYVER%
if exist ".venv" goto activate
py -%PYVER% -m venv .venv
if errorlevel 1 goto build_error

:activate
call ".venv\Scripts\activate.bat"
if errorlevel 1 goto build_error

python -m pip install --upgrade pip
if errorlevel 1 goto build_error

python -m pip install -r requirements-runtime.txt
if errorlevel 1 goto build_error

python -m pip install pyinstaller
if errorlevel 1 goto build_error

python -m PyInstaller --noconfirm --clean GenshinRichPresence.spec
if errorlevel 1 goto build_error

echo.
echo COMPILACION COMPLETADA.
echo Ejecutable: dist\GenshinRichPresence\GenshinRichPresence.exe
echo Todos los archivos necesarios quedan junto al EXE en esa misma carpeta.
echo Puedes mover esa carpeta completa a cualquier ubicacion.
echo.
pause
exit /b 0

:no_python
echo ERROR: No se encontro el lanzador de Python (py).
echo Instala Python 3.12 o 3.13 de 64 bits.
goto finish_error

:no_supported_python
echo ERROR: No se encontro Python 3.12 ni 3.13.
echo Instala una de esas versiones de 64 bits y vuelve a ejecutar.
goto finish_error

:build_error
echo.
echo ERROR: fallo la instalacion o compilacion. Revisa los mensajes anteriores.
goto finish_error

:finish_error
echo.
pause
exit /b 1
