@echo off
setlocal
cd /d "%~dp0"
set "MODE=--onefile"
set "DEST=dist_single"
set "OUTPUT=dist_single\PDF_Auto_Input.exe"
if /I "%~1"=="--onedir" (
    set "MODE=--onedir"
    set "DEST=dist_onedir"
    set "OUTPUT=dist_onedir\PDF_Auto_Input\PDF_Auto_Input.exe"
)
if not exist ".venv-win\Scripts\python.exe" (
    if exist "dist\python\python.exe" (
        "dist\python\python.exe" -m venv ".venv-win"
    ) else (
        py -3.12-64 -m venv ".venv-win"
    )
)
if not exist ".venv-win\Scripts\python.exe" goto fail
set "PY=.venv-win\Scripts\python.exe"
"%PY%" -c "import struct,sys; assert sys.platform=='win32' and struct.calcsize('P')==8 and sys.version_info[:2]==(3,12), 'Python 3.12 Windows x64 required'"
if errorlevel 1 goto fail
"%PY%" -m pip install -r requirements-dev.txt
if errorlevel 1 goto fail
"%PY%" -m unittest discover -v
if errorlevel 1 goto fail
"%PY%" scripts\collect_licenses.py
if errorlevel 1 goto fail
"%PY%" -m PyInstaller --noconfirm --clean --windowed %MODE% --name PDF_Auto_Input --distpath "%DEST%" --workpath ".build-win" --specpath ".build-win" --collect-all pypdfium2 --collect-all pypdfium2_raw --collect-all tkinterdnd2 --add-data "%CD%\licenses;licenses" --add-data "%CD%\guide_assets;guide_assets" "%CD%\app.py"
if errorlevel 1 goto fail
if not exist "%OUTPUT%" goto fail
powershell -NoProfile -Command "$p=Start-Process -FilePath (Resolve-Path '%OUTPUT%') -ArgumentList '--smoke-test' -PassThru; if (-not $p.WaitForExit(30000)) { $p.Kill(); throw 'Startup smoke test timed out' }; if ($p.ExitCode -ne 0) { throw ('Startup failed: '+$p.ExitCode) }"
if errorlevel 1 goto fail
echo.
echo Build and startup smoke test completed:
echo %CD%\%OUTPUT%
echo For real SendInput / Excel / Sage testing, see docs\WINDOWS_TEST.md.
pause
exit /b 0
:fail
echo Build or test failed. Check the messages above.
pause
exit /b 1
