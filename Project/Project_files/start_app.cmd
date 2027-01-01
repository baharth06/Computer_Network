@echo off
setlocal
title CampusNet NOC Launcher

echo ========================================================
echo   Campus Network Management System (CampusNet NOC)
echo ========================================================
echo.

if not exist "%~dp0backend\.venv\Scripts\python.exe" (
    echo [ERROR] Backend virtual environment not found at backend\.venv
    echo         Please follow the setup steps in README.md first.
    pause
    exit /b 1
)

if not exist "%~dp0frontend\node_modules" (
    echo [ERROR] Frontend dependencies not found at frontend\node_modules
    echo         Please run "cd frontend && npm install" first.
    pause
    exit /b 1
)

echo [1/2] Starting FastAPI Backend on http://127.0.0.1:8000 ...
start "CampusNet Backend API" /D "%~dp0backend" cmd /k ".venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"

timeout /t 2 /nobreak >nul

echo [2/2] Starting React Frontend on http://localhost:5173 ...
start "CampusNet Frontend UI" /D "%~dp0frontend" cmd /k "npm run dev"

echo.
echo Both servers are starting in separate Command Prompt windows.
echo   Frontend URL : http://localhost:5173
echo   Backend API  : http://127.0.0.1:8000/api/docs
echo.
echo   Demo Login   : admin / CampusAdmin@2027
echo   (Change this password in Settings for any shared deployment.)
echo.
echo Close the two server windows to stop the application.
pause
