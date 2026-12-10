# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. Zie LICENSE en NOTICE.txt.
"""Wanneer zijn twee namen eigenlijk dezelfde?

Hoofdletters, accenten, spaties en leestekens tellen niet mee:
'AC/DC', 'ac-dc' en 'ACDC' zijn dus een en dezelfde.
"""

import html
import re
import unicodedata

# Genres die anders geschreven worden maar hetzelfde zijn (na het vereenvoudigen).
# Vul gerust zelf aan: links de variant, rechts de groep waar ze bij hoort.
GENRE_SYNONIEMEN = {
    "alternatief": "alternative", "alternativ": "alternative",
    "alternrock": "alternativerock", "altrock": "alternativerock",
    "alternatieverock": "alternativerock",
    "ballade": "ballad", "ballads": "ballad", "ballades": "ballad",
    "rnb": "r&b", "rhythm&blues": "r&b",
    "rocknroll": "rock&roll", "rocknrol": "rock&roll",
    "klassiek": "classical", "klassiekemuziek": "classical",
    "elektronisch": "electronic", "electronica": "electronic", "elektronica": "electronic",
    "filmmuziek": "soundtrack", "soundtracks": "soundtrack",
    "electronicadance": "electronic&dance", "electronica&dance": "electronic&dance",
    "elektronica&dance": "electronic&dance", "electronicaydance": "electronic&dance",
}


# Namen die eigenlijk 'Various Artists' bedoelen (na het vereenvoudigen, zonder hoofdletters
# en leestekens: 'V.A.' wordt 'va'). Vul gerust zelf aan.
VERZAMEL_ARTIESTEN = {"various", "variousartist", "variousartists", "va", "diverseartiesten"}
VERZAMEL_NAAM = "Various Artists"
VERZAMEL_SLEUTEL = "variousartists"


# de map voor nummers waarvan we de artiest of het album niet kennen
ONBEKEND = "---ONBEKEND---"
NIET_INGEVULD = {"", "unknown", "unknownartist", "unknownalbum", "onbekend",
                 "onbekendalbum", "onbekendeartiest", "albumonbekend", "artiestonbekend",
                 "artisteinconnu", "albuminconnu", "inconnu"}


# Titels die geen titel zijn: 'Track 05', 'Spoor 3', 'CD1', '07'
GEEN_ECHTE_TITEL = re.compile(
    r"^((\d+\s*[-._]?\s*)?(audio ?)?(track|spoor|nummer|titel|title|piste)\s*\d*"
    r"|(cd|disc|disk|schijf)\s*\d+|\d+)$", re.IGNORECASE)

# Sommige programma's laten de naam van het veld zelf in de tag staan (artiest = "artist",
# album = "title"). Dat is geen echte waarde.
PLAATSHOUDERS = {"artist", "artiest", "artiste", "title", "titel", "titre", "album", "track",
                 "untitled", "noname", "nameless"}


def geen_naam(waarde):
    """Staat er wel iets, maar zonder een enkele letter of cijfer ('+/-', '?', '---')?"""
    return bool(waarde) and not re.search(r"\w", str(waarde))


def is_rommel(veld, waarde):
    """True als er niets zinnigs staat: leeg, 'Unknown Artist', de veldnaam zelf, alleen
    tekens zonder letters, of bij een titel 'Track 04' en 'CD1'."""
    if not ingevuld(waarde):
        return True
    if veld == "titel":
        return bool(GEEN_ECHTE_TITEL.match(str(waarde).strip()))
    return geen_naam(waarde) or sleutel("titel", waarde) in PLAATSHOUDERS


def ingevuld(waarde):
    """De waarde, of niets als er niets zinnigs staat ('Unknown Artist')."""
    if not waarde:
        return ""
    # Windows Media Player zet er een datum achter: 'Onbekend album (3/09/2005 14:40:50)'
    kern = re.sub(r"(?<=\S)\s*\([^()]*\)\s*$", "", str(waarde))
    return "" if sleutel("titel", kern) in NIET_INGEVULD else waarde


def zoektekst(tekst):
    """Kleine letters en zonder accenten, zodat 'beyonce' ook 'Beyoncé' vindt."""
    uit_elkaar = unicodedata.normalize("NFKD", str(tekst))
    return "".join(c for c in uit_elkaar if not unicodedata.combining(c)).casefold()


def herstel_tekst(tekst):
    """Haal rommel uit een naam: '&amp;', underscores en dubbele spaties."""
    tekst = re.sub(r"&amp[;/]\s*", "& ", str(tekst))
    tekst = html.unescape(tekst)
    if "_" in tekst:
        tekst = re.sub(r"(?<=[Ii]n)__(?=\w)", "' ", tekst)               # Nothin__On
        tekst = re.sub(r"(?<=[A-Za-z])_(?=(s|t|ll|re|ve|m|d)(?![A-Za-z]))", "'", tekst)
        tekst = tekst.replace("_", " ")
    return " ".join(tekst.split())


def sleutel(veld, waarde):
    """De vereenvoudigde vorm waarmee we vergelijken."""
    if not waarde:
        return ""
    if veld == "jaar":
        return str(waarde)
    tekst = zoektekst(herstel_tekst(waarde))
    tekst = re.sub(r"(?<![a-z])(featuring|feat|ft)(?![a-z])\.?", "feat", tekst)
    if veld in ("artiest", "albumartiest"):
        # 'Beatles, The', 'The Beatles' en 'Beatles' zijn dezelfde
        tekst = re.sub(r"^(.+?),\s*the$", r"\1", tekst)
        tekst = re.sub(r"^the\s+(?=.)", "", tekst)
    tekst = re.sub(r"(?<![a-z])(and|en|et)(?![a-z])", "&", tekst)
    kort = "".join(c for c in tekst if c.isalnum() or c == "&") or tekst.strip()
    if veld == "genre":
        kort = GENRE_SYNONIEMEN.get(kort, kort)
    if veld in ("artiest", "albumartiest") and kort in VERZAMEL_ARTIESTEN:
        kort = VERZAMEL_SLEUTEL
    return kort


def voorkeur(teller):
    """Kies uit {schrijfwijze: aantal} degene die er het verzorgdst uitziet."""
    def score(waarde):
        net = "_" not in waarde and "&amp" not in waarde
        # alles in kleine letters telt maar half, tenzij het veruit het meest voorkomt (a-ha)
        gewicht = teller[waarde] * (0.5 if waarde == waarde.lower() else 1)
        return (net, gewicht, waarde != waarde.lower(), waarde.count(" "),
                sum(c.isupper() for c in waarde[:1]), waarde)

    return max(teller, key=score)
