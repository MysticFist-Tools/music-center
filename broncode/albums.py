# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. Zie LICENSE en NOTICE.txt.
"""Een album als geheel bekijken, in plaats van elk nummer apart.

Twee cd's in een doosje zijn een album met cd 1 en cd 2. Wat nog niet in de
gegevens staat halen we, in deze volgorde, uit: de albumnaam, de andere nummers
in dezelfde map, de bestandsnaam en de mapnaam. Wat al ingevuld is blijft staan.

Dit bestand stelt alleen voor. Het verandert niets.
"""

import collections
import os
import re

from vergelijken import ONBEKEND, geen_naam, ingevuld, herstel_tekst, sleutel, voorkeur
from taal import tr

VELDEN = ["schijf", "nummer", "artiest", "titel", "albumartiest", "album", "jaar"]

SCHIJF_IN_ALBUM = re.compile(
    r"^(?P<album>.+?)[\s\-–,]*[\(\[]?\s*(?<![A-Za-z])(?:cd|disc|disk)[\s\-.]*"
    r"(?P<schijf>\d{1,2})\s*[\)\]]?\s*$", re.IGNORECASE)
SCHIJF_TUSSEN_HAAKJES = re.compile(
    r"^(?P<album>.+\([^()]*?),\s*(?:cd|disc|disk)\s*(?P<schijf>\d{1,2})\s*\)\s*$",
    re.IGNORECASE)
ALLEEN_SCHIJF = re.compile(r"^(?:cd|disc|disk)[\s\-_.]*(\d{1,2})$", re.IGNORECASE)
GEEN_ARTIEST = {"", "unknown", "unknownartist", "onbekend", "variousartists", "various", "va"}


GEEN_TITEL = re.compile(
    r"^(live( .*)?|.*\b(mix|remix|version|versie|edit|remaster(ed)?)|remaster(ed)?\b.*|"
    r"instrumental|acoustic|unplugged|demo|bonus( track)?)$", re.IGNORECASE)
KAAL_ALBUM = {"soundtrack", "ost", "originalsoundtrack", "originalmotionpicturesoundtrack"}


VERZAMEL = {"variousartists", "various", "va", "diverseartiesten", "verzamel"}
# mapnamen die niets zeggen over artiest of album: vul gerust aan
ALGEMENE_MAPPEN = {"downloaded", "downloads", "mp3", "flac", "wma", "audio", "albums", "album",
                   "cds", "tags", "new", "nieuw", "remixes", "singles", "house", "rock", "pop",
                   "dance", "ultratop", "diversen", "divers", "overige", "multimedia", "media",
                   "onbekend"}


def splits_album(album):
    """'30 Greatest Hits (Disc 2)' wordt ('30 Greatest Hits', 2)."""
    treffer = SCHIJF_TUSSEN_HAAKJES.match(album)
    if treffer:
        return treffer["album"].strip() + ")", int(treffer["schijf"])
    treffer = SCHIJF_IN_ALBUM.match(album)
    if treffer:
        return treffer["album"].strip(), int(treffer["schijf"])
    return album, None


def zonder_haakjes(naam):
    """'(Live)' wordt 'Live'. Haakjes middenin een naam blijven staan."""
    heel = re.fullmatch(r"\s*[\(\[]([^()\[\]]+)[\)\]]\s*", naam)
    return heel[1].strip() if heel else naam


def kuis_titel(titel, artiest, album, nummer):
    """Haal vooraan weg wat al in een ander veld staat: '(Album) (01) Titel'."""
    while True:
        voor = re.match(r"^\s*[\(\[]([^()\[\]]+)[\)\]]\s*[-–.]?\s*(?=\S)", titel)
        if not voor:
            return titel
        inhoud = voor[1].strip()
        if not ((inhoud.isdigit() and nummer and int(inhoud) == nummer)
                or (album and sleutel("album", inhoud) == sleutel("album", album))
                or (artiest and sleutel("artiest", inhoud) == sleutel("artiest", artiest))):
            return titel  # hoort bij de titel: '(You Make Me Feel Like) A Natural Woman'
        titel = titel[voor.end():]


