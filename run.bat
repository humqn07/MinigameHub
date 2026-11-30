@echo off
chcp 65001 > nul
title Mini-Game Hub (Incognito)

cd /d "%~dp0"

set "TARGET_SCRIPT=%~1"
if "%TARGET_SCRIPT%"=="" set "TARGET_SCRIPT=main.py"

if exist ".venv\Scripts\python.exe" (
    echo [Mini-Game Hub] 가상환경^(.venv^) + 크롬 시크릿 모드로 %TARGET_SCRIPT% 실행 중...
    ".venv\Scripts\python.exe" -m streamlit run "%TARGET_SCRIPT%"
) else (
    echo [Mini-Game Hub] 시스템 Python + 크롬 시크릿 모드로 %TARGET_SCRIPT% 실행 중...
    python -c "import os,sys,webbrowser; p=next((x for x in [r'C:\Program Files\Google\Chrome\Application\chrome.exe',r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',os.path.expandvars(r'%%LOCALAPPDATA%%\Google\Chrome\Application\chrome.exe')] if os.path.isfile(x)),None); p and webbrowser.register('chrome-incognito',None,webbrowser.BackgroundBrowser([p,'--incognito','%%s']),preferred=True); from streamlit.web.cli import main; sys.argv=['streamlit','run',r'%TARGET_SCRIPT%']; sys.exit(main())"
)

if %errorlevel% neq 0 (
    echo.
    echo 실행 중 오류가 발생했습니다. Python 및 streamlit 설치 상태를 확인해주세요.
    pause
)
