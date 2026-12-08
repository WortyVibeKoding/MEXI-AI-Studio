@echo off
setlocal EnableExtensions
chcp 65001 >nul
title MEXI AI Studio
cd /d "%~dp0"

echo.
echo  MEXI AI STUDIO - STARTUP CHECK
echo  ========================================

if not exist "%~dp0final.py" (
  echo [ERROR] final.py was not found.
  echo Extract the complete ZIP archive before starting MEXI AI.
  goto :fail
)
if not exist "%~dp0pc_operator.py" (
  echo [ERROR] pc_operator.py is missing. Re-download the complete release ZIP.
  goto :fail
)

set "PYTHON_CMD="
where py >nul 2>nul
if not errorlevel 1 (
  py -3 -c "import sys, tkinter; assert sys.version_info >= (3,10), 'Python 3.10 or newer required'; print(sys.executable)" > "%TEMP%\mexi_python_check.txt" 2>&1
  if not errorlevel 1 set "PYTHON_CMD=py -3"
)
if not defined PYTHON_CMD (
  where python >nul 2>nul
  if not errorlevel 1 (
    python -c "import sys, tkinter; assert sys.version_info >= (3,10), 'Python 3.10 or newer required'; print(sys.executable)" > "%TEMP%\mexi_python_check.txt" 2>&1
    if not errorlevel 1 set "PYTHON_CMD=python"
  )
)
if not defined PYTHON_CMD (
  echo [ERROR] Python 3.10+ with Tkinter was not found.
  echo Install Python from https://www.python.org/downloads/
  if exist "%TEMP%\mexi_python_check.txt" type "%TEMP%\mexi_python_check.txt"
  goto :fail
)

echo [OK] Python and Tkinter detected.
echo [INFO] Optional desktop control dependencies:
%PYTHON_CMD% -c "import pyautogui, PIL, pyperclip" >nul 2>nul
if errorlevel 1 (
  echo [INFO] Mouse, keyboard and screenshot require optional packages.
  echo [INFO] Install with: %PYTHON_CMD% -m pip install pyautogui pillow pyperclip
) else (
  echo [OK] Desktop automation dependencies detected.
)

echo [INFO] Starting MEXI AI Studio...
%PYTHON_CMD% "%~dp0final.py"
set "APP_EXIT=%ERRORLEVEL%"
if not "%APP_EXIT%"=="0" (
  echo.
  echo [ERROR] MEXI AI stopped with exit code %APP_EXIT%.
  echo Check Python, Tkinter, and the Ollama server.
  goto :fail
)
exit /b 0

:fail
echo.
echo Startup diagnostics finished. Press any key to close.
pause >nul
exit /b 1