def uit_bestandsnaam(pad):
    """Wat vertelt de bestandsnaam? Geeft alleen wat redelijk duidelijk is."""
    stam = herstel_tekst(os.path.splitext(os.path.basename(pad))[0])
    delen = [d.strip() for d in re.split(r"\s+[-–]\s+", stam) if d.strip()]

    def getal(tekst, hoogste=199):
        if re.fullmatch(r"\d{1,3}", tekst) and 0 < int(tekst) <= hoogste:
            return int(tekst)
        return None

    haakjes = re.match(
        r"^[\(\[]([^()\[\]]+)[\)\]]\s*[-–]\s*[\(\[]([^()\[\]]+)[\)\]]\s*"
        r"[\(\[](\d{1,3})[\)\]]\s*(.+)$", stam)
    if haakjes:  # (Artiest) - (Album) (nr) Titel
        return {"artiest": haakjes[1].strip(), "album": haakjes[2].strip(),
                "nummer": int(haakjes[3]), "titel": haakjes[4].strip()}

    uit = {}
    aantal = len(delen)
    if aantal >= 5 and getal(delen[-3], 20) and getal(delen[-2]):
        # Artiest - Album - cd - nr - Titel
        uit = {"artiest": delen[0], "album": " - ".join(delen[1:-3]),
               "schijf": getal(delen[-3]), "nummer": getal(delen[-2]), "titel": delen[-1]}
    elif aantal >= 3 and getal(delen[0]):
        # nr - Artiest - Titel
        uit = {"nummer": getal(delen[0]), "artiest": delen[1],
               "titel": " - ".join(delen[2:])}
    elif aantal >= 4 and getal(delen[-2]):
        # Artiest - Album - nr - Titel
        uit = {"artiest": delen[0], "album": " - ".join(delen[1:-2]),
               "nummer": getal(delen[-2]), "titel": delen[-1]}
    elif aantal == 3 and getal(delen[1]):
        uit = {"artiest": delen[0], "nummer": getal(delen[1]), "titel": delen[2]}
    elif aantal == 3 and re.match(r"^\d{1,2}\s*\.\s*\D", delen[2]):
        # Artiest - Album - 01.Titel
        nr, titel = delen[2].split(".", 1)
        uit = {"artiest": delen[0], "album": delen[1], "nummer": int(nr),
               "titel": titel.strip()}
    elif aantal == 2 and getal(delen[0], 99):
        uit = {"nummer": getal(delen[0]), "titel": delen[1]}
    elif aantal == 2:
        uit = {"artiest": delen[0], "titel": delen[1]}
    elif aantal == 1:
        dubbel = re.match(r"^([1-9])-(\d{2})\s*[.)\-]?\s*(\D.*)$", stam)       # 1-03 Titel
        voorop = re.match(r"^(?:(0\d)\s*[.)\-]?|(\d{1,2})\s*[.)])\s*(\D.*)$", stam)
        if dubbel:
            uit = {"schijf": int(dubbel[1]), "nummer": int(dubbel[2]), "titel": dubbel[3]}
        elif voorop and int(voorop[1] or voorop[2]):
            uit = {"nummer": int(voorop[1] or voorop[2]), "titel": voorop[3]}
    return uit


def map_en_schijf(pad):
    """(map van het album, cd-nummer volgens de mapnaam of None)."""
    map_ = os.path.dirname(pad)
    ouder, naam = os.path.split(map_)
    naam = herstel_tekst(naam)
    alleen = ALLEEN_SCHIJF.match(naam)
    if alleen:
        return ouder, int(alleen[1])
    basis, schijf = splits_album(naam)
    if schijf:
        return os.path.join(ouder, basis), schijf
    return map_, None


