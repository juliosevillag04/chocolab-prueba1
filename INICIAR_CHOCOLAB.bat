@echo off
setlocal
cd /d "%~dp0"
title ChocoLab - Laboratorio Matemático
where py >nul 2>nul
if errorlevel 1 (
    set "EDO_PY=python"
) else (
    set "EDO_PY=py -3"
)
%EDO_PY% -c "import flask, numpy, sympy, plotly" >nul 2>nul
if errorlevel 1 (
    %EDO_PY% -m pip install -r requirements.txt
    if errorlevel 1 (
        pause
        exit /b 1
    )
)
%EDO_PY% edo_app.py
if errorlevel 1 pause
endlocal
