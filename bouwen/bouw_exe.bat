@echo off
rem Bouwt zelf MusicCenter.exe (de versie met Python erin) in de map dist.
rem Normaal doet GitHub dit automatisch bij een release; dit is om het zelf te proberen.
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  echo Start eerst een keer Start Music Center.bat.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m pip install pyinstaller
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --windowed --name MusicCenter --paths broncode --collect-submodules talen broncode/music_center.py
if errorlevel 1 (
  echo Er ging iets mis.
  pause
  exit /b 1
)
xcopy /e /i /y hulp dist\MusicCenter\hulp >nul
copy /y LICENSE dist\MusicCenter\ >nul
copy /y NOTICE.txt dist\MusicCenter\ >nul
copy /y THIRD-PARTY-NOTICES.txt dist\MusicCenter\ >nul
copy /y LEESMIJ.txt dist\MusicCenter\ >nul
copy /y READ-ME.txt dist\MusicCenter\ >nul
echo Klaar: dist\MusicCenter\MusicCenter.exe
pause
