@echo off
rem Instalador do Ar Midea: dois cliques neste arquivo.
rem Chama o script do PowerShell sem esbarrar no bloqueio de scripts que o Windows traz por padrao.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\instalar.ps1" %*
set RESULT=%ERRORLEVEL%
echo.
pause
exit /b %RESULT%
