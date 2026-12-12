# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. Zie LICENSE en NOTICE.txt.
"""Welke kolommen kan de lijst tonen, en welke kiest de gebruiker?

Alleen logica, geen scherm: de keuze wordt als tekst bewaard (velden gescheiden door komma's,
in de volgorde van de kolommen). Titel is altijd zichtbaar, anders valt er niets te tonen.
"""
import time
import unicodedata

from taal import tr
from vergelijken import sleutel as vergelijksleutel, zoektekst

VERPLICHT = "titel"

# (veld, tekst of sleutel, is het een vertaalsleutel?, standaardbreedte)
_ALLE = [
    ("titel", "text_title_2", True, 220),
    ("artiest", "text_artist", True, 160),
    ("albumartiest", "text_album_artist", True, 150),
    ("album", "Album", False, 180),
    ("schijf", "CD", False, 45),
    ("nummer", "item_no", True, 45),
    ("jaar", "text_year", True, 55),
    ("genre", "text_genre", True, 100),
    ("componist", "text_composer", True, 130),
    ("opmerking", "text_comment", True, 150),
    ("duur", "item_length", True, 55),
    ("formaat", "item_type", True, 55),
    ("bitrate", "item_bitrate", True, 70),
    ("samplerate", "item_sample_rate", True, 80),
    ("grootte", "item_size", True, 70),
    ("toegevoegd", "text_date_added", True, 90),
    ("pad", "item_file", True, 300),
    ("hoes", "title_cover", True, 50),
]
VELDEN = [v for v, *_ in _ALLE]
STANDAARD = ["titel", "artiest", "album", "schijf", "nummer", "jaar", "genre", "duur",
             "formaat", "hoes"]
GETALLEN = {"nummer", "schijf", "duur", "bitrate", "samplerate", "grootte", "toegevoegd"}
RECHTS = {"nummer", "schijf", "duur", "bitrate", "samplerate", "grootte"}
_INFO = {v: (tekst, vertaal, breedte) for v, tekst, vertaal, breedte in _ALLE}


def naam(veld):
    """De kolomkop in de gekozen taal."""
    tekst, vertaal, _ = _INFO[veld]
    return tr(tekst) if vertaal else tekst


def breedte(veld):
    return _INFO[veld][2]


# Kolommen met veel tekst: alleen deze nemen de overgebleven ruimte over. De andere (CD, Nr,
# Jaar, Duur, Hoes ...) houden hun standaardbreedte, tenzij de gebruiker ze zelf breder sleept.
GROEIEND = {"titel", "artiest", "albumartiest", "album", "genre", "componist", "opmerking", "pad"}
MIN_BREEDTE = 30


def verdeel(velden, beschikbaar, eigen=None):
    """De breedte van elke kolom, in de volgorde van `velden`.

    `eigen` = breedtes die de gebruiker zelf instelde (veld -> breedte); die blijven zoals ze zijn.
    Is er meer ruimte dan nodig, dan wordt het surplus onder de tekstkolommen verdeeld
    (naar verhouding van hun breedte). Is er te weinig, dan blijven alle kolommen op hun
    breedte staan en komt er een schuifbalk.
    """
    eigen = eigen or {}
    breedtes, groeiers = [], []
    for i, veld in enumerate(velden):
        if veld in eigen:
            breedtes.append(max(MIN_BREEDTE, int(eigen[veld])))
        else:
            breedtes.append(breedte(veld))
            if veld in GROEIEND:
                groeiers.append(i)
    extra = int(beschikbaar) - sum(breedtes)
    if extra > 0 and groeiers:
        totaal = sum(breedtes[i] for i in groeiers)
        uitgedeeld = 0
        for i in groeiers:
            plus = extra * breedtes[i] // totaal
            breedtes[i] += plus
            uitgedeeld += plus
        breedtes[groeiers[-1]] += extra - uitgedeeld     # de afrondingsrest
    return breedtes


def _tekstbreedte(tekst):
    """Aantal tekens in een vaste-breedtelettertype (Chinese tekens e.d. zijn twee breed)."""
    return sum(2 if unicodedata.east_asian_width(t) in "WF" else 1 for t in tekst)


