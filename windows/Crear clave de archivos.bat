@echo off
chcp 65001 >nul
set PYTHONUTF8=1
if not exist "%~dp0conexion.bat" (echo Primero copia conexion.example.bat como conexion.bat y pon tus datos. & pause & exit /b 1)
call "%~dp0conexion.bat"
echo Escribe la clave dos veces. Mientras escribes no se ve nada: es normal.
ssh -t -q -i "%PI_KEY%" -o IdentitiesOnly=yes -o ConnectTimeout=15 %PI_USER%@%PI_HOST% "sudo smbpasswd -a %PI_USER%"
if errorlevel 1 (echo NO quedo guardada.) else (echo LISTO. Abre \\%PI_HOST%\Archivos con el usuario %PI_USER%.)
pause
