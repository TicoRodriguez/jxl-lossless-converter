@echo off
rem Build Windows exe files (no Python needed on the target PC).
rem Requires Python 3.10+ with tkinter on THIS build PC.
rem PyInstaller is installed into the user site-packages if missing.
setlocal
cd /d "%~dp0"

set "PYCMD="
where py >nul 2>nul && set "PYCMD=py -3"
if not defined PYCMD where python >nul 2>nul && set "PYCMD=python"
if not defined PYCMD (
  for /d %%D in (C:\Python3*) do (
    if exist "%%D\python.exe" set "PYCMD=%%D\python.exe"
  )
)
if not defined PYCMD (
  echo [ERROR] Python not found on this PC.
  echo Install Python 3.12+ from https://www.python.org/downloads/
  echo Check "py launcher" and "Add python.exe to PATH" in the installer,
  echo then run this file again.
  pause
  exit /b 1
)
echo Using Python: %PYCMD%
%PYCMD% --version
%PYCMD% -c "import tkinter" 2>nul
if errorlevel 1 (
  echo [ERROR] This Python has no tkinter. Reinstall Python with
  echo the "tcl/tk and IDLE" option enabled.
  pause
  exit /b 1
)

echo Installing/updating PyInstaller...
%PYCMD% -m pip install --user --upgrade pyinstaller
if errorlevel 1 (
  echo [ERROR] pip install failed.
  pause
  exit /b 1
)

echo Building GUI exe (windowed, onefile)...
%PYCMD% -m PyInstaller --noconfirm --clean --onefile --windowed --name jxl-lossless-converter jxl_lossless_converter.py
if errorlevel 1 (
  echo [ERROR] GUI exe build failed.
  pause
  exit /b 1
)

echo Building CLI exe (console, onefile)...
%PYCMD% -m PyInstaller --noconfirm --clean --onefile --console --name jxl-lossless-converter-cli jxl_lossless_converter.py
if errorlevel 1 (
  echo [ERROR] CLI exe build failed.
  pause
  exit /b 1
)

echo.
echo Done. Output:
echo   dist\jxl-lossless-converter.exe      (GUI)
echo   dist\jxl-lossless-converter-cli.exe  (CLI)
echo Copy the exe to any folder. config.json / tools / logs are
echo created beside the exe. Run the external-tools update in the
echo GUI once to fetch cjxl / 7z etc. into the tools folder.
pause
endlocal
