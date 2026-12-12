# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. Zie LICENSE en NOTICE.txt.
"""Is er een nieuwere versie van Music Center, en zo ja: bijwerken.

Er wordt hooguit een keer per dag aan GitHub gevraagd wat de nieuwste release is. Er gaat niets
van jou mee behalve wat elke webpagina meestuurt (je IP-adres en 'MusicCenter/versie').

Bijwerken gebeurt alleen nadat jij in het scherm op OK hebt geklikt: het juiste zipbestand van
de GitHub-release wordt gedownload en gecontroleerd (grootte en SHA-256), veilig uitgepakt, en
een klein script vervangt de programmabestanden zodra Music Center gesloten is. De map 'data'
(database, hoezen, logboek) wordt nooit aangeraakt.
"""
import hashlib
import http.client
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from datetime import date
from pathlib import Path

from taal import tr

REPOSITORY = "MysticFist-Tools/music-center"
WEBSITE = f"https://github.com/{REPOSITORY}"
RELEASES = f"https://github.com/{REPOSITORY}/releases"
PROBLEMEN = f"https://github.com/{REPOSITORY}/issues"
API = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"


def versie_cijfers(tekst):
    """'v1.2.3' -> (1, 2, 3). Geen geldige versie -> None."""
    m = re.fullmatch(r"\s*[vV]?(\d+(?:\.\d+)*)\s*", str(tekst or ""))
    if not m:
        return None
    cijfers = [int(d) for d in m.group(1).split(".")]
    while len(cijfers) > 1 and cijfers[-1] == 0:   # 1.0 en 1.0.0 zijn dezelfde versie
        cijfers.pop()
    return tuple(cijfers)


def is_nieuwer(gevonden, huidig):
    a, b = versie_cijfers(gevonden), versie_cijfers(huidig)
    return a is not None and b is not None and a > b


# welk zipbestand bij welke soort installatie hoort
ASSET_NAMEN = {"exe": "MusicCenter_Python_Included.zip", "bat": "MusicCenter_No_Python.zip"}
PAKKET_MAP = "MusicCenter"            # de map bovenaan in beide zipbestanden
MAX_DOWNLOAD = 600_000_000            # bytes; groter vertrouwen we niet
MAX_UITGEPAKT = 1_500_000_000
MAX_BESTANDEN = 20_000
MIJDEN = ("acoustid_sleutel.txt", "fpcalc.exe")   # eigen bestanden in hulp\ blijven staan


class BijwerkFout(Exception):
    """Iets ging mis bij het bijwerken; de tekst is bedoeld voor de gebruiker."""


class Geannuleerd(BijwerkFout):
    """De gebruiker klikte op Stoppen."""


def soort_installatie():
    """'exe' = MusicCenter.exe (Python zit erin), 'bat' = losse bestanden met Start Music Center.bat."""
    return "exe" if getattr(sys, "frozen", False) else "bat"


def _kies_asset(assets, naam):
    for a in assets or []:
        if not isinstance(a, dict) or a.get("name") != naam:
            continue
        url = str(a.get("browser_download_url", ""))
        if not url.startswith(f"https://github.com/{REPOSITORY}/releases/download/"):
            continue                       # vertrouw geen vreemd adres
        digest = str(a.get("digest") or "")
        sha = digest.split(":", 1)[1].lower() if digest.lower().startswith("sha256:") else ""
        if not re.fullmatch(r"[0-9a-f]{64}", sha):
            sha = ""
        try:
            grootte = int(a.get("size") or 0)
        except (TypeError, ValueError):
            grootte = 0
        return {"naam": naam, "url": url, "grootte": grootte, "sha256": sha}
    return None


def zoek_update(huidig, soort=None, openen=urllib.request.urlopen, tijdslimiet=8):
    """None als je de nieuwste hebt. Anders {'versie', 'adres', 'soort', 'asset'}, waarbij
    'asset' het juiste downloadbestand is (of None als dat er niet bij staat).
    Bij een fout: raise (de aanroeper beslist)."""
    vraag = urllib.request.Request(API, headers={
        "User-Agent": f"MusicCenter/{huidig}", "Accept": "application/vnd.github+json"})
    with openen(vraag, timeout=tijdslimiet) as antwoord:
        gegevens = json.loads(antwoord.read(200_000).decode("utf-8"))
    tag = str(gegevens.get("tag_name", ""))
    if not is_nieuwer(tag, huidig):
        return None
    adres = str(gegevens.get("html_url", ""))
    if not adres.lower().startswith(f"https://github.com/{REPOSITORY}/".lower()):
        adres = RELEASES                      # vertrouw geen vreemd adres
    soort = soort or soort_installatie()
    return {"versie": tag.lstrip("vV"), "adres": adres, "soort": soort,
            "asset": _kies_asset(gegevens.get("assets"), ASSET_NAMEN[soort])}


