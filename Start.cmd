@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Follow Local Development Setup in README.md first.
    exit /b 1
)
".venv\Scripts\python.exe" start.py %*
