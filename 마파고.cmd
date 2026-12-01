@echo off
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\mapago.ps1" -Action Start
if errorlevel 1 pause