def zoek_nieuwere(huidig, openen=urllib.request.urlopen, tijdslimiet=8):
    """('1.1', 'https://github.com/.../releases/tag/v1.1') als er een nieuwere is.
    (None, None) als je de nieuwste hebt. Bij een fout: raise (de aanroeper beslist)."""
    info = zoek_update(huidig, openen=openen, tijdslimiet=tijdslimiet)
    return (info["versie"], info["adres"]) if info else (None, None)


def vandaag_al_gecontroleerd(laatste, vandaag=None):
    return str(laatste or "") == (vandaag or date.today()).isoformat()


# hoe vaak er vanzelf gecontroleerd wordt: bij elke start, of na zoveel dagen
FREQUENTIES = ("start", "dag", "week", "maand")
STANDAARD_FREQUENTIE = "dag"
_DAGEN = {"dag": 1, "week": 7, "maand": 30}


def lees_frequentie(waarde):
    """De bewaarde keuze; iets onbekends geeft de standaard (1x per dag)."""
    waarde = str(waarde or "").strip().lower()
    return waarde if waarde in FREQUENTIES else STANDAARD_FREQUENTIE


def moet_controleren(aan, frequentie, laatste, vandaag=None):
    """Moet het programma nu vanzelf op een nieuwe versie controleren?
    'laatste' is de datum (jjjj-mm-dd) van de laatste geslaagde controle."""
    if not aan:
        return False
    frequentie = lees_frequentie(frequentie)
    if frequentie == "start":
        return True
    try:
        laatst = date.fromisoformat(str(laatste or ""))
    except ValueError:
        return True                      # nog nooit gecontroleerd of onleesbaar
    verschil = ((vandaag or date.today()) - laatst).days
    return verschil < 0 or verschil >= _DAGEN[frequentie]   # negatief: de klok werd verzet


# ---------------------------------------------------------------- bijwerken zelf

def is_ontwikkelmap(programmamap):
    """Een map met .git of bouwen\\ is een werkmap van de maker: daar werken we nooit automatisch bij."""
    p = Path(programmamap)
    return any((p / naam).exists() for naam in (".git", ".github", "bouwen"))


def kan_schrijven(map_):
    """Mogen we bestanden in deze map aanmaken en weer weghalen?"""
    try:
        with tempfile.NamedTemporaryFile(dir=str(map_), prefix=".mc_test_", delete=True):
            pass
        return True
    except OSError:
        return False


def _download(asset, doelbestand, voortgang, openen=urllib.request.urlopen):
    """Download het zipbestand; controleert grootte en SHA-256. voortgang(gedaan, totaal) -> False = stoppen."""
    verwacht = int(asset.get("grootte") or 0)
    if verwacht > MAX_DOWNLOAD:
        raise BijwerkFout(tr("msg_update_file_invalid"))
    vraag = urllib.request.Request(asset["url"], headers={"User-Agent": "MusicCenter-update"})
    sha = hashlib.sha256()
    gedaan = 0
    try:
        with openen(vraag, timeout=30) as antwoord, open(doelbestand, "wb") as uit:
            eind = getattr(antwoord, "geturl", lambda: asset["url"])()
            if not str(eind).lower().startswith("https://"):
                raise BijwerkFout(tr("msg_update_file_invalid"))
            totaal = verwacht or int(antwoord.headers.get("Content-Length") or 0)
            if totaal > MAX_DOWNLOAD:
                raise BijwerkFout(tr("msg_update_file_invalid"))
            if voortgang and voortgang(0, totaal) is False:
                raise Geannuleerd()
            while True:
                brok = antwoord.read(256 * 1024)
                if not brok:
                    break
                gedaan += len(brok)
                if gedaan > MAX_DOWNLOAD:
                    raise BijwerkFout(tr("msg_update_file_invalid"))
                sha.update(brok)
                uit.write(brok)
                if voortgang and voortgang(gedaan, totaal) is False:
                    raise Geannuleerd()
    except (urllib.error.URLError, http.client.HTTPException, OSError, TimeoutError) as fout:
        raise BijwerkFout(tr("msg_update_download_failed").format(fout)) from fout
    if (verwacht and gedaan != verwacht) or (asset.get("sha256") and sha.hexdigest() != asset["sha256"]):
        raise BijwerkFout(tr("msg_update_file_invalid"))


