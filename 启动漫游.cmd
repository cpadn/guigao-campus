@echo off
setlocal
cd /d "%~dp0"
where py.exe >nul 2>&1
if errorlevel 1 goto python
py -3 -B -X utf8 "%~dp0server.py" %*
goto done
:python
python -B -X utf8 "%~dp0server.py" %*
:done
if errorlevel 1 (
  echo Please check Python 3 and the campus files in this folder.
  if /i not "%~1"=="--no-open" pause
  exit /b 1
)
endlocal
