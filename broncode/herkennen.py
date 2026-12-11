# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. Zie LICENSE en NOTICE.txt.
"""Nummers herkennen aan hoe ze klinken (AcoustID / MusicBrainz).

Dit bestand verandert niets: het maakt een vingerafdruk van het geluid, zoekt die op en
doet een voorstel. Alleen die vingerafdruk (geen bestandsnaam, geen tags) gaat naar AcoustID.

Voor de vingerafdruk is het gratis programmaatje fpcalc nodig (onderdeel van Chromaprint,
van dezelfde makers als AcoustID). Het programma downloadt het zelf (met jouw toestemming)
naar de map 'hulp'; het bestand wordt gecontroleerd voor het gebruikt wordt.
"""

import difflib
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

from vergelijken import (GEEN_ECHTE_TITEL, ONBEKEND, VERZAMEL_SLEUTEL, herstel_tekst, ingevuld, is_rommel, sleutel,
                         zoektekst)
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
        raise HerkenFout(tr("text_download_failed").format(getattr(fout, 'reason', fout))) from fout
    if hashlib.sha256(inhoud).hexdigest() != zip_sha:
        raise HerkenFout(tr("text_the_downloaded_file_is_not"))
    try:
        with zipfile.ZipFile(io.BytesIO(inhoud)) as z:
            naam = next(n for n in z.namelist() if n.lower().endswith("/fpcalc.exe"))
            exe = z.read(naam)
    except (zipfile.BadZipFile, StopIteration) as fout:
        raise HerkenFout(tr("text_fpcalc_is_not_in_the")) from fout
    if hashlib.sha256(exe).hexdigest() != exe_sha:
        raise HerkenFout(tr("text_fpcalc_exe_is_not_what"))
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
                    raise HerkenFout(tr("text_the_service_answered_with_error").format(fout.code)) from fout
            except (OSError, http.client.HTTPException, ValueError) as fout:
                if poging < 2:
                    time.sleep(self.pauze * 2)
                    continue
                raise HerkenFout(tr("text_no_connection").format(getattr(fout, 'reason', fout))) from fout
            if inhoud.get("status") == "ok":
                return inhoud.get("results") or []
            fout = inhoud.get("error") or {}
            if fout.get("code") in (4, 6):  # 4 = ongeldige sleutel, 6 = ongeldige gebruiker
                raise SleutelFout(fout.get("message") or tr("text_invalid_api_key"))
            raise HerkenFout(fout.get("message") or tr("text_unexpected_answer_from_the_service"))
        raise HerkenFout(tr("text_the_service_stayed_busy"))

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


def opnamen_uit(treffers):
    """Alle bruikbare opnamen uit het antwoord, de beste eerst.

    Bij dezelfde score komt de opname die op de meeste uitgaven staat eerst: dat is meestal
    het origineel, en niet een cover of een opname die er per vergissing aan hangt.
    """
    uit, gezien = [], set()
    for treffer in treffers:
        score = float(treffer.get("score") or 0)
        if score < MINSTENS:
            continue
        for opname in treffer.get("recordings") or []:
            titel, artiest = (opname.get("title") or "").strip(), _artiesten(opname.get("artists"))
            # MusicBrainz zet soms '[unknown]' als artiest: daar heb je niets aan
            if not ingevuld(titel) or is_rommel("artiest", artiest):
                continue
            k = (sleutel("artiest", artiest), sleutel("titel", titel))
            if k in gezien:
                continue
            gezien.add(k)
            uit.append({"score": score, "titel": titel, "artiest": artiest,
                        "album": _album(opname), "id": opname.get("id") or "",
                        "uitgaven": len(opname.get("releasegroups") or [])})
    uit.sort(key=lambda o: (-round(o["score"], 2), -o["uitgaven"]))
    return uit[:25]


def kies(treffers):
    """Het beste nummer uit het antwoord: {score, titel, artiest, album, id, opnamen} of None."""
    opnamen = opnamen_uit(treffers)
    if not opnamen:
        return None
    beste = dict(opnamen[0])
    beste["opnamen"] = [{"titel": o["titel"], "artiest": o["artiest"], "album": o["album"]}
                        for o in opnamen]
    return beste


# =====================================================================
#  Is dat hetzelfde? (zonder op versies, 'feat.' of afgekapte titels te vallen)
# =====================================================================

_HAAKJES = re.compile(r"[\(\[][^\)\]]*(?:[\)\]]|$)")
_SAMEN = re.compile(r"\s+(?:feat\.?|ft\.?|featuring|vs\.?|versus|with|met|and|en|et|x)\s+|\s*[&,+/]\s*",
                    re.IGNORECASE)


