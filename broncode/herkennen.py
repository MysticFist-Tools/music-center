# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. Zie LICENSE en NOTICE.txt.
"""Nummers herkennen aan hoe ze klinken (AcoustID / MusicBrainz).

Dit bestand verandert niets: het maakt een vingerafdruk van het geluid, zoekt die op en
doet een voorstel. Alleen die vingerafdruk (geen bestandsnaam, geen tags) gaat naar AcoustID.

Voor de vingerafdruk is het gratis programmaatje fpcalc nodig (onderdeel van Chromaprint,
van dezelfde makers als AcoustID). Het programma downloadt het zelf (met jouw toestemming)
naar de map 'hulp'; het bestand wordt gecontroleerd voor het gebruikt wordt.
"""

import hashlib
import http.client
import io
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

from vergelijken import GEEN_ECHTE_TITEL, ONBEKEND, ingevuld, is_rommel, sleutel
from taal import tr

ACOUSTID = "https://api.acoustid.org/v2/lookup"
PAUZE = 0.4          # AcoustID aanvaardt hoogstens ongeveer drie vragen per seconde
ZEKER = 0.90         # vanaf deze score is het (bijna) zeker hetzelfde nummer
MINSTENS = 0.70      # lager dan dit stellen we niets voor
FPCALC_NAMEN = ("fpcalc.exe", "fpcalc")

# (GEEN_ECHTE_TITEL staat in vergelijken.py, zodat ook de andere stappen hem gebruiken)


class HerkenFout(Exception):
    """Iets waardoor verder proberen geen zin heeft (geen fpcalc, foute sleutel, ...)."""


class SleutelFout(HerkenFout):
    pass


# =====================================================================
#  fpcalc: de vingerafdruk
# =====================================================================

def zoek_fpcalc(programmamap):
    """Het pad naar fpcalc, of None. Eerst de map 'hulp', dan de programmamap, dan PATH."""
    for map_ in (os.path.join(programmamap, "hulp"), programmamap):
        for naam in FPCALC_NAMEN:
            pad = os.path.join(map_, naam)
            if os.path.isfile(pad):
                return pad
    return shutil.which("fpcalc")


def standaard_sleutel(programmamap):
    """De sleutel die bij het programma meegeleverd is (hulp\\acoustid_sleutel.txt), of ''."""
    try:
        with open(os.path.join(programmamap, "hulp", "acoustid_sleutel.txt"),
                  encoding="utf-8-sig") as f:
            return f.readline().strip()
    except OSError:
        return ""


FPCALC_ADRES = ("https://github.com/acoustid/chromaprint/releases/download/v1.5.1/"
                "chromaprint-fpcalc-1.5.1-windows-x86_64.zip")
# controlesom van die zip en van fpcalc.exe erin: een ander bestand wordt geweigerd
FPCALC_ZIP_SHA256 = "36b478e16aa69f757f376645db0d436073a42c0097b6bb2677109e7835b59bbc"
FPCALC_EXE_SHA256 = "659ea2dba1a12d7df4fe2b6f23f60fd9414ae61aca1b014ee8fa37c5e09b930b"


def download_fpcalc(hulpmap, openen=urllib.request.urlopen, adres=FPCALC_ADRES,
                    zip_sha=FPCALC_ZIP_SHA256, exe_sha=FPCALC_EXE_SHA256):
    """Haal fpcalc.exe officieel op (GitHub van Chromaprint) en zet het in 'hulp'."""
    try:
        with openen(urllib.request.Request(adres, headers={"User-Agent": "MusicCenter"}),
                    timeout=60) as antwoord:
            inhoud = antwoord.read()
    except (OSError, http.client.HTTPException) as fout:
        raise HerkenFout(tr("downloaden mislukt ({0})").format(getattr(fout, 'reason', fout))) from fout
    if hashlib.sha256(inhoud).hexdigest() != zip_sha:
        raise HerkenFout(tr("het gedownloade bestand is niet wat ik verwachtte, daarom heb ik "
                         "het niet gebruikt"))
    try:
        with zipfile.ZipFile(io.BytesIO(inhoud)) as z:
            naam = next(n for n in z.namelist() if n.lower().endswith("/fpcalc.exe"))
            exe = z.read(naam)
    except (zipfile.BadZipFile, StopIteration) as fout:
        raise HerkenFout(tr("fpcalc zit niet in het gedownloade bestand")) from fout
    if hashlib.sha256(exe).hexdigest() != exe_sha:
        raise HerkenFout(tr("fpcalc.exe is niet wat ik verwachtte, daarom heb ik het niet gebruikt"))
    os.makedirs(hulpmap, exist_ok=True)
    doel = os.path.join(hulpmap, "fpcalc.exe")
    with open(doel + ".deel", "wb") as f:  # eerst helemaal schrijven, dan pas de naam geven
        f.write(exe)
    os.replace(doel + ".deel", doel)
    return doel


