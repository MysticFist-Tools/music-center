# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. Zie LICENSE en NOTICE.txt.
"""Alles wat je muziekbestanden echt verandert, staat in dit bestand.

Twee dingen:
  1. gegevens (tags) in de bestanden schrijven
  2. bestanden en mappen hernoemen volgens een patroon

Altijd eerst een plan (voorbeeld), daarna pas uitvoeren. Alles wat gebeurt komt
in een logboek, zodat de laatste actie teruggedraaid kan worden.
"""

import base64
import filecmp
import hashlib
import json
import logging
import os
import re
import shutil
import time

import mutagen
from mutagen.aiff import AIFF
from mutagen.asf import ASF
from mutagen.flac import FLAC, Picture
from mutagen.id3 import APIC, COMM, Frames
from mutagen.mp3 import MP3
from mutagen.mp4 import MP4, MP4Cover
from mutagen.oggopus import OggOpus
from mutagen.oggvorbis import OggVorbis
from mutagen.wave import WAVE

from albums import map_en_schijf, splits_album, verloren_bij_hernoemen
from bibliotheek import (BEWERKBAAR, EXTENSIES, HOESNAMEN, PRULLENMAP, heeft_beeld,
                         lees_bestand, valt_onder)
from vergelijken import ONBEKEND, ingevuld
from vergelijken import sleutel as vergelijksleutel
from taal import taal as _taal, tr

PATROONVELDEN = ["titel", "artiest", "albumartiest", "album", "jaar", "genre",
                 "nummer", "schijf", "cd", "componist"]
# Engelse namen voor de velden in een patroon ({artist} kan ook): Nederlands blijft altijd werken
PATROON_ENGELS = {"titel": "title", "artiest": "artist", "albumartiest": "albumartist",
                  "jaar": "year", "nummer": "track", "schijf": "disc", "componist": "composer"}
PATROON_ALIAS = {en: nl for nl, en in PATROON_ENGELS.items()}


def patroonnaam(veld):
    """De naam van een patroonveld zoals hij in de gekozen taal getoond wordt."""
    return PATROON_ENGELS.get(veld, veld) if _taal() == "en" else veld


def patroon_in_taal(patroon):
    """Een patroon met de veldnamen in de gekozen taal (voor de voorbeeldpatronen)."""
    return re.sub(r"\{([a-z]+)\}", lambda m: "{" + patroonnaam(m.group(1)) + "}", patroon)


def patroon_naar_nl(patroon):
    """Engelse veldnamen ({artist}) vervangen door de Nederlandse waarmee verder gerekend wordt."""
    return re.sub(r"\{\s*([A-Za-z]+)\s*\}",
                  lambda m: "{" + PATROON_ALIAS.get(m.group(1).lower(), m.group(1)) + "}"
                  if m.group(1).lower() in PATROON_ALIAS else m.group(0), patroon or "")


BEELDEXTENSIES = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff"}

GERESERVEERD = {"CON", "PRN", "AUX", "NUL",
                *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}

MAXIMUM_PAD = 255


def _als_tekst(waarde):
    return "" if waarde is None else str(waarde)


# =====================================================================
#  Logboek
# =====================================================================

def nieuwe_actie(bib):
    rij = bib.db.execute("SELECT MAX(actie) AS hoogste FROM logboek").fetchone()
    return (rij["hoogste"] or 0) + 1


def _noteer(bib, actie, soort, nummer_id, oud, nieuw):
    bib.db.execute(
        "INSERT INTO logboek (actie, tijd, soort, nummer_id, oud, nieuw) "
        "VALUES (?, ?, ?, ?, ?, ?)", (actie, time.time(), soort, nummer_id, oud, nieuw))
    bib.db.commit()  # meteen bewaren, ook als er daarna iets misgaat


def laatste_actie(bib):
    """Samenvatting van wat je kunt terugdraaien, of None."""
    rij = bib.db.execute(
        "SELECT actie, MIN(tijd) AS tijd, "
        "SUM(soort = 'verplaats') AS verplaatst, SUM(soort = 'tags') AS geschreven, "
        "SUM(soort = 'database') AS opgekuist, SUM(soort = 'dubbel') AS dubbels, "
        "SUM(soort = 'hoes') AS hoezen, SUM(soort = 'beeld') AS beelden, "
        "SUM(soort = 'uitbeeld') AS uitgehaald "
        "FROM logboek GROUP BY actie ORDER BY actie DESC LIMIT 1").fetchone()
    return dict(rij) if rij else None


# =====================================================================
#  1. Gegevens in de bestanden schrijven
# =====================================================================

ID3_FRAMES = {"titel": "TIT2", "artiest": "TPE1", "albumartiest": "TPE2",
              "album": "TALB", "nummer": "TRCK", "schijf": "TPOS", "jaar": "TDRC",
              "genre": "TCON", "componist": "TCOM"}
MP4_SLEUTELS = {"titel": "\xa9nam", "artiest": "\xa9ART", "albumartiest": "aART",
                "album": "\xa9alb", "nummer": "trkn", "schijf": "disk",
                "jaar": "\xa9day", "genre": "\xa9gen", "componist": "\xa9wrt",
                "opmerking": "\xa9cmt"}
VORBIS_SLEUTELS = {"titel": "title", "artiest": "artist", "albumartiest": "albumartist",
                   "album": "album", "nummer": "tracknumber", "schijf": "discnumber",
                   "jaar": "date", "genre": "genre", "componist": "composer",
                   "opmerking": "comment"}
ASF_SLEUTELS = {"titel": "Title", "artiest": "Author", "albumartiest": "WM/AlbumArtist",
                "album": "WM/AlbumTitle", "nummer": "WM/TrackNumber",
                "schijf": "WM/PartOfSet", "jaar": "WM/Year", "genre": "WM/Genre",
                "componist": "WM/Composer", "opmerking": "Description"}


def _open(pad):
    audio = mutagen.File(pad)
    if audio is None:
        raise ValueError(tr("text_unknown_or_damaged_file"))
    if audio.tags is None:
        audio.add_tags()
    return audio


def _soort(audio):
    if isinstance(audio, (MP3, WAVE, AIFF)):
        return "id3"
    if isinstance(audio, MP4):
        return "mp4"
    if isinstance(audio, ASF):
        return "asf"
    return "vorbis"  # flac, ogg, opus


def _lees_ruw(audio, veld):
    """De waarde precies zoals ze in het bestand staat (lijst), voor het terugdraaien."""
    soort = _soort(audio)
    if soort == "id3":
        if veld == "opmerking":
            return [t for f in audio.tags.getall("COMM") if f.desc == "" for t in f.text]
        naam = ID3_FRAMES[veld]
        frame = audio.tags.get(naam) or (audio.tags.get("TYER") if veld == "jaar" else None)
        return [str(t) for t in frame.text] if frame else []
    if soort == "mp4":
        waarden = audio.tags.get(MP4_SLEUTELS[veld], [])
        return [list(w) if isinstance(w, tuple) else w for w in waarden]
    if soort == "asf":
        return [str(w) for w in audio.tags.get(ASF_SLEUTELS[veld], [])]
    return list(audio.tags.get(VORBIS_SLEUTELS[veld], []))


def _zet_ruw(audio, veld, waarden):
    """Schrijf een lijst waarden. Een lege lijst wist het veld."""
    soort = _soort(audio)
    if soort == "id3":
        if veld == "opmerking":
            for sleutel in [k for k, f in audio.tags.items()
                            if k.startswith("COMM") and f.desc == ""]:
                del audio.tags[sleutel]
            if waarden:
                audio.tags.add(COMM(encoding=3, lang="eng", desc="", text=waarden))
            return
        naam = ID3_FRAMES[veld]
        audio.tags.delall(naam)
        if veld == "jaar":
            audio.tags.delall("TYER")
        if waarden:
            audio.tags.add(Frames[naam](encoding=3, text=waarden))
        return
    sleutel = {"mp4": MP4_SLEUTELS, "asf": ASF_SLEUTELS, "vorbis": VORBIS_SLEUTELS}[soort][veld]
    if not waarden:
        if sleutel in audio.tags:
            del audio.tags[sleutel]
    elif soort == "mp4":
        audio.tags[sleutel] = [tuple(w) if isinstance(w, list) else w for w in waarden]
    else:
        audio.tags[sleutel] = waarden


