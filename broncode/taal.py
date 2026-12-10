# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. Zie LICENSE en NOTICE.txt.
"""Taalkeuze en vertalen.

De teksten in de code staan in het Nederlands. tr("tekst") geeft de tekst in de gekozen taal
terug; staat er in de taalbestanden (map 'talen') geen vertaling, dan blijft het Nederlands.
Bij tekst met invulplaatsen staan die als {0}, {1} ...: tr("{0} nummer(s)").format(aantal).

De taal wordt bij het opstarten bepaald: eerst de keuze in data\\instellingen.ini, anders de taal
van Windows (nl, en, fr, de), anders Engels. Wisselen werkt na een herstart.
"""

import configparser
import importlib
import importlib.util
import os
import sys
from pathlib import Path

TALEN = {"nl": "Nederlands", "en": "English", "fr": "Français", "de": "Deutsch"}
STANDAARD = "en"

_catalogus = {}
_taal = "nl"
ontbrekend = set()          # teksten waarvoor een vertaling ontbreekt (om te testen)


def programmamap():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def beschikbaar():
    """De taalcodes waarvoor een taalbestand bestaat (Nederlands is de brontaal)."""
    uit = ["nl"]
    map_ = Path(__file__).resolve().parent / "talen"
    for code in TALEN:
        if code != "nl" and ((map_ / f"{code}.py").exists() or (map_ / f"{code}.pyc").exists()
                             or _importeerbaar(code)):
            uit.append(code)
    return uit


def _importeerbaar(code):
    try:
        return importlib.util.find_spec(f"talen.{code}") is not None
    except (ImportError, ValueError):
        return False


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
    try:
        from PySide6.QtCore import QLocale
        return QLocale.system().name().split("_")[0].lower()
    except Exception:
        return ""


def kies_taal(map_=None):
    """De taal die nu gebruikt moet worden."""
    mogelijk = beschikbaar()
    for code in (os.environ.get("MUSIC_CENTER_TAAL", "").lower(), bewaarde_taal(map_),
                 systeemtaal()):
        if code in mogelijk:
            return code
    return STANDAARD if STANDAARD in mogelijk else "nl"


def laad(code=None):
    """Zet de taal. Zonder code: kies zoals hierboven."""
    global _catalogus, _taal
    code = code or kies_taal()
    _taal = code
    _catalogus = {}
    if code != "nl":
        try:
            _catalogus = importlib.import_module(f"talen.{code}").CATALOGUS
        except ImportError:
            _taal = "nl"
    return _taal


def taal():
    return _taal


def tr(tekst):
    """De tekst in de gekozen taal."""
    if _taal == "nl":
        return tekst
    uit = _catalogus.get(tekst)
    if uit is None:
        ontbrekend.add(tekst)
        return tekst
    return uit


def tr_in(code, tekst):
    """De tekst in een andere taal dan de huidige (voor de melding bij het wisselen)."""
    if code == "nl":
        return tekst
    try:
        return importlib.import_module(f"talen.{code}").CATALOGUS.get(tekst, tekst)
    except ImportError:
        return tekst


laad()
