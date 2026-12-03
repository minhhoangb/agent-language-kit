@echo off
setlocal
cd /d "%~dp0"
set "trackerPython=%USERPROFILE%\AppData\Local\Python\pythoncore-3.14-64\python.exe"
if exist "%trackerPython%" goto run_python
set "trackerPython=%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe"
if exist "%trackerPython%" goto run_python
py -3 --version >nul 2>&1
if errorlevel 1 goto fallback_python
py -3 "%~dp0tracker.py" %*
exit /b %errorlevel%

:fallback_python
set "trackerPython=python"
:run_python
"%trackerPython%" "%~dp0tracker.py" %*
exit /b %errorlevel%
