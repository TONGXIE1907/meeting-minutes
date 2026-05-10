@echo off
chcp 65001 >nul
cd /d "F:\会议纪要\Meeting_Minutes"

:: 使用已安装所有依赖的 Python
set PYTHON=D:\python\python.exe
if not exist "%PYTHON%" set PYTHON=python

echo ========================================
echo    📋 会议纪要生成器
echo ========================================
echo.
echo 正在检查依赖...
"%PYTHON%" -c "import fastapi, uvicorn, jinja2, whisper, engine, text_extractor, whisper_worker, prompt_template" 2>nul
if %errorlevel% neq 0 (
    echo 依赖未安装，正在安装...
    "%PYTHON%" -m pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo 安装失败，请手动运行: D:\python\python.exe -m pip install -r requirements.txt
        pause
        exit /b 1
    )
)

echo 正在启动服务器...
start "" "D:\python\python.exe" "F:\会议纪要\Meeting_Minutes\app.py"

:: 等待服务器启动
echo 等待服务器就绪...
:wait
timeout /t 1 /nobreak >nul
curl -s http://localhost:8080 >nul 2>nul
if %errorlevel% neq 0 goto wait

echo 服务器已启动，正在打开浏览器...
start http://localhost:8080

echo.
echo 按任意键关闭服务器...
pause >nul
taskkill /f /im python.exe /fi "WINDOWTITLE eq *app.py*" 2>nul
