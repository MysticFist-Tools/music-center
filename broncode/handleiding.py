# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. Zie LICENSE en NOTICE.txt.
"""Het Help-menu: 'About Music Center' en de volledige handleiding.

De tekst van de handleiding staat in HOOFDSTUKKEN (titel, html). Een nieuwe functie krijgt
gewoon een eigen hoofdstuk, of een alinea in een bestaand hoofdstuk.
"""

import html

from taal import taal as _taal, tr
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                               QPushButton, QSplitter, QTextBrowser, QVBoxLayout)

GEMAAKT_DOOR = "MysticFist"
EERSTE_VERSIE = "7 december 2026"
VERSIEDATUM = "10 december 2026"

STIJL = """
h1 { font-size: 20pt; margin-bottom: 4px; }
h2 { font-size: 14pt; margin-top: 18px; margin-bottom: 2px; }
h3 { font-size: 11pt; margin-top: 12px; margin-bottom: 0px; }
p, li { font-size: 10pt; }
code { font-family: Consolas, monospace; background-color: #eeeeee; }
td, th { padding: 3px 8px; font-size: 10pt; }
.tip { background-color: #e8f4e8; }
.let-op { background-color: #fff3cd; }
"""


def tip(tekst):
    return f'<table width="100%"><tr><td class="tip">💡 <b>Tip.</b> {tekst}</td></tr></table>'


def let_op(tekst):
    return f'<table width="100%"><tr><td class="let-op">⚠ <b>Let op.</b> {tekst}</td></tr></table>'


# =====================================================================
#  De hoofdstukken
# =====================================================================

HOOFDSTUKKEN = []


def hoofdstuk(titel):
    def maak(functie):
        HOOFDSTUKKEN.append((titel, functie))
        return functie
    return maak


@hoofdstuk("Welkom")
def _welkom():
    return f"""
<h1>Welkom bij Music Center</h1>
<p>Music Center is een programma om een grote muziekverzameling te <b>beheren</b>: alles in
één overzicht zien en doorzoeken, afspelen, en de gegevens (artiest, album, titel, tracknummer,
hoes ...) en de namen van bestanden en mappen netjes en consequent maken.</p>

<h2>Waar is het voor?</h2>
<ul>
<li><b>Overzicht:</b> al je muziek in één lijst, snel zoeken en filteren op artiest, album, genre
en jaar, hoezen bekijken en nummers afspelen.</li>
<li><b>Opkuisen:</b> ontbrekende of foute gegevens aanvullen en herstellen, verschillende
schrijfwijzen van dezelfde artiest gelijktrekken, dubbele nummers vinden.</li>
<li><b>Aanvullen:</b> hoezen uit de bestanden halen, info en hoezen online opzoeken, en
nummers zonder bruikbare gegevens herkennen aan hun geluid.</li>
<li><b>Ordenen:</b> de gegevens in de bestanden zelf zetten en bestanden hernoemen en in
mappen zetten volgens een vaste indeling, bijvoorbeeld
<code>Artiest\\Album\\CD 1\\01 - Titel.mp3</code>.</li>
</ul>

<h2>De belangrijkste afspraken</h2>
<ul>
<li><b>Niets verandert zonder voorbeeld.</b> Vóór een aanpassing zie je wat er gaat gebeuren.
Pas na jouw bevestiging gebeurt het.</li>
<li><b>Alles kan terug.</b> Elke aanpassing komt in een logboek. Met <b>Ongedaan maken</b> draai
je de laatste actie terug.</li>
<li><b>Er wordt nooit zomaar iets gewist.</b> Verwijderde nummers en dubbels verhuizen naar een
aparte map die je zelf leegmaakt wanneer je wilt.</li>
<li><b>Eerst de database, dan de bestanden.</b> De meeste acties veranderen eerst alleen de
database van Music Center (daar kan je alles rustig nakijken). Pas bij
<b>9. Naar bestanden schrijven</b> en <b>10. Namen en mappen</b> worden je muziekbestanden zelf
aangepast.</li>
<li><b>Je originelen blijven je originelen.</b> Heb je een reservekopie (bijvoorbeeld op een NAS),
dan raakt Music Center die nooit aan.</li>
</ul>
{tip("Lees eerst het hoofdstuk <b>Aanbevolen volgorde</b>. Daar staat in vijf minuten wat je "
     "in welke volgorde doet.")}
"""


@hoofdstuk("Aan de slag")
def _aan_de_slag():
    return """
<h1>Aan de slag</h1>

<h2>Starten</h2>
<p>Heb je de versie met Python erbij gedownload, dubbelklik dan op <b>MusicCenter.exe</b>. Gebruik
je de losse bestanden, dubbelklik dan op <b>Start Music Center.bat</b>. De eerste keer worden de
nodige onderdelen (PySide6 voor het scherm en geluid, tinytag om muziekgegevens te lezen, mutagen
om ze te schrijven) automatisch gedownload. Dat duurt enkele minuten en heb je maar één keer nodig.
Python 3 moet op de computer staan.</p>

<h2>Je muziekmap toevoegen</h2>
<ol>
<li>Open het menu <b>📁 Bestand</b>, klik op <b>➕ Map toevoegen</b> en kies de map waar je muziek staat. Submappen tellen mee.</li>
<li>Music Center leest nu alle muziekbestanden in. De voortgang zie je onderaan in de statusbalk.
Bij 10.000 nummers duurt de eerste keer even; je kan intussen al zoeken en afspelen.
Met <b>✋ Stoppen</b> breek je het inlezen af.</li>
<li>Klaar? Onderaan staat hoeveel nummers er zijn en hoe lang ze samen duren.</li>
</ol>
<p>Ondersteunde bestandstypes: <b>mp3, flac, m4a, ogg, opus, wav, wma, aif en aiff</b>.</p>

<h2>Later opnieuw inlezen</h2>
<p><b>📁 Bestand → 🔄 Opnieuw inlezen</b> (F5) zoekt nieuwe, gewijzigde en verdwenen bestanden.
Bestanden die niet veranderd zijn worden overgeslagen, dus dat gaat snel. Je eigen
aanpassingen in de database blijven behouden. Is een map of NAS even niet bereikbaar, dan blijven
de nummers uit die map gewoon in de database staan.</p>

<h2>Een map uit de database halen</h2>
<p><b>📁 Bestand → ➖ Map verwijderen</b> haalt een map uit Music Center. <b>De bestanden zelf blijven
staan.</b> Ook het logboek van die nummers verdwijnt dan uit de database.</p>
"""


