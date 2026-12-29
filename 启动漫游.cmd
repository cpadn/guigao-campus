@echo off
setlocal
chcp 65001 >nul 2>&1
cd /d "%~dp0"

if not exist "%~dp0index.html" goto missing_files
if not exist "%~dp0模型\campus.glb" if not exist "%~dp0模型\campus.glb.gz" goto missing_files

set "PS_NOOPEN="
if /i "%~1"=="--no-open" set "PS_NOOPEN=-NoOpen"
if /i "%~1"=="--ps-only" goto use_powershell
if /i "%~2"=="--ps-only" goto use_powershell

rem 1) Try Python launcher (py -3) only if it really runs
py -3 -c "import sys" >nul 2>&1
if not errorlevel 1 (
  py -3 -B -X utf8 "%~dp0server.py" %*
  goto done
)

rem 2) Try python in PATH only if it really runs (avoids Windows Store stub)
python -c "import sys" >nul 2>&1
if not errorlevel 1 (
  python -B -X utf8 "%~dp0server.py" %*
  goto done
)

:use_powershell
rem 3) Zero-dependency fallback: built-in Windows PowerShell + .NET static server
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0server.ps1" %PS_NOOPEN%
goto done

:missing_files
echo.
echo [启动失败] 未找到完整校园文件（缺少 index.html 或 模型\campus.glb）。
echo 请先右键压缩包选择【全部解压缩】，再双击解压后文件夹里的「启动漫游.cmd」！
echo 不要直接在压缩包预览窗口里双击运行。
echo.
if /i not "%~1"=="--no-open" pause
exit /b 1

:done
if errorlevel 1 (
  echo.
  echo [启动失败] 请确认已完整解压本文件夹，并允许 Windows PowerShell 运行本地服务。
  if /i not "%~1"=="--no-open" pause
  exit /b 1
)
endlocal
