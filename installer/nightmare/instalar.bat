@echo off
rem Instalador do SOTN Online Nightmare para Windows, sem o Inno Setup (o caminho oficial no
rem Windows continua sendo o SOTN-Nightmare-setup.exe). Confere o SHA256 do pacote ao lado e roda
rem o instalador com o Python que vem no pacote. Argumentos sao repassados (ex.: --destino PASTA).
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalar.ps1" %*
set CODIGO=%ERRORLEVEL%
if not "%CODIGO%"=="0" pause
exit /b %CODIGO%