@hoofdstuk("Het hoofdscherm")
def _hoofdscherm():
    return """
<h1>Het hoofdscherm</h1>

<h2>De werkbalk bovenaan</h2>
<table border="1" cellspacing="0">
<tr><th align="left">Knop</th><th align="left">Wat het doet</th></tr>
<tr><td>📁 Bestand</td><td>Je muziekmappen beheren: <b>➕ Map toevoegen</b> (een muziekmap in Music
Center zetten en inlezen), <b>➖ Map verwijderen</b> (een map uit de database halen, de bestanden
blijven staan) en <b>🔄 Opnieuw inlezen</b> (F5; nieuwe, gewijzigde en verdwenen bestanden zoeken).</td></tr>
<tr><td>🎵 Liedjes</td><td>Werken met de geselecteerde nummers: <b>✏️ Bewerken</b> (F2; gegevens
aanpassen) en <b>🗑 Verwijderen</b> (opzij zetten, zie hoofdstuk Verwijderen).</td></tr>
<tr><td>🧰 Acties</td><td>Alle genummerde acties 1 tot 11, in rubrieken.</td></tr>
<tr><td>↩ Ongedaan maken</td><td>De laatste actie terugdraaien.</td></tr>
<tr><td>✋ Stoppen</td><td>Verschijnt alleen als er iets op de achtergrond loopt (inlezen of
herkennen).</td></tr>
<tr><td>🌐 Taal (rechts)</td><td>De taal van het programma kiezen (Nederlands of English). Music Center
start opnieuw op om ze toe te passen.</td></tr>
<tr><td>❓ Help (rechts)</td><td>Deze handleiding en About Music Center.</td></tr>
</table>

<h2>Zoeken en filteren</h2>
<p>Onder de werkbalk staat een <b>zoekvak</b>. Typ een deel van een titel, artiest, album, genre,
jaar of mapnaam. Hoofdletters en accenten doen er niet toe: <i>beyonce</i> vindt ook
<i>Beyoncé</i>.</p>
<p>Daarnaast kies je in uitklaplijsten één <b>artiest</b>, <b>album</b>, <b>genre</b> of
<b>jaar</b>. Kies je eerst een artiest, dan toont de albumlijst alleen de albums van die artiest.
Verschillende schrijfwijzen van dezelfde naam (<i>AC/DC</i> en <i>ACDC</i>) tellen als één. Met
<b>Wissen</b> zet je alle filters terug.</p>

<h2>De lijst</h2>
<p>Elke rij is een nummer, met de kolommen Titel, Artiest, Album, Nr, Jaar, Genre, Duur en Type.
Klik op een kolomkop om te sorteren (nog eens klikken = omgekeerd). Je kan de breedte van de
kolommen slepen.</p>
<ul>
<li><b>Selecteren:</b> klik op een rij. Met <b>Ctrl</b> voeg je rijen toe, met <b>Shift</b>
selecteer je een reeks, met <b>Ctrl+A</b> alles wat in de lijst staat.</li>
<li><b>Dubbelklik</b> speelt het nummer af, daarna de rest van de lijst zoals je ze nu ziet.</li>
<li><b>Rechtermuisknop</b> geeft een menu met de handigste acties voor je selectie.</li>
</ul>

<h2>Het paneel rechts</h2>
<p>Bij het geselecteerde nummer zie je de <b>hoes</b> (tabblad Voorkant en tabblad Achterkant) en
daaronder alle <b>details</b>: de gegevens, duur, bitrate, samplerate, grootte en de volledige
naam van het bestand.
Waar de hoes vandaan komt, wordt in deze volgorde gezocht:</p>
<ol>
<li>een hoes die je in Music Center zelf bewaard hebt (bijvoorbeeld via online zoeken),</li>
<li>de afbeelding die in het muziekbestand zelf zit,</li>
<li>een afbeelding in de map: <code>folder.jpg</code>, <code>cover.jpg</code>,
<code>front.jpg</code>, <code>voorkant.jpg</code> of <code>albumart.jpg</code> voor de
voorkant; <code>back.jpg</code>, <code>achterkant.jpg</code> of <code>backcover.jpg</code> voor
de achterkant (jpg, jpeg of png). Staan de nummers in een map <i>CD 1</i> of <i>Disc 2</i>, dan
wordt ook de map erboven bekeken.</li>
</ol>
<p>De knop <b>Eigen scan kiezen ...</b> laat je zelf een afbeelding (jpg of png) kiezen voor het
album van het geselecteerde nummer. Kies eerst het tabblad Voorkant of Achterkant.</p>

<h2>De statusbalk</h2>
<p>Onderaan staat hoeveel nummers er getoond worden, de totale speelduur, en tijdens het werk de
voortgang of een korte melding van wat er net gebeurd is.</p>
"""


@hoofdstuk("Muziek afspelen")
def _afspelen():
    return """
<h1>Muziek afspelen</h1>
<ul>
<li><b>Dubbelklik</b> op een nummer start het. Daarna speelt de rest van de lijst door, in de
volgorde waarin je de lijst ziet (sorteer of filter dus eerst naar wens).</li>
<li>Onderaan staan de knoppen <b>Vorige</b>, <b>Afspelen/pauze</b>, <b>Stoppen</b> en
<b>Volgende</b>, een tijdbalk waarop je kan klikken of slepen om verder of terug te spoelen, en
een <b>volumeknop</b> (🔊) die onthouden wordt.</li>
<li>Boven de knoppen staat welk nummer speelt.</li>
</ul>
<p>Als je een bestand hernoemt, verplaatst of wegschrijft, laat Music Center het even los zodat
het bestand niet "in gebruik" is. Je merkt daar verder niets van.</p>
"""


@hoofdstuk("Bewerken en terugzetten")
def _bewerken():
    return """
<h1>Gegevens bewerken</h1>

<h2>Bewerken (F2)</h2>
<p>Selecteer een of meer nummers en klik op <b>🎵 Liedjes → ✏️ Bewerken</b> (of druk op F2). Je kan titel, artiest,
albumartiest, album, nummer, cd-nummer (schijf), jaar, genre, componist en opmerking aanpassen.</p>
<ul>
<li><b>Eén nummer:</b> alle velden staan ingevuld; pas aan wat je wilt.</li>
<li><b>Meerdere nummers:</b> velden die bij alle nummers hetzelfde zijn staan ingevuld; bij
verschillende staat "verschillend". Laat je zo'n vak leeg, dan blijft het zoals het is. Titel en
nummer kan je alleen per nummer aanpassen.</li>
<li>Nummer en cd-nummer moeten een getal zijn.</li>
</ul>

<h2>Waar wordt het bewaard?</h2>
<p>Een aanpassing wordt <b>in de database van Music Center</b> bewaard, niet meteen in het
muziekbestand. Zo kan je rustig werken en altijd terug. Wil je de aanpassing ook in het bestand
zelf, gebruik dan <b>9. Naar bestanden schrijven</b>.</p>
<p>Handmatig aangepaste velden worden beschermd: bij een volgende keer inlezen blijft jouw
aanpassing staan, ook als het bestand intussen veranderde.</p>

<h2>Terugzetten</h2>
<p>Rechtermuisknop &gt; <b>Gegevens uit het bestand terugzetten</b> wist je eigen aanpassingen van de
geselecteerde nummers en leest de gegevens opnieuw uit het bestand.</p>
"""


@hoofdstuk("Verwijderen")
def _verwijderen():
    return """
<h1>Nummers verwijderen</h1>
<p>Selecteer nummers en klik op <b>🎵 Liedjes → 🗑 Verwijderen</b> (of druk op <b>Delete</b> terwijl de lijst
actief is). Je moet eerst iets geselecteerd hebben; verwijderen gebeurt nooit op "alles".</p>
<p>De bestanden worden <b>niet gewist</b>. Ze verhuizen naar de map
<code>_Verwijderde nummers</code> in je muziekmap. Met <b>Ongedaan maken</b> haal je ze terug. Ze
zijn pas echt weg van je schijf als jij die map zelf leegmaakt.</p>
@@
""".replace("@@", let_op("Op sommige schijven bestaat er geen prullenbak. Daarom zet Music Center "
                  "alles eerst in een eigen map in plaats van het meteen te wissen."))


@hoofdstuk("Hoe de acties werken")
def _hoe_acties():
    return """
<h1>Hoe de acties werken</h1>
<p>In het menu <b>🧰 Acties</b> staan elf genummerde acties in vier rubrieken:</p>
<table border="1" cellspacing="0">
<tr><th align="left">Rubriek</th><th align="left">Acties</th></tr>
<tr><td><b>Opkuisen</b></td><td>1 Albums nakijken · 2 Foute info · 3 Schrijfwijzen · 4 Dubbele nummers</td></tr>
<tr><td><b>Aanvullen</b></td><td>5 Hoezen uit de bestanden halen · 6 Info en hoezen online zoeken ·
7 Nummers herkennen op geluid · 8 Herkende nummers nakijken</td></tr>
<tr><td><b>Naar je bestanden</b></td><td>9 Naar bestanden schrijven · 10 Namen en mappen</td></tr>
<tr><td><b>Instellingen</b></td><td>11 AcoustID-sleutel instellen</td></tr>
</table>

<h2>Op welke nummers werkt een actie?</h2>
<ul>
<li><b>Twee of meer nummers geselecteerd:</b> de actie werkt alleen op die nummers.</li>
<li><b>Niets of één nummer geselecteerd:</b> de actie werkt op de <b>hele lijst</b> (dus op wat
er door je zoekvak en filters nog zichtbaar is). Bovenaan het venster van de actie staat
waarop ze werkt, bijvoorbeeld "alle 10013 nummers" of "37 geselecteerde nummers".</li>
<li><b>Rechtermuisknop:</b> daar doet een actie altijd alleen wat je geselecteerd hebt. Is er
niets geselecteerd, dan krijg je een melding.</li>
</ul>
@@

<h2>Het voorbeeld</h2>
<p>Bijna elke actie toont eerst een venster met een <b>voorbeeld</b>. Daar vink je aan wat je
wilt doorvoeren, en pas met de knop onderaan (Aanpassen, Wegschrijven, Hernoemen ...) gebeurt het
echt. Met <b>Annuleren</b> verandert er niets.</p>

<h2>Eén stap terug</h2>
<p>Alles wat je met een actie doet vormt samen <b>één stap</b>. <b>↩ Ongedaan maken</b> draait de
laatste stap volledig terug, en zegt eerst wat er teruggedraaid wordt.</p>

<h2>Als er iets op de achtergrond loopt</h2>
<p>Tijdens het inlezen en het herkennen zijn de knoppen die iets aanpassen uitgeschakeld. Zoeken,
filteren en afspelen blijven werken. Met <b>✋ Stoppen</b> breek je af; wat al klaar was blijft
bewaard.</p>
""".replace("@@", tip("Wil je een actie proberen op een paar nummers? Selecteer er twee of drie. "
                "Zo zie je hoe het werkt voor je het op alles loslaat."))


