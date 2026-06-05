@echo off
title Novel2Script AI
echo.
echo  ================================================
echo   Novel2Script AI - 启动中...
echo  ================================================
echo.

:: 切换到脚本所在目录
cd /d "%~dp0"

:: 检查 uv
where uv >nul 2>&1
if errorlevel 1 (
    echo [警告] 未找到 uv，尝试使用系统 Python...
    goto USE_SYSTEM_PYTHON
)

:USE_UV
if not exist ".venv311" (
    echo [1/3] 创建 Python 3.11 虚拟环境（使用 uv）...
    uv venv .venv311 --python 3.11
    echo [2/3] 安装依赖（首次运行需要几分钟，请耐心等待）...
    uv pip install -r requirements.txt --python .venv311\Scripts\python.exe
    echo      依赖安装完成！
) else (
    echo [1/3] 使用已有虚拟环境 .venv311
    echo [2/3] 跳过依赖安装（删除 .venv311 可重装）
)
echo [3/3] 启动服务...
goto START_SERVER

:USE_SYSTEM_PYTHON
if not exist ".venv311" (
    echo [1/3] 创建虚拟环境（系统 Python）...
    python -m venv .venv311
    echo [2/3] 安装依赖...
    .venv311\Scripts\pip install -r requirements.txt -q
) else (
    echo [1/3] 使用已有虚拟环境
    echo [2/3] 跳过依赖安装
)
echo [3/3] 启动服务...

:START_SERVER
echo.
echo  ▶ 首页:     http://localhost:8010
echo  ▶ API 文档: http://localhost:8010/docs
echo  ▶ 健康检查: http://localhost:8010/health
echo.
echo  按 Ctrl+C 停止服务
echo.

:: 2 秒后自动打开浏览器
start /b cmd /c "timeout /t 2 >nul && start http://localhost:8010"

:: 启动 FastAPI（--reload 开发热重载）
.venv311\Scripts\python -m uvicorn app.main:app --host 0.0.0.0 --port 8010 --reload

pause
