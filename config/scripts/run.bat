@echo off
cd /d "%~dp0\..\.."
.venv\Scripts\python legacy\src\app.py --db legacy\data\bonds.db
pause
