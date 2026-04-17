@echo off
setlocal
powershell -ExecutionPolicy Bypass -File "%~dp0scripts\run-all.ps1" %*
endlocal