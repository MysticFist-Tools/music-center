# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. Zie LICENSE en NOTICE.txt.
"""Opkuisen: schrijfwijzen, foute info en dubbele nummers.

Dit bestand zoekt en stelt voor. Er verandert pas iets als jij het aanvinkt
en bevestigt, en alles kan teruggedraaid worden.
"""

import collections
import hashlib
import json
import logging
import os
import re
import time

from vergelijken import (VERZAMEL_NAAM, VERZAMEL_SLEUTEL, herstel_tekst, sleutel,
                         voorkeur)
from taal import tr

TEKSTVELDEN = ["artiest", "albumartiest", "album", "genre", "componist"]
VERLIESVRIJ = {"FLAC", "WAV", "AIFF", "AIF"}
LEGE_GENRES = {"unknown", "onbekend", "inconnu", "unbekannt", "desconocido", "default", "genre"}

NUMMER_VOORAAN = re.compile(r"^(\d{2})\s*[-.)]\s*(?=[^\d\s])")


# =====================================================================
#  1. Schrijfwijzen gelijktrekken
# =====================================================================

def schrijfwijzen(nummers, veld):
    """Groepeer de waarden van een veld die eigenlijk hetzelfde bedoelen."""
    groepen = collections.defaultdict(collections.Counter)
    leden = collections.defaultdict(list)
    for nummer in nummers:
        waarde = nummer[veld]
        if waarde:
            k = sleutel(veld, waarde)
            groepen[k][waarde] += 1
            leden[k].append((nummer["id"], waarde))
    resultaat = []
    for k, teller in groepen.items():
        verzamel = veld in ("artiest", "albumartiest") and k == VERZAMEL_SLEUTEL
        wordt = VERZAMEL_NAAM if verzamel else herstel_tekst(voorkeur(teller))
        resultaat.append({"veld": veld, "varianten": teller, "leden": leden[k], "wordt": wordt,
                          # ook als er maar een schrijfwijze is ('Various'): toch voorstellen
                          "vast": verzamel and set(teller) != {VERZAMEL_NAAM}})
    return sorted(resultaat, key=lambda g: g["wordt"].casefold())


def wijzigingen_schrijfwijzen(groepen):
    """Van aangevinkte groepen naar {nummer_id: {veld: nieuwe waarde}}."""
    resultaat = collections.defaultdict(dict)
    for groep in groepen:
        doel = groep["wordt"].strip()
        if not doel:
            continue
        for nummer_id, waarde in groep["leden"]:
            if waarde != doel:
                resultaat[nummer_id][groep["veld"]] = doel
    return dict(resultaat)


# =====================================================================
#  2. Foute info
# =====================================================================

def _geldig_jaar(tekst):
    return bool(re.fullmatch(r"(19|20)\d\d", tekst)) \
        and int(tekst) <= time.localtime().tm_year + 1


def herstel_jaar(jaar):
    """Geeft (nieuwe waarde, zeker?). Een lege waarde betekent: wissen."""
    tekst = jaar.strip().replace("o", "0").replace("O", "0")
    if _geldig_jaar(tekst):
        return tekst, True
    if re.fullmatch(r"\d\d", tekst):
        eeuw = "20" if int(tekst) <= time.localtime().tm_year % 100 else "19"
        return eeuw + tekst, True
    if jaar.strip().casefold() in ("0", "0000", "none"):
        return "", True
    aaneen = re.sub(r"[\s.\-'’()\[\]]", "", tekst)          # 2.004  (1998)  19-98
    if _geldig_jaar(aaneen):
        return aaneen, True
    if re.fullmatch(r"['’]\d\d", tekst):                      # '98
        return herstel_jaar(aaneen)
    datum = re.fullmatch(r"\d{1,2}[./\- ]\d{1,2}[./\- ](\d\d)", tekst)
    if datum:                                                   # 9.9.98
        return herstel_jaar(datum.group(1))[0], False
    return "", False


def _tekens(tekst):
    """(opgekuiste tekst, zeker?)"""
    nieuw = herstel_tekst(tekst)
    # tussen cijfers, of naast gewone spaties, kan '_' iets anders betekend hebben
    twijfel = re.search(r"\d_\d", tekst) or (
        " " in tekst and re.search(r"_(?!(s|t|ll|re|ve|m|d)(?![A-Za-z]))", tekst))
    return nieuw, not twijfel


