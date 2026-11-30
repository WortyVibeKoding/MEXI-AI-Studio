@echo off
setlocal
cd /d "%~dp0"
if not exist "%~dp0final.py" (
  echo [MEXI AI] final.py was not found next to START.bat.
  echo Extract the entire ZIP or clone the full repository first.
  pause
  exit /b 1
)
where py >nul 2>nul
if not errorlevel 1 (
  py -3 "%~dp0final.py"
) else (
  python "%~dp0final.py"
)
if errorlevel 1 (
  echo [MEXI AI] Startup failed. Check Python 3.10+ and Ollama.
  pause
)