def _veilig_uitpakken(zippad, doelmap):
    """Pakt uit zonder dat iets buiten doelmap kan terechtkomen; alles moet in de map MusicCenter\\ zitten."""
    doelmap = Path(doelmap).resolve()
    totaal = 0
    try:
        with zipfile.ZipFile(zippad) as zf:
            leden = zf.infolist()
            if not leden or len(leden) > MAX_BESTANDEN:
                raise BijwerkFout(tr("msg_update_zip_bad"))
            for lid in leden:
                naam = lid.filename
                delen = naam.replace("\\", "/").split("/")
                if (naam.startswith(("/", "\\")) or ":" in naam or ".." in delen
                        or delen[0] != PAKKET_MAP or "\x00" in naam
                        or (lid.external_attr >> 16) & 0o170000 == 0o120000):   # symlink
                    raise BijwerkFout(tr("msg_update_zip_bad"))
                totaal += lid.file_size
                if totaal > MAX_UITGEPAKT:
                    raise BijwerkFout(tr("msg_update_zip_bad"))
            for lid in leden:
                doel = (doelmap / lid.filename).resolve()
                if doelmap != doel and doelmap not in doel.parents:
                    raise BijwerkFout(tr("msg_update_zip_bad"))
                if lid.is_dir():
                    doel.mkdir(parents=True, exist_ok=True)
                    continue
                doel.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(lid) as bron, open(doel, "wb") as uit:
                    shutil.copyfileobj(bron, uit)
    except zipfile.BadZipFile as fout:
        raise BijwerkFout(tr("msg_update_zip_bad")) from fout
    return doelmap / PAKKET_MAP


def _controleer_pakket(pakketmap, soort):
    verplicht = (["MusicCenter.exe"] if soort == "exe"
                 else ["broncode/music_center.py", "Start Music Center.bat"])
    verplicht += ["talen/en.json"]
    for naam in verplicht:
        if not (Path(pakketmap) / naam).is_file():
            raise BijwerkFout(tr("msg_update_incomplete").format(naam))


def voorbereiden(info, programmamap, voortgang=None, openen=urllib.request.urlopen, tijdelijk=None):
    """Alles wat kan terwijl Music Center nog draait: controleren, downloaden, uitpakken.
    Geeft (werkmap, pakketmap). Bij een probleem: BijwerkFout (of Geannuleerd); er is dan niets veranderd."""
    soort, asset = info["soort"], info.get("asset")
    if not asset:
        raise BijwerkFout(tr("msg_update_no_package").format(ASSET_NAMEN[soort]))
    if is_ontwikkelmap(programmamap):
        raise BijwerkFout(tr("msg_update_dev_folder"))
    if not kan_schrijven(programmamap):
        raise BijwerkFout(tr("msg_update_not_writable").format(programmamap))
    werkmap = Path(tempfile.mkdtemp(prefix="MusicCenter_update_", dir=tijdelijk))
    try:
        if shutil.disk_usage(werkmap).free < max(asset["grootte"] * 4, 100_000_000):
            raise BijwerkFout(tr("msg_update_no_space"))
        zippad = werkmap / asset["naam"]
        _download(asset, zippad, voortgang, openen)
        pakketmap = _veilig_uitpakken(zippad, werkmap / "uitgepakt")
        _controleer_pakket(pakketmap, soort)
        zippad.unlink()
        return werkmap, pakketmap
    except BaseException:
        shutil.rmtree(werkmap, ignore_errors=True)
        raise