def _nieuwe_waarde(audio, veld, waarde):
    """Maak van een waarde uit de database wat het bestandstype verwacht."""
    if _als_tekst(waarde) == "":
        return []
    if veld in ("nummer", "schijf"):
        oud = _lees_ruw(audio, veld)
        if _soort(audio) == "mp4":
            totaal = oud[0][1] if oud else 0
            return [[int(waarde), totaal if totaal >= int(waarde) else 0]]
        # "3/12" blijft het totaal behouden
        if oud and "/" in str(oud[0]):
            totaal = str(oud[0]).split("/", 1)[1]
            # '1/1' mag niet '2/1' worden
            if not (totaal.isdigit() and int(totaal) < int(waarde)):
                return [f"{waarde}/{totaal}"]
    return [str(waarde)]


def _bewaar(audio):
    if _soort(audio) == "id3":
        # versie 2.3 wordt door de meeste autoradio's en Windows goed gelezen
        if _had_v24(audio.filename):
            audio.save(v2_version=4)
        else:
            audio.tags.update_to_v23()
            audio.save(v2_version=3)
    else:
        audio.save()


def _had_v24(pad):
    """Staat er nu al een ID3 2.4-kop in het bestand? Dan houden we dat zo."""
    try:
        with open(pad, "rb") as bestand:
            return bestand.read(4) == b"ID3\x04"
    except OSError:
        return False


def plan_tags(nummers, voortgang=lambda i: True):
    """Wat zou er veranderen? Alleen wat je zelf hebt aangepast wordt geschreven."""
    plan = []
    for i, nummer in enumerate(nummers):
        if not voortgang(i):
            break
        aangepast = [v for v in BEWERKBAAR if v in nummer["bewerkt"].split(",")]
        if not aangepast:
            continue
        regel = {"id": nummer["id"], "pad": nummer["pad"], "wijzigingen": {}, "fout": ""}
        if not os.path.isfile(nummer["pad"]):
            regel["fout"] = tr("text_file_not_found")
        else:
            in_bestand = lees_bestand(nummer["pad"])
            for veld in aangepast:
                oud, nieuw = _als_tekst(in_bestand[veld]), _als_tekst(nummer[veld])
                if oud != nieuw:
                    regel["wijzigingen"][veld] = (oud, nieuw)
        if regel["wijzigingen"] or regel["fout"]:
            plan.append(regel)
    return plan


def _ververs_nummer(bib, nummer_id, behouden=()):
    """Lees het bestand opnieuw in. Velden in 'behouden' blijven zoals in de database."""
    pad = bib.db.execute("SELECT pad FROM nummers WHERE id = ?", (nummer_id,)).fetchone()["pad"]
    gegevens = lees_bestand(pad)
    for veld in behouden:
        gegevens.pop(veld)
    info = os.stat(pad)
    gegevens.update(gewijzigd=info.st_mtime, grootte=info.st_size,
                    bewerkt=",".join(behouden))
    bib._werk_bij(nummer_id, gegevens)
    bib.db.commit()


def schrijf_tags(bib, plan, voortgang=lambda i: True, actie=None):
    actie = actie or nieuwe_actie(bib)
    gelukt, fouten = 0, []
    for i, regel in enumerate(plan):
        if not voortgang(i):
            break
        if regel["fout"]:
            continue
        pad = regel["pad"]
        try:
            audio = _open(pad)
            oud = {veld: _lees_ruw(audio, veld) for veld in regel["wijzigingen"]}
            for veld, (_, nieuw) in regel["wijzigingen"].items():
                _zet_ruw(audio, veld, _nieuwe_waarde(audio, veld, nieuw))
            _noteer(bib, actie, "tags", regel["id"], json.dumps(oud), pad)
            _bewaar(audio)
            nu = lees_bestand(pad)
            niet_overgenomen = [v for v, (_, nieuw) in regel["wijzigingen"].items()
                                if _als_tekst(nu[v]) != nieuw]
            _ververs_nummer(bib, regel["id"], niet_overgenomen)
            gelukt += 1
        except Exception as fout:  # een probleembestand mag de rest niet tegenhouden
            logging.warning("Schrijven mislukt voor %s: %s", pad, fout)
            fouten.append(f"{os.path.basename(pad)}: {fout}")
    return gelukt, fouten


# ---------- de voorkant in het muziekbestand zelf ----------

BEELDBAAR = (MP3, WAVE, AIFF, MP4, FLAC, OggVorbis, OggOpus)


def _beelden(audio):
    """De afbeeldingen die nu in het bestand zitten."""
    tags = audio.tags
    if _soort(audio) == "id3":
        return [f.data for f in tags.getall("APIC")] if tags is not None else []
    if _soort(audio) == "mp4":
        return [bytes(c) for c in (tags or {}).get("covr", [])]
    uit = [p.data for p in getattr(audio, "pictures", [])]
    if tags is not None:
        uit += [Picture(base64.b64decode(t)).data
                for t in tags.get("metadata_block_picture", [])]
        uit += [t.encode() for t in tags.get("coverart", [])]
    return uit


def _flac_beeld(data):
    beeld = Picture()
    beeld.type, beeld.data = 3, data  # 3 = voorkant
    beeld.mime = "image/png" if data.startswith(b"\x89PNG") else "image/jpeg"
    return beeld


def _zet_beeld(audio, data):
    """Alleen voor een bestand zonder afbeelding."""
    png = data.startswith(b"\x89PNG")
    if _soort(audio) == "id3":
        audio.tags.add(APIC(encoding=0, mime="image/png" if png else "image/jpeg",
                            type=3, desc="", data=data))
    elif _soort(audio) == "mp4":
        vorm = MP4Cover.FORMAT_PNG if png else MP4Cover.FORMAT_JPEG
        audio.tags["covr"] = [MP4Cover(data, imageformat=vorm)]
    elif isinstance(audio, FLAC):
        audio.add_picture(_flac_beeld(data))
    else:
        audio.tags["metadata_block_picture"] = [
            base64.b64encode(_flac_beeld(data).write()).decode("ascii")]


def _wis_beeld(audio, afdruk):
    """Haal alleen de afbeelding weg die wij erin zetten."""
    def van_ons(data):
        return hashlib.sha1(data).hexdigest() == afdruk

    if _soort(audio) == "id3":
        for sleutel in [k for k, f in audio.tags.items()
                        if k.startswith("APIC") and van_ons(f.data)]:
            del audio.tags[sleutel]
    elif _soort(audio) == "mp4":
        if any(van_ons(bytes(c)) for c in audio.tags.get("covr", [])):
            del audio.tags["covr"]
    elif isinstance(audio, FLAC):
        andere = [p for p in audio.pictures if not van_ons(p.data)]
        audio.clear_pictures()
        for beeld in andere:
            audio.add_picture(beeld)
    elif any(van_ons(Picture(base64.b64decode(t)).data)
             for t in audio.tags.get("metadata_block_picture", [])):
        del audio.tags["metadata_block_picture"]


def _voorkant_in_map(map_):
    try:
        namen = {os.path.splitext(n)[0].casefold(): n for n in os.listdir(map_)
                 if os.path.splitext(n)[1].lower() in (".jpg", ".jpeg", ".png")}
    except OSError:
        return None
    return next((os.path.join(map_, namen[n]) for n in HOESNAMEN["voor"] if n in namen), None)


