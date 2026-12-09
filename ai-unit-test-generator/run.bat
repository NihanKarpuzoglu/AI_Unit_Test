@echo off
rem ------------------------------------------------------------------
rem File:    run.bat
rem Project: AI Unit Test Generator
rem Purpose: Start the desktop application on Windows (double-click).
rem          The first start creates a Python environment in
rem          %LOCALAPPDATA%\AIUnitTestGenerator\venv and installs the
rem          packages; later starts reinstall only if requirements.txt
rem          changed. Needs Python 3.10+, a GCC toolchain (g++, gcc,
rem          gcov on PATH, e.g. MSYS2 ucrt64) and Edge WebView2 (part of
rem          Windows 11). Works from a \\wsl.localhost\... folder too.
rem          Extra arguments go to run.py, e.g.  run.bat --debug
rem ------------------------------------------------------------------
setlocal
set "APPDIR=%~dp0"
set "DATA=%LOCALAPPDATA%\AIUnitTestGenerator"
set "VENV=%DATA%\venv"
rem cmd cannot use a UNC folder as current directory; work from DATA.
if not exist "%DATA%" mkdir "%DATA%"
cd /d "%DATA%"

if not exist "%VENV%\Scripts\pythonw.exe" (
  echo First start: creating the Python environment in %VENV% ...
  where py >nul 2>nul && (py -3 -m venv "%VENV%") || (python -m venv "%VENV%")
  if not exist "%VENV%\Scripts\pythonw.exe" (
    echo Could not create the environment. Install Python 3.10 or newer from https://www.python.org
    pause & exit /b 1
  )
)

fc /b "%APPDIR%requirements.txt" "%VENV%\installed-requirements.txt" >nul 2>nul
if errorlevel 1 (
  echo Installing the Python packages ...
  "%VENV%\Scripts\python.exe" -m pip install --quiet --upgrade pip
  "%VENV%\Scripts\python.exe" -m pip install --quiet -r "%APPDIR%requirements.txt"
  if errorlevel 1 ( echo Installing the packages failed. & pause & exit /b 1 )
  copy /y "%APPDIR%requirements.txt" "%VENV%\installed-requirements.txt" >nul
)

rem pythonw: no console window. Start-up errors are shown in a message box.
start "" "%VENV%\Scripts\pythonw.exe" "%APPDIR%run.py" %*
endlocal
