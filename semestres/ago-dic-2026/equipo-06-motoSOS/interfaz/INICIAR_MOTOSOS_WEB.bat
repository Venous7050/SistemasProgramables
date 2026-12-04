@echo off
REM PROYECTO: MotoSOS
REM MATERIA: Sistemas Programables
REM INTEGRANTES:
REM Alan Mauricio Martínez Coronado — 23240005
REM Emmanuel Alejandro García Silva — 23240007
REM Cristobal Guerrero Fernandez — 23240014
REM OBJETIVO: Ejecutar el procedimiento INICIAR MOTOSOS WEB con las rutas locales de MotoSOS.
setlocal EnableExtensions DisableDelayedExpansion
title MOTOSOS - Arranque integrado
set "BRIDGE=%~dp0..\servidor"
for %%I in ("%BRIDGE%") do set "BRIDGE=%%~fI"
set "PYTHON=%BRIDGE%\.venv\Scripts\python.exe"
if not exist "%PYTHON%" (
  echo [ERROR] Falta el entorno virtual de Servidor.
  echo Crea .venv e instala servidor\requirements.txt antes de iniciar.
  pause
  exit /b 1
)
set "ACTION=start-web"
set "NONINTERACTIVE="
set "NOBROWSER="
set "NOPAUSE="
for %%A in (%*) do (
  if /I "%%~A"=="--comprobar" set "ACTION=check-web"
  if /I "%%~A"=="--sin-pausa" set "NOPAUSE=1"
  if /I "%%~A"=="--sin-pausa" set "NONINTERACTIVE=--noninteractive"
  if /I "%%~A"=="--sin-navegador" set "NOBROWSER=--no-browser"
)
cd /d "%BRIDGE%" || exit /b 1
"%PYTHON%" -u -m servidor.arranque %ACTION% %NONINTERACTIVE% %NOBROWSER%
set "RESULT=%ERRORLEVEL%"
if not defined NOPAUSE pause
exit /b %RESULT%