def _albummappen(bib):
    """Mappen die van een album zijn: een enkele albumnaam, bij de meeste nummers."""
    namen = {}
    for r in bib.db.execute("SELECT pad, album FROM nummers"):
        namen.setdefault(map_en_schijf(r["pad"])[0], []).append(
            vergelijksleutel("album", r["album"]))
    wortels = {os.path.normcase(m) for m in bib.mappen()}
    return {map_ for map_, lijst in namen.items()
            if len(set(lijst) - {""}) == 1 and lijst.count("") * 2 < len(lijst)
            and os.path.normcase(map_) not in wortels
            and os.path.basename(map_) != ONBEKEND}


def plan_hoezen(bib, nummers, voortgang=lambda i: True):
    """Welke bestanden zonder afbeelding kunnen een voorkant krijgen?

    Bron: de hoes die Music Center bewaarde, anders die in de map van het album.
    """
    bewaard = {r["sleutel"]: r["voor"] for r in bib.db.execute("SELECT * FROM hoezen")}
    albummappen = _albummappen(bib)
    in_map, plan = {}, []
    for i, nummer in enumerate(nummers):
        if not voortgang(i):
            break
        bron = None
        naam = bewaard.get(bib.hoes_sleutel(nummer))
        albummap = map_en_schijf(nummer["pad"])[0]
        if naam and (bib.hoezenmap / naam).is_file():
            bron = str(bib.hoezenmap / naam)
        # in een verzamelmap hoort folder.jpg niet bij een bepaald nummer
        elif albummap in albummappen and ingevuld(nummer["album"]):
            for map_ in (os.path.dirname(nummer["pad"]), albummap):
                if map_ not in in_map:
                    in_map[map_] = _voorkant_in_map(map_)
                bron = bron or in_map[map_]
        if not bron:
            continue
        try:
            audio = mutagen.File(nummer["pad"])
            if not isinstance(audio, BEELDBAAR) or _beelden(audio):
                continue
            plan.append({"id": nummer["id"], "pad": nummer["pad"], "bron": bron,
                         "bytes": os.path.getsize(bron)})
        except Exception as fout:
            logging.warning("Niet te lezen voor een hoes: %s (%s)", nummer["pad"], fout)
    return plan


def _nieuwe_grootte(bib, nummer_id, pad):
    info = os.stat(pad)
    bib.db.execute("UPDATE nummers SET gewijzigd = ?, grootte = ?, beeld_in_bestand = ? "
                   "WHERE id = ?", (info.st_mtime, info.st_size, heeft_beeld(pad), nummer_id))
    bib.db.commit()


def schrijf_hoezen(bib, plan, voortgang=lambda i: True, actie=None):
    actie = actie or nieuwe_actie(bib)
    gelukt, fouten = 0, []
    for i, regel in enumerate(plan):
        if not voortgang(i):
            break
        pad = regel["pad"]
        try:
            with open(regel["bron"], "rb") as bestand:
                data = bestand.read()
            if not data.startswith((b"\x89PNG", b"\xff\xd8")):
                raise ValueError(tr("text_the_cover_is_not_a"))
            audio = _open(pad)
            if _beelden(audio):
                continue
            _zet_beeld(audio, data)
            _noteer(bib, actie, "beeld", regel["id"], hashlib.sha1(data).hexdigest(), pad)
            _bewaar(audio)
            _nieuwe_grootte(bib, regel["id"], pad)
            gelukt += 1
        except Exception as fout:  # een probleembestand mag de rest niet tegenhouden
            logging.warning("Hoes niet in %s gezet: %s", pad, fout)
            fouten.append(f"{os.path.basename(pad)}: {fout}")
    return gelukt, fouten


# ---------- afbeeldingen weer uit de bestanden halen ----------

def _alle_beelden(audio):
    """Alle afbeeldingen met hun soort (3 = voorkant, 4 = achterkant)."""
    tags = audio.tags
    if tags is None and not getattr(audio, "pictures", None):
        return []
    if _soort(audio) == "id3":
        return [{"soort": int(f.type), "mime": f.mime, "naam": f.desc, "data": f.data}
                for f in tags.getall("APIC")]
    if _soort(audio) == "mp4":
        return [{"soort": 3, "naam": "", "data": bytes(c),
                 "mime": "image/png" if c.imageformat == MP4Cover.FORMAT_PNG else "image/jpeg"}
                for c in tags.get("covr", [])]
    beelden = list(getattr(audio, "pictures", []))
    if tags is not None:
        beelden += [Picture(base64.b64decode(t))
                    for t in tags.get("metadata_block_picture", [])]
    return [{"soort": int(p.type), "mime": p.mime, "naam": p.desc, "data": p.data}
            for p in beelden]


def _wis_alle_beelden(audio):
    if _soort(audio) == "id3":
        audio.tags.delall("APIC")
    elif _soort(audio) == "mp4":
        audio.tags.pop("covr", None)
    else:
        if isinstance(audio, FLAC):
            audio.clear_pictures()
        if audio.tags is not None and "metadata_block_picture" in audio.tags:
            del audio.tags["metadata_block_picture"]


def _zet_beelden_terug(audio, beelden):
    if _soort(audio) == "id3":
        for b in beelden:
            audio.tags.add(APIC(encoding=1, mime=b["mime"], type=b["soort"],
                                desc=b["naam"], data=b["data"]))
        return
    if _soort(audio) == "mp4":
        audio.tags["covr"] = [MP4Cover(
            b["data"], imageformat=MP4Cover.FORMAT_PNG if b["mime"] == "image/png"
            else MP4Cover.FORMAT_JPEG) for b in beelden]
        return
    als_beeld = []
    for b in beelden:
        beeld = Picture()
        beeld.type, beeld.mime, beeld.desc, beeld.data = b["soort"], b["mime"], b["naam"], b["data"]
        als_beeld.append(beeld)
    if isinstance(audio, FLAC):
        for beeld in als_beeld:
            audio.add_picture(beeld)
    else:
        audio.tags["metadata_block_picture"] = [
            base64.b64encode(p.write()).decode("ascii") for p in als_beeld]


def _per_kant(beelden):
    """{'voor': data, 'achter': data} voor zover het echt jpg of png is."""
    bruikbaar = [b for b in beelden if b["data"].startswith((b"\x89PNG", b"\xff\xd8"))]
    achter = [b["data"] for b in bruikbaar if b["soort"] == 4]
    voor = ([b["data"] for b in bruikbaar if b["soort"] == 3]
            or [b["data"] for b in bruikbaar if b["soort"] != 4])
    return {kant: lijst[0] for kant, lijst in (("voor", voor), ("achter", achter)) if lijst}


def _kant_in_map(map_, kant):
    try:
        return any(os.path.splitext(n)[0].casefold() in HOESNAMEN[kant]
                   and os.path.splitext(n)[1].lower() in (".jpg", ".jpeg", ".png")
                   for n in os.listdir(map_))
    except OSError:
        return False


def _bewaarde_hoes(bib, nummer, kant):
    rij = bib.db.execute(f"SELECT {kant} AS naam FROM hoezen WHERE sleutel = ?",
                         (bib.hoes_sleutel(nummer),)).fetchone()
    if rij and rij["naam"] and (bib.hoezenmap / rij["naam"]).is_file():
        return str(bib.hoezenmap / rij["naam"])
    return None


def plan_uithalen(bib, nummers, voortgang=lambda i: True):
    """Welke bestanden hebben een afbeelding, en welke hoes moet eerst veilig staan?"""
    albummappen = _albummappen(bib)
    gepland, plan = set(), []
    for i, nummer in enumerate(nummers):
        if not voortgang(i):
            break
        try:
            audio = mutagen.File(nummer["pad"])
            if not isinstance(audio, BEELDBAAR):
                continue
            beelden = _alle_beelden(audio)
        except Exception as fout:
            logging.warning("Niet te lezen: %s (%s)", nummer["pad"], fout)
            continue
        if not beelden:
            continue
        albummap = map_en_schijf(nummer["pad"])[0]
        if albummap not in albummappen or not ingevuld(nummer["album"]):
            albummap = None  # verzamelmap: de hoes blijft alleen in Music Center
        regel = {"id": nummer["id"], "pad": nummer["pad"], "nummer": nummer,
                 "albummap": albummap, "bytes": sum(len(b["data"]) for b in beelden),
                 "in_map": [], "in_programma": []}
        for kant in _per_kant(beelden):
            waar = albummap or bib.hoes_sleutel(nummer)
            if (waar, kant) in gepland:
                continue
            if albummap and not _kant_in_map(albummap, kant):
                regel["in_map"].append(kant)
                gepland.add((waar, kant))
            elif not albummap and not _bewaarde_hoes(bib, nummer, kant):
                regel["in_programma"].append(kant)
                gepland.add((waar, kant))
        plan.append(regel)
    return plan


