# Music Center

*[Nederlandse versie hieronder](#nederlands)*

**[⬇ Download the latest version](https://github.com/MysticFist-Tools/music-center/releases/latest)** (Windows, no installation needed)

A free Windows program to clean up and organise your music library: check tags, repair titles and
artists, find duplicates, add covers, look up info online, recognise tracks by sound, and put
everything in a tidy folder structure (`ARTIST \ ALBUM \ CD n \ Track - Title`).

Nothing is changed in your files without a preview first, and everything the program does is
logged so you can undo it.

The program and its manual are available in **English** and **Dutch (Nederlands)**. You choose the
language in the top right, next to Help; by default it follows your Windows language.

## Download

On the [**Releases** page](https://github.com/MysticFist-Tools/music-center/releases/latest) there are three ways to get Music Center:

1. **MusicCenter_Python_Included.zip**: unzip and double-click `MusicCenter.exe`. Python is included, nothing to install. This is the easiest one.
2. **MusicCenter_No_Python.zip**: smaller, but you need [Python 3](https://www.python.org/downloads/). Unzip and double-click `Start Music Center.bat`, which installs the rest.
3. **Source code (zip)**: the loose files, made by GitHub itself. Or copy the repository with `git clone`.

## Starting with Python (the loose files)

1. Install [Python 3](https://www.python.org/downloads/) if you do not have it yet
   (tick "Add python.exe to PATH" during the installation).
2. Download this folder (Code > Download ZIP) and unzip it.
3. Double-click `Start Music Center.bat`.
   The first time the components are installed; that takes a few minutes.
4. Start with File > Add folder. You find the manual with F1.

More explanation is in `READ-ME.txt` (English) and `LEESMIJ.txt` (Dutch).

## Looking things up online

To search for albums and recognise tracks, the program uses
[MusicBrainz](https://musicbrainz.org) and [AcoustID](https://acoustid.org) (Chromaprint).
What exactly goes online is described in the manual under "What goes online?".
Your music files themselves are never sent, only a short sound fingerprint or search terms.

At start-up the program checks GitHub at most once a day for a newer version and only shows a
notice; nothing is installed. You can switch that off in the Help menu.

## Translations

The texts are in `broncode/talen`: `en.py` (the program texts) and `handleiding_en.py` (the manual).
Dutch is the source language in the code. Another language is a new file `talen/<code>.py` with the
same keys as `en.py` (and optionally `talen/handleiding_<code>.py`); French and German are planned.
Corrections to the English texts are welcome.

## Components used

PySide6 (Qt for Python), mutagen, tinytag and fpcalc (Chromaprint). Their licences remain in
force for those components.

## Made by

MysticFist

## Licence

Music Center is free software, released under the **GNU General Public License, version 3 or later** (GPL-3.0-or-later). See [LICENSE](LICENSE).

You may use, change and share it for free, as long as you pass on the source code under the same licence. Under [NOTICE.txt](NOTICE.txt) the maker's name (MysticFist) and the reference to this original version must stay, and you must clearly state that your version has been modified.

The third-party components and their licences are listed in [THIRD-PARTY-NOTICES.txt](THIRD-PARTY-NOTICES.txt).

Copyright (C) 2026 MysticFist

---

# Nederlands

**[⬇ Download de nieuwste versie](https://github.com/MysticFist-Tools/music-center/releases/latest)** (Windows, geen installatie nodig)

Een gratis programma voor Windows om je muziekbibliotheek op te kuisen en netjes te ordenen:
tags nakijken, titels en artiesten herstellen, dubbels vinden, hoezen toevoegen en alles in
een mappenstructuur zetten (`ARTIEST \ ALBUM \ CD n \ Nummer - Titel`).

Het programma wijzigt niets aan je bestanden zonder dat je eerst een voorbeeld ziet, en alles
wat het doet wordt bijgehouden in een logboek zodat je het ongedaan kan maken.

Het programma en de handleiding zijn in het **Nederlands** en het **Engels**. Je kiest de taal
rechtsboven, naast Help; standaard volgt het de taal van Windows.

## Downloaden

Op de [pagina **Releases**](https://github.com/MysticFist-Tools/music-center/releases/latest) staan drie manieren om Music Center te krijgen:

1. **MusicCenter_Python_Included.zip**: uitpakken en dubbelklikken op `MusicCenter.exe`. Python zit erin, je hoeft niets te installeren. Dit is de makkelijkste.
2. **MusicCenter_No_Python.zip**: kleiner, maar je hebt [Python 3](https://www.python.org/downloads/) nodig. Uitpakken en dubbelklikken op `Start Music Center.bat`, dat installeert de rest.
3. **Source code (zip)**: de losse bestanden, gemaakt door GitHub zelf. Of kopieer de repository met `git clone`.

## Starten met Python (de losse bestanden)

1. Installeer [Python 3](https://www.python.org/downloads/) als je dat nog niet hebt
   (vink tijdens de installatie "Add python.exe to PATH" aan).
2. Download deze map (Code > Download ZIP) en pak hem uit.
3. Dubbelklik op `Start Music Center.bat`.
   De eerste keer worden de onderdelen geïnstalleerd; dat duurt enkele minuten.
4. Begin met Bestand > Map toevoegen. De handleiding vind je met F1.

Meer uitleg staat in `LEESMIJ.txt` (Nederlands) en `READ-ME.txt` (Engels).

## Online opzoeken

Voor het zoeken van albums en het herkennen van nummers gebruikt het programma
[MusicBrainz](https://musicbrainz.org) en [AcoustID](https://acoustid.org) (Chromaprint).
Wat er precies online gaat, staat in de handleiding onder "Wat gaat er online?".
Je muziekbestanden zelf worden nooit verstuurd, alleen een korte klankvingerafdruk of
zoektermen.

Bij het opstarten kijkt het programma hooguit één keer per dag op GitHub of er een nieuwere versie is
en toont dan alleen een melding; er wordt niets geïnstalleerd. Dat kan je uitzetten in het Help-menu.

## Vertalingen

De teksten staan in `broncode/talen`: `en.py` (de programmateksten) en `handleiding_en.py` (de handleiding).
In de code zelf is Nederlands de brontaal. Een extra taal is een nieuw bestand `talen/<code>.py` met
dezelfde sleutels als `en.py` (en eventueel `talen/handleiding_<code>.py`); Frans en Duits staan gepland.
Verbeteringen aan de Engelse teksten zijn welkom.

## Gebruikte onderdelen

PySide6 (Qt for Python), mutagen, tinytag en fpcalc (Chromaprint). Hun licenties blijven van
toepassing op die onderdelen.

## Gemaakt door

MysticFist

## Licentie

Music Center is vrije software, uitgegeven onder de **GNU General Public License, versie 3 of later** (GPL-3.0-or-later). Zie [LICENSE](LICENSE).

Je mag het gratis gebruiken, aanpassen en doorgeven, zolang je de broncode meegeeft onder dezelfde licentie. Volgens [NOTICE.txt](NOTICE.txt) blijft de naam van de maker (MysticFist) en de verwijzing naar deze oorspronkelijke versie staan, en vermeld je duidelijk dat jouw versie aangepast is.

De onderdelen van derden en hun licenties staan in [THIRD-PARTY-NOTICES.txt](THIRD-PARTY-NOTICES.txt).

Copyright (C) 2026 MysticFist