@hoofdstuk("1. Albums nakijken")
def _stap1():
    return """
<h1>1. Albums nakijken en vervolledigen</h1>
<p><b>Waarvoor:</b> een album wordt als geheel bekeken, en wat ontbreekt of niet klopt wordt
aangevuld: cd-nummer, tracknummer, titel, artiest, albumnaam, albumartiest. Dat gebeurt uit de
andere nummers van het album en uit bestands- en mapnamen.</p>

<h2>Wat doet het zoal?</h2>
<ul>
<li>Een nummer zonder tracknummer krijgt het nummer uit zijn bestandsnaam
(<code>07 - Titel.mp3</code>).</li>
<li>Staat in de titel <code>Artiest - Titel</code> of <code>01 Titel</code>, dan worden artiest,
nummer en titel gescheiden. Het tracknummer wordt dus nooit in de titel gelaten.</li>
<li>Twee cd's in één doosje worden één album met cd 1 en cd 2. Een (Disc 2) in de albumnaam
wordt herkend.</li>
<li>Een album met veel verschillende artiesten (zonder hoofdrol) krijgt de albumartiest
<b>Various Artists</b>. Soundtracks en verzamelalbums worden daarbij herkend. Ook een albumartiest
die uit niets dan tekens bestaat (zoals <code>+/-</code>) telt niet en wordt dan vervangen.</li>
<li>Het album wordt gelijkgetrokken: dezelfde albumnaam en albumartiest bij alle nummers.</li>
</ul>

<h2>Het venster</h2>
<p>Elk album is een rij die je kan openklappen. <b>Geel</b> verandert (hou je muis erop voor de
oude waarde). Dubbelklik op een vakje om zelf te verbeteren, of klik met de rechtermuisknop om een
waarde aan het hele album te geven. <b>Vink de albums aan</b> die je wilt aanpassen.</p>
<ul>
<li><b>⚠ bij een album</b> betekent: kijk dit even na (bijvoorbeeld twee keer hetzelfde
tracknummer, of de bestandsnaam spreekt de tags tegen).</li>
<li>Knop <b>Getoonde zonder ⚠ aanvinken</b>: alle veilige albums in één keer.</li>
<li>Vinkje onderaan: <b>Daarna meteen in de bestanden zelf schrijven</b> (je krijgt dan eerst nog
een voorbeeld, zie 9).</li>
</ul>
@@
<h2>Wat verwachten?</h2>
<p>Dit is de grootste opkuisstap. Zijn je gegevens al grotendeels goed, dan is de lijst klein.
Zijn ze slecht, dan is de lijst lang: laat je daardoor niet afschrikken, bekijk ze in delen.
Na het toepassen komen dezelfde voorstellen niet terug.</p>
""".replace("@@", tip("Begin met deze stap. Veel andere acties werken beter als de albums eerst op orde "
                "zijn."))


@hoofdstuk("2. Foute info")
def _stap2():
    return """
<h1>2. Foute info zoeken</h1>
<p><b>Waarvoor:</b> kleine, duidelijke fouten in de gegevens opsporen en herstellen.</p>
<table border="1" cellspacing="0">
<tr><th align="left">Soort</th><th align="left">Voorbeeld</th></tr>
<tr><td>Fout jaartal</td><td>een jaar dat geen geldig jaartal is (een datum, een tikfout) wordt hersteld waar dat duidelijk is</td></tr>
<tr><td>Vreemde tekens</td><td><code>&amp;amp;</code>, underscores en dubbele spaties in titels en albums</td></tr>
<tr><td>Nummer voor de titel</td><td>"01 Titel" wordt "Titel" met tracknummer 1</td></tr>
<tr><td>Artiest staat in de titel</td><td>geen artiest ingevuld en titel "Artiest - Titel"</td></tr>
</table>
<h2>Het venster</h2>
<p>Elke regel is één voorstel, met "Nu" en "Wordt". <b>Aangevinkt</b> = vrij zeker. De rest kijk je
beter even na. Je kan filteren op soort. Alleen de velden bij "Wordt" veranderen; al het andere
blijft zoals het was.</p>
"""


@hoofdstuk("3. Schrijfwijzen")
def _stap3():
    return """
<h1>3. Schrijfwijzen gelijktrekken</h1>
<p><b>Waarvoor:</b> dezelfde artiest, hetzelfde album of genre staat soms op verschillende
manieren: <i>adele</i> en <i>Adele</i>, <i>AC-DC</i>, <i>AC/DC</i> en <i>ACDC</i>. Dat geeft in
je lijst en in je mappen dubbele ingangen. Deze stap kiest per naam één schrijfwijze.</p>
<h2>Het venster</h2>
<ul>
<li>Bovenaan kies je het <b>veld</b>: Artiest, Albumartiest, Album, Genre of Componist. Daarachter
staat hoeveel namen verschillen.</li>
<li>Links staat wat er nu is (met hoeveel nummers), rechts <b>wat het wordt</b>. Dubbelklik op
"Wordt" om zelf de juiste naam te typen.</li>
<li>Zoek een naam met het zoekvak. Met het vinkje toon je ook namen zonder verschillen.</li>
<li>Vink aan wat je wilt doorvoeren, of gebruik "Alles hierin aanvinken".</li>
</ul>
<p>Bij artiesten en albumartiesten worden <b>Various, VA, V.A. en Diverse artiesten</b> altijd
<b>Various Artists</b>. Hoofdletters, accenten en leestekens tellen niet mee bij het vergelijken.</p>
@@
""".replace("@@", tip("Doe deze stap voor Artiest én voor Albumartiest. Zo komen alle nummers van "
                "een artiest straks in één map terecht."))


@hoofdstuk("4. Dubbele nummers")
def _stap4():
    return """
<h1>4. Dubbele nummers zoeken</h1>
<p><b>Waarvoor:</b> hetzelfde nummer staat soms twee of meer keer in je verzameling.</p>
<h2>Hoe wordt er gezocht?</h2>
<ul>
<li><b>Exact hetzelfde bestand:</b> bestanden van dezelfde grootte worden inhoudelijk vergeleken.</li>
<li><b>Zelfde album:</b> hetzelfde nummer op hetzelfde album, bijvoorbeeld in mp3 én flac.</li>
<li><b>Zelfde nummer, ander of geen album:</b> bijvoorbeeld op een verzamel-cd. Die staan
<b>nooit</b> vanzelf aangevinkt, want je wilt ze misschien allebei.</li>
</ul>
<h2>Het venster</h2>
<p>Per groep zie je de bestanden, met een reden. <b>Aangevinkt gaat weg.</b> Music Center stelt
voor het beste bestand te houden: verliesvrij (flac, wav) gaat voor mp3, een hogere bitrate voor
een lagere, en een bestand met volledige gegevens voor een met lege velden. <b>Dubbelklik om
te beluisteren</b> en zelf te beslissen.</p>
<p>Er wordt niets gewist: de bestanden verhuizen naar de map <code>_Verwijderde dubbels</code> in
je muziekmap. Met Ongedaan maken staan ze meteen terug.</p>
"""


@hoofdstuk("5. Hoezen uit bestanden")
def _stap5():
    return """
<h1>5. Hoezen uit de bestanden halen</h1>
<p><b>Waarvoor:</b> veel muziekbestanden hebben een afbeelding (de hoes) <i>in</i> het bestand.
Bij duizenden nummers maakt dat de bestanden onnodig groot, en niet elk programma gebruikt die
afbeelding. Deze actie haalt de afbeelding uit de bestanden en bewaart ze als gewoon
afbeeldingsbestand bij de muziek.</p>
<h2>Wat gebeurt er precies?</h2>
<ol>
<li>Music Center kijkt in welke bestanden een afbeelding zit.</li>
<li>Je krijgt een samenvatting: hoeveel bestanden, hoeveel MB, en wat er eerst bewaard wordt.</li>
<li><b>Eerst wordt de afbeelding veiliggesteld</b>: als <code>folder.jpg</code> (voorkant) of
<code>back.jpg</code> (achterkant) in de albummap, of, als daar ook andere muziek staat, in Music
Center zelf. Pas daarna wordt ze uit het bestand gehaald.</li>
</ol>
<p>Met <b>Ongedaan maken</b> komen de afbeeldingen terug in de bestanden.</p>
@@
""".replace("@@", let_op("Een hoes die al in de map staat blijft. Music Center overschrijft die niet "
                  "met een andere."))


