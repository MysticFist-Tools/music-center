# Music Center

[![Downloads](https://img.shields.io/github/downloads/MysticFist-Tools/music-center/total)](https://github.com/MysticFist-Tools/music-center/releases) [![Latest release](https://img.shields.io/github/v/release/MysticFist-Tools/music-center)](https://github.com/MysticFist-Tools/music-center/releases/latest) ![Platform](https://img.shields.io/badge/platform-Windows-0078D6) [![License](https://img.shields.io/github/license/MysticFist-Tools/music-center)](LICENSE) ![Python](https://img.shields.io/badge/python-3-3776AB) ![Languages](https://img.shields.io/badge/languages-EN%20%7C%20NL%20%7C%20FR-blue)

*[Nederlandse versie hieronder](#nederlands)*

**[⬇ Download the latest version](https://github.com/MysticFist-Tools/music-center/releases/latest)** (Windows, no installation needed)

A free Windows program to clean up and organise your music library: check tags, repair titles and
artists, find duplicates, add covers, look up info online, recognise tracks by sound, and put
everything in a tidy folder structure (`ARTIST \ ALBUM \ CD n \ Track - Title`).

Nothing is changed in your files without a preview first, and everything the program does is
logged so you can undo it.

The program and its manual are available in **English**, **Dutch (Nederlands)** and **French (Français)**, and you can add more languages yourself (see [Translations](#translations)). You choose the
language in the top right, next to Help; by default it follows your Windows language if that language is available, otherwise English.

## Screenshots

<p align="center"><img src="screenshots/main-window.jpg" alt="Main window: your library as a list, filters on top, cover and file info on the right" width="820"></p>

*The main window: your whole library in one list, with filters on top and the cover and file info on the right.*

<p align="center"><img src="screenshots/look-up-online.jpg" alt="Looking up info and covers online, with a preview of what will change" width="820"></p>

*Looking up info and covers online. Yellow shows what will change; nothing happens before you accept.*

<p align="center">
<img src="screenshots/clean-up-assistant.jpg" alt="The clean-up assistant: all steps from top to bottom" height="360">
&nbsp;
<img src="screenshots/actions-menu.jpg" alt="The Actions menu with all steps" height="360">
&nbsp;
<img src="screenshots/settings.jpg" alt="Settings: choose your columns and filters" height="360">
</p>

*The clean-up assistant walks you through the steps, the Actions menu has them all, and in Settings you choose your own columns and filters.*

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

At start-up the program checks GitHub for a newer version and only shows a notice (by default at most
once a day; you choose how often, or switch it off, in File > Settings > Updates). If you click "Version x available" you get an OK/Cancel
question; on OK the update is downloaded, checked and installed (your `data` folder is left alone) and
Music Center restarts by itself.

## Translations

The program and its manual come in **English** (the default), **Dutch (Nederlands)** and **French (Français)**. All texts are
in the folder `talen`, next to the program, so you can add a language yourself, without any
programming and without rebuilding the program:

1. Make a copy of `talen\en.json` and name it after the language code, for example `talen\es.json`
   (Spanish), `talen\fr.json` (French) or `talen\de.json` (German).
2. Open the new file in a text editor (Notepad is fine, save as **UTF-8**). At the top, under
   `_meta`, change `language_name` to the name of your language, written in that language
   (for example `Español`). This is the name shown on the language button.
3. Translate only the **text on the right** of each line. Leave the **keys on the left** unchanged,
   and keep the placeholders such as `{0}` or `{1}` and the line breaks `\n` exactly as they are.
4. Optional, the manual: copy the folder `talen\manual_en` to `talen\manual_es` and translate the
   texts in the `.html` files. Keep the first line `<!-- title: ... -->` (translate only the title) and
   the HTML tags. Without a manual in your language, the English manual is shown.
5. Restart Music Center. Your language now appears on the language button (🌐) in the top right.
   Texts you have not translated yet are shown in English.

If a translation has wrong placeholders, that one text is ignored (English is shown instead), so a
mistake can never break the program.

**Did you make a translation? Please send it to me!** Open an [Issue](https://github.com/MysticFist-Tools/music-center/issues)
and attach your files, or make a pull request, and I will add it so everyone can use it.
Corrections to the existing texts are welcome too.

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

Het programma en de handleiding zijn in het **Nederlands**, het **Engels** en het **Frans**, en je kan zelf extra talen toevoegen (zie [Vertalingen](#vertalingen)). Je kiest de taal
rechtsboven, naast Help; standaard volgt het de taal van Windows.

## Schermafdrukken

<p align="center"><img src="screenshots/main-window.jpg" alt="Hoofdvenster: je bibliotheek als lijst, filters bovenaan, hoes en bestandsinfo rechts" width="820"></p>

*Het hoofdvenster: je hele bibliotheek in één lijst, met filters bovenaan en de hoes en bestandsinfo rechts.*

<p align="center"><img src="screenshots/look-up-online.jpg" alt="Info en hoezen online opzoeken, met een voorbeeld van wat er verandert" width="820"></p>

*Info en hoezen online opzoeken. Geel toont wat er verandert; er gebeurt niets voor je het goedkeurt.*

<p align="center">
<img src="screenshots/clean-up-assistant.jpg" alt="De opkuisassistent: alle stappen van boven naar onder" height="360">
&nbsp;
<img src="screenshots/actions-menu.jpg" alt="Het menu Acties met alle stappen" height="360">
&nbsp;
<img src="screenshots/settings.jpg" alt="Instellingen: kies je eigen kolommen en filters" height="360">
</p>

*De opkuisassistent loodst je door de stappen, het menu Acties heeft ze allemaal, en in Instellingen kies je je eigen kolommen en filters. De schermafdrukken zijn in het Engels, maar het programma staat ook in het Nederlands en het Frans.*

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

Bij het opstarten kijkt het programma op GitHub of er een nieuwere versie is en toont dan alleen een melding
(standaard hooguit één keer per dag; hoe vaak, of helemaal niet, kies je in Bestand > Instellingen > Updates). Klik je op "Versie x beschikbaar", dan krijg je
een vraag met OK of Annuleren; bij OK wordt de update gedownload, gecontroleerd en geïnstalleerd (je map `data`
blijft ongemoeid) en start Music Center vanzelf opnieuw.

## Vertalingen

Het programma en de handleiding zijn er in het **Engels** (de standaardtaal), het **Nederlands** en het **Frans**.
Alle teksten staan in de map `talen`, naast het programma. Je kan dus zelf een taal toevoegen, zonder
te programmeren en zonder het programma opnieuw te bouwen:

1. Maak een kopie van `talen\en.json` en noem ze naar de taalcode, bijvoorbeeld `talen\es.json`
   (Spaans), `talen\fr.json` (Frans) of `talen\de.json` (Duits).
2. Open het nieuwe bestand in een teksteditor (Kladblok volstaat, bewaar als **UTF-8**). Bovenaan, onder
   `_meta`, pas je `language_name` aan naar de naam van je taal, geschreven in die taal
   (bijvoorbeeld `Español`). Die naam staat op de taalknop.
3. Vertaal alleen de **tekst rechts** op elke regel. Laat de **sleutels links** ongewijzigd en laat
   de invulplaatsen zoals `{0}` of `{1}` en de regeleinden `\n` precies zoals ze zijn.
4. Optioneel, de handleiding: kopieer de map `talen\manual_en` naar `talen\manual_es` en vertaal de
   teksten in de `.html`-bestanden. Laat de eerste regel `<!-- title: ... -->` staan (vertaal alleen de
   titel) en ook de HTML-tags. Zonder handleiding in jouw taal wordt de Engelse getoond.
5. Start Music Center opnieuw op. Je taal staat nu op de taalknop (🌐) rechtsboven.
   Teksten die je nog niet vertaald hebt, verschijnen in het Engels.

Heeft een vertaling foute invulplaatsen, dan wordt enkel die ene tekst genegeerd (je ziet dan het
Engels), zodat een foutje het programma nooit kan laten vastlopen.

**Heb je een vertaling gemaakt? Stuur ze me gerust door!** Maak een [Issue](https://github.com/MysticFist-Tools/music-center/issues)
aan met je bestanden als bijlage, of dien een pull request in, dan voeg ik ze toe zodat iedereen ze kan gebruiken.
Verbeteringen aan de bestaande teksten zijn ook welkom.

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
