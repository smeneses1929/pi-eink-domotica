@echo off
chcp 65001 >nul
set PYTHONUTF8=1
if not exist "%~dp0conexion.bat" (echo Primero copia conexion.example.bat como conexion.bat y pon tus datos. & pause & exit /b 1)
call "%~dp0conexion.bat"
title Enviar enlaces a la Raspberry
if not exist "%~dp0Enlaces luz.txt" (python "%~dp0enviar_enlaces.py" --plantilla "%~dp0Enlaces luz.txt" & start notepad "%~dp0Enlaces luz.txt" & echo Pega los enlaces, guarda y vuelve a abrir este archivo. & pause & exit /b)
python "%~dp0enviar_enlaces.py" "%~dp0Enlaces luz.txt"
echo.
pause