@hoofdstuk("6. Info en hoezen online")
def _stap6():
    return """
<h1>6. Info en hoezen online zoeken</h1>
<p><b>Waarvoor:</b> ontbrekende gegevens en hoezen opzoeken bij <b>MusicBrainz</b> (een grote,
vrije muziekdatabase) en het <b>Cover Art Archive</b> (de bijhorende hoezen).</p>

<h2>Hoe werkt het?</h2>
<p>Music Center zoekt per <b>album</b> (artiest en albumnaam), toont de gevonden uitgaven en
legt jouw nummers naast de nummers van die uitgave. Alleen artiest- en albumnamen en je
contactadres gaan online. De eerste keer vraagt Music Center eenmalig om een e-mailadres of
website: MusicBrainz eist dat bij elke aanvraag, zodat ze je kunnen bereiken als er iets
misloopt.</p>

<h2>Het venster, album per album</h2>
<ul>
<li>Links een lijst met gevonden uitgaven (jaar, land, drager, aantal nummers). Rechts jouw
nummers naast die van de uitgave. <b>Geel wordt aangepast.</b> Nummers die niet herkend worden
blijven zoals ze zijn.</li>
<li>Je kan zelf een andere zoekterm intikken als de eerste niet goed is.</li>
<li>Standaard worden alleen <b>lege vakjes</b> aangevuld (en hoofdletters in titels). Vink aan dat
bestaande gegevens vervangen mogen worden als je dat wilt (ook genre en jaar).</li>
<li>Voor- en achterkant van de hoes kan je aan- of uitvinken. Ze komen als <code>folder.jpg</code>
en <code>back.jpg</code> in de albummap. Staat daar ook andere muziek, dan gebeurt dat pas bij
<b>10. Namen en mappen</b>.</li>
<li>Vinkje om daarna meteen in de bestanden zelf te schrijven.</li>
</ul>

<h2>Titels als "Track 1" of "CD1": Ik ben zeker</h2>
<p>Normaal legt Music Center jouw nummers naast die van de uitgave <b>op titel</b>. Staat er als titel
alleen "Track 1", "Track 2" of "CD1", dan valt er niets te vergelijken en wordt niets overgenomen.
Weet je zeker dat de gekozen uitgave het goede album is (je vulde bovenaan zelf de albumnaam in en
het zijn de juiste nummers), vink dan <b>Ik ben zeker dat dit het juiste album is</b> aan:</p>
<ul>
<li>Je nummers worden gekoppeld op <b>cd-nummer en tracknummer</b>: nummer 3 van cd 1 krijgt de titel
en artiest van nummer 3 van cd 1 op de uitgave.</li>
<li>De hoes wordt meteen aangevinkt, ook als je al een andere hoes had.</li>
<li>Titels als "Track 1" of "CD1", en velden die niets zeggen ("artist" als artiest, "+/-" als
albumartiest), tellen als <b>leeg</b> en worden dus ook ingevuld als je enkel lege vakjes laat
aanvullen.</li>
<li>Bekijk eerst het geel gekleurde overzicht: dat toont wat er verandert. De keuze geldt voor één
album en staat bij het volgende album weer uit.</li>
</ul>
<p>Music Center raadt nooit: heeft een nummer geen tracknummer, of weet het niet welke cd van een
uitgave met meerdere cd's het is, dan wordt het niet gekoppeld.</p>

<h2>Alles automatisch</h2>
<p>Voor veel albums tegelijk bestaat de knop <b>Alles automatisch</b>. Die neemt een uitgave
alleen over als ze zeker genoeg is:</p>
<ul>
<li>de albumnaam klopt (een reeksnaam vooraan zoals "Radio 538: ..." mag),</li>
<li>minstens 90% van je nummers klopt op titel, tracknummer en artiest (een andere
schrijfwijze van de artiest mag),</li>
<li>een hoes die al in de map staat of die je zelf koos blijft.</li>
</ul>
<p>Wat afwijkt krijgt alleen de albumgegevens (zodat het album samen blijft) en komt in een
lijstje: <code>data\\na_te_kijken.txt</code>. Waarom een album niet lukte, staat in
<code>data\\music_center.log</code>. Heb je maar een paar liedjes van een cd (minder dan 40% en
minder dan 10), dan wordt die overgeslagen, tenzij je <b>ook losse liedjes</b> aanvinkt. Grote
albums gaan eerst. Is de dienst te druk, dan wacht het programma vanzelf. Wat al eerder bekeken
is, wordt een volgende keer overgeslagen.</p>
<p>De hele reeks vormt één stap: met <b>Ongedaan maken</b> draai je ze in één keer terug.</p>
@@
""".replace("@@", tip("Via de rechtermuisknop zoek je één album op. Bij één geselecteerd nummer gaat het "
                "hele album mee."))


@hoofdstuk("7. Nummers herkennen")
def _stap7():
    return """
<h1>7. Nummers herkennen op geluid</h1>
<p><b>Waarvoor:</b> sommige nummers hebben geen bruikbare gegevens: geen artiest, geen titel
("Track 05", "CD1"), of ze staan in <code>---ONBEKEND---</code>. Daar valt met bestandsnamen niets uit te
halen. Deze actie <b>luistert</b> naar het nummer, net zoals de app Shazam, en zoekt wat het is.</p>

<h2>Hoe werkt het?</h2>
<ol>
<li>Van het nummer wordt een <b>vingerafdruk</b> gemaakt: een korte code die het geluid
beschrijft (met het kleine programma <b>fpcalc</b>).</li>
<li>Die code wordt opgezocht bij <b>AcoustID</b>, een vrije dienst die gekoppeld is aan
MusicBrainz. Het antwoord is artiest, titel en vaak een album.</li>
<li>Het resultaat komt in een lijst om na te kijken (actie 8). Er verandert niets aan je nummers
zolang je dat niet goedkeurt.</li>
</ol>
<p>Alleen de vingerafdruk gaat online, <b>geen</b> bestandsnaam of tags.</p>

<h2>Welke nummers worden geprobeerd?</h2>
<p>Alleen nummers waar iets belangrijks ontbreekt: geen artiest, geen echte titel, of een plaats
in <code>---ONBEKEND---</code>. Nummers die compleet zijn worden overgeslagen. Wat al geprobeerd is,
wordt niet opnieuw gedaan. Is er een eerdere ronde waarbij niets gevonden werd, dan vraagt Music
Center of die opnieuw mogen.</p>

<h2>Eenmalig instellen</h2>
<ul>
<li><b>fpcalc:</b> de eerste keer vraagt Music Center of het dit gratis programmaatje mag
downloaden (ongeveer 1,5 MB, van de officiële pagina van Chromaprint op GitHub). Het wordt
gecontroleerd voor het gebruikt wordt en komt in de map <code>hulp</code>.</li>
<li><b>API-sleutel:</b> er wordt een sleutel van AcoustID meegeleverd, dus je hoeft niets te
doen. Wil je liever een eigen sleutel, zie <b>11. AcoustID-sleutel instellen</b>.</li>
</ul>

<h2>Op de achtergrond</h2>
<p>Het herkennen loopt op de achtergrond. Je kan intussen zoeken en luisteren, maar niets
aanpassen. De voortgang staat in de statusbalk. Met <b>✋ Stoppen</b> stop je; een volgende keer
gaat het verder waar het gebleven was. Reken op ongeveer een seconde of twee per nummer: voor
400 nummers dus ongeveer tien minuten.</p>

<h2>Wat verwachten?</h2>
<p>AcoustID kent vooral commerciële uitgaven. Remixen, dj-mixen en eigen opnames worden minder
vaak herkend. Wat niets oplevert krijgt de status "niets gevonden". Een bestand dat niet gelezen
kan worden telt als "onleesbaar".</p>
<h3>Kopieerbeveiligde bestanden</h3>
<p>Oude <code>.wma</code>-bestanden die in de tijd van Windows Media Player 9 en 10 (rond 2005)
van cd's zijn geript, staan vaak <b>kopieerbeveiligd (DRM)</b>. Niemand kan het geluid van zo'n
bestand lezen zonder de licentie, dus ook Music Center niet. Ze worden gemeld als
"kopieerbeveiligd", niet opnieuw geprobeerd en gaan ook niet naar AcoustID.</p>
<p>Je kan ze wel verder ordenen: zoek het album op met <b>6. Info en hoezen online zoeken</b> en vink
<b>Ik ben zeker</b> aan, dan komen titels en artiesten op tracknummer binnen. Laat het vinkje
<i>Na het sluiten ook in de bestanden zelf schrijven</i> bij zulke bestanden uit. Music Center
verbreekt de beveiliging niet: de nette oplossing is de cd opnieuw rippen zonder
kopieerbeveiliging.</p>
"""


