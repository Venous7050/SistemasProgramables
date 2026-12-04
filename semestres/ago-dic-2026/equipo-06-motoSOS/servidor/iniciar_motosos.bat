@echo off
REM PROYECTO: MotoSOS
REM MATERIA: Sistemas Programables
REM INTEGRANTES:
REM Alan Mauricio Martínez Coronado — 23240005
REM Emmanuel Alejandro García Silva — 23240007
REM Cristobal Guerrero Fernandez — 23240014
REM OBJETIVO: Ejecutar el procedimiento iniciar motosos con las rutas locales de MotoSOS.
call "%~dp0INICIAR_MOTOSOS_BRIDGE.bat" %*
exit /b %ERRORLEVEL%
