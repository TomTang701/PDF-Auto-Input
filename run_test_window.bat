@echo off
cd /d "%~dp0"
if exist "dist\python\pythonw.exe" (
    start "" "dist\python\pythonw.exe" "tests\key_test_window.py"
) else (
    py -3.12 "tests\key_test_window.py"
)