def _woorden(tekst):
    tekst = zoektekst(herstel_tekst(_HAAKJES.sub(" ", tekst or "")))
    tekst = re.split(r"\s+(?:feat\.?|ft\.?|featuring)\s+", tekst)[0]
    return re.findall(r"[a-z0-9]+", tekst)


def zelfde_titel(a, b):
    """'Stop Thinking (Acoustic Versio' en 'Stop Thinking' zijn dezelfde titel."""
    if not a or not b:
        return False
    if sleutel("titel", a) == sleutel("titel", b):
        return True
    wa, wb = _woorden(a), _woorden(b)
    if not wa or not wb:
        return False
    if wa == wb:
        return True
    kort, lang = sorted((wa, wb), key=len)
    if len(kort) < 2:  # 'Hey' en 'Hey Jude' zijn niet hetzelfde
        return False
    if kort == lang[:len(kort)]:
        return True
    # afgekapt midden in een woord: 'Stop Thinking (Acoustic Versio'
    return kort[:-1] == lang[:len(kort) - 1] and lang[len(kort) - 1].startswith(kort[-1])


def _delen(artiest):
    weg = re.sub(r"^\s*the\s+", "", zoektekst(herstel_tekst(_HAAKJES.sub(" ", artiest or ""))))
    return {sleutel("artiest", d) for d in _SAMEN.split(weg) if d and d.strip()} - {""}


def klein_verschil(oud, nieuw):
    """Een tikfout of rommel rond de echte naam: 'Rod Stuart' en 'Rod Stewart',
    'Hooverphonic cd 2' en 'Hooverphonic'. Geen ander nummer of andere artiest."""
    a, b = "".join(_woorden(oud)), "".join(_woorden(nieuw))
    if not a or not b:
        return False
    return a in b or b in a or difflib.SequenceMatcher(None, a, b).ratio() >= 0.75


def zelfde_artiest(a, b):
    """'Anouk en Kane' en 'Anouk', '50 Cent feat. Olivia' en '50 Cent' tellen als dezelfde."""
    if not a or not b:
        return False
    if sleutel("artiest", a) == sleutel("artiest", b):
        return True
    return bool(_delen(a) & _delen(b))


# =====================================================================
#  Welke nummers zijn het proberen waard, en wat stellen we voor?
# =====================================================================

def leeg(waarde):
    """True als er niets zinnigs staat: leeg, 'Unknown Artist', de veldnaam zelf ('artist'),
    alleen tekens zonder letters ('+/-'), of 'Various Artists' als artiest van een nummer."""
    return is_rommel("artiest", waarde) or sleutel("artiest", waarde) == VERZAMEL_SLEUTEL


def is_kandidaat(nummer):
    """Nummers waar iets belangrijks ontbreekt: artiest, titel, of in ---ONBEKEND---."""
    onbekend_map = ONBEKEND in os.path.normpath(nummer["pad"]).split(os.sep)
    titel = (nummer["titel"] or "").strip()
    stam = os.path.splitext(os.path.basename(nummer["pad"]))[0]
    slechte_titel = (not ingevuld(titel) or bool(GEEN_ECHTE_TITEL.match(titel))
                     or (sleutel("titel", titel) == sleutel("titel", stam)
                         and bool(GEEN_ECHTE_TITEL.match(stam))))
    return leeg(nummer["artiest"]) or slechte_titel or onbekend_map


def bevestigd(nummer, opnamen):
    """True als een van de opnamen die AcoustID kent, klopt met wat er al staat."""
    artiest, titel = (nummer["artiest"] or "").strip(), (nummer["titel"] or "").strip()
    if leeg(artiest) or not ingevuld(titel):
        return False
    return any(zelfde_artiest(artiest, o["artiest"]) and zelfde_titel(titel, o["titel"])
               for o in opnamen or [])


def _beste_opname(nummer, gevonden):
    """Past een andere opname uit het antwoord beter bij wat er al staat? Neem die dan."""
    artiest, titel = (nummer["artiest"] or "").strip(), (nummer["titel"] or "").strip()
    for o in gevonden.get("opnamen") or []:
        if (not leeg(artiest) and zelfde_artiest(artiest, o["artiest"])) or \
                (ingevuld(titel) and not GEEN_ECHTE_TITEL.match(titel)
                 and zelfde_titel(titel, o["titel"])):
            return {**gevonden, **o}
    return gevonden


