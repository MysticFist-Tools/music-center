# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. Zie LICENSE en NOTICE.txt.
"""Taalkeuze en vertalen.

De teksten van het programma staan niet in de code maar in taalbestanden in de map 'talen' naast
het programma: talen\\en.json, talen\\nl.json, ... Elk bestand heeft bovenaan een blok "_meta" met
de naam van de taal ("language_name") en daarna regels "sleutel": "tekst". In de code staat alleen
de sleutel, bijvoorbeeld tr("button_cancel"); bij tekst met invulplaatsen staan die als {0}, {1}
...: tr("text_files_renamed").format(aantal).

Het programma zoekt zelf welke talen in de map staan. Een taal toevoegen is dus een bestand
toevoegen (zie README): de taalknop toont ze na een herstart vanzelf. Ontbreekt een sleutel in de
gekozen taal, dan wordt de Engelse tekst getoond; Engels is de standaardtaal.

De taal wordt bij het opstarten bepaald: eerst de keuze in data\\instellingen.ini, anders de taal
van Windows, anders Engels. Wisselen werkt na een herstart.
"""

import configparser
import json
import logging
import os
import re
import string
import sys
from pathlib import Path

STANDAARD = "en"
_BESTAND = re.compile(r"^([a-z]{2,3}(?:-[a-z0-9]{2,8})?)\.json$")
_PLAATSHOUDER = re.compile(r"\{\d+[^{}]*\}")   # alleen {0}, {1:.1f} ...: de invulplaatsen van .format()

_catalogus = {}             # de gekozen taal
_terugval = {}              # Engels
_taal = STANDAARD
_cache = {}                 # code -> (naam, {sleutel: tekst}) of None
ontbrekend = set()          # sleutels die in geen enkele taal staan (om te testen)
in_terugval = set()         # sleutels die in de gekozen taal ontbreken en Engels tonen


def programmamap():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def talenmap():
    return programmamap() / "talen"


def _plaatshouders(tekst):
    return sorted(_PLAATSHOUDER.findall(tekst))


def _formaat_ok(tekst):
    try:
        list(string.Formatter().parse(tekst))
        return True
    except ValueError:
        return False


def _lees(code):
    """(naam, {sleutel: tekst}) uit talen\\<code>.json, of None als het bestand ontbreekt of niet klopt."""
    if code in _cache:
        return _cache[code]
    uit = None
    pad = talenmap() / f"{code}.json"
    try:
        with open(pad, encoding="utf-8-sig") as f:
            data = json.load(f)
        if isinstance(data, dict):
            meta = data.get("_meta") if isinstance(data.get("_meta"), dict) else {}
            naam = str(meta.get("language_name") or code).strip() or code
            uit = (naam, {k: v for k, v in data.items()
                          if not k.startswith("_") and isinstance(v, str)})
    except (OSError, ValueError) as fout:
        logging.warning("Taalbestand %s is niet bruikbaar: %s", pad, fout)
    _cache[code] = uit
    return uit


def _gecontroleerd(code, catalogus):
    """Laat geen vertaling toe die het programma kan laten vastlopen: de invulplaatsen
    ({0}, {1} ...) moeten dezelfde zijn als in het Engels en de accolades moeten kloppen."""
    referentie = (_lees(STANDAARD) or ("", {}))[1]
    goed = {}
    for sleutel, tekst in catalogus.items():
        ref = referentie.get(sleutel)
        if not _formaat_ok(tekst) or (ref is not None and _plaatshouders(tekst) != _plaatshouders(ref)):
            logging.warning("Taal %s: de tekst bij '%s' wordt genegeerd (invulplaatsen kloppen niet).",
                            code, sleutel)
            continue
        goed[sleutel] = tekst
    return goed


def talennamen():
    """{code: naam} van alle talen waarvoor een bruikbaar bestand in de map 'talen' staat."""
    uit = {}
    try:
        bestanden = os.listdir(talenmap())
    except OSError:
        return uit
    for bestand in bestanden:
        m = _BESTAND.match(bestand)
        if m and _lees(m.group(1)):
            uit[m.group(1)] = _lees(m.group(1))[0]
    return dict(sorted(uit.items(), key=lambda kv: kv[1].casefold()))


def beschikbaar():
    """De taalcodes waarvoor een taalbestand bestaat, op naam gesorteerd."""
    return list(talennamen())


def naam(code):
    return talennamen().get(code, code)


def bewaarde_taal(map_=None):
    """De taal uit instellingen.ini (of '')."""
    pad = (Path(map_) if map_ else programmamap()) / "data" / "instellingen.ini"
    try:
        lezer = configparser.RawConfigParser(strict=False)
        lezer.read(pad, encoding="utf-8")
        return lezer.get("General", "taal", fallback="").strip().lower()
    except (OSError, configparser.Error, UnicodeError):
        return ""


def systeemtaal():
    """De taalcodes van Windows, bijvoorbeeld ['nl-be', 'nl']."""
    try:
        from PySide6.QtCore import QLocale
        volledig = QLocale.system().name().replace("_", "-").lower()
        return [volledig, volledig.split("-")[0]]
    except Exception:
        return []


def kies_taal(map_=None):
    """De taal die nu gebruikt moet worden."""
    mogelijk = beschikbaar()
    kandidaten = [os.environ.get("MUSIC_CENTER_TAAL", "").lower(), bewaarde_taal(map_)]
    kandidaten += systeemtaal()
    for code in kandidaten:
        if code in mogelijk:
            return code
    return STANDAARD


def laad(code=None):
    """Zet de taal. Zonder code: kies zoals hierboven."""
    global _catalogus, _terugval, _taal
    code = code or kies_taal()
    engels = _lees(STANDAARD)
    _terugval = dict(engels[1]) if engels else {}
    gekozen = _lees(code) if code != STANDAARD else None
    if gekozen:
        _catalogus = _gecontroleerd(code, gekozen[1])
        _taal = code
    else:
        _catalogus = {}
        _taal = STANDAARD
    return _taal


def taal():
    return _taal


def tr(sleutel):
    """De tekst bij deze sleutel in de gekozen taal (anders Engels, anders de sleutel zelf)."""
    tekst = _catalogus.get(sleutel)
    if tekst is not None:
        return tekst
    tekst = _terugval.get(sleutel)
    if tekst is not None:
        if _taal != STANDAARD:
            in_terugval.add(sleutel)
        return tekst
    ontbrekend.add(sleutel)
    return sleutel


def tr_in(code, sleutel):
    """De tekst in een andere taal dan de huidige (voor de melding bij het wisselen)."""
    gekozen = _lees(code)
    if gekozen:
        catalogus = gekozen[1] if code == STANDAARD else _gecontroleerd(code, gekozen[1])
        tekst = catalogus.get(sleutel)
        if tekst is not None:
            return tekst
    return _terugval.get(sleutel, sleutel)


laad()