@hoofdstuk("8. Herkende nummers nakijken")
def _stap8():
    return """
<h1>8. Herkende nummers nakijken</h1>
<p><b>Waarvoor:</b> hier beslis je wat er met de resultaten van actie 7 gebeurt.</p>
<p>Elke regel is een voorstel met <b>Nu</b> en <b>Wordt</b>. De soort geeft de zekerheid, bijvoorbeeld
"Herkend (97%)".</p>
<ul>
<li><b>Aangevinkt</b> = zekerheid van 90% of meer.</li>
<li>Tussen 70% en 90% staat een voorstel er ook, maar <b>niet aangevinkt</b>: beluister het
eerst (dubbelklik in de hoofdlijst) en vink het dan zelf aan. Onder 70% wordt niets voorgesteld.</li>
<li><b>Alleen lege velden worden ingevuld.</b> Een artiest of titel die er al staat wordt niet
overschreven. Als "leeg" tellen ook "Unknown Artist", "Artiste inconnu" en de veldnaam zelf
(sommige programma's laten bij artiest <i>artist</i> en bij album <i>title</i> staan, of bij de
titel <i>Track 04</i>).</li>
<li><b>Album bij herkend nummer</b> is altijd een gok (een nummer staat vaak op meerdere
albums) en staat dus altijd uit. Vink het alleen aan als je zeker bent.</li>
</ul>
<p>Na het toepassen kan je alles met <b>Ongedaan maken</b> terugdraaien. Daarna loop je best nog
eens door 1 (Albums nakijken) en 10 (Namen en mappen), zodat de herkende nummers netjes in hun
map terechtkomen.</p>
"""


@hoofdstuk("9. Naar bestanden schrijven")
def _stap9():
    return """
<h1>9. Naar bestanden schrijven</h1>
<p><b>Waarvoor:</b> alles wat je tot nu toe in Music Center aanpaste staat alleen in de
database. Met deze actie zet je het ook <b>in de muziekbestanden zelf</b> (de "tags"), zodat andere
programma's en spelers het ook zien: je telefoon, je auto, je NAS.</p>

<h2>Het voorbeeld</h2>
<p>Je ziet per bestand welk gegeven verandert: <b>Nu in het bestand</b> naast <b>Wordt</b>. Er
wordt alleen geschreven wat verschilt. Onder het voorbeeld staat hoeveel bestanden nieuwe gegevens
krijgen.</p>
<ul>
<li>Het vinkje <b>Ook de voorkant in de bestanden zelf zetten</b> (standaard uit) stopt de hoes in
de bestanden, alleen waar nog geen afbeelding in zit. Het omgekeerde van actie 5.</li>
</ul>
<p>Alle bestandstypes worden op hun eigen manier beschreven (ID3 voor mp3, Vorbis voor flac en
ogg, MP4 voor m4a, enzovoort). Alles wordt gelogd: met <b>Ongedaan maken</b> staan de oude
gegevens terug in de bestanden.</p>
@@
""".replace("@@", let_op("Dit verandert je echte bestanden. Probeer het eerst op een paar nummers (selecteer "
                  "er twee of drie), en laat het voorbeeld niet ongezien voorbijgaan."))


@hoofdstuk("10. Namen en mappen")
def _stap10():
    return """
<h1>10. Namen en mappen</h1>
<p><b>Waarvoor:</b> bestanden hernoemen en in mappen zetten volgens een vaste indeling. Zo staat
alles overzichtelijk op je schijf, bijvoorbeeld:</p>
<p><code>Muziek\\ABBA\\Arrival\\01 - When I Kissed The Teacher.mp3</code><br>
<code>Muziek\\Queen\\Greatest Hits\\CD 2\\05 - Under Pressure.mp3</code></p>

<h2>De standaard indeling</h2>
<ul>
<li><b>Map:</b> <code>{albumartiest}/{album}/{cd}</code> — dus Artiest\\Album, en een extra map
<b>CD 1</b>, <b>CD 2</b> ... alleen bij albums met meer dan één cd.</li>
<li><b>Bestand:</b> <code>{nummer} - {titel}</code>, bijvoorbeeld <code>07 - Titel.mp3</code>. Een
nummer zonder tracknummer heet gewoon <code>Titel.mp3</code>.</li>
<li><b>Zonder artiest of album:</b> het nummer komt in een map <code>---ONBEKEND---</code>.</li>
</ul>

<h2>Het venster</h2>
<ul>
<li><b>Bestanden hernoemen</b> en <b>In mappen ordenen</b> zijn los aan of uit te zetten.</li>
<li>Kies een patroon uit de lijst of <b>typ er zelf een</b>. Tussen { } komt het gegeven, de rest
blijft letterlijk staan. Met / maak je een submap. Met de knoppen <b>Invoegen:</b> zet je een
veld op de plaats van de cursor. Beschikbaar: titel, artiest, albumartiest, album, jaar, genre,
nummer, schijf, cd en componist (de Engelse namen title, artist, albumartist, year, track, disc en composer
werken ook).</li>
<li><b>Nieuwe mappen komen in:</b> je muziekmap, of een map daarin (ook een nieuwe, bijvoorbeeld
<code>Muziek\\Gesorteerd</code>).</li>
<li>Het vinkje over <b>'Onbekend'</b> heb je alleen nodig als je patroon een gegeven bevat zoals
{jaar} of {genre} dat soms ontbreekt. Anders wordt zo'n nummer overgeslagen.</li>
<li>De tabel toont <b>Nu</b>, <b>Wordt</b> en een <b>Status</b> per nummer. Je ziet dus alles
vooraf.</li>
</ul>

<h2>Wanneer wordt een nummer overgeslagen?</h2>
<p>Een nummer dat niet veilig te verplaatsen is, blijft gewoon staan, met een reden in de
statuskolom:</p>
<ul>
<li><i>cd-nummer onbekend</i>: het album heeft meerdere cd's maar bij dit nummer staat geen
cd-nummer. Geef het een cd-nummer met Bewerken.</li>
<li><i>eerst 'Albums nakijken'</i>: een gegeven staat alleen in de oude bestandsnaam. Dat gaat
niet verloren: pas eerst actie 1 toe.</li>
<li><i>ontbreekt: ...</i>, <i>lege naam</i>, <i>pad te lang</i> (Windows laat maximaal 255
tekens toe) en <i>bestand niet gevonden</i>.</li>
<li><i>al goed</i>: het staat al zoals het hoort.</li>
</ul>
<p>Tekens die Windows niet toelaat in een naam (zoals <code>? : * " &lt; &gt; |</code>) worden een
streepje, en bestaat een naam al, dan komt er (2) achter. Eerst worden de gegevens in de bestanden gezet; wat alleen in de oude
naam staat wordt niet weggegooid.</p>

<h2>Wat verwachten?</h2>
<p>Bij een grote verzameling kan dit een paar minuten duren. Mappen die leeg achterblijven worden
opgeruimd (nooit je muziekmap zelf). Met <b>Ongedaan maken</b> gaat alles terug naar waar het stond.</p>
@@
""".replace("@@", let_op("Dit verplaatst je echte bestanden. Probeer het eerst op een kopie van enkele "
                  "albums en let op het voorbeeld."))


@hoofdstuk("11. AcoustID-sleutel")
def _stap11():
    return """
<h1>11. AcoustID-sleutel instellen</h1>
<p>Voor actie 7 (nummers herkennen) gebruikt Music Center een <b>sleutel</b> van AcoustID, de
<b>Application key</b>. Dat is een korte rij letters en cijfers die aan <i>een programma</i> hangt.
Er wordt er <b>één meegeleverd</b>, dus normaal hoef je hier niets te doen.</p>
<p>Een eigen sleutel is nodig als de meegeleverde niet meer werkt (je krijgt dan "invalid API key"
of "AcoustID weigert je API-sleutel"), bijvoorbeeld omdat ze door veel gebruik geblokkeerd werd.
Een eigen sleutel gaat altijd voor op de meegeleverde. Hem aanvragen is gratis en duurt ongeveer
twee minuten.</p>
<h2>Zo krijg je een eigen sleutel</h2>
<ol>
<li>Kies <b>Acties &gt; 11. AcoustID-sleutel instellen</b>. Er opent een venster met deze uitleg.
Klik daarin op <b>Website van AcoustID openen</b>. (Of ga zelf naar
<code>acoustid.org/new-application</code>, zonder punt achteraan.)</li>
<li>Meld je aan. AcoustID heeft <i>geen apart wachtwoord</i>: kies <b>Continue with Google</b>, of
vul je e-mailadres in en klik op de link in de mail die je krijgt. <b>Continue with MusicBrainz</b>
kan ook, als je daar al een account hebt.</li>
<li>Je komt op een formulier om <b>je toepassing te registreren</b>. Vul een naam in (bijvoorbeeld
"Music Center") en een versie (bijvoorbeeld "1.0") en bevestig.</li>
<li>Je krijgt nu je <b>Application key</b> te zien. Kopieer die, ga terug naar Music Center en plak
ze in het vak.</li>
</ol>
@@
<p>Je kan de sleutel altijd wijzigen of wissen (het vak leeg laten en OK). Hij staat bij jou in
<code>data\\instellingen.ini</code>.</p>
<h2>De meegeleverde sleutel</h2>
<p>Die staat als eerste regel in het tekstbestand <code>hulp\\acoustid_sleutel.txt</code>. Wie nog
geen eigen sleutel ingevuld heeft, gebruikt die. Het is een <b>Application key</b>, nooit de
persoonlijke sleutel van een account.</p>
""".replace("@@", let_op("Op de pagina \"Your account\" van AcoustID staat ook een sleutel (\"API key\"). "
                         "Dat is een <b>andere</b> sleutel en die werkt in Music Center niet: je krijgt dan "
                         "\"invalid API key\". Je hebt de <b>Application key</b> nodig."))


