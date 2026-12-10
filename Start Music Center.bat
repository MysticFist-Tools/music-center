@echo off
rem Start Music Center. De eerste keer worden de onderdelen geinstalleerd.
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto controle

set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (where python >nul 2>nul && set "PY=python")
if not defined PY goto geenpython

echo Eerste start: een eigen Python-omgeving maken...
%PY% -m venv .venv
if errorlevel 1 goto fout

:controle
".venv\Scripts\python.exe" -c "import PySide6, tinytag, mutagen" >nul 2>nul
if not errorlevel 1 goto start
echo Onderdelen installeren, dit kan enkele minuten duren...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fout

:start
start "" ".venv\Scripts\pythonw.exe" "broncode\music_center.py"
exit /b 0

:geenpython
echo Python is niet gevonden. Installeer Python 3 via https://www.python.org/downloads/
pause
exit /b 1

:fout
echo.
echo Er ging iets mis. Maak een foto of kopie van de tekst hierboven.
pause
exit /b 1
