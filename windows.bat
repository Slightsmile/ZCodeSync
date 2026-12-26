@echo off
setlocal
set "SCRIPT=%~dp0zcode_model_refresh.py"
set "PYTHON_EXE="

rem Prefer a Python runtime copied into the portable folder.
for %%P in ("%~dp0python\python.exe" "%~dp0runtime\python.exe") do (
  if not defined PYTHON_EXE if exist "%%~P" set "PYTHON_EXE=%%~P"
)

rem Otherwise find Python already installed for this user or on PATH.
if not defined PYTHON_EXE for /f "delims=" %%X in ('where py.exe 2^>nul') do if not defined PYTHON_EXE set "PYTHON_EXE=%%X"
if not defined PYTHON_EXE for /f "delims=" %%X in ('where python.exe 2^>nul') do if not defined PYTHON_EXE set "PYTHON_EXE=%%X"
if not defined PYTHON_EXE for %%P in ("%LOCALAPPDATA%\Programs\Python\Python314\python.exe" "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" "%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe" "%LOCALAPPDATA%\Python\pythoncore-3.13-64\python.exe" "%LOCALAPPDATA%\Python\pythoncore-3.12-64\python.exe") do if not defined PYTHON_EXE if exist "%%~P" set "PYTHON_EXE=%%~P"

if defined PYTHON_EXE goto run_python

echo You are not a developer if python isn't installed in your pc
echo.
echo Python 3 is needed. Trying to install it for your Windows account with winget...
where winget.exe >nul 2>nul
if errorlevel 1 goto python_download
winget install --id Python.Python.3.14 --exact --scope user --silent --accept-package-agreements --accept-source-agreements
if errorlevel 1 goto python_download
for %%P in ("%LOCALAPPDATA%\Programs\Python\Python314\python.exe" "%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe") do if not defined PYTHON_EXE if exist "%%~P" set "PYTHON_EXE=%%~P"
if not defined PYTHON_EXE for /f "delims=" %%X in ('where python.exe 2^>nul') do if not defined PYTHON_EXE set "PYTHON_EXE=%%X"
if defined PYTHON_EXE goto run_python

:python_download
echo Automatic Python setup was unavailable. Opening the official Python downloads page.
start "" "https://www.python.org/downloads/"
echo Install Python 3, then run this file again.
pause
exit /b 1

:run_python
"%PYTHON_EXE%" -c "import sys; sys.exit(0 if sys.version_info.major == 3 else 1)" >nul 2>nul
if errorlevel 1 (
  echo The Python launcher found is not a working Python 3 installation.
  pause
  exit /b 1
)
"%PYTHON_EXE%" "%SCRIPT%"
echo.
pause
