# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. Zie LICENSE en NOTICE.txt.
"""Bibliotheek: alles rond de database en het inlezen van muziekbestanden.

Dit bestand weet niets van het scherm. Het leest je muziekbestanden alleen;
aanpassen gebeurt uitsluitend in aanpassen.py.
"""

import json
import logging
import os
import re
import shutil
import sqlite3
import time
from pathlib import Path

import mutagen
from tinytag import TinyTag

import herkennen
from vergelijken import zoektekst
from taal import tr

EXTENSIES = {".mp3", ".flac", ".m4a", ".ogg", ".opus", ".wav", ".wma", ".aif", ".aiff"}

# Velden die je in het programma kunt aanpassen
BEWERKBAAR = ["titel", "artiest", "albumartiest", "album", "nummer", "schijf",
              "jaar", "genre", "componist", "opmerking"]

# Alle velden die uit een bestand komen
UIT_BESTAND = BEWERKBAAR + ["duur", "bitrate", "samplerate", "formaat", "extra"]

GETALLEN = {"nummer", "schijf", "duur", "bitrate", "samplerate"}

PRULLENMAP = "_Verwijderde dubbels"
VERWIJDERDMAP = "_Verwijderde nummers"

HOESNAMEN = {
    "voor": ["front", "cover", "folder", "voorkant", "albumart"],
    "achter": ["back", "achterkant", "backcover"],
}


def jaar_uit(waarde):
    """Haal het jaartal uit bv. '9/9/2004' of '2004-05-12'. Anders: zoals het is."""
    tekst = str(waarde or "").strip()
    treffer = re.search(r"(?<!\d)(19|20)\d\d(?!\d)", tekst)
    return treffer.group() if treffer else tekst[:10]


def valt_onder(pad, map_):
    """Staat 'pad' in 'map_' (of in een submap ervan)?"""
    pad = os.path.normcase(pad)
    map_ = os.path.normcase(map_)
    return pad == map_ or pad.startswith(map_.rstrip(os.sep) + os.sep)


ID3_BIJ_WAV = {"titel": "TIT2", "artiest": "TPE1", "albumartiest": "TPE2",
               "album": "TALB", "genre": "TCON", "componist": "TCOM", "jaar": "TDRC",
               "nummer": "TRCK", "schijf": "TPOS"}


def _id3_gaat_voor(pad, gegevens):
    """WAV en AIFF kunnen twee soorten gegevens bevatten. Wij schrijven ID3,
    dus die krijgt voorrang bij het lezen."""
    try:
        tags = mutagen.File(pad).tags
        if not tags:
            return
        for veld, naam in ID3_BIJ_WAV.items():
            if naam in tags and tags[naam].text:
                waarde = str(tags[naam].text[0]).strip()
                if veld in ("nummer", "schijf"):
                    waarde = waarde.split("/")[0]
                    if waarde.isdigit():
                        gegevens[veld] = int(waarde)
                elif waarde:
                    gegevens[veld] = jaar_uit(waarde) if veld == "jaar" else waarde
        for frame in tags.getall("COMM"):
            if frame.desc == "" and frame.text:
                gegevens["opmerking"] = frame.text[0].strip()
    except Exception as fout:
        logging.info("Geen ID3 in %s: %s", pad, fout)


def heeft_beeld(pad):
    """Zit er een afbeelding in het bestand zelf? 1 = ja, 0 = nee, None = weten we niet."""
    try:
        bestand = mutagen.File(pad)
        if bestand is None:
            return None
        if getattr(bestand, "pictures", None):
            return 1
        tags = bestand.tags
        if tags is None:
            return 0
        if hasattr(tags, "getall"):  # ID3 (mp3, wav, aiff)
            return 1 if tags.getall("APIC") else 0
        return 1 if any(naam in tags for naam in ("covr", "metadata_block_picture",
                                                  "WM/Picture")) else 0
    except Exception as fout:
        logging.info("Afbeelding in bestand niet te controleren (%s): %s", pad, fout)
        return None


