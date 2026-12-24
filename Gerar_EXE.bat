@echo off
setlocal
chcp 65001 >nul
title Gerar o EternalTube.exe
cd /d "%~dp0"

rem  Uso:  Gerar_EXE.bat  -> pasta dist\EternalTube com o EternalTube.exe
rem  Usage: Gerar_EXE.bat -> folder dist\EternalTube with EternalTube.exe
rem
rem  O yt-dlp NAO vai dentro do .exe (ele precisa ser atualizado toda hora): o programa
rem  usa o yt-dlp.exe oficial em %USERPROFILE%\.eternaltube\bin (botao "Instalar o
rem  yt-dlp" na barra de baixo) ou o do PATH.

for %%F in (EternalTube_gui.py EternalTube_idioma.py EternalTube_en.py EternalTube_core.py EternalTube_pagina.py EternalTube_render.py EternalTube_arte.py requirements.txt) do if not exist "%%F" (
  echo.
  echo  Falta o arquivo / Missing file: %%F
  echo  Coloque todos os arquivos do EternalTube na mesma pasta.
  echo  Put all EternalTube files in the same folder.
  echo.
  pause
  exit /b 1
)

set "PY="
python -c "import sys" >nul 2>&1
if not errorlevel 1 set "PY=python"
if not defined PY (
  py -3 -c "import sys" >nul 2>&1
  if not errorlevel 1 set "PY=py -3"
)
if not defined PY (
  echo.
  echo  Python 3 nao encontrado. Instale em python.org marcando "Add python.exe to PATH".
  echo  Python 3 not found. Install it from python.org with "Add python.exe to PATH" checked.
  echo.
  pause
  exit /b 1
)

echo.
echo  Conferindo os componentes...
echo  Checking the components...
rem  So o PyInstaller e atualizado; o PySide6 fica na versao que ja funciona (6.12.0).
%PY% -m pip install --upgrade pyinstaller
if errorlevel 1 goto :erro
%PY% -c "from PySide6 import QtCore, QtWebEngineWidgets" >nul 2>&1
if errorlevel 1 (
  %PY% -m pip show PySide6 >nul 2>&1
  if not errorlevel 1 (
    echo.
    echo  O PySide6 esta instalado mas nao abre. Rode o Consertar_PySide6.bat antes.
    echo  PySide6 is installed but fails to load. Run Consertar_PySide6.bat first.
    echo.
    pause
    exit /b 1
  )
  %PY% -m pip install "PySide6==6.12.0"
  if errorlevel 1 goto :erro
)
%PY% -c "import PIL" >nul 2>&1
if errorlevel 1 %PY% -m pip install "Pillow>=9.5"

if not exist EternalTube.ico %PY% EternalTube_gui.py --gerar-icone

echo.
echo  Gerando o programa (pode levar alguns minutos; o navegador interno e grande)...
echo  Building the program, this may take a few minutes...
%PY% -m PyInstaller --noconfirm --clean --windowed --name EternalTube --icon EternalTube.ico --exclude-module tkinter --exclude-module pkg_resources --exclude-module yt_dlp --exclude-module yt_dlp_ejs EternalTube_gui.py
if errorlevel 1 goto :erro

echo.
echo  Autoteste do .exe (pagina, TIFF e reconhecimento de arquivos)...
echo  Self-test of the .exe...
if exist autoteste.txt del autoteste.txt
start /wait "" "dist\EternalTube\EternalTube.exe" --autoteste "%~dp0autoteste.txt"
type autoteste.txt
findstr /b /c:"AUTOTESTE OK" autoteste.txt >nul
if errorlevel 1 goto :erro

echo.
echo  Pronto! / Done!
echo  dist\EternalTube\EternalTube.exe
explorer dist\EternalTube
echo.
pause
exit /b 0

:erro
echo.
echo  Deu erro. Copie o texto acima e mande para o Claude.
echo  Something went wrong. Copy the text above.
echo.
pause
exit /b 1
