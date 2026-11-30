@echo off
chcp 65001 > nul
title Mini-Game Hub

cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (
    echo [Mini-Game Hub] 가상환경^(.venv^)으로 실행합니다...
    ".venv\Scripts\python.exe" -m streamlit run main.py
) else (
    echo [Mini-Game Hub] 시스템 Python으로 실행합니다...
    python -m streamlit run main.py
)

if %errorlevel% neq 0 (
    echo.
    echo 실행 중 오류가 발생했습니다. Python 및 streamlit 설치 상태를 확인해주세요.
    pause
)
