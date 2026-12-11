# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. Zie LICENSE en NOTICE.txt.
"""Info en hoezen opzoeken bij MusicBrainz en het Cover Art Archive.

Dit bestand verandert niets: het haalt gegevens op en doet een voorstel.
Alleen artiest-, album- en titelnamen (en je contactadres) gaan naar die diensten.
"""

import copy
import difflib
import http.client
import json
import logging
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from albums import VERZAMEL, map_en_schijf, splits_album
from vergelijken import (GEEN_ECHTE_TITEL, ONBEKEND, geen_naam, herstel_tekst, ingevuld,
                         is_rommel, sleutel)
from taal import tr

MUSICBRAINZ = "https://musicbrainz.org/ws/2"
HOEZENARCHIEF = "https://coverartarchive.org"
PAUZE = 1.1  # MusicBrainz aanvaardt hoogstens een vraag per seconde

# MusicBrainz gebruikt 'mooie' leestekens, wij de gewone van het toetsenbord
LEESTEKENS = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"',
                            "‐": "-", "‑": "-", "…": "..."})


class OnlineFout(Exception):
    pass


def _gewoon(tekst):
    return (tekst or "").translate(LEESTEKENS).strip()


def _artiestnaam(delen):
    return _gewoon("".join(d.get("name", "") + d.get("joinphrase", "") for d in delen or []))


def _jaar(datum):
    return int(datum[:4]) if datum and datum[:4].isdigit() else None


def _tussen_aanhalingstekens(tekst):
    return '"' + tekst.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _soepele_zoekterm(album):
    """Lucene-zoekterm die tikfouten verdraagt: woorden van 4+ letters mogen 1-2 letters
    afwijken ('Pont' vindt 'Point'). Korte woorden blijven exact."""
    woorden = re.findall(r"[^\W_]+", album)
    delen = [f"{w}~" if len(w) >= 4 else w for w in woorden]
    return "(" + " AND ".join(delen) + ")" if delen else ""


