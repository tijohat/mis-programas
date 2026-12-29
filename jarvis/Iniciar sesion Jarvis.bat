@echo off
rem Inicia sesion en Claude Code una sola vez para que Jarvis pueda responder.
for /f "delims=" %%i in ('dir /b /s /o-d "%LOCALAPPDATA%\Claude-Data\claude.exe" 2^>nul') do (set CL=%%i & goto :ok)
echo No encontre claude.exe. Abre la app de Claude y vuelve a intentar.
pause
exit /b
:ok
echo Se abrira Claude Code. Escribe /login, entra con tu cuenta y luego escribe /exit.
cd /d "%~dp0..\.."
"%CL:~0,-1%"