@hoofdstuk("Rechtermuisknop")
def _rechtermuis():
    return """
<h1>Het rechtermuisknop-menu</h1>
<p>Klik met de rechtermuisknop op een nummer voor de acties die je het meest nodig hebt. Ze werken
alleen op wat je geselecteerd hebt.</p>
<table border="1" cellspacing="0">
<tr><th align="left">Optie</th><th align="left">Wat het doet</th></tr>
<tr><td>▶ Afspelen</td><td>Speelt dit nummer en daarna de rest van de lijst.</td></tr>
<tr><td>✏️ Bewerken</td><td>Gegevens aanpassen.</td></tr>
<tr><td>↩ Gegevens uit het bestand terugzetten</td><td>Je eigen aanpassingen wissen.</td></tr>
<tr><td>💾 Naar bestanden schrijven</td><td>Actie 9 voor de selectie.</td></tr>
<tr><td>🗂 Namen en mappen</td><td>Actie 10 voor de selectie.</td></tr>
<tr><td>🖼 Hoezen uit de bestanden halen</td><td>Actie 5 voor de selectie.</td></tr>
<tr><td>🌐 Info en hoezen online zoeken</td><td>Actie 6 voor de selectie.</td></tr>
<tr><td>🎧 Herkennen op geluid</td><td>Actie 7 voor de selectie.</td></tr>
<tr><td>🗑 Verwijderen (Delete)</td><td>Nummers opzij zetten.</td></tr>
<tr><td>📂 Map openen</td><td>Toont het bestand in Verkenner.</td></tr>
</table>
"""


@hoofdstuk("Ongedaan maken en logboek")
def _ongedaan():
    return """
<h1>Ongedaan maken en het logboek</h1>
<p>Alles wat Music Center aan je gegevens of bestanden doet, wordt opgeschreven in het
<b>logboek</b> (in de database): wat er veranderde, wat het was, en wanneer. Daardoor kan bijna
alles terug.</p>
<h2>Ongedaan maken</h2>
<p>Klik op <b>↩ Ongedaan maken</b>. Music Center vertelt eerst wat de laatste actie was en
wanneer ze gebeurde (bijvoorbeeld "37 bestand(en) hernoemd of verplaatst") en vraagt bevestiging.
Daarna wordt alles van die ene actie teruggedraaid: database, getagde bestanden, verplaatste
bestanden, hoezen.</p>
<ul>
<li>Een actie die uit vele stukken bestaat (zoals <i>Alles automatisch</i> bij online zoeken)
telt als één stap.</li>
<li>Je kan meerdere keren na elkaar ongedaan maken: telkens de vorige actie.</li>
<li>Bestanden die je zelf intussen verplaatst of gewist hebt, kunnen niet teruggezet worden.
Dat staat dan in de melding na afloop.</li>
</ul>
<h2>Is er iets dat niet terug kan?</h2>
<p>Een map of bestand dat je <b>zelf</b> buiten Music Center wist (bijvoorbeeld de map
<code>_Verwijderde nummers</code> leegmaken), kan niet meer teruggezet worden. Maak daarvoor eerst
zeker dat je het niet meer nodig hebt.</p>
"""


@hoofdstuk("De mappenstructuur")
def _structuur():
    return """
<h1>De mappenstructuur</h1>
<p>Music Center gaat uit van de indeling <b>ARTIEST \\ ALBUM \\ CD n \\ Nr - Titel</b>:</p>
<pre>
Muziek
 ├─ ABBA
 │   └─ Arrival
 │       ├─ 01 - When I Kissed The Teacher.mp3
 │       └─ 02 - Dancing Queen.mp3
 ├─ Queen
 │   └─ Greatest Hits
 │       ├─ CD 1
 │       │   └─ 01 - Bohemian Rhapsody.mp3
 │       └─ CD 2
 │           └─ 01 - Another One Bites The Dust.mp3
 ├─ Various Artists
 │   └─ Hitzone 51
 │       └─ ...
 ├─ ---ONBEKEND---
 │   └─ ---ONBEKEND---
 │       └─ Titel zonder artiest of album.mp3
 ├─ _Verwijderde dubbels
 └─ _Verwijderde nummers
</pre>
<ul>
<li>De map <b>CD n</b> bestaat alleen bij albums met meer dan één cd.</li>
<li>Staat er geen tracknummer, dan heet het bestand gewoon <code>Titel.mp3</code>.</li>
<li>Albums met veel verschillende artiesten staan onder <b>Various Artists</b>. Zoeken op
artiest blijft in Music Center werken, want de artiest van elk nummer blijft bewaard.</li>
<li>Onbekende artiest of onbekend album: <b>---ONBEKEND---</b>.</li>
<li><code>_Verwijderde dubbels</code> en <code>_Verwijderde nummers</code>: hier verhuist wat je
opzij zet. Die mappen zelf telt Music Center niet mee in je collectie.</li>
</ul>
<p>Je kan de indeling zelf aanpassen in actie 10. De standaard is een aanrader omdat veel
programma's (en je NAS) er goed mee overweg kunnen.</p>
"""


@hoofdstuk("Aanbevolen volgorde")
def _volgorde():
    return """
<h1>Aanbevolen volgorde</h1>
<p>Je hoeft niet alles te doen, en je mag stappen herhalen. Maar in deze volgorde werkt het het
vlotst, omdat elke stap de vorige nodig heeft of ervan profiteert.</p>

<h2>Voorbereiding</h2>
<ol>
<li><b>Maak een reservekopie</b> van je muziek (of weet zeker dat je die op een NAS hebt) en
van de map <code>data</code> van Music Center.</li>
<li>Voeg je muziekmap toe en wacht tot het inlezen klaar is.</li>
</ol>

<h2>De database opkuisen (er verandert nog niets aan je bestanden)</h2>
<ol>
<li><b>1. Albums nakijken</b>: de basis. Zoek eerst de albums met een ⚠ en bekijk ze.</li>
<li><b>3. Schrijfwijzen</b>: eerst voor Artiest, dan Albumartiest, dan Album en Genre.</li>
<li><b>2. Foute info</b>: de overgebleven kleine foutjes.</li>
<li><b>4. Dubbele nummers</b>: nu de gegevens op orde zijn, worden dubbels beter herkend.</li>
</ol>

<h2>De database aanvullen</h2>
<ol start="5">
<li><b>6. Info en hoezen online</b>: ontbrekende gegevens en hoezen, album per album of automatisch.</li>
<li><b>7 en 8. Herkennen op geluid</b>: voor wat dan nog altijd zonder gegevens is.</li>
<li>Doe daarna nog eens 1 en 3 voor wat er nieuw bijgekomen is.</li>
</ol>

<h2>Naar je bestanden</h2>
<ol start="8">
<li><b>9. Naar bestanden schrijven</b>: de gegevens in de bestanden zelf.</li>
<li><b>10. Namen en mappen</b>: de bestanden hernoemen en ordenen. Probeer dit eerst op een
kopie van enkele albums.</li>
<li>Controleer daarna met een nieuwe <b>Opnieuw inlezen (F5)</b> dat alles klopt.</li>
</ol>

<h2>Later, bij nieuwe muziek</h2>
<p>Voeg de nieuwe muziek toe (of Opnieuw inlezen) en doe opnieuw 1, 3, 6, 9 en 10. Met een
selectie van twee of meer nummers werk je alleen op de nieuwe nummers.</p>
@@
""".replace("@@", tip("Elke stap vraagt eerst bevestiging en is ongedaan te maken. Spring dus gerust "
                "even uit de volgorde als je iets wilt proberen."))


