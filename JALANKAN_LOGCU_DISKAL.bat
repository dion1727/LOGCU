@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 goto RUN_PY
where python >nul 2>&1
if not errorlevel 1 goto RUN_PYTHON
echo Python 3.10 atau lebih baru belum ditemukan.
pause
exit /b 1
:RUN_PY
py -3 app.py
if errorlevel 1 pause
exit /b
:RUN_PYTHON
python app.py
if errorlevel 1 pause
exit /b