def voorstellen(nummer, gevonden, genegeerd=None):
    """Lijst voorstellen voor een nummer: [{soort, wijzigingen, zeker}].

    Lege velden worden ingevuld (aangevinkt als de score hoog is). Staat er al iets anders,
    dan komt dat in een apart voorstel dat nooit vanzelf aangevinkt is: jij kiest. Alleen
    artiest en titel: een album zoek je met stap 6.
    genegeerd = {veld: [waarden]} die je eerder weggezet hebt: die komen niet terug.
    """
    if not gevonden:
        return []
    genegeerd = genegeerd or {}

    def weg(veld, waarde):
        return sleutel(veld, waarde) in {sleutel(veld, w) for w in genegeerd.get(veld, [])}

    procent = round(gevonden["score"] * 100)
    zeker = gevonden["score"] >= ZEKER
    # per schijf van 5% (en niet per procent) zodat de filter in het nakijkvenster kort blijft
    onder = 95 if procent >= 95 else 90 if procent >= 90 else (procent // 10) * 10
    boven = 100 if onder == 95 else onder + (4 if onder == 90 else 9)
    schijf = f"{onder}-{boven}%"
    if bevestigd(nummer, gevonden.get("opnamen")):
        gevonden = {**gevonden, "album": ""}  # jouw info klopt: niets voorstellen
        klopt = True
    else:
        gevonden = _beste_opname(nummer, gevonden)
        klopt = False
    uit = []
    wijzigingen = {}
    def nieuw(veld):  # niets voorstellen dat er al staat ('1969' blijft '1969')
        return (gevonden[veld] and not weg(veld, gevonden[veld])
                and sleutel(veld, gevonden[veld]) != sleutel(veld, nummer[veld] or ""))

    if leeg(nummer["artiest"]) and nieuw("artiest"):
        wijzigingen["artiest"] = gevonden["artiest"]
    titel = (nummer["titel"] or "").strip()
    if (not ingevuld(titel) or GEEN_ECHTE_TITEL.match(titel)) and nieuw("titel"):
        wijzigingen["titel"] = gevonden["titel"]
    if wijzigingen:
        uit.append({"soort": tr("text_recognised").format(schijf), "wijzigingen": wijzigingen,
                    "zeker": zeker, "code": "invullen"})
    # wat er al staat maar echt anders is (bv. foute info uit mapnamen): apart en niet aangevinkt
    anders = {}
    if not klopt:
        for veld, gelijk in (("artiest", zelfde_artiest), ("titel", zelfde_titel)):
            huidig = (nummer[veld] or "").strip()
            if (veld not in wijzigingen and huidig and gevonden[veld]
                    and not gelijk(huidig, gevonden[veld]) and not weg(veld, gevonden[veld])):
                anders[veld] = gevonden[veld]
    if anders:
        # tikfouten apart van echt andere nummers: die eerste zijn bijna altijd juist
        klein = all(klein_verschil(nummer[veld] or "", w) for veld, w in anders.items())
        sleutel_tekst = "text_recognised_spelling_differs" if klein else "text_recognised_differs"
        uit.append({"soort": tr(sleutel_tekst).format(schijf),
                    "wijzigingen": anders, "zeker": False, "code": "anders"})
    # geen album: dat is werk voor stap 6 (online zoeken), niet voor herkennen op geluid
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
    kolommen = {r[1] for r in bib.db.execute("PRAGMA table_info(herkend)")}
    if "opnamen" not in kolommen:   # sinds v1.2: alle opnamen uit het antwoord (JSON)
        bib.db.execute("ALTER TABLE herkend ADD COLUMN opnamen TEXT")
    if "genegeerd" not in kolommen:  # sinds v1.2: voorstellen die je wegzette (JSON)
        bib.db.execute("ALTER TABLE herkend ADD COLUMN genegeerd TEXT")
    bib.db.commit()


def eerder(bib):
    """{nummer_id: rij} van alles wat al geprobeerd is."""
    return {r["nummer_id"]: r for r in bib.db.execute("SELECT * FROM herkend")}


def _bewaar(bib, nummer_id, uitkomst, gevonden=None):
    g = gevonden or {}
    opnamen = json.dumps(g["opnamen"], ensure_ascii=False) if g.get("opnamen") else None
    # wat je eerder wegzette (genegeerd) blijft bewaard
    bib.db.execute("""INSERT INTO herkend (nummer_id, uitkomst, score, titel, artiest, album,
                                           opname, tijd, opnamen)
                      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                      ON CONFLICT(nummer_id) DO UPDATE SET
                        uitkomst = excluded.uitkomst, score = excluded.score,
                        titel = excluded.titel, artiest = excluded.artiest,
                        album = excluded.album, opname = excluded.opname,
                        tijd = excluded.tijd, opnamen = excluded.opnamen""",
                   (nummer_id, uitkomst, g.get("score"), g.get("titel"), g.get("artiest"),
                    g.get("album"), g.get("id"), time.time(), opnamen))
    bib.db.commit()


def _gevonden(rij):
    """Wat we bewaarden, in de vorm van kies()."""
    try:
        opnamen = json.loads(rij["opnamen"]) if rij["opnamen"] else None
    except ValueError:
        opnamen = None
    return {"score": rij["score"], "titel": rij["titel"], "artiest": rij["artiest"],
            "album": rij["album"] or "", "id": rij["opname"], "opnamen": opnamen}


def _genegeerd(rij):
    try:
        return json.loads(rij["genegeerd"]) if rij["genegeerd"] else {}
    except ValueError:
        return {}


def twijfelgevallen(bib, nummers):
    """Herkend met een oudere versie (zonder alle opnamen) en iets dat anders is dan wat er
    staat: opnieuw opvragen laat toe na te gaan of je eigen info toch klopt."""
    gedaan = eerder(bib)
    uit = []
    for n in nummers:
        rij = gedaan.get(n["id"])
        if rij is None or rij["uitkomst"] != "gevonden" or rij["opnamen"]:
            continue
        if any(v["code"] == "anders" for v in voorstellen(n, _gevonden(rij), _genegeerd(rij))):
            uit.append(n)
    return uit


def negeer(bib, lijst):
    """Zet deze voorstellen weg: ze komen niet meer terug in het nakijkvenster."""
    for v in lijst:
        rij = bib.db.execute("SELECT genegeerd FROM herkend WHERE nummer_id = ?",
                             (v["id"],)).fetchone()
        if rij is None:
            continue
        weg = _genegeerd(rij)
        for veld, waarde in v["wijzigingen"].items():
            if waarde not in weg.setdefault(veld, []):
                weg[veld].append(waarde)
        bib.db.execute("UPDATE herkend SET genegeerd = ? WHERE nummer_id = ?",
                       (json.dumps(weg, ensure_ascii=False), v["id"]))
    bib.db.commit()


def te_proberen(bib, nummers, opnieuw=False, ook_volledige=False, ook_twijfel=False):
    """Kandidaten die we nog niet probeerden. opnieuw=True: ook wat 'niets gevonden' gaf.
    ook_volledige=True: ook nummers die al een artiest en titel hebben.
    ook_twijfel=True: ook de twijfelgevallen (zie twijfelgevallen)."""
    gedaan = eerder(bib)
    twijfel = {n["id"] for n in twijfelgevallen(bib, nummers)} if ook_twijfel else set()
    return [n for n in nummers if n["id"] in twijfel or (ook_volledige or is_kandidaat(n)) and (
        n["id"] not in gedaan
        or (opnieuw and (gedaan[n["id"]]["uitkomst"] == "geen"
                         or (gedaan[n["id"]]["uitkomst"] == "fout"
                             and not is_beveiligd(n["pad"])))))]


def volledige(bib, nummers):
    """Nummers met artiest en titel die nog nooit herkend zijn: die doen we alleen op vraag
    (handig als de info die er staat fout is)."""
    gedaan = eerder(bib)
    return [n for n in nummers if not is_kandidaat(n) and n["id"] not in gedaan]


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
            telling["reden"] = tr("text_acoustid_rejects_your_api_key").format(fout)
            break
        except HerkenFout as fout:
            mislukt += 1
            logging.warning("Herkennen mislukt (%s): %s", rij["pad"], fout)
            if mislukt >= 5:
                telling["reden"] = tr("text_stopped_failed_five_times_in").format(fout)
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
        for v in voorstellen(n, _gevonden(rij), _genegeerd(rij)):
            lijst.append({"id": n["id"], "bestand": os.path.basename(n["pad"]),
                          "map": os.path.dirname(n["pad"]), "soort": v["soort"],
                          "wijzigingen": v["wijzigingen"], "zeker": v["zeker"],
                          "oud": {veld: n[veld] for veld in v["wijzigingen"]}})
    lijst.sort(key=lambda v: (not v["zeker"], v["map"].casefold(), v["bestand"].casefold()))
    return lijst
