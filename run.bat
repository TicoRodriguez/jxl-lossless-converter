@echo off
cd /d "%~dp0"
where pyw >nul 2>nul
if %errorlevel%==0 (
  start "" pyw -3 "%~dp0jxl_lossless_converter.py" %*
) else (
  start "" pythonw "%~dp0jxl_lossless_converter.py" %*
)
