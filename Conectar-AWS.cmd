@echo off
setlocal
cd /d "%~dp0"
set "CLI=%~dp0.tools\aws\Amazon\AWSCLIV2\aws.exe"
if not exist "%CLI%" set "CLI=aws.exe"
set "AWS_DEFAULT_REGION=us-east-1"
set "AWS_PAGER="
echo Inicia sesion en AWS en tu navegador. No compartas claves ni codigos.
"%CLI%" login --profile factory --region us-east-1
if errorlevel 1 goto error
"%CLI%" sts get-caller-identity --profile factory --region us-east-1 --query Account --output text >nul
if errorlevel 1 goto error
echo AWS LISTO. Ya puedes cerrar esta ventana.
pause
exit /b 0
:error
echo No se pudo confirmar el acceso. Comparte solo el mensaje de error, sin codigos.
pause
exit /b 1
