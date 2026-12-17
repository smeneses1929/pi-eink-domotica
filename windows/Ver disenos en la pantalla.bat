@echo off
chcp 65001 >nul
set PYTHONUTF8=1
if not exist "%~dp0conexion.bat" (echo Primero copia conexion.example.bat como conexion.bat y pon tus datos. & pause & exit /b 1)
call "%~dp0conexion.bat"
ssh -q -i "%PI_KEY%" -o IdentitiesOnly=yes -o ConnectTimeout=15 %PI_USER%@%PI_HOST% "sudo systemctl start demo-pantalla"
if errorlevel 1 (echo No se pudo. Revisa que la Raspberry este encendida.) else (echo LISTO. Mira la pantalla y toca para avanzar.)
pause