def haal_beelden_uit(bib, plan, voortgang=lambda i: True):
    """Eerst de hoes veilig zetten, dan pas uit het bestand halen."""
    actie = nieuwe_actie(bib)
    reserve = bib.datamap / "uit_bestanden"  # voor Ongedaan maken; elk beeld een keer
    reserve.mkdir(exist_ok=True)
    gelukt, fouten = 0, []
    for i, regel in enumerate(plan):
        if not voortgang(i):
            break
        pad, nummer, albummap = regel["pad"], regel["nummer"], regel["albummap"]
        try:
            audio = _open(pad)
            beelden = _alle_beelden(audio)
            if not beelden:
                continue
            for kant, data in _per_kant(beelden).items():
                if albummap and not _kant_in_map(albummap, kant):
                    bron = (_bewaarde_hoes(bib, nummer, kant)
                            or zet_hoes(bib, actie, [nummer], kant, data))
                    bewaar_in_albummap(bib, actie, albummap, kant, bron)
                    if not _kant_in_map(albummap, kant):
                        raise OSError(tr("text_the_cover_could_not_be"))
                    geef_hoes_vrij(bib, [nummer], kant, albummap)
                elif not albummap and not _bewaarde_hoes(bib, nummer, kant):
                    zet_hoes(bib, actie, [nummer], kant, data)
            lijst = []
            for b in beelden:
                afdruk = hashlib.sha1(b["data"]).hexdigest()
                if not (reserve / afdruk).is_file():
                    (reserve / afdruk).write_bytes(b["data"])
                lijst.append({"soort": b["soort"], "mime": b["mime"], "naam": b["naam"],
                              "afdruk": afdruk})
            _wis_alle_beelden(audio)
            _noteer(bib, actie, "uitbeeld", regel["id"], json.dumps(lijst), pad)
            _bewaar(audio)
            _nieuwe_grootte(bib, regel["id"], pad)
            gelukt += 1
        except Exception as fout:  # een probleembestand mag de rest niet tegenhouden
            logging.warning("Afbeelding niet uit %s gehaald: %s", pad, fout)
            fouten.append(f"{os.path.basename(pad)}: {fout}")
    return gelukt, fouten


# =====================================================================
#  2. Bestanden en mappen hernoemen
# =====================================================================

def veilige_naam(tekst, limiet=100):
    """Maak van tekst een naam die Windows aanvaardt."""
    tekst = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", tekst)
    tekst = " ".join(tekst.split()).strip(" .")
    tekst = tekst[:limiet].rstrip(" .")
    if tekst.split(".")[0].strip().upper() in GERESERVEERD:
        tekst = "_" + tekst
    return tekst


def vul_patroon(patroon, nummer, onbekend=False):
    """Vervang {veld} door de waarde. Geeft (tekst, lijst van ontbrekende velden)."""
    ontbreekt = []

    def vervang(treffer):
        veld = treffer.group(1).strip().lower()
        veld = PATROON_ALIAS.get(veld, veld)
        if veld not in PATROONVELDEN:
            raise ValueError(tr("text_unknown_field").format(treffer.group(1)))
        if veld == "cd":  # alleen bij een album met meerdere cd's, anders niets
            return nummer.get("_cd", "")
        waarde = nummer[veld]
        if veld == "albumartiest" and not waarde:
            waarde = nummer["artiest"]
        if veld in ("nummer", "schijf") and waarde is not None:
            waarde = f"{int(waarde):02d}" if veld == "nummer" else str(waarde)
        waarde = veilige_naam(_als_tekst(waarde))
        if not waarde:
            ontbreekt.append(veld)
            waarde = "Onbekend" if onbekend else ""
        return waarde

    return re.sub(r"\{([^{}]*)\}", vervang, patroon), ontbreekt


def _eigenaar_album(nummer):
    return (vergelijksleutel("artiest", nummer["albumartiest"] or nummer["artiest"]),
            vergelijksleutel("album", nummer["album"]))


def _map_album(nummer):
    return (os.path.normcase(map_en_schijf(nummer["pad"])[0]),
            vergelijksleutel("album", nummer["album"]))


def _albumkenmerken(bib):
    """Kijkt naar de hele collectie, ook als je maar een deel selecteerde.

    Geeft (albums met meerdere cd's, albums in een map met meerdere artiesten).
    """
    meerdere, artiesten = set(), {}
    for n in bib.db.execute("SELECT pad, artiest, albumartiest, album, schijf FROM nummers"):
        if not ingevuld(n["album"]):
            continue
        if n["schijf"] and int(n["schijf"]) > 1:
            meerdere.add(_eigenaar_album(n))
        artiesten.setdefault(_map_album(n), set()).add(_eigenaar_album(n)[0])
    return meerdere, {k for k, wie in artiesten.items() if len(wie) > 1}