def uit_map(map_, wortels=()):
    """Wat vertellen de mapnamen? Alleen onder je toegevoegde muziekmap."""
    normaal = os.path.normcase(map_)
    wortel = max((w for w in wortels
                  if normaal.startswith(os.path.normcase(w).rstrip("\\/") + os.sep)),
                 key=len, default="")
    rest = map_[len(wortel.rstrip("\\/")):] if wortel else map_
    ruw = [d for d in re.split(r"[\\/]+", rest) if d and not d.endswith(":")]
    # een map die met _ begint (zoals _Todo_Tags) is een werkmap, geen artiest
    delen = ["_" if d.startswith("_") else herstel_tekst(d) for d in ruw]
    while delen and re.fullmatch(r"[\(\[]?\s*bonus( ?(cd|dis[ck]))?\s*[\)\]]?", delen[-1], re.I):
        delen.pop()
    if not delen:
        return {}

    def algemeen(naam):
        kort = sleutel("titel", naam)
        return (naam == "_" or kort in ALGEMENE_MAPPEN
                or kort.startswith(("music", "muziek")))

    jaar = ""

    def schoon(naam):
        nonlocal jaar
        gevonden = re.search(r"[\(\[]\s*((?:19|20)\d\d)\s*[\)\]]", naam)
        if gevonden:
            jaar = jaar or gevonden[1]
            naam = naam.replace(gevonden[0], " ")
        naam = re.sub(r"[\(\[]\s*(\d{2,3}\s*k(bps)?|\d\s*cd'?s?|flac|mp3)\s*[\)\]]", " ",
                      naam, flags=re.I)
        return " ".join(naam.split()).strip(" -")

    ruw_ouder = delen[-2] if len(delen) > 1 else ""
    laatste = schoon(delen[-1])
    ouder = "" if not ruw_ouder or algemeen(ruw_ouder) else schoon(ruw_ouder)
    verzamel = sleutel("titel", ouder) in VERZAMEL
    if verzamel:
        ouder = ""
    if not laatste or algemeen(laatste) or sleutel("titel", laatste) in VERZAMEL:
        return {}

    uit = {}
    stukken = re.split(r"\s+[-–]\s+", laatste)
    if len(stukken) >= 3 and re.fullmatch(r"(19|20)\d\d", stukken[1]):
        jaar = jaar or stukken[1]
        uit = {"artiest": stukken[0], "album": " - ".join(stukken[2:])}
    elif len(stukken) >= 2 and (not ouder
                                or sleutel("artiest", ouder) == sleutel("artiest", stukken[0])):
        uit = {"artiest": stukken[0], "album": " - ".join(stukken[1:])}
    elif ouder:
        if laatste.casefold().startswith(ouder.casefold() + "-"):
            laatste = laatste[len(ouder) + 1:].strip()
        uit = {"artiest": ouder, "album": laatste}
    elif verzamel:
        uit = {"album": laatste, "albumartiest": "Various Artists"}
    else:
        uit = {"misschien_artiest": laatste}  # een map: artiest, of gewoon een verzameling
    if jaar:
        uit["jaar"] = jaar
    return uit


def _vul_uit_buren(leden):
    """Ontbreekt album of artiest bij enkele nummers in een map? Neem dat van de rest."""
    for veld in ("album", "artiest"):
        gevuld = collections.Counter(v[veld] for _, v, _, _ in leden if v[veld])
        if (gevuld and sum(gevuld.values()) * 2 >= len(leden)
                and len({sleutel(veld, w) for w in gevuld}) == 1):
            for _, nieuw, _, _ in leden:
                nieuw[veld] = nieuw[veld] or voorkeur(gevuld)


BLOOT_NUMMER = re.compile(r"^(\d{2})\s+(?=[^\d\s])")