@hoofdstuk("Wat gaat er online?")
def _privacy():
    return """
<h1>Wat gaat er online?</h1>
<p>Music Center werkt volledig op je eigen computer. Alleen de onderstaande acties maken
verbinding met het internet. De rest (zoeken, afspelen, bewerken, wegschrijven, hernoemen)
gebeurt lokaal.</p>
<table border="1" cellspacing="0">
<tr><th align="left">Actie</th><th align="left">Dienst</th><th align="left">Wat wordt verstuurd</th></tr>
<tr><td>6. Info en hoezen online</td><td>MusicBrainz, Cover Art Archive</td>
<td>artiest- en albumnamen en je contactadres (door MusicBrainz verplicht)</td></tr>
<tr><td>7. Herkennen op geluid</td><td>AcoustID</td>
<td>de vingerafdruk van het geluid en je API-sleutel; geen bestandsnaam, geen tags</td></tr>
<tr><td>Eenmalig bij 7</td><td>GitHub (Chromaprint)</td>
<td>niets: alleen het downloaden van het programma fpcalc</td></tr>
<tr><td>Bij het opstarten (hooguit 1 keer per dag)</td><td>GitHub</td>
<td>niets van jou: alleen de vraag wat de nieuwste versie is. Zoals bij elke webpagina ziet
GitHub je IP-adres en dat je Music Center gebruikt.</td></tr>
</table>
<p>Die controle op een nieuwe versie laat alleen een melding zien en installeert niets. Je zet ze
uit via <b>Help &gt; Automatisch controleren</b>. Met <b>Help &gt; Nu op een nieuwe versie
controleren</b> kan je het zelf vragen.</p>
<p>Je muziekbestanden zelf worden nooit geüpload.</p>
<p>De knop <b>Steun Music Center</b> (als die er is) opent alleen een webpagina in je browser, en
alleen als je erop klikt. Music Center stuurt daarbij niets door.</p>
"""


@hoofdstuk("Waar staat wat?")
def _bestanden():
    return """
<h1>Waar staat wat?</h1>
<p>Alles van Music Center staat in zijn eigen map (waar <b>MusicCenter.exe</b> of <b>Start Music Center.bat</b> staat):</p>
<table border="1" cellspacing="0">
<tr><th align="left">Bestand of map</th><th align="left">Wat het is</th></tr>
<tr><td><code>data\\muziek.db</code></td><td>De database: je nummers, je aanpassingen, het
logboek. <b>Dit is het belangrijkste.</b></td></tr>
<tr><td><code>data\\hoezen</code></td><td>Hoezen die in Music Center zelf bewaard zijn.</td></tr>
<tr><td><code>data\\instellingen.ini</code></td><td>Instellingen (venstergrootte, volume, patronen, taal,
contactadres, AcoustID-sleutel, controle op nieuwe versies).</td></tr>
<tr><td><code>data\\music_center.log</code></td><td>Waarschuwingen en fouten, handig bij problemen.</td></tr>
<tr><td><code>data\\na_te_kijken.txt</code></td><td>Nummers die bij online zoeken afweken.</td></tr>
<tr><td><code>hulp</code></td><td>Hulpprogramma's (fpcalc), de meegeleverde
<code>acoustid_sleutel.txt</code> en eventueel <code>donatie.txt</code> (de link voor een
vrijwillige gift; zonder link is er geen knop).</td></tr>
<tr><td><code>broncode</code></td><td>De programmacode (Python-bestanden). Niet nodig om te gebruiken.</td></tr>
<tr><td><code>.venv</code></td><td>De eigen Python-omgeving. Niet aankomen.</td></tr>
<tr><td><code>LEESMIJ.txt</code></td><td>Korte uitleg met de belangrijkste punten.</td></tr>
</table>
<h2>Een reservekopie maken</h2>
<p>Kopieer de map <b>data</b>. Dat is alles wat je nodig hebt om verder te kunnen (en om ongedaan
te kunnen maken). Gooi die map niet weg, anders kan je niet meer terugdraaien.</p>
<h2>Verhuizen naar een andere computer</h2>
<p>Kopieer de hele map van Music Center, en laat de muziekmap op dezelfde plaats staan (zelfde
stationsletter of netwerkpad). Verandert het pad van de muziek, voeg dan de map opnieuw toe.</p>
"""


@hoofdstuk("Problemen oplossen")
def _problemen():
    return """
<h1>Problemen oplossen</h1>

<h3>De knoppen zijn grijs.</h3>
<p>Er loopt iets op de achtergrond (inlezen of herkennen). Wacht tot het klaar is of klik op
<b>✋ Stoppen</b>.</p>

<h3>"Selecteer eerst een of meer nummers."</h3>
<p>Je koos een actie via de rechtermuisknop of Verwijderen zonder selectie. Selecteer
nummers (Ctrl+A kiest alles wat in de lijst staat).</p>

<h3>Een nummer wordt bij "Namen en mappen" overgeslagen.</h3>
<p>Kijk in de statuskolom naar de reden (zie 10. Namen en mappen). Meestal: cd-nummer ontbreekt
bij een album met meerdere cd's, of een gegeven staat alleen in de bestandsnaam.</p>

<h3>Mijn aanpassingen staan niet in andere programma's.</h3>
<p>Bewerken bewaart in de database. Gebruik <b>9. Naar bestanden schrijven</b> om ze ook in de
bestanden te zetten.</p>

<h3>Een map of NAS is niet bereikbaar.</h3>
<p>De nummers blijven in de database staan. Zodra de schijf er weer is, klik je op Opnieuw
inlezen.</p>

<h3>Herkennen geeft "AcoustID weigert je API-sleutel".</h3>
<p>Heb je zelf een sleutel ingevuld, dan heb je meestal de verkeerde geplakt. Op de pagina
<i>Your account</i> van AcoustID staat ook een sleutel (<i>API key</i>), maar dat is je
<b>persoonlijke</b> sleutel en die werkt niet in Music Center. Je hebt de <b>Application key</b>
nodig, die je aanvraagt op <code>acoustid.org/new-application</code>. Controleer ze via
11. AcoustID-sleutel instellen (zonder spaties).</p>
<p>Gebruik je de meegeleverde sleutel en komt deze melding, dan is die waarschijnlijk geblokkeerd.
Vraag dan een eigen sleutel aan (hoofdstuk 11); die gaat altijd voor.</p>

<h3>Herkennen: "kopieerbeveiligd" bij oude .wma-bestanden.</h3>
<p>Die zijn versleuteld (DRM) en kunnen niet herkend worden. Zie hoofdstuk 7. Zoek het album op met 6
en vink "Ik ben zeker" aan.</p>

<h3>Herkennen: "geen verbinding" of "vijf keer op rij mislukt".</h3>
<p>Controleer je internetverbinding en probeer later opnieuw. Wat al klaar was blijft bewaard.</p>

<h3>Downloaden van fpcalc mislukt.</h3>
<p>Je kan <code>fpcalc.exe</code> ook zelf halen: <code>github.com/acoustid/chromaprint/releases</code>,
het zipbestand voor windows-x86_64. Zet <code>fpcalc.exe</code> in de map <code>hulp</code>.</p>

<h3>Ik wil iets terugdraaien dat ik lang geleden deed.</h3>
<p>Ongedaan maken draait telkens de laatste actie terug. Je kan dat herhalen tot je er bent.</p>

<h3>Er ging iets mis met een foutmelding.</h3>
<p>Details staan in <code>data\\music_center.log</code>. Bewaar dat bestand als je hulp zoekt.</p>
"""


@hoofdstuk("Sneltoetsen")
def _toetsen():
    return """
<h1>Sneltoetsen</h1>
<table border="1" cellspacing="0">
<tr><th align="left">Toets</th><th align="left">Doet</th></tr>
<tr><td>F1</td><td>Deze handleiding</td></tr>
<tr><td>F2</td><td>Bewerken</td></tr>
<tr><td>F5</td><td>Opnieuw inlezen</td></tr>
<tr><td>Delete</td><td>Geselecteerde nummers opzij zetten (in de lijst)</td></tr>
<tr><td>Ctrl+A</td><td>Alles selecteren wat in de lijst staat</td></tr>
<tr><td>Dubbelklik</td><td>Afspelen</td></tr>
</table>
"""


@hoofdstuk("Woordenlijst")
def _woorden():
    return """
<h1>Woordenlijst</h1>
<table border="1" cellspacing="0">
<tr><th align="left">Woord</th><th align="left">Betekenis</th></tr>
<tr><td><b>Tags</b></td><td>De gegevens die in een muziekbestand zelf zitten: titel, artiest,
album, nummer, jaar, genre ...</td></tr>
<tr><td><b>Database</b></td><td>Music Center's eigen overzicht van je muziek (<code>muziek.db</code>).
Aanpassingen staan daar eerst in, vóór ze in de bestanden gaan.</td></tr>
<tr><td><b>Artiest</b></td><td>Wie dit nummer zingt.</td></tr>
<tr><td><b>Albumartiest</b></td><td>Wie het album heeft uitgebracht. Bij een verzamelalbum is dat
<i>Various Artists</i> terwijl elk nummer een eigen artiest heeft. Bij een gewoon album is het dezelfde
als de artiest.</td></tr>
<tr><td><b>Schijf / CD</b></td><td>Het cd-nummer bij albums met meerdere cd's.</td></tr>
<tr><td><b>Various Artists</b></td><td>Albumartiest voor verzamelalbums.</td></tr>
<tr><td><b>---ONBEKEND---</b></td><td>Map voor nummers zonder artiest of album.</td></tr>
<tr><td><b>Voorstel / voorbeeld</b></td><td>Wat Music Center wil doen, voor je het goedkeurt.</td></tr>
<tr><td><b>Logboek</b></td><td>Het overzicht van alles wat veranderd is, waarmee Ongedaan maken werkt.</td></tr>
<tr><td><b>MusicBrainz</b></td><td>Een grote vrije muziekdatabase op het internet.</td></tr>
<tr><td><b>Cover Art Archive</b></td><td>De bijhorende verzameling albumhoezen.</td></tr>
<tr><td><b>AcoustID / vingerafdruk</b></td><td>Een korte code die een geluid beschrijft; daarmee kan
een nummer herkend worden, ook zonder tags.</td></tr>
<tr><td><b>fpcalc</b></td><td>Het kleine programma dat de vingerafdruk maakt (onderdeel van
Chromaprint).</td></tr>
<tr><td><b>Verliesvrij</b></td><td>Formaten zoals flac en wav, zonder kwaliteitsverlies; mp3 en
anderen verliezen een beetje kwaliteit door de compressie.</td></tr>
</table>
"""