class Zoeker:
    def __init__(self, contact, versie, openen=urllib.request.urlopen, pauze=PAUZE):
        contact = contact.encode("ascii", "ignore").decode()
        self.kop = {"User-Agent": f"MusicCenter/{versie} ( {contact} )"}
        self.openen = openen
        self.pauze = pauze
        self.laatste = 0.0

    def _haal(self, adres):
        """De inhoud van een adres, of None als het niet bestaat."""
        for poging in range(5):
            if adres.startswith(MUSICBRAINZ):
                wacht = self.laatste + self.pauze - time.monotonic()
                if wacht > 0:
                    time.sleep(wacht)
                self.laatste = time.monotonic()
            try:
                vraag = urllib.request.Request(adres, headers=self.kop)
                with self.openen(vraag, timeout=20) as antwoord:
                    return antwoord.read()
            except urllib.error.HTTPError as fout:
                if fout.code == 404:
                    return None
                if fout.code != 503 or poging == 4:
                    raise OnlineFout(tr("text_the_service_answered_with_error").format(fout.code)) from fout
                wacht = (2, 5, 10, 20)[poging] * self.pauze  # te druk: steeds langer wachten
                logging.warning("Dienst heeft het druk (503), %.0f s wachten", wacht)
                time.sleep(wacht)
            except (OSError, http.client.HTTPException) as fout:
                if poging < 2:  # een verbroken verbinding lukt meestal bij een nieuwe poging
                    time.sleep(self.pauze)
                    continue
                raise OnlineFout(tr("text_no_connection").format(getattr(fout, 'reason', fout))) from fout

    def _gegevens(self, adres):
        inhoud = self._haal(adres)
        if inhoud is None:
            return {}
        try:
            return json.loads(inhoud)
        except ValueError as fout:
            raise OnlineFout(tr("text_unreadable_answer_from_the_service")) from fout

    def zoek(self, artiest, album, aantal_nummers=0, verzamel=False, soepel=False):
        """Uitgaven die op deze artiest en dit album lijken, de beste eerst.

        Bij een cd met verschillende artiesten (verzamel) zoeken we alleen op het album: de
        artiest meegeven heeft daar geen zin. Uitgaven van 'Various Artists' komen dan eerst.
        """
        verzamel = verzamel or is_verzamelartiest(artiest)
        self.soepel_gezocht = False

        def vraag_maken(albumterm):
            delen = [f"release:{albumterm}"]
            if artiest and not is_verzamelartiest(artiest):
                delen.append(f"artist:{_tussen_aanhalingstekens(artiest)}")
            return urllib.parse.urlencode(
                {"query": " AND ".join(delen), "fmt": "json", "limit": 25})

        releases = self._gegevens(
            f"{MUSICBRAINZ}/release?{vraag_maken(_tussen_aanhalingstekens(album))}").get("releases", [])
        if not releases and soepel and _soepele_zoekterm(album):
            # niets onder die exacte naam: misschien een tikfout in jouw tags
            releases = self._gegevens(
                f"{MUSICBRAINZ}/release?{vraag_maken(_soepele_zoekterm(album))}").get("releases", [])
            self.soepel_gezocht = bool(releases)
        uit = []
        for r in releases:
            dragers = r.get("media") or []
            uit.append({
                "id": r["id"],
                "artiest": _artiestnaam(r.get("artist-credit")),
                "titel": _gewoon(r.get("title")),
                "jaar": _jaar(r.get("date")),
                "land": r.get("country") or "",
                "drager": " + ".join(d.get("format") or "?" for d in dragers),
                "nummers": r.get("track-count") or sum(d.get("track-count", 0) for d in dragers),
                "toelichting": r.get("disambiguation") or "",
                "score": int(r.get("score") or 0)})
        # beste treffer eerst; daarbinnen wat qua aantal nummers het dichtst ligt. Meer dan
        # een nummer te weinig zakt (een extra track kan), bij gelijke afstand liefst niet te klein
        doel = aantal_nummers
        uit.sort(key=lambda u: (-(u["score"] // 10),
                                verzamel and not is_verzamelartiest(u["artiest"]),
                                u["nummers"] < doel - 1,
                                abs(u["nummers"] - doel), u["nummers"] < doel,
                                u["jaar"] or 9999))
        return uit

    def zoek_op_nummers(self, artiest, titels, aantal_nummers=0, hoeveel=3):
        """Zonder albumnaam: op welke uitgaven staan deze nummers? De uitgave waar de meeste
        van je titels op staan komt eerst, en daarbinnen liefst een gewoon album."""
        gevonden = {}
        for titel in titels[:hoeveel]:
            delen = [f"recording:{_tussen_aanhalingstekens(titel)}"]
            if artiest:
                delen.append(f"artist:{_tussen_aanhalingstekens(artiest)}")
            vraag = urllib.parse.urlencode(
                {"query": " AND ".join(delen), "fmt": "json", "limit": 15})
            for opname in self._gegevens(f"{MUSICBRAINZ}/recording?{vraag}").get("recordings", []):
                if int(opname.get("score") or 0) < 80:
                    continue
                for r in opname.get("releases") or []:
                    if not r.get("id"):
                        continue
                    groep = r.get("release-group") or {}
                    dragers = r.get("media") or []
                    u = gevonden.setdefault(r["id"], {
                        "id": r["id"],
                        "artiest": _artiestnaam(r.get("artist-credit") or opname.get("artist-credit")),
                        "titel": _gewoon(r.get("title")),
                        "jaar": _jaar(r.get("date")),
                        "land": r.get("country") or "",
                        "drager": " + ".join(d.get("format") or "?" for d in dragers),
                        "nummers": r.get("track-count") or sum(d.get("track-count", 0) for d in dragers),
                        "toelichting": r.get("disambiguation") or "",
                        "album": groep.get("primary-type") == "Album" and not groep.get("secondary-types"),
                        "officieel": (r.get("status") or "Official") == "Official",
                        "treffers": set()})
                    u["treffers"].add(sleutel("titel", titel))
        doel = aantal_nummers
        uit = sorted(gevonden.values(), key=lambda u: (
            -len(u["treffers"]), not u["album"], not u["officieel"],
            abs((u["nummers"] or 0) - doel), u["jaar"] or 9999))[:25]
        for u in uit:
            u["score"] = 100 if u["album"] else 80
            del u["treffers"]
        return uit

    def uitgave(self, mbid):
        """Alle gegevens van een uitgave, met de nummers per cd."""
        r = self._gegevens(f"{MUSICBRAINZ}/release/{urllib.parse.quote(mbid)}"
                           "?inc=recordings+artist-credits+release-groups+genres&fmt=json")
        if not r:
            raise OnlineFout(tr("text_this_release_no_longer_exists"))
        groep = r.get("release-group") or {}
        genres = groep.get("genres") or r.get("genres") or []
        genre = max(genres, key=lambda g: g.get("count", 0))["name"].title() if genres else ""
        artiest = _artiestnaam(r.get("artist-credit"))
        # een bijgeleverde dvd telt niet mee als cd
        dragers = [d for d in r.get("media") or []
                   if not re.search("dvd|blu-?ray|vhs", d.get("format") or "", re.I)]
        nummers = []
        for volgorde, drager in enumerate(dragers, 1):
            for spoor in drager.get("tracks") or []:
                nummers.append({
                    "schijf": volgorde if len(dragers) > 1 else None,
                    "nummer": spoor.get("position"),
                    "titel": _gewoon(spoor.get("title")),
                    "artiest": _artiestnaam(spoor.get("artist-credit")) or artiest})
        achterkant = (r.get("cover-art-archive") or {}).get("back")  # None = onbekend
        return {"id": mbid, "groep": groep.get("id"), "artiest": artiest,
                "heeft_achter": achterkant,
                "titel": _gewoon(r.get("title")), "genre": genre,
                # het jaar waarin het album voor het eerst verscheen, niet van een heruitgave
                "jaar": _jaar(groep.get("first-release-date")) or _jaar(r.get("date")),
                "nummers": nummers}

    def uitgave_gecached(self, mbid):
        """Zoals uitgave, maar een uitgave die al opgehaald is kost geen nieuwe aanvraag."""
        cache = self.__dict__.setdefault("_uitgaven", {})
        if mbid not in cache:
            cache[mbid] = self.uitgave(mbid)
        return copy.deepcopy(cache[mbid])

    def hoes(self, uitgave, kant):
        """De afbeelding als bytes, of None als er geen is. kant = 'voor' of 'achter'."""
        if kant == "achter" and uitgave.get("heeft_achter") is False:
            return None
        deel = "front" if kant == "voor" else "back"
        adressen = [f"{HOEZENARCHIEF}/release/{uitgave['id']}/{deel}-{maat}"
                    for maat in (1200, 500)]
        if kant == "voor" and uitgave.get("groep"):  # voorkant van een andere persing
            adressen.append(f"{HOEZENARCHIEF}/release-group/{uitgave['groep']}/front-500")
        for adres in adressen:
            inhoud = self._haal(adres)
            if inhoud:
                return inhoud
        return None


# =====================================================================
#  Jouw nummers naast die van de uitgave
# =====================================================================

def _albumsleutel(nummer):
    map_, _ = map_en_schijf(nummer["pad"])
    album, _ = splits_album(nummer["album"] or "")
    return os.path.normcase(map_), sleutel("album", album)


def groepeer(gekozen, alles):
    """Per album. Een gekozen nummer neemt de rest van zijn album mee."""
    gezocht = {_albumsleutel(n) for n in gekozen}
    gekozen_ids = {n["id"] for n in gekozen}
    groepen = {}
    for n in alles:
        k = _albumsleutel(n)
        # zonder albumnaam weten we niet wat samen hoort: dan alleen wat je koos
        if k in gezocht and (k[1] or n["id"] in gekozen_ids):
            groepen.setdefault(k, []).append(n)
    for leden in groepen.values():
        leden.sort(key=lambda n: (n["schijf"] or 0, n["nummer"] or 0, n["pad"]))
    return list(groepen.values())


def is_verzamelartiest(artiest):
    return sleutel("artiest", artiest or "") in VERZAMEL


def is_verzameling(leden):
    """Een cd met verschillende artiesten: 'Various Artists' als albumartiest, of zonder
    albumartiest met veel verschillende artiesten."""
    if any(is_verzamelartiest(n["albumartiest"]) for n in leden):
        return True
    if any(ingevuld(n["albumartiest"]) and not geen_naam(n["albumartiest"]) for n in leden):
        return False
    artiesten = {sleutel("artiest", n["artiest"]) for n in leden
                 if ingevuld(n["artiest"]) and not geen_naam(n["artiest"])}
    return len(artiesten) >= max(3, len(leden) // 2)


def zoektitels(leden):
    """Titels waarmee je een album kunt vinden als de albumnaam ontbreekt ('Track 1' niet)."""
    uit = []
    for n in leden:
        titel = (n["titel"] or "").strip()
        if ingevuld(titel) and not GEEN_ECHTE_TITEL.match(titel) and titel not in uit:
            uit.append(titel)
    return uit


def verwacht_aantal(leden):
    """Hoeveel nummers de cd minstens lijkt te tellen: heb je nummer 14, dan zeker 14."""
    return max([len(leden)] + [int(n["nummer"] or 0) for n in leden])


def zoekwoorden(leden):
    """(artiest, album) om mee te beginnen zoeken."""
    eerste = leden[0]
    artiest = next((n["albumartiest"] for n in leden
                    if ingevuld(n["albumartiest"]) and not geen_naam(n["albumartiest"])), "")
    if not artiest:
        # een artiest die bij al je nummers dezelfde is (lege of 'Unknown' tellen niet mee)
        artiesten = {sleutel("artiest", n["artiest"]): n["artiest"] for n in leden
                     if ingevuld(n["artiest"]) and not geen_naam(n["artiest"])}
        if len(artiesten) == 1:
            artiest = next(iter(artiesten.values()))
    if sleutel("artiest", artiest) in VERZAMEL:
        artiest = "Various Artists"
    album, _ = splits_album(eerste["album"] or "")
    if not ingevuld(album):
        map_, _ = map_en_schijf(eerste["pad"])
        naam = os.path.basename(map_)
        album = "" if naam == ONBEKEND else herstel_tekst(naam)
    return ingevuld(artiest), album


def _op_titel(titel):
    return sleutel("titel", titel)


def _zonder_toevoeging(titel):
    return sleutel("titel", re.sub(r"[\(\[][^()\[\]]*[\)\]]", " ", titel or ""))


def _koppel_op_plaats(eigen, uitgave, vrij, paren):
    """Wat op titel niet lukte: nummers met een tracknummer (en cd-nummer) die precies een
    nummer op de uitgave aanwijzen. Zonder tracknummer koppelen we niet."""
    meer_cds = any(s["schijf"] for s in uitgave["nummers"])
    for n in eigen:
        if n["id"] in paren or not n["nummer"]:
            continue
        if meer_cds and not n["schijf"]:
            continue  # welke cd? dan raden we niet
        kandidaten = [s for s in vrij
                      if int(s["nummer"] or 0) == int(n["nummer"])
                      and (not meer_cds or int(s["schijf"] or 0) == int(n["schijf"]))]
        if len(kandidaten) == 1:
            paren[n["id"]] = kandidaten[0]
            vrij.remove(kandidaten[0])


def koppel(eigen, uitgave, op_plaats=False):
    """{id van jouw nummer: nummer op de uitgave}. Op titel, elk maar een keer.
    op_plaats=True (je bent zeker van het album): wat overblijft op cd- en tracknummer."""
    vrij = list(uitgave["nummers"])
    paren = {}
    for vereenvoudig in (_op_titel, _zonder_toevoeging):
        for n in eigen:
            doel = vereenvoudig(n["titel"])
            if n["id"] in paren or not doel:
                continue
            kandidaten = [s for s in vrij if vereenvoudig(s["titel"]) == doel]
            if kandidaten:
                beste = min(kandidaten, key=lambda s: (s["schijf"] != n["schijf"],
                                                      s["nummer"] != n["nummer"]))
                paren[n["id"]] = beste
                vrij.remove(beste)
    if op_plaats:
        _koppel_op_plaats(eigen, uitgave, vrij, paren)
    return paren


def voorstel(nummer, spoor, uitgave, vervangen=False):
    """{veld: nieuwe waarde}. Standaard alleen lege velden en hoofdletters in titels."""
    gevonden = {"schijf": spoor["schijf"], "nummer": spoor["nummer"], "titel": spoor["titel"],
                "artiest": spoor["artiest"], "albumartiest": uitgave["artiest"],
                "album": uitgave["titel"], "jaar": str(uitgave["jaar"] or ""),
                "genre": uitgave["genre"]}
    uit = {}
    for veld, nieuw in gevonden.items():
        oud = nummer[veld]
        # 'Track 1', 'CD1', 'artist' en '+/-' tellen als leeg
        leeg = oud in (None, "", 0) or (veld in ("titel", "artiest", "albumartiest", "album")
                                         and is_rommel(veld, oud))
        if nieuw in (None, "") or str(nieuw) == str(oud or ""):
            continue
        # een titel die alleen in hoofdletters verschilt mag altijd mee
        alleen_hoofdletters = veld == "titel" and str(oud).casefold() == str(nieuw).casefold()
        if leeg or vervangen or alleen_hoofdletters:
            uit[veld] = nieuw
    return uit


# =====================================================================
#  Vanzelf overnemen: alleen als het zeker hetzelfde album is
# =====================================================================

def _zelfde_album(gevonden, eigen):
    zonder = re.sub(r"\s*[\(\[][^()\[\]]*[\)\]]\s*$", "", gevonden)  # '(Remastered)'
    reeks = zonder.partition(": ")[2]  # 'Radio 538: Hitzone 51'
    return sleutel("album", eigen) in {sleutel("album", t) for t in (gevonden, zonder, reeks) if t}


def _zelfde_artiest(eigen, gevonden):
    a, b = sleutel("artiest", ingevuld(eigen)), sleutel("artiest", gevonden)
    if not a or a in VERZAMEL or a == b:
        return True
    if min(len(a), len(b)) >= 3 and (a in b or b in a):  # 'U2' naast 'U2 & gast'
        return True
    # een andere schrijfwijze ('Pink' en 'P!nk'), niet een andere artiest
    return difflib.SequenceMatcher(None, a, b).ratio() >= GELIJKENIS


def _zelfde_titel(eigen, gevonden):
    """'(Remastered)' en '(feat. ...)' tellen niet; '(Live)' of '(Remix)' wel."""
    def kaal(titel):
        return _op_titel(re.sub(r"[\(\[][^()\[\]]*(remaster|feat|ft\.)[^()\[\]]*[\)\]]", "",
                                titel or "", flags=re.IGNORECASE))
    return kaal(eigen) == kaal(gevonden)


def _zelfde_plaats(nummer, spoor):
    """Tracknummer en cd-nummer mogen ontbreken, maar niet tegenspreken."""
    return all(not nummer[veld] or not spoor[veld] or int(nummer[veld]) == int(spoor[veld])
               for veld in ("nummer", "schijf"))


GELIJKENIS = 0.75  # zo sterk moeten twee schrijfwijzen van een artiest op elkaar lijken
BIJNA = 0.9        # zoveel van jouw nummers moet op de uitgave kloppen


def afwijkend(leden, uitgave):
    """Jouw nummers die niet kloppen met deze uitgave: titel, tracknummer of artiest."""
    paren = koppel(leden, uitgave)
    return [n for n in leden if n["id"] not in paren or not (
        _zelfde_titel(n["titel"], paren[n["id"]]["titel"])
        and _zelfde_plaats(n, paren[n["id"]])
        and _zelfde_artiest(n["artiest"], paren[n["id"]]["artiest"]))]


def klopt(leden, uitgave):
    return len(leden) - len(afwijkend(leden, uitgave)) >= BIJNA * len(leden)


def voorstellen(leden, uitgave, vervangen=False):
    """{id: wijzigingen}. Wat afwijkt krijgt alleen de albumgegevens, zodat het album
    samen blijft; titel, nummer en artiest blijven zoals ze waren."""
    paren = koppel(leden, uitgave)
    fout = {n["id"] for n in afwijkend(leden, uitgave)}
    leeg = dict.fromkeys(("schijf", "nummer", "titel", "artiest"))
    uit = {}
    for n in leden:
        nieuw = voorstel(n, leeg if n["id"] in fout else paren[n["id"]], uitgave, vervangen)
        if nieuw:
            uit[n["id"]] = nieuw
    return uit


def te_weinig(nummers, verwacht):
    """Een uitgave met veel minder nummers dan jouw cd kan het niet zijn (een bonustrack meer
    of minder wel). Meer nummers kan wel: misschien heb je maar een deel van de cd."""
    return bool(nummers) and nummers + 3 < verwacht and nummers < 0.8 * verwacht


def beoordeel(zoeker, leden, treffers, hoeveel=6):
    """Zet bij elke treffer of hij kan kloppen en sorteer: wat klopt eerst.

    t['onmogelijk']: veel minder nummers dan jouw cd. t['klopt']: hoeveel van jouw nummers op
    de uitgave kloppen (alleen voor de beste paar, en alleen als je echte titels hebt).
    """
    verwacht = verwacht_aantal(leden)
    echte_titels = len(zoektitels(leden)) >= max(2, len(leden) // 2)
    for t in treffers:
        t["onmogelijk"] = te_weinig(t.get("nummers"), verwacht)
        t["klopt"], t["van"] = None, len(leden)
    if echte_titels:
        for t in [t for t in treffers if not t["onmogelijk"]][:hoeveel]:
            try:
                uitgave = zoeker.uitgave_gecached(t["id"])
            except OnlineFout as fout:
                logging.warning("Uitgave niet gecontroleerd (%s): %s", t["id"], fout)
                continue
            t["klopt"] = len(leden) - len(afwijkend(leden, uitgave))

    def rang(i_t):
        i, t = i_t
        if t["onmogelijk"]:
            return (3, 0, i)
        if t["klopt"] is None:
            return (1, 0, i)
        verhouding = t["klopt"] / max(1, t["van"])
        return (0 if verhouding >= 0.5 else 2, -verhouding, i)

    return [t for _, t in sorted(enumerate(treffers), key=rang)]


AANDEEL = 0.4   # zoveel van de cd moet je hebben om het als album te behandelen ...
GENOEG = 10     # ... of zoveel liedjes (grote verzamelbox)
LOS = "los"


def losse_liedjes(leden, totaal):
    """Heb je maar een paar liedjes van een cd met dit aantal nummers?"""
    return len(leden) < GENOEG and len(leden) < AANDEEL * totaal


def zoek_vanzelf(zoeker, leden, kanten, hoogstens=5, ook_los=False, met_hoezen=True):
    """(uitgave, {kant: afbeelding}) als we zeker genoeg zijn, anders None.

    LOS = overgeslagen omdat je maar een paar liedjes van die cd hebt.
    met_hoezen=False: de afbeeldingen haal je zelf op met haal_hoezen.
    """
    album, _ = splits_album(ingevuld(leden[0]["album"]))
    artiest, zoekalbum = zoekwoorden(leden)

    def niet_zeker(reden):  # in het logbestand, zodat je kunt zien waarom
        logging.warning("Niet zeker: %s / %s (%d nummers): %s",
                        artiest or "?", zoekalbum or "?", len(leden), reden)

    if not album or not any(ingevuld(n["artiest"]) or ingevuld(n["albumartiest"])
                            for n in leden):
        niet_zeker(tr("text_no_album_name_or_artist"))
        return None  # zonder albumnaam of artiest valt er niets te controleren
    verzamel = is_verzameling(leden)
    if verzamel:
        artiest = ""  # bij verschillende artiesten zoeken we alleen op het album
    passend = [t for t in zoeker.zoek(artiest, zoekalbum, verwacht_aantal(leden), verzamel)
               if _zelfde_album(t["titel"], album)
               and (not t["nummers"] or t["nummers"] >= BIJNA * len(leden))]
    if not passend:
        niet_zeker(tr("text_nothing_found_with_that_name"))
        return None
    aantallen = [t["nummers"] for t in passend if t["nummers"]]
    if not ook_los and aantallen and losse_liedjes(leden, min(aantallen)):
        return LOS  # dat weten we al na een vraag
    beste, rang, meeste, gevonden_bij = None, None, 0, None
    for i, treffer in enumerate(passend[:hoogstens]):
        uitgave = zoeker.uitgave(treffer["id"])
        fout = len(afwijkend(leden, uitgave))
        meeste = max(meeste, len(leden) - fout)
        if not klopt(leden, uitgave):
            continue
        if beste is None and not ook_los and losse_liedjes(leden, len(uitgave["nummers"])):
            return LOS
        # liefst zo weinig mogelijk afwijkingen, en dan een persing met achterkant
        zonder_achter = "achter" in kanten and not uitgave["heeft_achter"]
        if rang is None or (fout, zonder_achter) < rang:
            beste, rang = uitgave, (fout, zonder_achter)
        gevonden_bij = i if gevonden_bij is None else gevonden_bij
        if rang == (0, False) or i > gevonden_bij:  # hoogstens nog een persing erna
            break
    if beste is None:
        niet_zeker(tr("text_found_but_at_most_tracks").format(meeste))
        return None
    return beste, haal_hoezen(zoeker, beste, kanten) if met_hoezen else {}


def haal_hoezen(zoeker, uitgave, kanten):
    """{kant: afbeelding}. Mag naast het zoeken lopen: het Hoezenarchief kent geen limiet."""
    beelden = {}
    for kant in kanten:
        try:
            beelden[kant] = zoeker.hoes(uitgave, kant)
        except OnlineFout as fout:
            logging.warning("Hoes niet opgehaald (%s, %s): %s", uitgave["id"], kant, fout)
            uitgave["hoes_mislukt"] = True  # volgende ronde opnieuw proberen
    return {kant: beeld for kant, beeld in beelden.items() if beeld}
