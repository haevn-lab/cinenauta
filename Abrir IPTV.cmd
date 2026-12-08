@echo off
cd /d "%~dp0"
if exist "%~dp0Cinenauta.exe" (
    start "" "%~dp0Cinenauta.exe"
) else if exist "%~dp0.venv\Scripts\pythonw.exe" (
    start "" "%~dp0.venv\Scripts\pythonw.exe" "%~dp0cinenauta.py"
) else (
    where pythonw.exe >nul 2>nul
    if errorlevel 1 (
        start "" pyw.exe -3 "%~dp0cinenauta.py"
    ) else (
        start "" pythonw.exe "%~dp0cinenauta.py"
    )
)
