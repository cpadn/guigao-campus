@echo off
setlocal
cd /d "%~dp0"
for /d %%D in (*) do if exist "%%D\wrangler.json" cd /d "%%D"
where node.exe >nul 2>&1
if errorlevel 1 goto missing
if exist "node_modules\wrangler\bin\wrangler.js" (
 node.exe "node_modules\wrangler\bin\wrangler.js" dev --local --ip 127.0.0.1 --port 18894 --config wrangler.json
 goto done
)
where wrangler.cmd >nul 2>&1
if not errorlevel 1 (
 call wrangler.cmd dev --local --ip 127.0.0.1 --port 18894 --config wrangler.json
 goto done
)
:missing
echo Local multiplayer development needs Node.js and Wrangler.
echo See the usage instructions. Online play: https://guigao.pages.dev/
pause
exit /b 1
:done
if errorlevel 1 pause
endlocal
