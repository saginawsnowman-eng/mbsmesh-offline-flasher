@echo off
rem Update the kit on Windows while you have internet. Double-click it.
title Update the MBSmesh offline flasher
cd /d "%~dp0"
rem One line on purpose: Windows reads this file as it runs, and the update may replace it.
if exist "tools\update.ps1" (powershell -NoLogo -NoProfile -ExecutionPolicy Bypass -File "tools\update.ps1" & pause & exit /b) else (echo   Extract the whole folder first. & pause & exit /b 1)