def lees_bestand(pad):
    """Lees zoveel mogelijk gegevens uit een muziekbestand."""
    gegevens = {veld: (None if veld in GETALLEN else "") for veld in UIT_BESTAND}
    gegevens["formaat"] = Path(pad).suffix.lstrip(".").upper()
    gegevens["extra"] = "{}"
    gegevens["beeld_in_bestand"] = None

    try:
        tag = TinyTag.get(pad)
    except Exception as fout:  # een kapot bestand mag het inlezen niet stoppen
        logging.warning("Kon gegevens niet lezen van %s: %s", pad, fout)
        gegevens["titel"] = Path(pad).stem
        return gegevens

    for veld, naam in [("titel", "title"), ("artiest", "artist"),
                       ("albumartiest", "albumartist"), ("album", "album"),
                       ("genre", "genre"), ("componist", "composer"),
                       ("opmerking", "comment")]:
        gegevens[veld] = (getattr(tag, naam) or "").strip()

    gegevens["titel"] = gegevens["titel"] or Path(pad).stem
    gegevens["jaar"] = jaar_uit(tag.year)
    gegevens["nummer"] = tag.track
    gegevens["schijf"] = tag.disc
    gegevens["duur"] = tag.duration
    gegevens["bitrate"] = round(tag.bitrate) if tag.bitrate else None
    gegevens["samplerate"] = tag.samplerate

    extra = {sleutel: "; ".join(str(w) for w in waarden)
             for sleutel, waarden in tag.other.items()}
    for sleutel, waarde in [(tr("item_total_number_of_tracks"), tag.track_total),
                            (tr("item_total_number_of_discs"), tag.disc_total),
                            ("kanalen", tag.channels),
                            ("bitdiepte", tag.bitdepth)]:
        if waarde:
            extra[sleutel] = str(waarde)
    gegevens["extra"] = json.dumps(extra, ensure_ascii=False)
    if Path(pad).suffix.lower() in {".wav", ".aif", ".aiff"}:
        _id3_gaat_voor(pad, gegevens)
    gegevens["beeld_in_bestand"] = heeft_beeld(pad)
    return gegevens


