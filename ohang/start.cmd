@echo off
chcp 65001 >nul
cd /d "%~dp0"
where node >nul 2>nul || (echo Node.js kerak: https://nodejs.org & pause & exit /b 1)
if not exist node_modules\mpg123-decoder call npm install --no-audit --no-fund || (pause & exit /b 1)
node setup.mjs || (pause & exit /b 1)
node server.mjs --open
pause
