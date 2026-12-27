@echo off
cd /d "%~dp0"
py -3 -m venv .venv || goto :fail
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto :fail
.venv\Scripts\python.exe -m app.db.migrate || goto :fail
.venv\Scripts\python.exe -m pytest -q || goto :fail
echo.
echo Setup complete. Now run run.bat
pause
exit /b 0
:fail
echo.
echo Setup failed. Copy the messages above and send them.
pause
exit /b 1