def _nummer_voor_titel(leden):
    """'01 Klacht', '02 Delilah' ...: staat dat bij (bijna) elk nummer van de map, met telkens
    een ander getal, dan is het getal het tracknummer en hoort het niet in de titel."""
    kandidaten = [(lid, BLOOT_NUMMER.match(lid[1]["titel"])) for lid in leden]
    kandidaten = [(lid, m) for lid, m in kandidaten if m and int(m[1])]
    getallen = [int(m[1]) for _, m in kandidaten]
    # nummers die al vaststaan (bv. '01' tot '09' zijn al herkend) tellen mee, maar mogen
    # niet botsen met de getallen die we nu in de titels zien
    al_gekend = [lid[1]["nummer"] for lid, m in
                 [(lid, BLOOT_NUMMER.match(lid[1]["titel"])) for lid in leden]
                 if not (m and int(m[1])) and lid[1]["nummer"]]
    if len(kandidaten) < 3 or len(kandidaten) + len(al_gekend) < 0.6 * len(leden) \
            or len(set(getallen)) != len(getallen) or set(getallen) & set(al_gekend):
        return
    for lid, m in kandidaten:
        nieuw = lid[1]
        if nieuw["nummer"] in (None, int(m[1])):
            nieuw["nummer"] = int(m[1])
            nieuw["titel"] = nieuw["titel"][m.end():]


def _vul_uit_map(leden, info):
    """Vul lege velden uit de mapnaam. Geeft een lijst opmerkingen."""
    opmerkingen = []
    if "artiest" in info and "album" in info:  # staan ze in het bestand omgewisseld?
        wissel = (sleutel("artiest", info["artiest"]), sleutel("artiest", info["album"]))
        for _, nieuw, _, _ in leden:
            nu = (sleutel("artiest", nieuw["album"]), sleutel("artiest", nieuw["artiest"]))
            if nu == wissel and wissel[0] != wissel[1]:
                nieuw["artiest"], nieuw["album"] = nieuw["album"], nieuw["artiest"]
                if tr("artiest en album stonden omgewisseld") not in opmerkingen:
                    opmerkingen.append(tr("artiest en album stonden omgewisseld"))
    misschien = info.get("misschien_artiest")
    if misschien:
        bekend = collections.Counter(
            a for n, v, _, _ in leden
            for a in (v["artiest"], uit_bestandsnaam(n["pad"]).get("artiest"))
            if a and sleutel("artiest", a) == sleutel("artiest", misschien))
        if bekend:
            info = {**info, "artiest": voorkeur(bekend)}

    gebruikt = False
    for _, nieuw, _, _ in leden:
        for veld in ("artiest", "album", "albumartiest", "jaar"):
            if not info.get(veld):
                continue
            kaal = veld == "album" and sleutel("album", nieuw["album"]) in KAAL_ALBUM
            if not nieuw[veld]:
                nieuw[veld], gebruikt = info[veld], True
            elif kaal and info.get("artiest"):
                nieuw[veld], gebruikt = f"{info['artiest']} {nieuw[veld]}", True
    if gebruikt:
        opmerkingen.append(tr("iets ingevuld uit de mapnaam, kijk even na"))
    return opmerkingen


def _voorstel(n):
    """Wat zou dit ene nummer worden? Geeft (nieuwe waarden, verschillen met de naam)."""
    naam = uit_bestandsnaam(n["pad"])
    _, map_schijf = map_en_schijf(n["pad"])
    stam = os.path.splitext(os.path.basename(n["pad"]))[0]

    titel = (n["titel"] or "").strip()
    nummer = n["nummer"] or None
    if not titel or titel == stam:  # geen titel in het bestand
        titel = naam.get("titel") or titel
        # 'Memory - Cats' bij artiest 'Barbara Streisand': het eerste deel is geen artiest
        # die we kunnen bevestigen, dus de titel blijft volledig (anders gaat info verloren)
        tag_artiest = ingevuld(n["artiest"])
        if (naam.get("titel") and naam.get("artiest") and tag_artiest
                and not naam.get("album")
                and sleutel("artiest", naam["artiest"]) != sleutel("artiest", tag_artiest)
                # 'The Complete Tom Jones - 05 ...': het voorste deel is de artiest of het album
                and sleutel("artiest", tag_artiest) not in sleutel("artiest", naam["artiest"])
                and sleutel("album", naam["artiest"]) != sleutel("album", n["album"] or "")):
            titel = f"{naam['artiest']} - {naam['titel']}"
    titel = herstel_tekst(titel)
    voorop = re.match(r"^(\d{2})\s*[-.)]\s*(?=[^\d\s])", titel)
    if voorop and int(voorop[1]) and (nummer or naam.get("nummer")) in (None, int(voorop[1])):
        nummer = nummer or int(voorop[1])
        titel = titel[voorop.end():]

    # 'Unknown Artist' telt als leeg, zodat bestands- en mapnaam mogen aanvullen
    artiest = zonder_haakjes(herstel_tekst(ingevuld(n["artiest"])) or naam.get("artiest", ""))
    album, album_schijf = splits_album(
        herstel_tekst(ingevuld(n["album"])) or naam.get("album", ""))
    # '(Disc 2)' in de albumnaam is betrouwbaarder dan het cd-veld: sommige
    # programma's zetten daar overal 1 in
    schijf = album_schijf or n["schijf"] or naam.get("schijf") or map_schijf

    anders = []
    if n["nummer"] and naam.get("nummer") and n["nummer"] != naam["nummer"]:
        anders.append("tracknummer")
    return {"schijf": schijf, "nummer": nummer or naam.get("nummer"), "artiest": artiest,
            "titel": titel,
            "albumartiest": ("" if geen_naam(n["albumartiest"]) else
                             zonder_haakjes(herstel_tekst(ingevuld(n["albumartiest"])))),
            "album": album, "jaar": n["jaar"] or ""}, anders


