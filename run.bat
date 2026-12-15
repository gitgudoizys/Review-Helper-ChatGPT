@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
    py app.py
) else (
    python app.py
)
if errorlevel 1 (
    echo.
    echo Review Helper did not start. Check that Python 3 and Tkinter are installed.
    pause
)
endlocal