def zoek_foute_info(nummers):
    """Lijst voorstellen: {id, bestand, soort, wijzigingen, oud, zeker}."""
    voorstellen = []

    def stel_voor(nummer, soort, wijzigingen, zeker):
        wijzigingen = {v: w for v, w in wijzigingen.items() if w != nummer[v]}
        if wijzigingen:
            voorstellen.append({
                "id": nummer["id"], "bestand": os.path.basename(nummer["pad"]),
                "map": os.path.dirname(nummer["pad"]),
                "soort": soort, "wijzigingen": wijzigingen, "zeker": zeker,
                "oud": {v: nummer[v] for v in wijzigingen}})

    for n in nummers:
        jaar = n["jaar"] or ""
        if jaar and not _geldig_jaar(jaar):
            nieuw, zeker = herstel_jaar(jaar)
            stel_voor(n, tr("text_wrong_year"), {"jaar": nieuw}, zeker)

        # titel
        titel, zeker = _tekens(n["titel"] or "")
        voorloop = NUMMER_VOORAAN.match(titel)
        extra = {}
        if voorloop:
            titel = titel[voorloop.end():]
            if n["nummer"] is None and int(voorloop.group(1)):
                extra["nummer"] = int(voorloop.group(1))
        if not n["artiest"] and " - " in titel:
            artiest, rest = (d.strip() for d in titel.split(" - ", 1))
            if artiest and rest and not artiest.isdigit():
                stel_voor(n, tr("text_artist_is_in_the_title"),
                          {"artiest": artiest, "titel": rest, **extra}, False)
        elif voorloop:
            past = n["nummer"] in (None, int(voorloop.group(1)))
            stel_voor(n, tr("text_number_before_the_title"), {"titel": titel, **extra}, zeker and past)
        elif titel and titel != n["titel"]:
            stel_voor(n, tr("text_strange_characters"), {"titel": titel}, zeker)

        # album (cd-nummers regelt 'Albums nakijken')
        album, zeker = _tekens(n["album"] or "")
        if album and album != n["album"]:
            stel_voor(n, tr("text_strange_characters"), {"album": album}, zeker)

        if (n["genre"] or "").strip().casefold() in LEGE_GENRES:
            stel_voor(n, tr("text_meaningless_genre"), {"genre": ""}, True)

        for veld in ("artiest", "albumartiest", "genre", "componist"):
            waarde = n[veld] or ""
            nieuw, zeker = _tekens(waarde)
            if nieuw and nieuw != waarde:
                stel_voor(n, tr("text_strange_characters"), {veld: nieuw}, zeker)
    return voorstellen


# =====================================================================
#  Wijzigingen in de database toepassen (met logboek)
# =====================================================================

def pas_toe(bib, per_nummer, actie):
    """per_nummer = {nummer_id: {veld: waarde}}. Bestanden blijven ongemoeid."""
    aantal = 0
    for nummer_id, wijzigingen in per_nummer.items():
        rij = bib.db.execute("SELECT * FROM nummers WHERE id = ?", (nummer_id,)).fetchone()
        if rij is None:
            continue
        oud = {v: rij[v] for v in wijzigingen}
        oud["bewerkt"] = rij["bewerkt"]
        bib.db.execute(
            "INSERT INTO logboek (actie, tijd, soort, nummer_id, oud, nieuw) "
            "VALUES (?, ?, 'database', ?, ?, ?)",
            (actie, time.time(), nummer_id, json.dumps(oud), rij["pad"]))
        bib.bewerk([nummer_id], wijzigingen, bewaren=False)
        aantal += 1
    bib.db.commit()
    return aantal


# =====================================================================
#  3. Dubbele nummers
# =====================================================================

def _zoeksleutel_nummer(n):
    artiest = herstel_tekst(n["artiest"] or "")
    titel = NUMMER_VOORAAN.sub("", herstel_tekst(n["titel"] or ""))
    if " - " in titel:
        voor, na = titel.split(" - ", 1)
        if not artiest:
            artiest, titel = voor, na
        elif sleutel("artiest", voor) == sleutel("artiest", artiest):
            titel = na
    a, t = sleutel("artiest", artiest), sleutel("titel", titel)
    algemeen = re.fullmatch(r"(track|piste|audiotrack|titel|nummer|unknown)?\d*", t)
    if not t or (algemeen and a in ("", "unknown", "unknownartist")):
        return None
    return a, t