class Bibliotheek:
    def __init__(self, datamap):
        self.datamap = Path(datamap)
        self.hoezenmap = self.datamap / "hoezen"
        self.hoezenmap.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.datamap / "muziek.db", timeout=30)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self._maak_tabellen()
        herkennen.maak_tabel(self)
        self.opnieuw_te_lezen = self._werk_database_bij()

    def _maak_tabellen(self):
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS mappen (
                pad TEXT PRIMARY KEY COLLATE NOCASE
            );
            CREATE TABLE IF NOT EXISTS nummers (
                id           INTEGER PRIMARY KEY,
                pad          TEXT NOT NULL UNIQUE COLLATE NOCASE,
                gewijzigd    REAL,
                grootte      INTEGER,
                toegevoegd   REAL,
                bewerkt      TEXT NOT NULL DEFAULT '',
                titel        TEXT, artiest TEXT, albumartiest TEXT, album TEXT,
                nummer       INTEGER, schijf INTEGER, jaar TEXT, genre TEXT,
                componist    TEXT, opmerking TEXT,
                duur         REAL, bitrate INTEGER, samplerate INTEGER,
                formaat      TEXT, extra TEXT, beeld_in_bestand INTEGER
            );
            CREATE TABLE IF NOT EXISTS hoezen (
                sleutel TEXT PRIMARY KEY,
                voor    TEXT,
                achter  TEXT
            );
            CREATE TABLE IF NOT EXISTS logboek (
                actie     INTEGER NOT NULL,
                tijd      REAL,
                soort     TEXT,
                nummer_id INTEGER,
                oud       TEXT,
                nieuw     TEXT
            );
        """)
        self.db.commit()

    def _werk_database_bij(self):
        """Oudere versies: lees de bestanden opnieuw in waar dat nodig is."""
        versie = self.db.execute("PRAGMA user_version").fetchone()[0]
        aantal = 0
        if versie < 1:  # versie 0.2 kapte jaartallen af
            aantal = self.db.execute(
                "UPDATE nummers SET gewijzigd = 0 WHERE jaar <> '' "
                "AND jaar NOT GLOB '[12][0-9][0-9][0-9]'").rowcount
            self.db.execute("PRAGMA user_version = 1")
        if versie < 2:  # sinds 1.3: weten of er een afbeelding in het bestand zelf zit
            kolommen = {r[1] for r in self.db.execute("PRAGMA table_info(nummers)")}
            if "beeld_in_bestand" not in kolommen:
                self.db.execute("ALTER TABLE nummers ADD COLUMN beeld_in_bestand INTEGER")
            aantal = max(aantal, self.db.execute("UPDATE nummers SET gewijzigd = 0").rowcount)
            self.db.execute("PRAGMA user_version = 2")
        self.db.commit()
        return aantal

    def sluit(self):
        self.db.close()

    # ---------- mappen ----------

    def mappen(self):
        return [r["pad"] for r in self.db.execute("SELECT pad FROM mappen ORDER BY pad")]

    def voeg_map_toe(self, pad):
        self.db.execute("INSERT OR IGNORE INTO mappen (pad) VALUES (?)",
                        (os.path.normpath(pad),))
        self.db.commit()

    def verwijder_map(self, pad):
        """Haal een map uit de database. De bestanden zelf blijven staan."""
        self.db.execute("DELETE FROM mappen WHERE pad = ?", (pad,))
        andere = self.mappen()
        weg = [(r["id"],) for r in self.db.execute("SELECT id, pad FROM nummers")
               if valt_onder(r["pad"], pad)
               and not any(valt_onder(r["pad"], m) for m in andere)]
        self.db.executemany("DELETE FROM nummers WHERE id = ?", weg)
        # ook hun geschiedenis: de volgnummers komen bij het opnieuw inlezen weer in gebruik,
        # en 'Ongedaan maken' zou dan de verkeerde nummers aanraken
        self.db.executemany("DELETE FROM logboek WHERE nummer_id = ?", weg)
        self.db.commit()

    # ---------- inlezen ----------

    def scan(self, voortgang=lambda klaar, totaal, pad: None, stoppen=lambda: False):
        """Lees alle mappen in. Ongewijzigde bestanden worden overgeslagen."""
        resultaat = {"nieuw": 0, "aangepast": 0, "verwijderd": 0,
                     "onbereikbaar": [], "gestopt": False}
        bekend = {os.path.normcase(r["pad"]): r for r in self.db.execute(
            "SELECT id, pad, gewijzigd, grootte, bewerkt FROM nummers")}

        bestanden = []
        for map_ in self.mappen():
            if not os.path.isdir(map_):
                resultaat["onbereikbaar"].append(map_)
                continue
            for basis, submappen, namen in os.walk(
                    map_, onerror=lambda f: resultaat["onbereikbaar"].append(f.filename)):
                submappen[:] = [m for m in submappen if m not in (PRULLENMAP, VERWIJDERDMAP)]
                if stoppen():
                    resultaat["gestopt"] = True
                    return resultaat
                bestanden += [os.path.join(basis, n) for n in namen
                              if os.path.splitext(n)[1].lower() in EXTENSIES
                              and not n.startswith("._")]

        gezien = set()
        for teller, pad in enumerate(bestanden, 1):
            if stoppen():
                resultaat["gestopt"] = True
                break
            voortgang(teller, len(bestanden), pad)
            sleutel = os.path.normcase(pad)
            if sleutel in gezien:
                continue
            gezien.add(sleutel)
            try:
                info = os.stat(pad)
            except OSError as fout:
                logging.warning("Niet bereikbaar: %s (%s)", pad, fout)
                continue

            oud = bekend.get(sleutel)
            if oud and oud["gewijzigd"] == info.st_mtime and oud["grootte"] == info.st_size:
                continue

            gegevens = lees_bestand(pad)
            gegevens["gewijzigd"] = info.st_mtime
            gegevens["grootte"] = info.st_size
            if oud:
                # wat je zelf hebt aangepast, blijft behouden
                for veld in filter(None, oud["bewerkt"].split(",")):
                    gegevens.pop(veld, None)
                self._werk_bij(oud["id"], gegevens)
                resultaat["aangepast"] += 1
            else:
                gegevens["pad"] = pad
                gegevens["toegevoegd"] = time.time()
                kolommen = ", ".join(gegevens)
                vragen = ", ".join("?" * len(gegevens))
                self.db.execute(f"INSERT INTO nummers ({kolommen}) VALUES ({vragen})",
                                list(gegevens.values()))
                resultaat["nieuw"] += 1
            if teller % 25 == 0:
                self.db.commit()

        # Alleen opruimen als we zeker weten dat een bestand echt weg is.
        # Staat je NAS even uit, dan blijft alles gewoon in de database.
        if not resultaat["gestopt"]:
            for sleutel, rij in bekend.items():
                if sleutel in gezien or os.path.exists(rij["pad"]):
                    continue
                if any(valt_onder(rij["pad"], m) for m in resultaat["onbereikbaar"]):
                    continue
                self.db.execute("DELETE FROM nummers WHERE id = ?", (rij["id"],))
                resultaat["verwijderd"] += 1

        self.db.commit()
        return resultaat

    # ---------- nummers ----------

    def alle_nummers(self):
        return [dict(r) for r in self.db.execute("SELECT * FROM nummers")]

    def _werk_bij(self, nummer_id, gegevens):
        zet = ", ".join(f"{veld} = ?" for veld in gegevens)
        self.db.execute(f"UPDATE nummers SET {zet} WHERE id = ?",
                        [*gegevens.values(), nummer_id])

    def bewerk(self, ids, wijzigingen, bewaren=True):
        """Pas gegevens aan in de database (niet in het bestand zelf)."""
        wijzigingen = {v: w for v, w in wijzigingen.items() if v in BEWERKBAAR}
        if not wijzigingen:
            return
        for nummer_id in ids:
            rij = dict(self.db.execute("SELECT * FROM nummers WHERE id = ?",
                                       (nummer_id,)).fetchone())
            oude_sleutel = self.hoes_sleutel(rij)
            bewerkt = set(filter(None, rij["bewerkt"].split(","))) | set(wijzigingen)
            self._werk_bij(nummer_id, {**wijzigingen, "bewerkt": ",".join(sorted(bewerkt))})
            # eigen hoes verhuist mee als de albumnaam verandert
            nieuwe_sleutel = self.hoes_sleutel({**rij, **wijzigingen})
            if nieuwe_sleutel != oude_sleutel:
                self.db.execute(
                    "INSERT OR IGNORE INTO hoezen (sleutel, voor, achter) "
                    "SELECT ?, voor, achter FROM hoezen WHERE sleutel = ?",
                    (nieuwe_sleutel, oude_sleutel))
        if bewaren:
            self.db.commit()

    def herstel(self, ids):
        """Zet de gegevens terug zoals ze in het bestand staan."""
        mislukt = 0
        for nummer_id in ids:
            rij = self.db.execute("SELECT pad FROM nummers WHERE id = ?",
                                  (nummer_id,)).fetchone()
            if not os.path.isfile(rij["pad"]):
                mislukt += 1
                continue
            self._werk_bij(nummer_id, {**lees_bestand(rij["pad"]), "bewerkt": ""})
        self.db.commit()
        return mislukt

    # ---------- hoezen ----------

    @staticmethod
    def hoes_sleutel(nummer):
        """Nummers van hetzelfde album delen dezelfde hoes."""
        if not nummer["album"]:
            return zoektekst(nummer["pad"])
        groep = nummer["albumartiest"] or os.path.dirname(nummer["pad"])
        return zoektekst(f"{groep}|{nummer['album']}")

    def bewaar_hoes(self, nummer, kant, bronbestand):
        """Kopieer je eigen scan naar de datamap. kant = 'voor' of 'achter'."""
        if kant not in HOESNAMEN:
            raise ValueError(kant)
        naam = f"{time.time_ns()}{Path(bronbestand).suffix.lower()}"
        shutil.copy2(bronbestand, self.hoezenmap / naam)
        sleutel = self.hoes_sleutel(nummer)
        self.db.execute("INSERT OR IGNORE INTO hoezen (sleutel) VALUES (?)", (sleutel,))
        self.db.execute(f"UPDATE hoezen SET {kant} = ? WHERE sleutel = ?", (naam, sleutel))
        self.db.commit()

    def zoek_hoes(self, nummer, kant):
        """Geef de afbeelding als bytes, of None.

        Volgorde: je eigen scan, dan in het muziekbestand, dan in de map.
        """
        rij = self.db.execute("SELECT voor, achter FROM hoezen WHERE sleutel = ?",
                              (self.hoes_sleutel(nummer),)).fetchone()
        if rij and rij[kant] and (self.hoezenmap / rij[kant]).is_file():
            return (self.hoezenmap / rij[kant]).read_bytes()

        try:
            beelden = TinyTag.get(nummer["pad"], image=True).images
            beeld = beelden.front_cover if kant == "voor" else beelden.back_cover
            if beeld is None and kant == "voor":
                beeld = beelden.any
                if beeld is beelden.back_cover:
                    beeld = None
            if beeld is not None:
                return beeld.data
        except Exception as fout:
            logging.info("Geen hoes in %s: %s", nummer["pad"], fout)

        mappen = [Path(nummer["pad"]).parent]
        if re.fullmatch(r"(cd|disc|disk)[\s\-_.]*\d{1,2}", mappen[0].name, re.IGNORECASE):
            mappen.append(mappen[0].parent)  # de hoes staat bij het album, boven 'CD 1'
        for map_ in mappen:
            try:
                plaatjes = {p.stem.casefold(): p for p in map_.iterdir()
                            if p.suffix.lower() in {".jpg", ".jpeg", ".png"}}
                for naam in HOESNAMEN[kant]:
                    if naam in plaatjes:
                        return plaatjes[naam].read_bytes()
            except OSError:
                pass
        return None