def plan_namen(bib, nummers, bestandspatroon, mappatroon="", onbekend=False,
               niet_in_bestand=(), doelwortel=""):
    """Bereken de nieuwe namen. Er verandert nog niets.

    Leeg bestandspatroon = naam behouden. Leeg mappatroon = in dezelfde map laten.
    Nieuwe mappen komen onder 'doelwortel': je muziekmap of een map daarin (ook een nieuwe).
    Zonder doelwortel is dat de muziekmap waar het nummer nu in staat.
    """
    bestandspatroon = patroon_naar_nl(bestandspatroon)
    mappatroon = patroon_naar_nl(mappatroon)
    muziekmappen = bib.mappen()
    doelwortel = os.path.normpath(doelwortel.strip()) if (doelwortel or "").strip() else ""
    if doelwortel and mappatroon.strip() and not any(
            valt_onder(doelwortel, m) for m in muziekmappen):
        raise ValueError(tr("text_the_target_folder_must_be"))
    bezet = set()
    plan = []
    meerdere_cds, gemengd = _albumkenmerken(bib)
    in_mappen = mappatroon.strip().lower()
    for nummer in nummers:
        oud = nummer["pad"]
        regel = {"id": nummer["id"], "oud": oud, "nieuw": oud, "status": "", "doen": False,
                 "wortel": max((m for m in muziekmappen if valt_onder(oud, m)),
                               key=len, default=os.path.dirname(oud))}
        plan.append(regel)
        if not os.path.isfile(oud):
            regel["status"] = tr("text_file_not_found")
            continue
        if nummer["id"] in niet_in_bestand:
            regel["status"] = tr("text_skipped_the_data_is_not")
            continue

        ontbreekt = []
        stam, extensie = os.path.splitext(os.path.basename(oud))
        naampatroon = bestandspatroon.strip()
        if not nummer["nummer"]:  # geen tracknummer: dan gewoon zonder, niet overslaan
            naampatroon = re.sub(r"\{nummer\}\s*[-–._]?\s*", "", naampatroon,
                                 flags=re.IGNORECASE).strip(" -–._")
        if "{cd}" in in_mappen:
            if _eigenaar_album(nummer) in meerdere_cds:
                if not nummer["schijf"]:
                    regel["status"] = tr("text_skipped_disc_number_unknown")
                    continue
                nummer = {**nummer, "_cd": f"CD {int(nummer['schijf'])}"}
        # een album met meerdere artiesten en geen albumartiest: weten we niet wie de
        # eigenaar is, dus ---ONBEKEND--- (vul later Albumartiest in en ordenen kan opnieuw)
        eigenaar_onbekend = ("{albumartiest}" in in_mappen and not ingevuld(nummer["albumartiest"])
                             and ingevuld(nummer["album"]) and _map_album(nummer) in gemengd)
        # zonder artiest of album gaat het nummer toch mee, naar de map ONBEKEND
        voor_map, kaart, onvolledig = nummer, mappatroon.strip(), False
        if kaart:
            artiest = ingevuld(nummer["artiest"])
            eigenaar = ingevuld(nummer["albumartiest"]) or (
                "" if eigenaar_onbekend else artiest)
            album = ingevuld(nummer["album"])
            voor_map = {**nummer, "artiest": artiest or ONBEKEND,
                        "albumartiest": eigenaar or ONBEKEND, "album": album or ONBEKEND}
            for veld, waarde in (("artiest", artiest), ("albumartiest", eigenaar),
                                 ("album", album)):
                if not waarde and "{" + veld + "}" in in_mappen:
                    onvolledig = True
                    kaart = re.sub(r"\{" + veld + r"\}", "", kaart, flags=re.IGNORECASE)
        origineel = stam
        if naampatroon:
            tekst, mist = vul_patroon(naampatroon, nummer, onbekend)
            stam = veilige_naam(tekst, 150)
            if onvolledig and not onbekend and (mist or not stam):
                stam = origineel  # dan alleen verhuizen
            else:
                ontbreekt += mist
        doelmap = os.path.dirname(oud)
        if mappatroon.strip():
            delen = []
            for stuk in re.split(r"[\\/]+", mappatroon.strip()):
                tekst, mist = vul_patroon(stuk, voor_map, onbekend)
                ontbreekt += mist
                deel = veilige_naam(tekst)
                if deel:
                    delen.append(deel)  # ook twee keer ---ONBEKEND---: de opbouw blijft gelijk
            doelmap = os.path.join(doelwortel or regel["wortel"], *delen)

        if ontbreekt and not onbekend:
            regel["status"] = tr("text_skipped_missing") + ", ".join(sorted(patroonnaam(v) for v in set(ontbreekt)))
            continue
        if not stam:
            regel["status"] = tr("text_skipped_empty_name")
            continue

        nieuw = os.path.join(doelmap, stam + extensie)
        if nieuw != oud:
            kwijt = verloren_bij_hernoemen(nummer, naampatroon, kaart)
            if kwijt and onvolledig:
                # de oude naam is de enige aanwijzing: die houden we, alleen verhuizen
                stam = origineel
                nieuw = os.path.join(doelmap, stam + extensie)
            elif kwijt and (bestandspatroon.strip() or mappatroon.strip()):
                regel["status"] = (tr("text_skipped_first_use_check_albums") +
                                   ", ".join(kwijt) + tr("text_is_only_in_the_name"))
                continue
        volgnummer = 1
        while nieuw != oud and (nieuw.casefold() in bezet or (
                os.path.exists(nieuw) and not os.path.samefile(nieuw, oud))):
            volgnummer += 1
            nieuw = os.path.join(doelmap, f"{stam} ({volgnummer}){extensie}")
        bezet.add(nieuw.casefold())

        if nieuw == oud:
            regel["status"] = tr("text_already_fine")
        elif len(nieuw) > MAXIMUM_PAD:
            regel["status"] = tr("text_skipped_path_too_long")
        else:
            regel.update(nieuw=nieuw, doen=True,
                         status=tr("text_name_already_existed_numbered") if volgnummer > 1 else "ok")
    return plan


def _verplaats(bron, doel):
    """Hernoem zonder ooit een ander bestand te overschrijven."""
    if os.path.exists(doel) and not os.path.samefile(bron, doel):
        raise FileExistsError(tr("text_a_file_already_exists").format(doel))
    os.makedirs(os.path.dirname(doel), exist_ok=True)
    os.rename(bron, doel)


def _zet_pad(bib, nummer_id, nieuw):
    rij = dict(bib.db.execute("SELECT * FROM nummers WHERE id = ?", (nummer_id,)).fetchone())
    oude_sleutel = bib.hoes_sleutel(rij)
    nieuwe_sleutel = bib.hoes_sleutel({**rij, "pad": nieuw})
    bib.db.execute("DELETE FROM nummers WHERE pad = ? AND id <> ?", (nieuw, nummer_id))
    bib.db.execute("UPDATE nummers SET pad = ? WHERE id = ?", (nieuw, nummer_id))
    if oude_sleutel != nieuwe_sleutel:  # eigen scan verhuist mee
        bib.db.execute(
            "INSERT OR IGNORE INTO hoezen (sleutel, voor, achter) "
            "SELECT ?, voor, achter FROM hoezen WHERE sleutel = ?",
            (nieuwe_sleutel, oude_sleutel))


def _ruim_lege_mappen_op(mappen, grenzen):
    """Verwijder mappen die leeg achterblijven, maar nooit je muziekmap zelf."""
    for map_ in sorted(mappen, key=len, reverse=True):
        while any(valt_onder(map_, g) and os.path.normcase(map_) != os.path.normcase(g)
                  for g in grenzen):
            try:
                os.rmdir(map_)  # lukt alleen als de map echt leeg is
            except OSError:
                break
            map_ = os.path.dirname(map_)


def _albummap(map_):
    """De map van het album: bij 'Album/CD 2' is dat 'Album'."""
    boven = map_en_schijf(os.path.join(map_, "x"))[0]
    return boven if os.path.isdir(boven) else map_


def _staat_muziek(map_):
    return any(os.path.splitext(naam)[1].lower() in EXTENSIES
               for _, _, namen in os.walk(map_) for naam in namen)


def _neem_hoezen_mee(bib, actie, verhuizingen, tik):
    """Is alle muziek uit een map naar een album verhuisd, dan gaan de plaatjes mee."""
    doel_per_bron = {}
    for bronmap, doelmappen in verhuizingen.items():
        doelen = {_albummap(d) for d in doelmappen}
        for bron in {bronmap, _albummap(bronmap)}:
            doel_per_bron.setdefault(bron, set()).update(doelen)
    muziekmappen = {os.path.normcase(m) for m in bib.mappen()}
    for bronmap, doelen in sorted(doel_per_bron.items(), key=lambda p: len(p[0]), reverse=True):
        tik()  # het scherm blijft reageren
        # bij twijfel (meerdere albums, of er blijft muziek achter) niets meenemen
        if len(doelen) != 1 or os.path.normcase(bronmap) in muziekmappen \
                or any(os.path.basename(m) == ONBEKEND for m in (bronmap, *doelen)) \
                or not os.path.isdir(bronmap) or _staat_muziek(bronmap):
            continue
        doelmap = next(iter(doelen))
        for naam in os.listdir(bronmap):
            if os.path.splitext(naam)[1].lower() not in BEELDEXTENSIES:
                continue
            bron, doel = os.path.join(bronmap, naam), os.path.join(doelmap, naam)
            if os.path.exists(doel):
                continue
            try:
                _verplaats(bron, doel)
                _noteer(bib, actie, "plaatje", None, bron, doel)
            except OSError as fout:
                logging.warning("Plaatje niet meegenomen (%s): %s", bron, fout)


def eigen_albummap(bib, nummers):
    """De map van dit album, als daar geen andere muziek in staat. Anders None."""
    mappen = {map_en_schijf(n["pad"])[0] for n in nummers}
    if len(mappen) != 1:
        return None
    map_ = mappen.pop()
    if os.path.basename(map_) == ONBEKEND or not os.path.isdir(map_) or \
            os.path.normcase(map_) in {os.path.normcase(m) for m in bib.mappen()}:
        return None
    ids = {n["id"] for n in nummers}
    for rij in bib.db.execute("SELECT id, pad FROM nummers"):
        if rij["id"] not in ids and valt_onder(rij["pad"], map_):
            return None
    return map_