# Kopieerbeveiligde (DRM) Windows Media-bestanden: de 'Content Encryption Object' in de kop.
# Oude Windows Media Player-rips (rond 2005) stonden standaard zo. Niemand kan ze lezen
# zonder de licentie, dus ook fpcalc niet.
DRM_KENMERKEN = (bytes.fromhex("FBB3112223BDD211B4B700A0C955FC6E"),   # Content Encryption
                 bytes.fromhex("14E68A292226174CB935DAE07EE9289C"))   # Extended Content Encryption


def is_beveiligd(pad):
    """True voor een kopieerbeveiligd bestand (DRM): daar valt niets aan te herkennen."""
    extensie = os.path.splitext(pad)[1].lower()
    if extensie == ".m4p":  # beveiligde iTunes-aankoop
        return True
    if extensie not in (".wma", ".wmv", ".asf"):
        return False
    try:
        with open(pad, "rb") as bestand:
            kop = bestand.read(65536)
    except OSError:
        return False
    return any(kenmerk in kop for kenmerk in DRM_KENMERKEN)


def vingerafdruk(fpcalc, pad, uitvoeren=subprocess.run):
    """(duur in seconden, afdruk) van een bestand, of None als het niet lukt."""
    opties = {}
    if sys.platform == "win32":  # geen zwart venstertje bij elk nummer
        opties["creationflags"] = 0x08000000  # CREATE_NO_WINDOW
    try:
        uit = uitvoeren([fpcalc, "-json", "-length", "120", pad], capture_output=True,
                        timeout=90, **opties)
    except (OSError, subprocess.SubprocessError) as fout:
        logging.warning("fpcalc mislukt voor %s: %s", pad, fout)
        return None
    if uit.returncode != 0:
        logging.warning("fpcalc kon %s niet lezen: %s", pad,
                        (uit.stderr or b"").decode("utf-8", "replace").strip()[:200])
        return None
    try:
        gegevens = json.loads(uit.stdout)
        duur, afdruk = int(round(float(gegevens["duration"]))), gegevens["fingerprint"]
    except (ValueError, KeyError, TypeError):
        return None
    return (duur, afdruk) if duur > 0 and afdruk else None


# =====================================================================
#  AcoustID: wat is dit voor een nummer?
# =====================================================================

class Herkenner:
    def __init__(self, sleutel_, versie, openen=urllib.request.urlopen, pauze=PAUZE):
        self.sleutel = sleutel_.strip()
        self.kop = {"User-Agent": f"MusicCenter/{versie}"}
        self.openen = openen
        self.pauze = pauze
        self.laatste = 0.0

    def zoek(self, duur, afdruk):
        """De ruwe lijst treffers van AcoustID: [{score, recordings: [...]}]."""
        gegevens = urllib.parse.urlencode({
            "client": self.sleutel, "duration": duur, "fingerprint": afdruk,
            "meta": "recordings releasegroups", "format": "json"}).encode()
        for poging in range(4):
            wacht = self.laatste + self.pauze - time.monotonic()
            if wacht > 0:
                time.sleep(wacht)
            self.laatste = time.monotonic()
            try:
                vraag = urllib.request.Request(ACOUSTID, data=gegevens, headers=self.kop)
                with self.openen(vraag, timeout=30) as antwoord:
                    inhoud = json.loads(antwoord.read())
            except urllib.error.HTTPError as fout:
                inhoud = self._foutantwoord(fout)
                if inhoud is None:
                    if fout.code in (429, 500, 502, 503) and poging < 3:
                        time.sleep((2, 5, 10)[poging])  # te druk: steeds langer wachten
                        continue
                    raise HerkenFout(tr("de dienst antwoordde met fout {0}").format(fout.code)) from fout
            except (OSError, http.client.HTTPException, ValueError) as fout:
                if poging < 2:
                    time.sleep(self.pauze * 2)
                    continue
                raise HerkenFout(tr("geen verbinding ({0})").format(getattr(fout, 'reason', fout))) from fout
            if inhoud.get("status") == "ok":
                return inhoud.get("results") or []
            fout = inhoud.get("error") or {}
            if fout.get("code") in (4, 6):  # 4 = ongeldige sleutel, 6 = ongeldige gebruiker
                raise SleutelFout(fout.get("message") or tr("ongeldige API-sleutel"))
            raise HerkenFout(fout.get("message") or tr("onverwacht antwoord van de dienst"))
        raise HerkenFout(tr("de dienst bleef druk"))

    @staticmethod
    def _foutantwoord(fout):
        """AcoustID meldt een foute sleutel als HTTP 400 met uitleg in het antwoord."""
        try:
            inhoud = json.loads(fout.read())
        except (OSError, ValueError, AttributeError):
            return None
        return inhoud if isinstance(inhoud, dict) and inhoud.get("status") == "error" else None


