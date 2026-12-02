@echo off
setlocal
cd /d "%~dp0"
set "PY="
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
if not errorlevel 1 set "PY=py -3"
if not defined PY (
  python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
  if not errorlevel 1 set "PY=python"
)
if not defined PY (
  echo.
  echo  AYROS icin Python 3.11 veya uzeri bulunamadi.
  echo  https://www.python.org/downloads/ adresinden Python kurun.
  echo  Kurulumda "Add python.exe to PATH" kutusunu isaretleyin, sonra bu dosyayi tekrar acin.
  echo.
  pause
  exit /b 1
)
echo  AYROS MMY arayuzu baslatiliyor... Kapatmak icin bu pencerede Ctrl+C.
%PY% -m ayros.arayuz %*
if errorlevel 1 pause
