@echo off
rem Double-click to serve the Idle Realm test builds to your phone (see serve_apk.ps1).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0serve_apk.ps1" %*
pause