def _artiest_en_titel(waarden, pad):
    """('Gang Starr', '1-2 And 1-2') als de titel eigenlijk 'Artiest - Titel' is."""
    delen = re.split(r"\s+[-–]\s+", waarden["titel"], maxsplit=1)
    if len(delen) != 2 or not all(d.strip() for d in delen) or delen[0].strip().isdigit():
        return None
    voor, na = (d.strip() for d in delen)
    if GEEN_TITEL.match(na):  # 'Zomer - Live' is geen artiest met titel
        return None
    in_naam = uit_bestandsnaam(pad).get("artiest")
    if in_naam and sleutel("artiest", in_naam) != sleutel("artiest", voor):
        return None
    return voor, na


def _haal_artiest_uit_titels(leden):
    """Verzamelalbums en soundtracks. Geeft True als er iets verplaatst is.

    Staat bij de meeste nummers 'Artiest - Titel' in de titel, met telkens een
    andere artiest, dan is wat nu bij 'artiest' staat niet de echte artiest.
    """
    for _, nieuw, _, _ in leden:  # artiest staat er dubbel: 'Adele - Hello' bij Adele
        gesplitst = re.split(r"\s+[-–]\s+", nieuw["titel"], maxsplit=1)
        if (len(gesplitst) == 2 and gesplitst[1].strip() and nieuw["artiest"]
                and sleutel("artiest", gesplitst[0]) == sleutel("artiest", nieuw["artiest"])):
            nieuw["titel"] = gesplitst[1].strip()

    paren = [(nieuw, _artiest_en_titel(nieuw, n["pad"])) for n, nieuw, _, _ in leden]
    gevonden = [(nieuw, paar) for nieuw, paar in paren if paar]
    if len(gevonden) < 3 or len(gevonden) < 0.6 * len(leden):
        return False
    verschillend = {sleutel("artiest", paar[0]) for _, paar in gevonden}
    nu = {sleutel("artiest", nieuw["artiest"]) for nieuw, _ in gevonden}
    staarten = collections.Counter(sleutel("titel", paar[1]) for _, paar in gevonden)
    if len(nu) != 1 or len(verschillend) < 3 or staarten.most_common(1)[0][1] > len(gevonden) / 2:
        return False

    oude_artiest = gevonden[0][0]["artiest"]
    for nieuw, (voor, na) in gevonden:
        # 'Soundtrack' van artiest 'Blade' wordt album 'Blade Soundtrack'
        if (sleutel("album", nieuw["album"]) in KAAL_ALBUM and oude_artiest
                and sleutel("artiest", oude_artiest) not in GEEN_ARTIEST):
            nieuw["album"] = f"{oude_artiest} {nieuw['album']}"
        if sleutel("artiest", nieuw["albumartiest"]) in GEEN_ARTIEST | nu:
            nieuw["albumartiest"] = "Various Artists"
        nieuw["artiest"], nieuw["titel"] = voor, na
    return True