def tabel_als_tekst(koppen, rijen, rechts=(), voet=""):
    """De lijst als uitgelijnde tekst: kolomkoppen, een streep, de rijen en eventueel een voetregel.

    `rijen` is een lijst van lijsten teksten (even lang als `koppen`); `rechts` zijn de
    kolomnummers die rechts uitgelijnd worden (getallen). Niets wordt afgekapt.
    """
    def schoon(tekst):
        return " ".join(str(tekst).split())          # geen nieuwe regels of tabs in een cel

    koppen = [schoon(k) for k in koppen]
    rijen = [[schoon(c) for c in rij] for rij in rijen]
    breedtes = [_tekstbreedte(k) for k in koppen]
    for rij in rijen:
        for i, cel in enumerate(rij):
            breedtes[i] = max(breedtes[i], _tekstbreedte(cel))

    def regel(cellen):
        delen = []
        for i, cel in enumerate(cellen):
            vul = " " * (breedtes[i] - _tekstbreedte(cel))
            delen.append(vul + cel if i in rechts else cel + vul)
        return "  ".join(delen).rstrip()

    lijnen = [regel(koppen), "  ".join("-" * b for b in breedtes)]
    lijnen += [regel(rij) for rij in rijen]
    if voet:
        lijnen += ["", voet]
    return "\n".join(lijnen) + "\n"


def tijd(seconden):
    if not seconden:
        return ""
    uren, rest = divmod(int(round(seconden)), 3600)
    minuten, sec = divmod(rest, 60)
    return f"{uren}:{minuten:02}:{sec:02}" if uren else f"{minuten}:{sec:02}"


def weergave(veld, nummer):
    """De tekst in de cel."""
    waarde = nummer.get(veld)
    if waarde is None or waarde == "":
        return ""
    if veld == "duur":
        return tijd(waarde)
    if veld == "bitrate":
        return tr("text_kbps").format(waarde)
    if veld == "samplerate":
        return f"{waarde} Hz"
    if veld == "grootte":
        return f"{waarde / 1048576:.1f} MB"
    if veld == "toegevoegd":
        try:
            return time.strftime("%Y-%m-%d", time.localtime(float(waarde)))
        except (OverflowError, OSError, ValueError):
            return ""
    return str(waarde)


def sorteerwaarde(veld, nummer):
    """Waarop er gesorteerd wordt: getallen als getal, tekst zonder hoofdletters en accenten."""
    waarde = nummer.get(veld)
    if veld in GETALLEN:
        try:
            return float(waarde or 0)
        except (TypeError, ValueError):
            return 0.0
    return zoektekst(waarde or "")


def lees_keuze(tekst):
    """De bewaarde keuze -> lijst velden. Onbekende of dubbele velden vallen weg; Titel is er
    altijd bij (vooraan als hij ontbrak); een lege of kapotte keuze geeft de standaard."""
    gekozen = []
    for deel in str(tekst or "").split(","):
        veld = deel.strip()
        if veld in VELDEN and veld not in gekozen:
            gekozen.append(veld)
    if not gekozen:
        return list(STANDAARD)
    if VERPLICHT not in gekozen:
        gekozen.insert(0, VERPLICHT)
    return gekozen


def bewaar_keuze(velden):
    return ",".join(lees_keuze(",".join(velden)))


# ---------------------------------------------------------------- filters
# Boven de lijst staan keuzelijsten om te filteren. De gebruiker kiest zelf bij welke gegevens.

NIET_FILTERBAAR = {"pad", "grootte"}       # elk bestand is anders: filteren heeft geen zin
FILTERBAAR = [v for v in VELDEN if v not in NIET_FILTERBAAR]
STANDAARD_FILTERS = ["artiest", "album", "genre", "jaar"]
TEKSTFILTERS = {"titel", "artiest", "albumartiest", "album", "genre", "componist",
                "opmerking", "formaat", "jaar"}
GETALFILTERS = {"schijf", "nummer", "samplerate"}
HOES_SLEUTELS = ("beide", "voor", "achter", "geen")      # de keuzes van het filter Hoes

# bij duur en bitrate kies je een groep: (bovengrens, tekst); None = alles daarboven
DUUR_GROEPEN = [(120, "< 2:00"), (240, "2:00 – 4:00"), (360, "4:00 – 6:00"),
                (600, "6:00 – 10:00"), (None, "> 10:00")]
