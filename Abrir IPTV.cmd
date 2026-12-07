@echo off
cd /d "%~dp0"
python cinenauta.py
if errorlevel 1 pause