def heeft_hoes(bib, nummers, kant):
    """Koos je al een hoes, of staat er al een in de map van dit album?"""
    if kant not in ("voor", "achter"):
        raise ValueError(kant)
    for sleutel in {bib.hoes_sleutel(n) for n in nummers}:
        rij = bib.db.execute(f"SELECT {kant} AS naam FROM hoezen WHERE sleutel = ?",
                             (sleutel,)).fetchone()
        if rij and rij["naam"] and (bib.hoezenmap / rij["naam"]).is_file():
            return True
    mappen = {map_en_schijf(n["pad"])[0] for n in nummers}
    mappen |= {os.path.dirname(n["pad"]) for n in nummers}
    for map_ in mappen:
        try:
            for naam in os.listdir(map_):
                stam, extensie = os.path.splitext(naam)
                if stam.casefold() in HOESNAMEN[kant] and extensie.lower() in BEELDEXTENSIES:
                    return True
        except OSError:
            pass
    return False


# 0 was 'twijfel' volgens de oude, te strenge controle: die proberen we opnieuw
UITKOMSTEN = (None, "gelukt", "los", "twijfel", "bekeken")  # bekeken: door jou zelf afgehandeld


def _afdruk(leden):
    """Verandert er iets aan titel, artiest, album of nummering, dan is de afdruk anders."""
    gegevens = sorted([n["id"]] + [str(n[v] or "") for v in
                      ("titel", "artiest", "album", "nummer", "schijf")] for n in leden)
    return hashlib.sha1(json.dumps(gegevens).encode()).hexdigest()


def _tabel_bekeken(bib):
    bib.db.execute("CREATE TABLE IF NOT EXISTS online_bekeken "
                   "(afdruk TEXT PRIMARY KEY, gelukt INTEGER, tijd REAL)")


def onthoud_bekeken(bib, leden, uitkomst):
    """uitkomst: 'twijfel', 'gelukt' of 'los' (overgeslagen losse liedjes)."""
    _tabel_bekeken(bib)
    bib.db.execute("INSERT OR REPLACE INTO online_bekeken VALUES (?, ?, ?)",
                   (_afdruk(leden), UITKOMSTEN.index(uitkomst), time.time()))
    bib.db.commit()


def zelf_bekeken(bib, leden):
    """Heb je dit album zelf al behandeld (Overnemen of Overslaan) in het online-venster?"""
    _tabel_bekeken(bib)
    rij = bib.db.execute("SELECT gelukt FROM online_bekeken WHERE afdruk = ?",
                         (_afdruk(leden),)).fetchone()
    return bool(rij) and UITKOMSTEN[rij[0]] == "bekeken"


def online_gevonden(bib):
    """Albums waarvoor eerder online een hoes is overgenomen (staat in het logboek)."""
    return {r[0] for r in bib.db.execute(
        "SELECT nieuw FROM logboek WHERE soort = 'hoes' AND actie NOT IN "
        "(SELECT actie FROM logboek WHERE soort = 'uitbeeld')")}


def hoezen_in_orde(bib, leden, gevonden):
    """Voor- en achterkant zijn er, of we zochten al en er was alleen een voorkant."""
    return heeft_hoes(bib, leden, "voor") and (
        any(bib.hoes_sleutel(n) in gevonden for n in leden)
        or heeft_hoes(bib, leden, "achter"))


def eerder_bekeken(bib, leden):
    """'gelukt', 'twijfel', 'los', of None als er online nog iets te halen kan zijn."""
    if hoezen_in_orde(bib, leden, online_gevonden(bib)):
        return "gelukt"
    _tabel_bekeken(bib)
    rij = bib.db.execute("SELECT gelukt FROM online_bekeken WHERE afdruk = ?",
                         (_afdruk(leden),)).fetchone()
    return UITKOMSTEN[rij[0]] if rij else None


def bewaar_in_albummap(bib, actie, map_, kant, bron, vervangen=False):
    """Zet de hoes als folder.jpg of back.jpg bij de muziek. Niets wordt gewist."""
    try:
        bestaande = [os.path.join(map_, naam) for naam in os.listdir(map_)
                     if os.path.splitext(naam)[0].casefold() in HOESNAMEN[kant]
                     and os.path.splitext(naam)[1].lower() in BEELDEXTENSIES]
        if bestaande:
            if not vervangen or any(filecmp.cmp(p, bron, shallow=False) for p in bestaande):
                return
            for pad in bestaande:  # de vorige blijft bewaard onder een andere naam
                stam, extensie = os.path.splitext(pad)
                opzij, teller = f"{stam} (oud){extensie}", 1
                while os.path.exists(opzij):
                    teller += 1
                    opzij = f"{stam} (oud {teller}){extensie}"
                _verplaats(pad, opzij)
                _noteer(bib, actie, "plaatje", None, pad, opzij)
        naam = ("folder" if kant == "voor" else "back") + os.path.splitext(bron)[1]
        doel = os.path.join(map_, naam)
        shutil.copyfile(bron, doel)
        _noteer(bib, actie, "kopie", None, str(bron), doel)
    except OSError as fout:
        logging.warning("Hoes niet in de albummap gezet (%s): %s", map_, fout)


# ---------------------------------------------------------------------
#  Eigen hoezenkopieen (data\hoezen) opruimen
#  Staat dezelfde hoes al in de albummap, dan is de kopie in Music Center overbodig: het
#  programma haalt de hoes dan uit de albummap. Er wordt alleen in data\hoezen gewist, nooit
#  in je muziekmappen, en alleen als de afbeelding daar byte voor byte identiek staat.
# ---------------------------------------------------------------------

def _hoes_staat_in_map(map_, kant, bron):
    """Staat precies deze afbeelding al als hoes (folder.jpg, back.jpg, ...) in de albummap?"""
    try:
        for naam in os.listdir(map_):
            stam, extensie = os.path.splitext(naam)
            if stam.casefold() in HOESNAMEN[kant] and extensie.lower() in BEELDEXTENSIES \
                    and filecmp.cmp(os.path.join(map_, naam), bron, shallow=False):
                return True
    except OSError:
        pass
    return False


def _wis_eigen_hoes(bib, sleutel, kant, naam):
    """Haalt de koppeling weg; het bestand zelf alleen als geen enkel album het nog gebruikt."""
    bib.db.execute(f"UPDATE hoezen SET {kant} = NULL WHERE sleutel = ? AND {kant} = ?",
                   (sleutel, naam))
    if not bib.db.execute("SELECT 1 FROM hoezen WHERE voor = ? OR achter = ?",
                          (naam, naam)).fetchone():
        try:
            (bib.hoezenmap / naam).unlink()
        except FileNotFoundError:
            pass
        except OSError as fout:
            logging.warning("Eigen hoes niet gewist (%s): %s", naam, fout)


def geef_hoes_vrij(bib, nummers, kant, map_):
    """Na het neerzetten in de albummap: is de hoes daar identiek, dan wissen we de eigen kopie.
    Een hoes die alleen in Music Center bewaard wordt (verzamelmap) blijft gewoon staan."""
    vrij = 0
    for sleutel in {bib.hoes_sleutel(n) for n in nummers}:
        rij = bib.db.execute(f"SELECT {kant} AS naam FROM hoezen WHERE sleutel = ?",
                             (sleutel,)).fetchone()
        naam = rij["naam"] if rij else None
        if naam and (bib.hoezenmap / naam).is_file() \
                and _hoes_staat_in_map(map_, kant, str(bib.hoezenmap / naam)):
            _wis_eigen_hoes(bib, sleutel, kant, naam)
            vrij += 1
    if vrij:
        bib.db.commit()
    return vrij