def _artiesten(delen):
    return "".join((d.get("name") or "") + (d.get("joinphrase") or "") for d in delen or []).strip()


def _album(opnamen):
    """Een gewoon album waar dit nummer op staat (geen verzamelaar, live, ...), of ''."""
    for groep in opnamen.get("releasegroups") or []:
        if groep.get("type") == "Album" and not groep.get("secondarytypes") and groep.get("title"):
            return groep["title"]
    return ""


def kies(treffers):
    """Het beste nummer uit het antwoord: {score, titel, artiest, album, id} of None."""
    beste = None
    for treffer in treffers:
        score = float(treffer.get("score") or 0)
        for opname in treffer.get("recordings") or []:
            titel, artiest = (opname.get("title") or "").strip(), _artiesten(opname.get("artists"))
            if not titel or not artiest:
                continue
            kandidaat = {"score": score, "titel": titel, "artiest": artiest,
                         "album": _album(opname), "id": opname.get("id") or ""}
            if beste is None or score > beste["score"]:
                beste = kandidaat
            break  # de eerste opname van een treffer is de meest gebruikte
    return beste if beste and beste["score"] >= MINSTENS else None


# =====================================================================
#  Welke nummers zijn het proberen waard, en wat stellen we voor?
# =====================================================================

def leeg(waarde):
    """True als er niets zinnigs staat: leeg, 'Unknown Artist', de veldnaam zelf ('artist')
    of alleen tekens zonder letters ('+/-')."""
    return is_rommel("artiest", waarde)


def is_kandidaat(nummer):
    """Nummers waar iets belangrijks ontbreekt: artiest, titel, of in ---ONBEKEND---."""
    onbekend_map = ONBEKEND in os.path.normpath(nummer["pad"]).split(os.sep)
    titel = (nummer["titel"] or "").strip()
    stam = os.path.splitext(os.path.basename(nummer["pad"]))[0]
    slechte_titel = (not ingevuld(titel) or bool(GEEN_ECHTE_TITEL.match(titel))
                     or (sleutel("titel", titel) == sleutel("titel", stam)
                         and bool(GEEN_ECHTE_TITEL.match(stam))))
    return leeg(nummer["artiest"]) or slechte_titel or onbekend_map


def voorstellen(nummer, gevonden):
    """Lijst voorstellen voor een nummer: [{soort, wijzigingen, zeker}]. Alleen lege velden."""
    if not gevonden:
        return []
    procent = round(gevonden["score"] * 100)
    zeker = gevonden["score"] >= ZEKER
    # per schijf van 5% (en niet per procent) zodat de filter in het nakijkvenster kort blijft
    onder = 95 if procent >= 95 else 90 if procent >= 90 else (procent // 10) * 10
    boven = 100 if onder == 95 else onder + (4 if onder == 90 else 9)
    schijf = f"{onder}-{boven}%"
    uit = []
    wijzigingen = {}
    if leeg(nummer["artiest"]):
        wijzigingen["artiest"] = gevonden["artiest"]
    titel = (nummer["titel"] or "").strip()
    if not ingevuld(titel) or GEEN_ECHTE_TITEL.match(titel):
        wijzigingen["titel"] = gevonden["titel"]
    if wijzigingen:
        uit.append({"soort": tr("Herkend ({0})").format(schijf), "wijzigingen": wijzigingen,
                    "zeker": zeker})
    if gevonden["album"] and leeg(nummer["album"]):
        # een album is een gok: dit nummer staat vaak op meer dan een album
        uit.append({"soort": tr("Album bij herkend nummer ({0})").format(schijf),
                    "wijzigingen": {"album": gevonden["album"]}, "zeker": False})
    return uit


# =====================================================================
#  Onthouden wat al geprobeerd is, en het hele werk op een rij
# =====================================================================

def maak_tabel(bib):
    bib.db.executescript("""
        CREATE TABLE IF NOT EXISTS herkend (
            nummer_id INTEGER PRIMARY KEY,
            uitkomst  TEXT,   -- 'gevonden', 'geen' (niets gevonden), 'fout' (onleesbaar)
                              -- of 'beveiligd' (kopieerbeveiligd, DRM)
            score     REAL, titel TEXT, artiest TEXT, album TEXT, opname TEXT,
            tijd      REAL
        );
        -- ids worden hergebruikt na verwijderen: wat bij een weg nummer hoorde mag niet blijven
        CREATE TRIGGER IF NOT EXISTS herkend_opruimen AFTER DELETE ON nummers
        BEGIN DELETE FROM herkend WHERE nummer_id = OLD.id; END;
    """)
    bib.db.commit()


def eerder(bib):
    """{nummer_id: rij} van alles wat al geprobeerd is."""
    return {r["nummer_id"]: r for r in bib.db.execute("SELECT * FROM herkend")}


def _bewaar(bib, nummer_id, uitkomst, gevonden=None):
    g = gevonden or {}
    bib.db.execute("INSERT OR REPLACE INTO herkend VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                   (nummer_id, uitkomst, g.get("score"), g.get("titel"), g.get("artiest"),
                    g.get("album"), g.get("id"), time.time()))
    bib.db.commit()


