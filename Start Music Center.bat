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
rem Een snelkoppeling met het Music Center-icoontje (een .bat kan zelf geen icoon hebben).
rem Wordt een keer gemaakt; je mag ze verplaatsen of naar je bureaublad kopieren.
set "MC_DIR=%~dp0"
if exist "Music Center.lnk" goto openen
powershell -NoProfile -Command "try { $d=$env:MC_DIR; $s=(New-Object -ComObject WScript.Shell).CreateShortcut($d+'Music Center.lnk'); $s.TargetPath=$d+'Start Music Center.bat'; $s.WorkingDirectory=$d; $s.IconLocation=$d+'hulp\Music-Center.ico'; $s.WindowStyle=7; $s.Description='Music Center'; $s.Save() } catch {}" >nul 2>nul
:openen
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
