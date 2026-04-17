@echo off
setlocal
powershell -ExecutionPolicy Bypass -File "%~dp0scripts\start-once.ps1" %*
endlocal