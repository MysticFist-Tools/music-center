# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. Zie LICENSE en NOTICE.txt.
"""Is er een nieuwere versie van Music Center? Alleen een melding, er wordt niets geinstalleerd.

Er wordt hooguit een keer per dag aan GitHub gevraagd wat de nieuwste release is. Er gaat niets
van jou mee behalve wat elke webpagina meestuurt (je IP-adres en 'MusicCenter/versie').
"""
import json
import re
import urllib.request
from datetime import date

REPOSITORY = "MysticFist-Tools/music-center"
RELEASES = f"https://github.com/{REPOSITORY}/releases"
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


def zoek_nieuwere(huidig, openen=urllib.request.urlopen, tijdslimiet=8):
    """('1.1', 'https://github.com/.../releases/tag/v1.1') als er een nieuwere is.
    (None, None) als je de nieuwste hebt. Bij een fout: raise (de aanroeper beslist)."""
    vraag = urllib.request.Request(API, headers={
        "User-Agent": f"MusicCenter/{huidig}", "Accept": "application/vnd.github+json"})
    with openen(vraag, timeout=tijdslimiet) as antwoord:
        gegevens = json.loads(antwoord.read(200_000).decode("utf-8"))
    tag = str(gegevens.get("tag_name", ""))
    if not is_nieuwer(tag, huidig):
        return None, None
    adres = str(gegevens.get("html_url", ""))
    if not adres.lower().startswith(f"https://github.com/{REPOSITORY}/".lower()):
        adres = RELEASES                      # vertrouw geen vreemd adres
    return tag.lstrip("vV"), adres


def vandaag_al_gecontroleerd(laatste, vandaag=None):
    return str(laatste or "") == (vandaag or date.today()).isoformat()
