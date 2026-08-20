@echo off
chcp 65001 >nul
title 报告分析 - 启动器
cd /d %~dp0

echo ================================================
echo   报告分析 启动器
echo   首次使用请先完成: ① 安装依赖 ② 配置 API Key
echo ================================================

REM ---------- 1. 检查 Python ----------
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到 Python，请先安装 Python 3.10+
    echo 下载地址: https://www.python.org/downloads/ （安装时勾选 Add to PATH）
    pause
    exit /b 1
)

REM ---------- 2. 检查依赖 ----------
python -c "import pandas, plotly, kaleido, fpdf, langchain, langchain_openai, langgraph, openpyxl, docx, pypdf, dotenv" >nul 2>&1
if errorlevel 1 (
    echo [提示] 依赖不完整，正在自动安装（需要几分钟）...
    python -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [错误] 依赖安装失败，请手动执行: pip install -r requirements.txt
        pause
        exit /b 1
    )
    echo [完成] 依赖安装成功
) else (
    echo [OK] 依赖完整
)

REM ---------- 3. 检查 .env ----------
if not exist .env (
    copy .env.example .env >nul
    echo [提示] 已自动创建 .env 配置文件
    echo        请用记事本打开 .env，填入你的 API Key 后重新运行本文件
    echo        （不用 AI 功能的程序可跳过此步）
    pause
)

REM ---------- 4. 菜单 ----------
:menu
echo.
echo ================================================
echo   请选择要运行的程序:
echo     1. 规则版分析    （纯计算，不用 AI）
echo     2. AI 自动分析   （AI 写深度报告 + 图表）
echo     3. AI+人工协作   （AI 分析中会问你问题）
echo     4. 项目统计报告  （给代码项目出统计报告）
echo     5. 任意文件报告  （给任意文件出专属报告）
echo     0. 退出
echo ================================================
set /p choice=请输入序号后回车:

if "%choice%"=="1" (
    python src\main.py rule
    pause
    goto menu
)
if "%choice%"=="2" (
    python src\main.py agent
    pause
    goto menu
)
if "%choice%"=="3" (
    python src\main.py interactive
    pause
    goto menu
)
if "%choice%"=="4" (
    set /p proj=请输入要统计的项目路径（直接回车统计当前项目）:
    if "%proj%"=="" (python src\main.py stats .) else (python src\main.py stats %proj%)
    pause
    goto menu
)
if "%choice%"=="5" (
    set /p filepath=请输入文件路径（直接回车跳过）:
    if not "%filepath%"=="" (python src\main.py file %filepath%)
    pause
    goto menu
)
if "%choice%"=="0" (
    exit /b 0
)
echo [提示] 输入无效，请重新选择
goto menu