def _vingerafdruk(pad):
    som = hashlib.md5()
    with open(pad, "rb") as bestand:
        while blok := bestand.read(1 << 20):
            som.update(blok)
    return som.hexdigest()


def _kwaliteit(n):
    """Hoe hoger, hoe liever we deze houden."""
    naam = os.path.splitext(os.path.basename(n["pad"]))[0].casefold()
    kopie = bool(re.search(r"\(\d\)$|copy|kopie", naam))
    ingevuld = sum(bool(n[v]) for v in ("artiest", "album", "jaar", "genre", "nummer"))
    return (n["formaat"] in VERLIESVRIJ, n["bitrate"] or 0, ingevuld, not kopie, -len(n["pad"]))


def zoek_dubbels(nummers, voortgang=lambda klaar, totaal: True):
    """Geeft een lijst groepen. Elke groep: {naam, soort, leden: [...]}.

    Elk lid: {nummer, weg (voorgesteld om weg te doen), reden}.
    """
    per_id = {n["id"]: n for n in nummers}
    ouder = {i: i for i in per_id}

    def stam(i):
        while ouder[i] != i:
            ouder[i] = ouder[ouder[i]]
            i = ouder[i]
        return i

    def koppel(a, b):
        ouder[stam(a)] = stam(b)

    # exact hetzelfde bestand: eerst even grote, dan de inhoud vergelijken
    per_grootte = collections.defaultdict(list)
    for n in nummers:
        if n["grootte"]:
            per_grootte[n["grootte"]].append(n)
    te_controleren = [n for groep in per_grootte.values() if len(groep) > 1 for n in groep]
    afdruk = {}
    for teller, n in enumerate(te_controleren):
        if not voortgang(teller, len(te_controleren)):
            return []
        try:
            afdruk[n["id"]] = (n["grootte"], _vingerafdruk(n["pad"]))
        except OSError as fout:
            logging.info("Niet leesbaar: %s (%s)", n["pad"], fout)
    eerste = {}
    for nummer_id, som in afdruk.items():
        koppel(nummer_id, eerste.setdefault(som, nummer_id))

    # zelfde artiest en titel, en (bijna) even lang
    per_naam = collections.defaultdict(list)
    for n in nummers:
        k = _zoeksleutel_nummer(n)
        if k:
            per_naam[k].append(n)
    for (artiest, _), groep in per_naam.items():
        speling = 3 if artiest else 1
        groep.sort(key=lambda n: n["duur"] or 0)
        begin = groep[0]
        for n in groep[1:]:
            if begin["duur"] and n["duur"] and n["duur"] - begin["duur"] <= speling:
                koppel(n["id"], begin["id"])
            else:
                begin = n

    clusters = collections.defaultdict(list)
    for i in per_id:
        clusters[stam(i)].append(per_id[i])

    resultaat = []
    for groep in clusters.values():
        if len(groep) < 2:
            continue
        groep.sort(key=_kwaliteit, reverse=True)
        gehouden = []
        leden = []
        for n in groep:
            weg, reden = False, tr("text_best_quality") if not gehouden else tr("text_other_or_no_album")
            for beter in gehouden:
                if n["id"] in afdruk and afdruk[n["id"]] == afdruk.get(beter["id"]):
                    weg, reden = True, tr("text_exactly_the_same_file_2")
                    break
                if n["album"] and sleutel("album", n["album"]) == sleutel("album", beter["album"]):
                    weg, reden = True, tr("text_same_album_2")
            if not weg:
                gehouden.append(n)
            leden.append({"nummer": n, "weg": weg, "reden": reden})
        redenen = {lid["reden"] for lid in leden}
        soort = (tr("text_exactly_the_same_file") if tr("text_exactly_the_same_file_2") in redenen
                 else tr("text_same_album") if tr("text_same_album_2") in redenen
                 else tr("text_same_track_other_or_no"))
        n = groep[0]
        naam = " - ".join(filter(None, [n["artiest"], n["titel"]]))
        resultaat.append({"naam": naam, "soort": soort, "leden": leden})
    return sorted(resultaat, key=lambda g: g["naam"].casefold())
