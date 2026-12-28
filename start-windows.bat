@echo off
rem Start the offline flasher on Windows. Double-click it. It needs only Chrome or Edge.
title MBSmesh offline flasher
cd /d "%~dp0"
if not exist "tools\server.ps1" (echo. & echo   Extract the whole folder first, then run this from the new folder. & pause & exit /b 1)
powershell -NoLogo -NoProfile -ExecutionPolicy Bypass -File "tools\server.ps1" %* || (pause & exit /b 1)
