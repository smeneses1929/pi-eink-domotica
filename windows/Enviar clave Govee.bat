@echo off
chcp 65001 >nul
set PYTHONUTF8=1
if not exist "%~dp0conexion.bat" (echo Primero copia conexion.example.bat como conexion.bat y pon tus datos. & pause & exit /b 1)
call "%~dp0conexion.bat"
title Enviar clave Govee
if not exist "%~dp0Clave Govee.txt" (echo CLAVE=> "%~dp0Clave Govee.txt" & start notepad "%~dp0Clave Govee.txt" & echo Pega la clave despues del signo =, guarda y vuelve a abrir este archivo. & pause & exit /b)
python "%~dp0enviar_clave_govee.py" "%~dp0Clave Govee.txt"
echo.
pause
