@echo off
setlocal
chcp 65001 >nul
title EternalTube
cd /d "%~dp0"

for %%F in (EternalTube_gui.py EternalTube_idioma.py EternalTube_en.py EternalTube_core.py EternalTube_pagina.py EternalTube_render.py EternalTube_arte.py requirements.txt) do if not exist "%%F" (
  echo.
  echo  Falta o arquivo / Missing file: %%F
  echo  %~dp0
  echo  Coloque todos os arquivos do EternalTube na mesma pasta.
  echo  Put all EternalTube files in the same folder.
  echo.
  pause
  exit /b 1
)

call :procurar
if defined PY goto :run

echo.
echo  Instalando os componentes que faltam (PySide6, Pillow, yt-dlp)...
echo  Installing missing components (PySide6, Pillow, yt-dlp)...
echo.
rem  Sem --upgrade: so instala o que falta e nunca troca a versao do PySide6 que ja
rem  existe (o --upgrade ja quebrou o PySide6 deste PC uma vez). O yt-dlp se atualiza
rem  pelo botao "Atualizar o yt-dlp" dentro do programa.
python -m pip install -r requirements.txt
if errorlevel 1 py -3 -m pip install -r requirements.txt
call :procurar
if defined PY goto :run

rem  O PySide6 esta instalado, mas nao abre (erro de DLL)?
python -m pip show PySide6 >nul 2>&1
if errorlevel 1 py -3 -m pip show PySide6 >nul 2>&1
if not errorlevel 1 (
  echo.
  echo  O PySide6 esta instalado, mas nao abre ^(erro de DLL^) ou falta o QtWebEngine.
  echo  Rode o Consertar_PySide6.bat desta pasta e depois abra de novo.
  echo  PySide6 is installed but fails to load. Run Consertar_PySide6.bat.
  echo.
  pause
  exit /b 1
)

echo.
echo  Nao consegui instalar. Confira se o Python 3 esta instalado (python.org,
echo  marcando "Add python.exe to PATH") e rode este arquivo de novo.
echo  Could not install. Make sure Python 3 is installed (python.org, with
echo  "Add python.exe to PATH" checked) and run this file again.
echo.
pause
exit /b 1

:run
where ffmpeg >nul 2>&1
if errorlevel 1 (
  if not exist "%USERPROFILE%\.eternaltube\bin\ffmpeg.exe" (
    echo.
    echo  Aviso: o FFmpeg nao foi encontrado. Sem ele o video e o audio nao sao juntados.
    echo  Instale com:  winget install Gyan.FFmpeg   e abra o EternalTube de novo.
    echo  Warning: FFmpeg not found. Install it with: winget install Gyan.FFmpeg
    echo.
  )
)
echo.
echo  Abrindo o EternalTube... / Starting EternalTube...
echo  (nao feche esta janela / do not close this window)
%PY% EternalTube_gui.py %*
if errorlevel 1 pause
exit /b

:procurar
set "PY="
python -c "from PySide6 import QtCore, QtWebEngineWidgets; import PIL, yt_dlp" >nul 2>&1
if not errorlevel 1 set "PY=python"
if defined PY exit /b 0
py -3 -c "from PySide6 import QtCore, QtWebEngineWidgets; import PIL, yt_dlp" >nul 2>&1
if not errorlevel 1 set "PY=py -3"
exit /b 0
