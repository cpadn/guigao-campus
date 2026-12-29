@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

set "BLENDER_EXE="
where blender >nul 2>nul && set "BLENDER_EXE=blender"
if "%BLENDER_EXE%"=="" if exist "C:\Users\%USERNAME%\.local\bin\blender.cmd" set "BLENDER_EXE=C:\Users\%USERNAME%\.local\bin\blender.cmd"
if "%BLENDER_EXE%"=="" if exist "D:\贵高\2026-12-26_Blender自动化建模\02_思考过程\迁移前备份\Blender 5.2\blender.exe" set "BLENDER_EXE=D:\贵高\2026-12-26_Blender自动化建模\02_思考过程\迁移前备份\Blender 5.2\blender.exe"

if "%BLENDER_EXE%"=="" (
  echo [错误] 未找到 blender 命令，请将 Blender 加入环境变量 PATH 或修改本脚本中的 BLENDER_EXE 路径。
  pause
  exit /b 1
)

echo 正在从 campus_master.blend 导出最新漫游模型 ..\模型\campus.glb ...
call "%BLENDER_EXE%" --background "%~dp0campus_master.blend" --python "%~dp0export_campus_glb.py" -- "%~dp0..\模型\campus.glb"
if errorlevel 1 (
  echo [失败] 导出过程中发生错误，请检查上方日志。
  pause
  exit /b 1
)
echo.
echo 导出成功！可返回上级目录双击「启动漫游.cmd」预览最新全校效果。
pause
