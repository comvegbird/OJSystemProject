@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0backend"

echo ==========================================
echo   OJ Teaching Platform - Start
echo ==========================================
echo.

if not exist ".venv\Scripts\python.exe" goto INSTALL
goto SEED

:INSTALL
echo [1/3] First run: creating venv and installing dependencies.
echo       Uses Tsinghua mirror. Takes 1-3 minutes.
python -m venv .venv
".venv\Scripts\python.exe" -m pip install -q -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt
if errorlevel 1 goto FAIL
goto SEED

:SEED
if exist "oj.db" goto RUN
echo [2/3] Seeding database.
".venv\Scripts\python.exe" -m app.seed --reset
goto RUN

:RUN
echo [3/3] Starting server and judge.
echo.
start "OJ Server" cmd /k ".venv\Scripts\python.exe -m uvicorn app.main:app --port 8000"
timeout /t 4 >nul
start "OJ Judge" cmd /k ".venv\Scripts\python.exe scripts\mock_judge.py"
timeout /t 2 >nul
start "" http://127.0.0.1:8000/ui/
echo.
echo Ready. Browser should open at http://127.0.0.1:8000/ui/
echo   "OJ Server" window = API + web page
echo   "OJ Judge"  window = judge service
echo   Close both windows to stop.
echo.
timeout /t 6 >nul
exit /b 0

:FAIL
echo.
echo [ERROR] Dependency install failed. Check network and run again.
pause
exit /b 1