def plan_eigen_hoezen_opruimen(bib, voortgang=lambda i: True):
    """Welke bestanden in data\\hoezen zijn overbodig? Geeft {'dubbel': [...], 'wees': [...]}.

    dubbel: de hoes van een album dat op een eigen plek in je collectie staat en waarvan dezelfde
            afbeelding al in die albummap staat (bij elke map waar het album staat).
    wees:   bestanden waar geen enkel album nog naar verwijst."""
    rijen = [dict(r) for r in bib.db.execute("SELECT * FROM hoezen")]
    verwezen = {r[k] for r in rijen for k in ("voor", "achter") if r[k]}
    per_map, per_sleutel = {}, {}
    for n in bib.db.execute("SELECT pad, album, albumartiest FROM nummers"):
        n = dict(n)
        map_ = map_en_schijf(n["pad"])[0]
        per_map[map_] = per_map.get(map_, 0) + 1
        mappen = per_sleutel.setdefault(bib.hoes_sleutel(n), {})
        mappen[map_] = mappen.get(map_, 0) + 1
    boven = set()           # mappen met nog muziek in een submap zijn geen albummap
    for map_ in per_map:
        ouder = os.path.dirname(map_)
        while ouder != os.path.dirname(ouder) and os.path.normcase(ouder) not in boven:
            boven.add(os.path.normcase(ouder))
            ouder = os.path.dirname(ouder)
    boven.update(os.path.normcase(m) for m in bib.mappen())

    def albummap_van(sleutel):
        """Alle mappen van dit album, of None als er een twijfelgeval bij zit."""
        mappen = per_sleutel.get(sleutel)
        if not mappen:
            return None
        for map_, aantal in mappen.items():
            if os.path.normcase(map_) in boven or os.path.basename(map_) == ONBEKEND \
                    or not os.path.isdir(map_) or per_map.get(map_) != aantal:
                return None     # verzamelmap of gemengde map: de hoes hoort daar niet bij
        return list(mappen)

    dubbel, gezien = [], set()
    for i, rij in enumerate(rijen):
        if not voortgang(i):
            break
        mappen = None
        for kant in ("voor", "achter"):
            naam = rij[kant]
            bron = bib.hoezenmap / naam if naam else None
            if not naam or not bron.is_file():
                continue
            if mappen is None:
                mappen = albummap_van(rij["sleutel"]) or []
            if mappen and all(_hoes_staat_in_map(m, kant, str(bron)) for m in mappen):
                dubbel.append({"sleutel": rij["sleutel"], "kant": kant, "naam": naam,
                               "mappen": mappen, "bytes": bron.stat().st_size})
                gezien.add(naam)
    wees = []
    try:
        for bestand in bib.hoezenmap.iterdir():
            if bestand.is_file() and bestand.name not in verwezen \
                    and bestand.suffix.lower() in BEELDEXTENSIES:
                wees.append({"naam": bestand.name, "bytes": bestand.stat().st_size})
    except OSError as fout:
        logging.warning("Map met hoezen niet te lezen: %s", fout)
    return {"dubbel": dubbel, "wees": wees}


def eigen_hoezen_tellen(plan):
    """(aantal bestanden, bytes) dat het plan vrijmaakt; een bestand dat twee keer voorkomt telt een keer."""
    grootte = {r["naam"]: r["bytes"] for r in plan["dubbel"] + plan["wees"]}
    return len(grootte), sum(grootte.values())


def ruim_eigen_hoezen_op(bib, plan, voortgang=lambda i: True):
    """Voert het plan uit. Controleert nog eens of de hoes echt in de albummap staat.
    Geeft (aantal bestanden gewist, bytes vrijgemaakt)."""
    gewist, bytes_ = 0, 0
    werk = plan["dubbel"] + plan["wees"]
    for i, regel in enumerate(werk):
        if not voortgang(i):
            break
        naam = regel["naam"]
        bron = bib.hoezenmap / naam
        if not bron.is_file():
            continue
        if "sleutel" in regel:
            if not all(_hoes_staat_in_map(m, regel["kant"], str(bron)) for m in regel["mappen"]):
                continue                 # intussen veranderd: laten staan
            _wis_eigen_hoes(bib, regel["sleutel"], regel["kant"], naam)
        elif not bib.db.execute("SELECT 1 FROM hoezen WHERE voor = ? OR achter = ?",
                                (naam, naam)).fetchone():
            try:
                bron.unlink()
            except OSError as fout:
                logging.warning("Eigen hoes niet gewist (%s): %s", naam, fout)
        if not bron.exists():
            gewist += 1
            bytes_ += regel["bytes"]
    bib.db.commit()
    return gewist, bytes_


def _hoezen_in_albummappen(bib, actie, ids, tik):
    """Na het ordenen: wat Music Center als hoes heeft, komt ook in de albummap."""
    bewaard = {r["sleutel"]: r for r in bib.db.execute("SELECT * FROM hoezen")}
    if not bewaard:
        return
    per_map, verplaatst = {}, set()
    for n in map(dict, bib.db.execute("SELECT * FROM nummers")):
        map_ = map_en_schijf(n["pad"])[0]
        per_map.setdefault(map_, []).append(n)
        if n["id"] in ids:
            verplaatst.add(map_)
    # mappen met nog muziek in een submap zijn geen albummap (een keer berekenen)
    boven = set()
    for map_ in per_map:
        ouder = os.path.dirname(map_)
        while ouder != os.path.dirname(ouder) and os.path.normcase(ouder) not in boven:
            boven.add(os.path.normcase(ouder))
            ouder = os.path.dirname(ouder)
    boven.update(os.path.normcase(m) for m in bib.mappen())
    klaar = []
    for map_ in verplaatst:
        tik()
        leden = per_map[map_]
        albums = {vergelijksleutel("album", n["album"]) for n in leden}
        if len(albums) != 1 or "" in albums or os.path.normcase(map_) in boven \
                or os.path.basename(map_) == ONBEKEND \
                or not os.path.isdir(map_):
            continue
        for kant in ("voor", "achter"):
            for n in leden:
                rij = bewaard.get(bib.hoes_sleutel(n))
                if rij and rij[kant] and (bib.hoezenmap / rij[kant]).is_file():
                    bewaar_in_albummap(bib, actie, map_, kant, str(bib.hoezenmap / rij[kant]))
                    klaar.append((leden, kant, map_))
                    break
    for leden, kant, map_ in klaar:   # pas nu: elke map heeft zijn kopie al gekregen
        geef_hoes_vrij(bib, leden, kant, map_)


def voer_namen_uit(bib, plan, voortgang=lambda i: True):
    actie = nieuwe_actie(bib)
    gelukt, fouten = 0, []
    verhuizingen = {}
    wortels = set()
    verplaatst = set()
    for i, regel in enumerate(plan):
        if not voortgang(i):
            break
        if not regel["doen"]:
            continue
        oud, nieuw = regel["oud"], regel["nieuw"]
        try:
            _verplaats(oud, nieuw)
        except OSError as fout:
            logging.warning("Hernoemen mislukt voor %s: %s", oud, fout)
            fouten.append(f"{os.path.basename(oud)}: {fout}")
            continue
        _zet_pad(bib, regel["id"], nieuw)
        _noteer(bib, actie, "verplaats", regel["id"], oud, nieuw)
        gelukt += 1
        verplaatst.add(regel["id"])
        wortels.add(regel["wortel"])
        if os.path.dirname(oud) != os.path.dirname(nieuw):
            verhuizingen.setdefault(os.path.dirname(oud), set()).add(os.path.dirname(nieuw))
    def tik():
        voortgang(max(len(plan) - 1, 0))

    _neem_hoezen_mee(bib, actie, verhuizingen, tik)
    _hoezen_in_albummappen(bib, actie, verplaatst, tik)
    _ruim_lege_mappen_op(verhuizingen, wortels)
    return gelukt, fouten


# =====================================================================
#  3. Dubbele nummers opzij zetten (nooit echt wissen)
# =====================================================================