BITRATE_GROEPEN = [(128, "< 128 kbps"), (192, "128 – 191 kbps"), (256, "192 – 255 kbps"),
                   (320, "256 – 319 kbps"), (321, "320 kbps"), (None, "> 320 kbps")]
_GROEPEN = {"duur": DUUR_GROEPEN, "bitrate": BITRATE_GROEPEN}


def _groepsleutel(groepen, waarde):
    try:
        w = float(waarde or 0)
    except (TypeError, ValueError):
        return ""
    if w <= 0:
        return ""
    for i, (grens, _) in enumerate(groepen):
        if grens is None or w < grens:
            return str(i)
    return ""


def filtersleutel(veld, nummer):
    """Waarmee dit nummer bij een filter vergeleken wordt ('' = geen waarde).
    Het filter Hoes hoort hier niet bij: dat vraagt de bibliotheek."""
    waarde = nummer.get(veld)
    if veld in TEKSTFILTERS:
        return vergelijksleutel(veld, waarde)
    if veld in GETALFILTERS:
        try:
            return str(int(waarde)) if waarde else ""
        except (TypeError, ValueError):
            return ""
    if veld in _GROEPEN:
        return _groepsleutel(_GROEPEN[veld], waarde)
    if veld == "toegevoegd":
        try:
            return time.strftime("%Y-%m", time.localtime(float(waarde))) if waarde else ""
        except (OverflowError, OSError, ValueError):
            return ""
    return ""


def filtertekst(veld, sleutel):
    """De tekst in de keuzelijst voor een sleutel (niet voor de tekstvelden: daar komt de
    mooiste schrijfwijze uit de nummers zelf)."""
    if veld in _GROEPEN:
        return _GROEPEN[veld][int(sleutel)][1]
    if veld == "samplerate":
        return f"{sleutel} Hz"
    return sleutel


def filtervolgorde(veld, sleutel, tekst):
    """Hoe de keuzes in de lijst gesorteerd staan: getallen als getal, tekst zonder accenten."""
    if veld in GETALFILTERS or veld in _GROEPEN:
        return (0, int(sleutel), "")
    return (1, 0, zoektekst(tekst))


def lees_filters(tekst):
    """De bewaarde keuze -> lijst velden. Nog nooit bewaard (None) geeft de standaard;
    een lege keuze betekent bewust geen enkel filter."""
    if tekst is None:
        return list(STANDAARD_FILTERS)
    gekozen = []
    for deel in str(tekst).split(","):
        veld = deel.strip()
        if veld in FILTERBAAR and veld not in gekozen:
            gekozen.append(veld)
    return gekozen


def bewaar_filters(velden):
    return ",".join(lees_filters(",".join(velden)))


# ---------------------------------------------------------------- het instellingenvenster

def lees_volgorde(tekst, gekozen):
    """De volgorde van alle rijen in het venster: de bewaarde volgorde, aangevuld met wat nieuw
    is. De gekozen kolommen staan in de volgorde van de kolommen zelf (die kan je ook door te
    slepen in de lijst gewijzigd hebben)."""
    rij = []
    for deel in str(tekst or "").split(","):
        veld = deel.strip()
        if veld in VELDEN and veld not in rij:
            rij.append(veld)
    rij += [v for v in gekozen if v not in rij]
    rij += [v for v in VELDEN if v not in rij]
    plaatsen = [i for i, v in enumerate(rij) if v in gekozen]
    for plaats, veld in zip(plaatsen, gekozen):
        rij[plaats] = veld
    return rij


def lijst_voor_venster(gekozen, filters, volgorde=""):
    """Alle velden voor het venster: [(veld, in de lijst, als filter)]."""
    gekozen = lees_keuze(",".join(gekozen))
    return [(v, v in gekozen, v in filters) for v in lees_volgorde(volgorde, gekozen)]


def keuze_uit_venster(rijen):
    """Rijen [(veld, in de lijst, als filter)] -> de kolommen in volgorde; Titel blijft aan."""
    gekozen = [v for v, aan, _ in rijen if aan or v == VERPLICHT]
    return lees_keuze(",".join(gekozen))


def filters_uit_venster(rijen):
    return [v for v, _, filter_ in rijen if filter_ and v in FILTERBAAR]


def volgorde_uit_venster(rijen):
    return ",".join(v for v, _, _ in rijen)
