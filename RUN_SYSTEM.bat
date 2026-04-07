@echo off
title Internal Threat Detection System
color 0A
echo.
echo ============================================================
echo    INTERNAL THREAT DETECTION SYSTEM - STARTUP
echo ============================================================
echo.
echo [1] Starting Backend Server (Python)...
echo.

cd backend
start "Backend Server" cmd /k "python standalone_app.py"

echo [2] Waiting for backend to initialize...
timeout /t 3 /nobreak >nul

echo.
echo [3] Backend server started at: http://localhost:5000
echo.
echo [4] Starting Frontend Development Server...
echo.

cd ../frontend
start "Frontend Server" cmd /k "npm install && npm start"

echo.
echo ============================================================
echo    SYSTEM STARTUP COMPLETE
echo ============================================================
echo.
echo Backend API: http://localhost:5000
echo Frontend Dashboard: http://localhost:3000 (will open automatically)
echo.
echo Press any key to open the dashboard in your browser...
pause >nul

start http://localhost:3000

echo.
echo System is running! Close this window to stop both servers.
pause