def zet_dubbels_opzij(bib, nummers, voortgang=lambda i: True, mapnaam=PRULLENMAP):
    """Verplaats naar een aparte map in je muziekmap en haal uit de lijst."""
    actie = nieuwe_actie(bib)
    muziekmappen = bib.mappen()
    gelukt, fouten, verlaten = 0, [], set()
    for i, nummer in enumerate(nummers):
        if not voortgang(i):
            break
        pad = nummer["pad"]
        wortel = max((m for m in muziekmappen if valt_onder(pad, m)),
                     key=len, default=os.path.dirname(pad))
        stam, extensie = os.path.splitext(
            os.path.join(wortel, mapnaam, os.path.relpath(pad, wortel)))
        doel, volgnummer = stam + extensie, 1
        while os.path.exists(doel):
            volgnummer += 1
            doel = f"{stam} ({volgnummer}){extensie}"
        rij = bib.db.execute("SELECT * FROM nummers WHERE id = ?", (nummer["id"],)).fetchone()
        try:
            _verplaats(pad, doel)
        except OSError as fout:
            logging.warning("Opzij zetten mislukt voor %s: %s", pad, fout)
            fouten.append(f"{os.path.basename(pad)}: {fout}")
            continue
        bib.db.execute("DELETE FROM nummers WHERE id = ?", (nummer["id"],))
        _noteer(bib, actie, "dubbel", nummer["id"], json.dumps(dict(rij)), doel)
        verlaten.add(os.path.dirname(pad))
        gelukt += 1
    _ruim_lege_mappen_op(verlaten, muziekmappen)
    return gelukt, fouten


def _zet_rij_terug(bib, rij):
    if bib.db.execute("SELECT 1 FROM nummers WHERE id = ?", (rij["id"],)).fetchone():
        del rij["id"]
    kolommen = ", ".join(rij)
    vragen = ", ".join("?" * len(rij))
    bib.db.execute(f"INSERT OR REPLACE INTO nummers ({kolommen}) VALUES ({vragen})",
                   list(rij.values()))


# =====================================================================
#  4. Een gekozen hoes bewaren (in de map data van Music Center)
# =====================================================================

class HoesGeweigerd(Exception):
    """De hoes zou bij meer dan een album terechtkomen en is daarom niet geplaatst."""


_HOES_GEBRUIKT = {"actie": None, "afdrukken": {}}  # welke afbeelding bij welk album, per actie


def _album_identiteit(nummer):
    """Wat samen een album is: map (zonder 'CD 1') en albumnaam. Zonder albumnaam weten we
    niet wat samen hoort: dan telt elk nummer apart."""
    album, _ = splits_album(nummer["album"] or "")
    if not ingevuld(album):
        return ("", nummer["pad"])
    map_, _ = map_en_schijf(nummer["pad"])
    return (os.path.normcase(map_), vergelijksleutel("album", album))


def zet_hoes(bib, actie, nummers, kant, data):
    """Bewaar de afbeelding bij het album van deze nummers. Staat in het logboek.

    Een hoes komt nooit bij meer dan een album terecht: niet als de nummers uit verschillende
    albums komen, en niet als dezelfde afbeelding in deze actie al bij een ander album staat.
    """
    if kant not in ("voor", "achter"):
        raise ValueError(kant)
    albums = {_album_identiteit(n) for n in nummers}
    if len(albums) > 1:
        raise HoesGeweigerd(tr("msg_cover_refused_several_albums").format(len(albums)))
    if _HOES_GEBRUIKT["actie"] != actie:
        _HOES_GEBRUIKT.update(actie=actie, afdrukken={})
    afdruk = hashlib.sha1(data).hexdigest()
    if albums and _HOES_GEBRUIKT["afdrukken"].setdefault((kant, afdruk), next(iter(albums))) \
            != next(iter(albums)):
        raise HoesGeweigerd(tr("msg_cover_refused_same_cover_other_album"))
    extensie = ".png" if data[:8] == b"\x89PNG\r\n\x1a\n" else ".jpg"
    naam = f"{time.time_ns()}{extensie}"
    (bib.hoezenmap / naam).write_bytes(data)
    for sleutel in sorted({bib.hoes_sleutel(n) for n in nummers}):
        rij = bib.db.execute(f"SELECT {kant} AS vorige FROM hoezen WHERE sleutel = ?",
                             (sleutel,)).fetchone()
        bib.db.execute("INSERT OR IGNORE INTO hoezen (sleutel) VALUES (?)", (sleutel,))
        bib.db.execute(f"UPDATE hoezen SET {kant} = ? WHERE sleutel = ?", (naam, sleutel))
        oud = {"kant": kant, "vorige": rij["vorige"] if rij else None}
        _noteer(bib, actie, "hoes", None, json.dumps(oud), sleutel)
    return str(bib.hoezenmap / naam)


# =====================================================================
#  Terugdraaien
# =====================================================================

def maak_ongedaan(bib):
    """Draai de laatste actie terug. Wat niet lukt, blijft in het logboek staan."""
    actie = laatste_actie(bib)
    if not actie:
        return 0, []
    regels = bib.db.execute("SELECT rowid, * FROM logboek WHERE actie = ? ORDER BY rowid DESC",
                            (actie["actie"],)).fetchall()
    gelukt, fouten, verlaten = 0, [], set()
    for r in regels:
        try:
            if r["soort"] == "tags":
                audio = _open(r["nieuw"])
                oud = json.loads(r["oud"])
                for veld, waarden in oud.items():
                    _zet_ruw(audio, veld, waarden)
                _bewaar(audio)
                _ververs_nummer(bib, r["nummer_id"])
                gelukt += 1
            elif r["soort"] == "beeld":
                audio = _open(r["nieuw"])
                _wis_beeld(audio, r["oud"])
                _bewaar(audio)
                _nieuwe_grootte(bib, r["nummer_id"], r["nieuw"])
                gelukt += 1
            elif r["soort"] == "uitbeeld":
                audio = _open(r["nieuw"])
                if not _alle_beelden(audio):
                    reserve = bib.datamap / "uit_bestanden"
                    _zet_beelden_terug(audio, [
                        {**b, "data": (reserve / b["afdruk"]).read_bytes()}
                        for b in json.loads(r["oud"])])
                    _bewaar(audio)
                    _nieuwe_grootte(bib, r["nummer_id"], r["nieuw"])
                gelukt += 1
            elif r["soort"] == "database":
                oud = json.loads(r["oud"])
                if bib.db.execute("SELECT 1 FROM nummers WHERE id = ?",
                                  (r["nummer_id"],)).fetchone():
                    bib._werk_bij(r["nummer_id"], oud)
                    gelukt += 1
            elif r["soort"] == "dubbel":
                rij = json.loads(r["oud"])
                _verplaats(r["nieuw"], rij["pad"])
                _zet_rij_terug(bib, rij)
                verlaten.add(os.path.dirname(r["nieuw"]))
                gelukt += 1
            elif r["soort"] == "hoes":
                oud = json.loads(r["oud"])
                kant = "achter" if oud["kant"] == "achter" else "voor"
                bib.db.execute(f"UPDATE hoezen SET {kant} = ? WHERE sleutel = ?",
                               (oud["vorige"], r["nieuw"]))
            elif r["soort"] == "kopie":
                if os.path.exists(r["nieuw"]) and os.path.exists(r["oud"]) \
                        and filecmp.cmp(r["nieuw"], r["oud"], shallow=False):
                    os.remove(r["nieuw"])  # alleen de kopie die wij zelf maakten
                    verlaten.add(os.path.dirname(r["nieuw"]))
            else:
                _verplaats(r["nieuw"], r["oud"])
                verlaten.add(os.path.dirname(r["nieuw"]))
                if r["soort"] == "verplaats":
                    _zet_pad(bib, r["nummer_id"], r["oud"])
                    gelukt += 1
            bib.db.execute("DELETE FROM logboek WHERE rowid = ?", (r["rowid"],))
            if r["soort"] != "database":
                bib.db.commit()
        except Exception as fout:
            logging.warning("Terugdraaien mislukt voor %s: %s", r["nieuw"], fout)
            fouten.append(f"{os.path.basename(r['nieuw'])}: {fout}")
    bib.db.commit()
    _ruim_lege_mappen_op(verlaten, bib.mappen())
    return gelukt, fouten
