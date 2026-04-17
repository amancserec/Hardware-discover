@echo off
setlocal
powershell -ExecutionPolicy Bypass -File "%~dp0scripts\automaton-main.ps1" %*
endlocal