# Het script draait zonder zichtbaar venster en krijgt alle paden via omgevingsvariabelen (MC_*),
# zodat accenten of vreemde tekens in een mapnaam geen probleem geven. Het script zelf is ASCII.
# Gaat er iets mis, dan verschijnt een gewoon berichtvenster (via PowerShell); de details staan
# in update.log. Er wordt nergens op een toets gewacht, zodat er nooit iets onzichtbaar blijft hangen.
SCRIPT = r'''@echo off
setlocal
set /a TELLER=0
:wacht
tasklist /FI "PID eq %MC_PID%" /NH /FO CSV 2>nul | find """%MC_PID%""" >nul
if errorlevel 1 goto gesloten
set /a TELLER+=1
if %TELLER% GEQ 90 goto te_laat
ping -n 2 127.0.0.1 >nul
goto wacht
:te_laat
echo %DATE% %TIME% Music Center did not close in time >> "%MC_LOG%"
goto einde
:gesloten
ping -n 3 127.0.0.1 >nul
echo %DATE% %TIME% update start: "%MC_SRC%" to "%MC_DEST%" >> "%MC_LOG%"
robocopy "%MC_SRC%" "%MC_DEST%" /E /XD "%MC_DEST%\data" "%MC_DEST%\.venv" /XF acoustid_sleutel.txt fpcalc.exe /R:5 /W:2 /NFL /NDL /NJH /NP >> "%MC_LOG%" 2>&1
set RC=%ERRORLEVEL%
echo %DATE% %TIME% robocopy exit code %RC% >> "%MC_LOG%"
if %RC% GEQ 8 goto mislukt
@@PIP@@
cd /d "%MC_DEST%"
@@START@@
goto einde
:mislukt
echo %DATE% %TIME% update failed >> "%MC_LOG%"
call :melding
cd /d "%MC_DEST%"
@@START@@
:einde
(goto) 2>nul & rmdir /s /q "%MC_WORK%"
:melding
powershell -NoProfile -WindowStyle Hidden -Command "Add-Type -AssemblyName PresentationFramework; [void][System.Windows.MessageBox]::Show($env:MC_TXT_FAIL, $env:MC_TXT_TITLE)"
exit /b
'''

# alleen bij de losse bestanden (bat): zijn alle onderdelen er nog, anders installeren (zoals Start Music Center.bat)
PIP_BAT = r'''"%MC_DEST%\.venv\Scripts\python.exe" -c "import PySide6, tinytag, mutagen" >nul 2>nul
if not errorlevel 1 goto weiter
"%MC_DEST%\.venv\Scripts\python.exe" -m pip install -r "%MC_DEST%\requirements.txt" >> "%MC_LOG%" 2>&1
if not errorlevel 1 goto weiter
echo %DATE% %TIME% pip install failed >> "%MC_LOG%"
call :melding
goto einde
:weiter'''
START_EXE = 'start "" "%MC_START%"'
START_BAT = 'start "" "%MC_START%" "%MC_DEST%\\broncode\\music_center.py"'


def bouw_script(soort):
    tekst = SCRIPT.replace("@@PIP@@", PIP_BAT if soort == "bat" else "")
    return tekst.replace("@@START@@", START_BAT if soort == "bat" else START_EXE)


def start_script(werkmap, pakketmap, programmamap, soort, datamap, pid=None):
    """Schrijft het hulpscript en start het zonder zichtbaar venster. Daarna moet Music Center meteen
    afsluiten (netjes, zodat de database dicht gaat). Geeft het pad van het script."""
    programmamap = Path(programmamap)
    logmap = Path(datamap) if Path(datamap).is_dir() else Path(werkmap)
    log = logmap / "update.log"
    if soort == "exe":
        start = programmamap / "MusicCenter.exe"
    else:
        start = programmamap / ".venv" / "Scripts" / "pythonw.exe"
    script = Path(werkmap) / "bijwerken.bat"
    script.write_bytes(bouw_script(soort).replace("\n", "\r\n").encode("ascii"))
    omgeving = dict(os.environ)
    omgeving.update({
        "MC_SRC": str(pakketmap), "MC_DEST": str(programmamap), "MC_START": str(start),
        "MC_PID": str(pid or os.getpid()), "MC_LOG": str(log), "MC_WORK": str(werkmap),
        "MC_TXT_TITLE": tr("title_new_version"),
        "MC_TXT_FAIL": tr("msg_update_script_failed").format(RELEASES, log),
    })
    vlaggen = (getattr(subprocess, "CREATE_NO_WINDOW", 0)
               | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
    subprocess.Popen(["cmd.exe", "/c", str(script)], env=omgeving, creationflags=vlaggen,
                     cwd=str(werkmap), close_fds=True)
    logging.getLogger(__name__).info("Updatescript gestart: %s", script)
    return script
