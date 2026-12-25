@echo off
setlocal
set "SCRIPT=%~dp0zcode_model_refresh.py"
set "PYTHON_EXE="

for /f "delims=" %%X in ('where py.exe 2^>nul') do (
  if not defined PYTHON_EXE set "PYTHON_EXE=%%X"
)

if not defined PYTHON_EXE (
  for /f "delims=" %%X in ('where python.exe 2^>nul') do (
    if not defined PYTHON_EXE set "PYTHON_EXE=%%X"
  )
)

if defined PYTHON_EXE (
  if /i "%PYTHON_EXE:~-6%"=="py.exe" (
    "%PYTHON_EXE%" -3 -c "import sys; sys.exit(0 if sys.version_info.major == 3 else 1)" >nul 2>nul
  ) else (
    "%PYTHON_EXE%" -c "import sys; sys.exit(0 if sys.version_info.major == 3 else 1)" >nul 2>nul
  )
  if errorlevel 1 set "PYTHON_EXE="
)

if not defined PYTHON_EXE (
  for %%P in ("%LOCALAPPDATA%\Programs\Python\Python314\python.exe" "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" "%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe" "%LOCALAPPDATA%\Python\pythoncore-3.13-64\python.exe" "%LOCALAPPDATA%\Python\pythoncore-3.12-64\python.exe") do (
    if not defined PYTHON_EXE if exist "%%~P" set "PYTHON_EXE=%%~P"
  )
)

if not defined PYTHON_EXE (
  echo Python 3 is required. The updater uses only Python's standard library.
  echo Opening the official Python download page...
  start "" "https://www.python.org/downloads/"
  echo Install Python, then run this file again.
  pause
  exit /b 1
)

if /i "%PYTHON_EXE:~-6%"=="py.exe" (
  "%PYTHON_EXE%" -3 "%SCRIPT%"
) else (
  "%PYTHON_EXE%" "%SCRIPT%"
)
echo.
pause