# =====================================================================
#  De vensters
# =====================================================================

DONATIE_ZIN = (
    "<p>" + tr("Music Center is gratis en blijft gratis. Wil je het project steunen, dan kan dat met een "
               "<b>vrijwillige gift</b>. Er is niets vergrendeld: het programma werkt precies hetzelfde met "
               "of zonder gift.") + "</p>")


def over_tekst(versie, datamap="", donatie=False):
    """De tekst van 'About Music Center' (html)."""
    rijen = [
        (tr("Gemaakt door"), html.escape(GEMAAKT_DOOR)),
        (tr("Eerste versie"), html.escape(tr(EERSTE_VERSIE))),
        (tr("Deze versie"), tr("{0} van {1}").format(html.escape(versie), html.escape(tr(VERSIEDATUM)))),
        (tr("Gebouwd met"), tr("Python 3, PySide6 (Qt), SQLite, tinytag en mutagen, "
                               "samen met Claude (Anthropic)")),
        (tr("Online diensten"), "MusicBrainz, Cover Art Archive, AcoustID (Chromaprint)"),
    ]
    if datamap:
        rijen.append((tr("Gegevens"), html.escape(str(datamap))))
    tabel = "".join(f"<tr><td><b>{naam}</b></td><td>{waarde}</td></tr>\n" for naam, waarde in rijen)
    licentie = tr("Music Center is vrije software onder de GNU General Public License, versie 3 "
                  "of later: je mag het gratis gebruiken, aanpassen en doorgeven, als je de broncode meegeeft en de "
                  "naam van de maker en de verwijzing naar de oorspronkelijke versie laat staan (zie LICENSE en "
                  "NOTICE.txt). Onderdelen: PySide6 (LGPL), tinytag (MIT), mutagen (GPL 2 of later) en "
                  "Chromaprint/fpcalc (eigen licentie). MusicBrainz-gegevens zijn vrij beschikbaar; hoezen komen van "
                  "het Cover Art Archive en blijven eigendom van hun makers.")
    return (f"<h2>Music Center {html.escape(versie)}</h2>\n"
            f"<p>{tr('Een programma om een grote muziekverzameling te beheren, op te kuisen en te ordenen.')}</p>\n"
            f"<table>\n{tabel}</table>\n"
            f'<p style="font-size:9pt;">{licentie}</p>\n'
            f"{DONATIE_ZIN if donatie else ''}")


class OverVenster(QDialog):
    def __init__(self, versie, datamap="", ouder=None, open_handleiding=None, donatie_url=""):
        super().__init__(ouder)
        self.setWindowTitle(tr("About Music Center"))
        self.setMinimumWidth(520)
        opmaak = QVBoxLayout(self)
        tekst = QLabel(over_tekst(versie, datamap, bool(donatie_url)))
        tekst.setTextFormat(Qt.TextFormat.RichText)
        tekst.setWordWrap(True)
        tekst.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        opmaak.addWidget(tekst)
        rij = QHBoxLayout()
        if donatie_url:
            steun = QPushButton(tr("❤ Steun Music Center"))
            steun.setAutoDefault(False)
            steun.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(donatie_url)))
            rij.addWidget(steun)
        rij.addStretch()
        if open_handleiding:
            knop = QPushButton(tr("Handleiding"))
            knop.clicked.connect(lambda: (self.accept(), open_handleiding()))
            rij.addWidget(knop)
        sluit = QPushButton(tr("Sluiten"))
        sluit.setDefault(True)
        sluit.clicked.connect(self.accept)
        rij.addWidget(sluit)
        opmaak.addLayout(rij)


def kies_hoofdstukken():
    """De hoofdstukken in de gekozen taal (Nederlands als er geen vertaling is)."""
    if _taal() != "nl":
        try:
            import importlib
            return importlib.import_module(f"talen.handleiding_{_taal()}").HOOFDSTUKKEN
        except ImportError:
            pass
    return HOOFDSTUKKEN


class HandleidingVenster(QDialog):
    """Links de hoofdstukken, rechts de tekst. Blijft open naast het programma."""

    def __init__(self, ouder=None):
        super().__init__(ouder)
        self.setWindowTitle(tr("Handleiding Music Center"))
        self.resize(1050, 720)
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint)
        self.setModal(False)
        self.hoofdstukken = [(titel, functie()) for titel, functie in kies_hoofdstukken()]

        opmaak = QVBoxLayout(self)
        zoekrij = QHBoxLayout()
        self.zoek = QLineEdit()
        self.zoek.setPlaceholderText(tr("🔍 Zoeken in de handleiding ..."))
        self.zoek.setClearButtonEnabled(True)
        zoekrij.addWidget(self.zoek, 1)
        self.volgende = QPushButton(tr("Volgende treffer"))
        self.volgende.setAutoDefault(False)
        zoekrij.addWidget(self.volgende)
        opmaak.addLayout(zoekrij)

        splitter = QSplitter()
        self.lijst = QListWidget()
        for titel, _ in self.hoofdstukken:
            self.lijst.addItem(titel)
        self.lijst.setMinimumWidth(200)
        self.lijst.setMaximumWidth(320)
        self.tekst = QTextBrowser()
        self.tekst.setOpenExternalLinks(False)
        self.tekst.document().setDefaultStyleSheet(STIJL)
        splitter.addWidget(self.lijst)
        splitter.addWidget(self.tekst)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([240, 800])
        opmaak.addWidget(splitter, 1)
        sluit = QPushButton(tr("Sluiten"))
        sluit.setAutoDefault(False)
        sluit.clicked.connect(self.close)
        onder = QHBoxLayout()
        onder.addStretch()
        onder.addWidget(sluit)
        opmaak.addLayout(onder)

        self.lijst.currentRowChanged.connect(self.toon)
        self.zoek.textChanged.connect(self._zoek_nieuw)
        self.zoek.returnPressed.connect(self._zoek_volgende)
        self.volgende.clicked.connect(self._zoek_volgende)
        self.lijst.setCurrentRow(0)

    def toon(self, rij):
        if 0 <= rij < len(self.hoofdstukken):
            self.tekst.setHtml(self.hoofdstukken[rij][1])
            self.tekst.moveCursor(self.tekst.textCursor().MoveOperation.Start)

    def ga_naar(self, titel_begin):
        for i, (titel, _) in enumerate(self.hoofdstukken):
            if titel.startswith(titel_begin):
                self.lijst.setCurrentRow(i)
                return

    def _zoek_nieuw(self, tekst):
        """Zoek vanaf het begin van het eerste hoofdstuk dat de tekst bevat."""
        if not tekst.strip():
            return
        huidig = self.lijst.currentRow()
        volgorde = list(range(huidig, len(self.hoofdstukken))) + list(range(huidig))
        for i in volgorde:
            if tekst.casefold() in _platte_tekst(self.hoofdstukken[i][1]).casefold():
                if i != self.lijst.currentRow():
                    self.lijst.setCurrentRow(i)
                self.tekst.moveCursor(self.tekst.textCursor().MoveOperation.Start)
                self.tekst.find(tekst)
                return

    def _zoek_volgende(self):
        tekst = self.zoek.text().strip()
        if not tekst:
            return
        if self.tekst.find(tekst):
            return
        # niets meer in dit hoofdstuk: naar het volgende hoofdstuk met een treffer
        huidig = self.lijst.currentRow()
        for stap in range(1, len(self.hoofdstukken) + 1):
            i = (huidig + stap) % len(self.hoofdstukken)
            if tekst.casefold() in _platte_tekst(self.hoofdstukken[i][1]).casefold():
                self.lijst.setCurrentRow(i)
                self.tekst.moveCursor(self.tekst.textCursor().MoveOperation.Start)
                self.tekst.find(tekst)
                return


def _platte_tekst(html_tekst):
    from PySide6.QtGui import QTextDocument
    document = QTextDocument()
    document.setHtml(html_tekst)
    return document.toPlainText()
