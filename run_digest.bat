@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" run_digest.py %*
) else (
  python run_digest.py %*
  if errorlevel 9009 (
    echo 未找到 python。请先双击运行 setup.ps1，或安装 Python 并加入 PATH。
    exit /b 9009
  )
)
exit /b %ERRORLEVEL%