def te_proberen(bib, nummers, opnieuw=False):
    """Kandidaten die we nog niet probeerden. opnieuw=True: ook wat 'niets gevonden' gaf."""
    gedaan = eerder(bib)
    return [n for n in nummers if is_kandidaat(n) and (
        n["id"] not in gedaan
        or (opnieuw and (gedaan[n["id"]]["uitkomst"] == "geen"
                         or (gedaan[n["id"]]["uitkomst"] == "fout"
                             and not is_beveiligd(n["pad"])))))]


def herken_nummers(bib, ids, fpcalc, herkenner, voortgang=None, gestopt=lambda: False,
                   afdrukken=vingerafdruk):
    """Probeer deze nummers te herkennen en bewaar de uitkomst. Geeft een telling.

    Stopt bij een foute sleutel meteen en na vijf mislukte vragen op rij (geen verbinding).
    """
    telling = {"gevonden": 0, "geen": 0, "fout": 0, "beveiligd": 0, "totaal": len(ids),
               "gestopt": False, "reden": ""}
    mislukt = 0
    for i, nummer_id in enumerate(ids):
        if gestopt():
            telling["gestopt"] = True
            break
        rij = bib.db.execute("SELECT id, pad FROM nummers WHERE id = ?", (nummer_id,)).fetchone()
        if rij is None:
            continue
        if voortgang:
            voortgang(i, len(ids), rij["pad"], dict(telling))
        if is_beveiligd(rij["pad"]):  # niet eens proberen: dat lukt nooit
            _bewaar(bib, nummer_id, "beveiligd")
            telling["beveiligd"] += 1
            continue
        afdruk = afdrukken(fpcalc, rij["pad"])
        if afdruk is None:
            _bewaar(bib, nummer_id, "fout")
            telling["fout"] += 1
            continue
        try:
            gevonden = kies(herkenner.zoek(*afdruk))
        except SleutelFout as fout:
            telling["reden"] = tr("AcoustID weigert je API-sleutel: {0}").format(fout)
            break
        except HerkenFout as fout:
            mislukt += 1
            logging.warning("Herkennen mislukt (%s): %s", rij["pad"], fout)
            if mislukt >= 5:
                telling["reden"] = tr("Gestopt: vijf keer op rij mislukt ({0})").format(fout)
                break
            continue
        mislukt = 0
        _bewaar(bib, nummer_id, "gevonden" if gevonden else "geen", gevonden)
        telling["gevonden" if gevonden else "geen"] += 1
    return telling


def nakijklijst(bib, nummers):
    """Voorstellen voor het nakijkvenster: {id, bestand, map, soort, wijzigingen, zeker, oud}."""
    gedaan = eerder(bib)
    lijst = []
    for n in nummers:
        rij = gedaan.get(n["id"])
        if rij is None or rij["uitkomst"] != "gevonden":
            continue
        gevonden = {"score": rij["score"], "titel": rij["titel"], "artiest": rij["artiest"],
                    "album": rij["album"] or "", "id": rij["opname"]}
        for v in voorstellen(n, gevonden):
            lijst.append({"id": n["id"], "bestand": os.path.basename(n["pad"]),
                          "map": os.path.dirname(n["pad"]), "soort": v["soort"],
                          "wijzigingen": v["wijzigingen"], "zeker": v["zeker"],
                          "oud": {veld: n[veld] for veld in v["wijzigingen"]}})
    lijst.sort(key=lambda v: (not v["zeker"], v["map"].casefold(), v["bestand"].casefold()))
    return lijst