def _is_verzameling(leden):
    """Een album met veel verschillende artiesten, waarvan er geen de hoofdrol heeft."""
    telling = collections.Counter(sleutel("artiest", v["artiest"])
                                  for _, v, _, _ in leden if v["artiest"])
    totaal = sum(telling.values())
    return (len(telling) >= 3 and totaal >= 0.8 * len(leden)
            and telling.most_common(1)[0][1] <= 0.5 * totaal)


def _verschilt(oud, nieuw):
    return (oud or "") != (nieuw or "")


def zoek_albums(nummers, wortels=()):
    """Albums waar iets aan te vullen of recht te zetten valt."""
    per_map = collections.defaultdict(list)
    for n in nummers:
        nieuw, anders = _voorstel(n)
        map_, _ = map_en_schijf(n["pad"])
        per_map[os.path.normcase(map_)].append((n, nieuw, anders, map_))

    groepen = collections.defaultdict(list)
    opmerkingen = {}
    for mapsleutel, leden in per_map.items():
        if os.path.basename(leden[0][3]) != ONBEKEND:  # daar horen buren niet samen
            _vul_uit_buren(leden)
            _nummer_voor_titel(leden)
        opmerkingen[mapsleutel] = _vul_uit_map(leden, uit_map(leden[0][3], wortels))
        for lid in leden:
            groepen[(mapsleutel, sleutel("album", lid[1]["album"]))].append(lid)

    albums = []
    for (mapsleutel, albumsleutel), leden in groepen.items():
        map_ = leden[0][3]
        uit_titel = _haal_artiest_uit_titels(leden)
        artiesten = collections.Counter(v["artiest"] for _, v, _, _ in leden if v["artiest"])
        een_artiest = (len({sleutel("artiest", a) for a in artiesten}) == 1
                       and sum(artiesten.values()) == len(leden))
        artiest = voorkeur(artiesten) if een_artiest else ""
        if sleutel("artiest", artiest) in GEEN_ARTIEST:
            artiest = ""

        namen = collections.Counter(v["album"] for _, v, _, _ in leden if v["album"])
        albumnaam = voorkeur(namen) if namen else ""
        albumartiesten = collections.Counter(
            v["albumartiest"] for _, v, _, _ in leden if v["albumartiest"])
        gedeeld = voorkeur(albumartiesten) if albumartiesten else artiest
        verzameling = bool(albumsleutel) and not gedeeld and _is_verzameling(leden)
        if verzameling:
            gedeeld = "Various Artists"
        if uit_titel:
            namen_nieuw = collections.Counter(v["album"] for _, v, _, _ in leden if v["album"])
            albumnaam = voorkeur(namen_nieuw) if namen_nieuw else ""

        regels = []
        for n, nieuw, anders, _ in leden:
            if albumsleutel:  # alleen binnen een echt album gelijktrekken
                nieuw["album"] = albumnaam
                nieuw["albumartiest"] = nieuw["albumartiest"] or gedeeld
                if artiest:
                    nieuw["artiest"] = artiest
                # 'bon jovi' als albumartiest naast 'Bon Jovi' als artiest
                laag = nieuw["albumartiest"]
                if (laag and laag == laag.lower() and laag != nieuw["artiest"]
                        and sleutel("artiest", laag) == sleutel("artiest", nieuw["artiest"])):
                    nieuw["albumartiest"] = nieuw["artiest"]
            nieuw["titel"] = kuis_titel(nieuw["titel"], nieuw["artiest"], nieuw["album"],
                                        nieuw["nummer"])
            for veld in ("artiest", "album", "albumartiest"):
                nieuw[veld] = nieuw[veld] or n[veld] or ""  # niets beters gevonden: laten staan
            oud = {veld: n[veld] for veld in VELDEN}
            regels.append({"id": n["id"], "bestand": os.path.basename(n["pad"]),
                           "oud": oud, "nieuw": nieuw, "anders": anders})
        if not any(_verschilt(r["oud"][v], r["nieuw"][v]) for r in regels for v in VELDEN):
            continue
        regels.sort(key=lambda r: (r["nieuw"]["schijf"] or 0, r["nieuw"]["nummer"] or 999,
                                   r["bestand"].casefold()))

        waarschuwingen = list(opmerkingen[mapsleutel])
        if verzameling:
            waarschuwingen.append(tr("album met veel verschillende artiesten: Albumartiest "
                                  "'Various Artists' voorgesteld"))
        if uit_titel:
            waarschuwingen.append(tr("artiest uit de titel gehaald, kijk even na"))
        plaatsen = collections.Counter(
            (r["nieuw"]["schijf"] or 1, r["nieuw"]["nummer"])
            for r in regels if r["nieuw"]["nummer"])
        if albumsleutel and any(a > 1 for a in plaatsen.values()):
            waarschuwingen.append(tr("hetzelfde tracknummer komt twee keer voor"))
        zonder = sum(not r["nieuw"]["nummer"] for r in regels)
        verbeterd = sum(bool(r["oud"]["schijf"]) and r["oud"]["schijf"] != r["nieuw"]["schijf"]
                        for r in regels)
        opmerking = []
        if verbeterd:
            opmerking.append(tr("bij {0} stond een ander cd-nummer dan in de albumnaam").format(verbeterd))
        if albumsleutel and zonder:
            opmerking.append(tr("{0} zonder tracknummer").format(zonder))
        if any(r["anders"] for r in regels):
            waarschuwingen.append(tr("bestandsnaam of albumnaam spreekt de gegevens tegen"))

        schijven = collections.Counter(r["nieuw"]["schijf"] for r in regels)
        if any(schijven):
            verdeling = " · ".join(
                tr("cd {0}: {1}").format(s, a) if s else tr("zonder cd-nummer: {0}").format(a)
                for s, a in sorted(schijven.items(), key=lambda p: p[0] or 99))
        else:
            verdeling = tr("{0} nummer(s)").format(len(regels))

        if albumsleutel:
            titel = " – ".join(filter(None, [artiest or gedeeld, albumnaam]))
        else:
            titel = tr("(zonder album) {0}").format(os.path.basename(map_))
        albums.append({"titel": titel, "map": map_, "verdeling": verdeling,
                       "waarschuwingen": waarschuwingen, "regels": regels,
                       # geen risico, wel goed om te weten
                       "opmerking": "; ".join(opmerking),
                       "sleutel": (albumsleutel, sleutel("artiest", artiest or gedeeld))
                       if albumsleutel else None})

    keren = collections.Counter(a["sleutel"] for a in albums if a["sleutel"])
    for album in albums:
        album["ook_elders"] = bool(album["sleutel"]) and keren[album["sleutel"]] > 1
    return sorted(albums, key=lambda a: (a["titel"].casefold(), a["map"].casefold()))


def verloren_bij_hernoemen(nummer, patroon, mappatroon=""):
    """Wat staat alleen in de oude naam en zou dus verdwijnen?"""
    naam = uit_bestandsnaam(nummer["pad"])
    _, map_schijf = map_en_schijf(nummer["pad"])
    beide = (patroon + mappatroon).lower()
    kwijt = []
    for veld, woord in [("nummer", tr("tracknummer")), ("schijf", tr("cd-nummer")),
                        ("album", tr("album")), ("artiest", tr("artiest"))]:
        in_naam = naam.get(veld) or (map_schijf if veld == "schijf" and mappatroon else None)
        if in_naam and not nummer[veld] and "{" + veld + "}" not in beide:
            kwijt.append(woord)
    stam = os.path.splitext(os.path.basename(nummer["pad"]))[0]
    if nummer["titel"] == stam and naam.get("titel") not in (None, stam):
        kwijt.append(tr("titel"))  # er zit nog geen echte titel in het bestand
    return kwijt
