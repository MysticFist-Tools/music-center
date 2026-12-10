# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. See LICENSE and NOTICE.txt.
"""English texts. Key = the Dutch text in the code, value = the English text.

A text without a translation here simply stays Dutch. Placeholders {0}, {1} ... must stay.
"""

CATALOGUS = {
    'onbekend of beschadigd bestand':
        'unknown or damaged file',
    'bestand niet gevonden':
        'file not found',
    'De doelmap moet je muziekmap zijn of daarin liggen, anders vindt Music Center de nummers niet terug.':
        'The target folder must be your music folder or inside it, otherwise Music Center cannot find the tracks again.',
    'overgeslagen, gegevens staan nog niet in het bestand':
        'skipped, the data is not in the file yet',
    'overgeslagen, lege naam':
        'skipped, empty name',
    'al goed':
        'already fine',
    'overgeslagen, ontbreekt: ':
        'skipped, missing: ',
    'overgeslagen, pad te lang':
        'skipped, path too long',
    'de hoes is geen jpg of png':
        'the cover is not a jpg or png',
    'overgeslagen, cd-nummer onbekend':
        'skipped, disc number unknown',
    'er bestaat al een bestand {0}':
        'a file {0} already exists',
    'Onbekend veld: {{{0}}}':
        'Unknown field: {{{0}}}',
    ' staat alleen in de naam':
        ' is only in the name',
    'de hoes kon niet in de map bewaard worden':
        'the cover could not be saved in the folder',
    "overgeslagen, eerst 'Albums nakijken': ":
        "skipped, first use 'Check albums': ",
    'naam bestond al, genummerd':
        'name already existed, numbered',
    'iets ingevuld uit de mapnaam, kijk even na':
        'something was filled in from the folder name, please check',
    "album met veel verschillende artiesten: Albumartiest 'Various Artists' voorgesteld":
        "album with many different artists: Album artist 'Various Artists' suggested",
    'artiest uit de titel gehaald, kijk even na':
        'artist taken from the title, please check',
    'hetzelfde tracknummer komt twee keer voor':
        'the same track number appears twice',
    'bestandsnaam of albumnaam spreekt de gegevens tegen':
        'file name or album name contradicts the data',
    'artiest en album stonden omgewisseld':
        'artist and album were swapped',
    '{0} nummer(s)':
        '{0} track(s)',
    '(zonder album) {0}':
        '(no album) {0}',
    'bij {0} stond een ander cd-nummer dan in de albumnaam':
        '{0} had a different disc number than the album name',
    '{0} zonder tracknummer':
        '{0} without track number',
    'cd {0}: {1}':
        'disc {0}: {1}',
    'zonder cd-nummer: {0}':
        'without disc number: {0}',
    'totaal aantal nummers':
        'total number of tracks',
    'totaal aantal schijven':
        'total number of discs',
    'Music Center is vrije software onder de GNU General Public License, versie 3 of later: je mag het gratis gebruiken, aanpassen en doorgeven, als je de broncode meegeeft en de naam van de maker en de verwijzing naar de oorspronkelijke versie laat staan (zie LICENSE en NOTICE.txt). Onderdelen: PySide6 (LGPL), tinytag (MIT), mutagen (GPL 2 of later) en Chromaprint/fpcalc (eigen licentie). MusicBrainz-gegevens zijn vrij beschikbaar; hoezen komen van het Cover Art Archive en blijven eigendom van hun makers.':
        "Music Center is free software under the GNU General Public License, version 3 or later: you may use, change and share it for free, as long as you pass on the source code and keep the maker's name and the reference to the original version (see LICENSE and NOTICE.txt). Components: PySide6 (LGPL), tinytag (MIT), mutagen (GPL 2 or later) and Chromaprint/fpcalc (own licence). MusicBrainz data is freely available; covers come from the Cover Art Archive and remain the property of their makers.",
    'Music Center is gratis en blijft gratis. Wil je het project steunen, dan kan dat met een <b>vrijwillige gift</b>. Er is niets vergrendeld: het programma werkt precies hetzelfde met of zonder gift.':
        'Music Center is free and stays free. If you want to support the project, you can do so with a <b>voluntary gift</b>. Nothing is locked: the program works exactly the same with or without a gift.',
    'Gemaakt door':
        'Made by',
    'Eerste versie':
        'First version',
    'Deze versie':
        'This version',
    'Gebouwd met':
        'Built with',
    'Python 3, PySide6 (Qt), SQLite, tinytag en mutagen, samen met Claude (Anthropic)':
        'Python 3, PySide6 (Qt), SQLite, tinytag and mutagen, together with Claude (Anthropic)',
    'Online diensten':
        'Online services',
    'Een programma om een grote muziekverzameling te beheren, op te kuisen en te ordenen.':
        'A program to manage, clean up and organise a large music collection.',
    'About Music Center':
        'About Music Center',
    'Sluiten':
        'Close',
    'Handleiding Music Center':
        'Music Center manual',
    '🔍 Zoeken in de handleiding ...':
        '🔍 Search the manual ...',
    'Volgende treffer':
        'Next match',
    'Gegevens':
        'Data',
    '❤ Steun Music Center':
        '❤ Support Music Center',
    'Handleiding':
        'Manual',
    '{0} van {1}':
        '{0} of {1}',
    'het gedownloade bestand is niet wat ik verwachtte, daarom heb ik het niet gebruikt':
        'the downloaded file is not what I expected, so I did not use it',
    'fpcalc.exe is niet wat ik verwachtte, daarom heb ik het niet gebruikt':
        'fpcalc.exe is not what I expected, so I did not use it',
    'de dienst bleef druk':
        'the service stayed busy',
    'fpcalc zit niet in het gedownloade bestand':
        'fpcalc is not in the downloaded file',
    'onverwacht antwoord van de dienst':
        'unexpected answer from the service',
    'downloaden mislukt ({0})':
        'download failed ({0})',
    'ongeldige API-sleutel':
        'invalid API key',
    'Herkend ({0})':
        'Recognised ({0})',
    'Album bij herkend nummer ({0})':
        'Album for recognised track ({0})',
    'AcoustID weigert je API-sleutel: {0}':
        'AcoustID rejects your API key: {0}',
    'Gestopt: vijf keer op rij mislukt ({0})':
        'Stopped: failed five times in a row ({0})',
    'geen verbinding ({0})':
        'no connection ({0})',
    'de dienst antwoordde met fout {0}':
        'the service answered with error {0}',
    'Titel':
        'Title',
    'Artiest':
        'Artist',
    'Albumartiest':
        'Album artist',
    'Nummer':
        'Track',
    'Schijf':
        'Disc',
    'Jaar':
        'Year',
    'Genre':
        'Genre',
    'Componist':
        'Composer',
    'Opmerking':
        'Comment',
    '<p><b>Waarvoor?</b> Om nummers op geluid te herkennen (actie 7) gebruikt Music Center een sleutel van AcoustID. Er wordt er <b>één meegeleverd</b>, dus normaal hoef je hier niets te doen. Werkt het herkennen niet (bijvoorbeeld "invalid API key") of wil je liever je eigen sleutel, dan vraag je er gratis één aan; dat duurt ongeveer twee minuten. Een eigen sleutel gaat altijd voor.</p><p><b>Zo doe je dat:</b></p><ol><li>Klik op de knop <b>Website van AcoustID openen</b> hieronder.</li><li>Meld je aan. Er is <i>geen apart wachtwoord</i>: kies <b>Continue with Google</b>, of vul je e-mailadres in en klik op de link in de mail die je krijgt (<b>Continue with MusicBrainz</b> kan ook, als je daar een account hebt).</li><li>Je komt op een formulier om <b>je toepassing te registreren</b>. Vul een naam in (bijvoorbeeld <i>Music Center</i>) en een versie (bijvoorbeeld <i>1.0</i>) en bevestig.</li><li>Je krijgt nu een <b>Application key</b> te zien: een korte rij letters en cijfers. Kopieer die en plak ze in het vak hieronder.</li></ol><p><b>Let op:</b> AcoustID toont ook een sleutel op de pagina <i>Your account</i> ("API key"). Dat is <b>een andere sleutel</b> en die werkt hier <b>niet</b> (je krijgt dan "invalid API key"). Je hebt de <b>Application key</b> nodig.</p><p style=\'color:#666\'>Alleen de vingerafdruk van het geluid gaat naar AcoustID, geen bestandsnaam of tags. De sleutel wordt bewaard in data\\instellingen.ini. Het vak leeg laten en op OK klikken wist de sleutel.</p>':
        '<p><b>What for?</b> To recognise tracks by sound (action 7), Music Center uses a key from AcoustID. One is <b>included</b>, so normally you do not need to do anything here. If recognising does not work (for example "invalid API key") or you prefer your own key, you can request one for free; it takes about two minutes. Your own key always takes priority.</p><p><b>How to do it:</b></p><ol><li>Click the <b>Open the AcoustID website</b> button below.</li><li>Sign in. There is <i>no separate password</i>: choose <b>Continue with Google</b>, or enter your e-mail address and click the link in the mail you receive (<b>Continue with MusicBrainz</b> also works if you have an account there).</li><li>You arrive at a form to <b>register your application</b>. Enter a name (for example <i>Music Center</i>) and a version (for example <i>1.0</i>) and confirm.</li><li>You now see an <b>Application key</b>: a short string of letters and digits. Copy it and paste it in the box below.</li></ol><p><b>Note:</b> AcoustID also shows a key on the <i>Your account</i> page ("API key"). That is <b>a different key</b> and it does <b>not</b> work here (you get "invalid API key"). You need the <b>Application key</b>.</p><p style=\'color:#666\'>Only the fingerprint of the sound goes to AcoustID, no file name or tags. The key is stored in data\\instellingen.ini. Leaving the box empty and clicking OK deletes the key.</p>',
    'Nr':
        'No.',
    'Duur':
        'Length',
    'Type':
        'Type',
    'Geen afbeelding':
        'No image',
    "De aanpassing wordt in de database bewaard. Wil je ze ook in de bestanden zelf, kies dan daarna 'Naar bestanden schrijven'.":
        "The change is saved in the database. If you also want it in the files themselves, then choose 'Write to files' afterwards.",
    'Bewaren':
        'Save',
    'Annuleren':
        'Cancel',
    'AcoustID-sleutel instellen':
        'Set AcoustID key',
    '🌐 Website van AcoustID openen':
        '🌐 Open the AcoustID website',
    'Plak hier de sleutel':
        'Paste the key here',
    '➕ Map toevoegen':
        '➕ Add folder',
    '🔄 Opnieuw inlezen':
        '🔄 Rescan',
    '➖ Map verwijderen':
        '➖ Remove folder',
    '✏️ Bewerken':
        '✏️ Edit',
    '🗑 Verwijderen':
        '🗑 Delete',
    '1. Albums nakijken en vervolledigen ...':
        '1. Check and complete albums ...',
    '2. Foute info zoeken ...':
        '2. Find faulty info ...',
    '3. Schrijfwijzen gelijktrekken ...':
        '3. Make spellings consistent ...',
    '4. Dubbele nummers zoeken ...':
        '4. Find duplicate tracks ...',
    '9. Naar bestanden schrijven ...':
        '9. Write to files ...',
    '10. Namen en mappen ...':
        '10. Names and folders ...',
    '5. Hoezen uit de bestanden halen ...':
        '5. Extract covers from the files ...',
    '6. Info en hoezen online zoeken ...':
        '6. Look up info and covers online ...',
    '7. Nummers herkennen op geluid (AcoustID) ...':
        '7. Recognise tracks by sound (AcoustID) ...',
    '8. Herkende nummers nakijken ...':
        '8. Check recognised tracks ...',
    '11. AcoustID-sleutel instellen ...':
        '11. Set AcoustID key ...',
    '↩ Ongedaan maken':
        '↩ Undo',
    '✋ Stoppen':
        '✋ Stop',
    '📖 Handleiding':
        '📖 Manual',
    'ℹ️ About Music Center':
        'ℹ️ About Music Center',
    '⬆ Nieuwe versie beschikbaar':
        '⬆ New version available',
    'Nu op een nieuwe versie controleren':
        'Check for a new version now',
    'Automatisch controleren (hooguit 1 keer per dag)':
        'Check automatically (at most once a day)',
    '❤ Steun Music Center (vrijwillig)':
        '❤ Support Music Center (voluntary)',
    '📁 Bestand':
        '📁 File',
    '🎵 Liedjes':
        '🎵 Songs',
    'Opkuisen':
        'Clean up',
    'Aanvullen':
        'Complete',
    'Naar je bestanden':
        'To your files',
    'Instellingen':
        'Settings',
    '🧰 Acties':
        '🧰 Actions',
    '❓ Help':
        '❓ Help',
    '🔍 Zoeken op titel, artiest, album, genre, jaar, map ...':
        '🔍 Search by title, artist, album, genre, year, folder ...',
    'Wissen':
        'Clear',
    'Voorkant':
        'Front',
    'Achterkant':
        'Back',
    'Eigen scan kiezen ...':
        'Choose your own scan ...',
    'Dubbelklik op een nummer om het te beluisteren':
        'Double-click a track to listen to it',
    'Vorige':
        'Previous',
    'Afspelen / pauze':
        'Play / pause',
    'Stoppen':
        'Stop',
    'Volgende':
        'Next',
    "Begin met Bestand → 'Map toevoegen' en kies de map waar je muziek staat.":
        "Start with File → 'Add folder' and choose the folder where your music is.",
    'Afbeeldingen (*.jpg *.jpeg *.png)':
        'Images (*.jpg *.jpeg *.png)',
    '▶ Afspelen':
        '▶ Play',
    '↩ Gegevens uit het bestand terugzetten':
        '↩ Restore data from the file',
    '💾 Naar bestanden schrijven':
        '💾 Write to files',
    '🗂 Namen en mappen':
        '🗂 Names and folders',
    '🖼 Hoezen uit de bestanden halen':
        '🖼 Extract covers from the files',
    '🌐 Info en hoezen online zoeken':
        '🌐 Look up info and covers online',
    '🎧 Herkennen op geluid (AcoustID)':
        '🎧 Recognise by sound (AcoustID)',
    '🗑 Verwijderen (Delete)':
        '🗑 Delete (Delete)',
    '📂 Map openen':
        '📂 Open folder',
    'Terugzetten':
        'Restore',
    'Verwijderen':
        'Delete',
    'Verwijderen ...':
        'Deleting ...',
    'Bestanden vergelijken ...':
        'Comparing files ...',
    'Kijken waar nog geen hoes in zit ...':
        'Checking where there is no cover yet ...',
    'Kijken waar een hoes in zit ...':
        'Checking where there is a cover ...',
    'Hoezen uit de bestanden halen':
        'Extract covers from the files',
    'Afbeeldingen uit de bestanden halen ...':
        'Extracting images from the files ...',
    'Hernoemen ...':
        'Renaming ...',
    'Music Center':
        'Music Center',
    'Kijken welke hoezen er al zijn ...':
        'Checking which covers already exist ...',
    '%d/%m/%Y om %H:%M':
        '%d/%m/%Y at %H:%M',
    'Ongedaan maken':
        'Undo',
    'Kies je muziekmap':
        'Choose your music folder',
    'Map verwijderen':
        'Remove folder',
    'Welke map uit de database halen?\n(De bestanden zelf blijven staan.)':
        'Which folder should be removed from the database?\n(The files themselves stay where they are.)',
    'Muziek zoeken ...':
        'Searching for music ...',
    'Herkennen':
        'Recognise',
    'Herkennen ...':
        'Recognising ...',
    'Controleren op een nieuwe versie ...':
        'Checking for a new version ...',
    'Bewerken':
        'Edit',
    '<b>Application key:</b>':
        '<b>Application key:</b>',
    'Alle artiesten':
        'All artists',
    'Alle albums':
        'All albums',
    'Alle genres':
        'All genres',
    'Alle jaren':
        'All years',
    'Bitrate':
        'Bitrate',
    'Samplerate':
        'Sample rate',
    'Grootte':
        'Size',
    'Bestand':
        'File',
    'Selecteer eerst een of meer nummers.\n(Ctrl+A kiest alles wat in de lijst staat.)':
        'Please select one or more tracks first.\n(Ctrl+A selects everything in the list.)',
    'Niet alles is gelukt':
        'Not everything worked',
    'bestand(en) bijgewerkt':
        'file(s) updated',
    'voorkant(en) toegevoegd':
        'front cover(s) added',
    'Bestanden schrijven ...':
        'Writing files ...',
    'In deze bestanden zit geen afbeelding.':
        'These files contain no image.',
    'Eerst wegschrijven':
        'Write first',
    'Albums nakijken':
        'Check albums',
    'Niets aan te vullen.':
        'Nothing to complete.',
    'Eenmalig: contactadres':
        'One-time: contact address',
    'MusicBrainz vraagt bij elke aanvraag een e-mailadres of website, zodat ze\nje kunnen bereiken als er iets misloopt. Het gaat alleen naar MusicBrainz\nen het Cover Art Archive en staat bij jou in data\\instellingen.ini.\n\nE-mailadres of website:':
        'MusicBrainz asks for an e-mail address or website with every request, so that\nthey can reach you if something goes wrong. It only goes to MusicBrainz\nand the Cover Art Archive and is stored on your computer in data\\instellingen.ini.\n\nE-mail address or website:',
    'Hoezen':
        'Covers',
    'Foute info':
        'Faulty info',
    'Niets verdachts gevonden.':
        'Nothing suspicious found.',
    'Dubbele nummers':
        'Duplicate tracks',
    'Geen dubbels gevonden.':
        'No duplicates found.',
    'Opzij zetten ...':
        'Setting aside ...',
    'Er is niets om terug te draaien.':
        'There is nothing to undo.',
    'hoes(zen) toegevoegd':
        'cover(s) added',
    'Teruggezet.':
        'Restored.',
    '{0}: {1} nieuw, {2} gewijzigd, {3} verdwenen. Totaal {4} nummers.':
        '{0}: {1} new, {2} changed, {3} gone. {4} tracks in total.',
    'Gestopt':
        'Stopped',
    'Klaar':
        'Done',
    'Niet alles was bereikbaar':
        'Not everything was reachable',
    'Nog één hulpprogramma nodig':
        'One more helper program needed',
    'Geen enkel van deze nummers heeft nog iets nodig (artiest en titel staan er, en ze staan niet in ---ONBEKEND---), of ze zijn al herkend.\nHeb je al herkend? Kijk de resultaten na met 8.':
        'None of these tracks needs anything (artist and title are there, and they are not in ---ONBEKEND---), or they have already been recognised.\nHave you already recognised them? Check the results with 8.',
    'AcoustID-sleutel bewaard.':
        'AcoustID key saved.',
    'AcoustID-sleutel gewist.':
        'AcoustID key deleted.',
    '{0}: {1} herkend, {2} niets gevonden, {3} bestand(en) onleesbaar.':
        '{0}: {1} recognised, {2} nothing found, {3} file(s) unreadable.',
    'Herkende nummers':
        'Recognised tracks',
    'Niets na te kijken: er is niets herkend dat nog iets invult.\n(Eerst herkennen met 7, of alles is al aangepast.)':
        'Nothing to check: nothing was recognised that still fills in anything.\n(Recognise with 7 first, or everything has already been applied.)',
    'Gevonden aan het geluid (AcoustID). Aangevinkt = score van 90% of meer. Alleen lege velden worden ingevuld; een album is altijd een gok, dus dat vink je zelf aan.':
        'Found by sound (AcoustID). Ticked = score of 90% or more. Only empty fields are filled in; an album is always a guess, so you tick that yourself.',
    '(verschillend, leeg laten = niet aanpassen)':
        '(different, leave empty = do not change)',
    'Music Center {0}':
        'Music Center {0}',
    '{0} van {1} nummers   |   speelduur {2}':
        '{0} of {1} tracks   |   playing time {2}',
    'Scan van de {0}kant':
        'Scan of the {0} side',
    'Je eigen aanpassingen van {0} nummer(s) wissen?':
        'Delete your own changes to {0} track(s)?',
    '\n... en nog {0}':
        '\n... and {0} more',
    "{0} nummer(s) verwijderen?\n\n{1}\n\nZe gaan naar de map '{2}' in je muziekmap. Met 'Ongedaan maken' haal je ze terug.":
        "Delete {0} track(s)?\n\n{1}\n\nThey go to the folder '{2}' in your music folder. With 'Undo' you can bring them back.",
    '{0} nummer(s) verwijderd.':
        '{0} track(s) deleted.',
    'Uit {0} bestand(en) de afbeelding halen? Samen {1:.1f} MB.\n\nEerst bewaar ik wat nog nergens anders staat:\n- {2} afbeelding(en) in de albummap (folder.jpg / back.jpg)\n- {3} alleen in Music Center (nummers in verzamelmappen)\n\nMet Ongedaan maken komen ze terug in de bestanden.':
        'Extract the image from {0} file(s)? {1:.1f} MB in total.\n\nFirst I save what is not stored anywhere else:\n- {2} image(s) in the album folder (folder.jpg / back.jpg)\n- {3} only in Music Center (tracks in compilation folders)\n\nWith Undo they come back into the files.',
    '{0} bestand(en) zonder afbeelding gemaakt.':
        '{0} file(s) made without image.',
    '{0} bestand(en) hernoemd of verplaatst.':
        '{0} file(s) renamed or moved.',
    'alle {0} nummers':
        'all {0} tracks',
    '{0} nummer(s) aangepast.':
        '{0} track(s) changed.',
    '{0} nummer(s) aangepast in de database.\n\nWil je dit ook in de bestanden zelf? Selecteer ze (Ctrl+A) en kies Acties > Naar bestanden schrijven.':
        '{0} track(s) changed in the database.\n\nDo you also want this in the files themselves? Select them (Ctrl+A) and choose Actions > Write to files.',
    'Inlezen mislukt':
        'Scanning failed',
    'Inlezen {0}/{1}: {2}':
        'Scanning {0}/{1}: {2}',
    'Deze mappen kon ik niet lezen (de nummers blijven in de database):\n\n':
        'I could not read these folders (the tracks stay in the database):\n\n',
    'fpcalc downloaden ...':
        'Downloading fpcalc ...',
    '{0} nummer(s) herkennen? Dat duurt ongeveer {1} min.\n\nHet loopt op de achtergrond: je kan intussen zoeken en luisteren, maar niets aanpassen. Er verandert niets aan je nummers: je krijgt daarna eerst een lijst om na te kijken (8). Je kan altijd stoppen en later verder gaan.':
        'Recognise {0} track(s)? That takes about {1} min.\n\nIt runs in the background: meanwhile you can search and listen, but not change anything. Nothing changes in your tracks: afterwards you first get a list to check (8). You can always stop and continue later.',
    'Herkennen mislukt':
        'Recognising failed',
    'Herkennen {0}/{1}: {2}  ({3} herkend, {4} niets gevonden)':
        'Recognising {0}/{1}: {2}  ({3} recognised, {4} nothing found)',
    "\n{0} bestand(en) zijn kopieerbeveiligd (DRM, meestal oude Windows Media Player-rips). Die kunnen niet herkend worden; zoek ze op met 6 en vink daar 'Ik ben zeker' aan.":
        "\n{0} file(s) are copy-protected (DRM, mostly old Windows Media Player rips). They cannot be recognised; look them up with 6 and tick 'I am sure' there.",
    '{0}\n\nNu de herkende nummers nakijken?':
        '{0}\n\nCheck the recognised tracks now?',
    'Nieuwe versie':
        'New version',
    '⚠ Kan dit nummer niet afspelen: {0}':
        '⚠ Cannot play this track: {0}',
    'Er ging iets mis:\n{0}\n\nDetails staan in {1}':
        'Something went wrong:\n{0}\n\nDetails are in {1}',
    '{0} nummers bewerken':
        'Edit {0} tracks',
    'Hoes':
        'Cover',
    'Bij {0} bestand(en) staan je aanpassingen nog niet in het bestand zelf. Die schrijven we eerst weg, anders raak je bij het hernoemen info kwijt.\n\nDoorgaan?':
        'For {0} file(s) your changes are not in the file itself yet. We write those first, otherwise you lose info when renaming.\n\nContinue?',
    '{0} geselecteerde nummers':
        '{0} selected tracks',
    'Bij {0} album(s) staat de hoes nog niet in de map, omdat daar ook andere muziek staat. Dat gebeurt bij 10. Namen en mappen.':
        'For {0} album(s) the cover is not in the folder yet, because other music is in that folder too. That happens with 10. Names and folders.',
    "{0} dubbel(s) verplaatst naar '_Verwijderde dubbels'.":
        "{0} duplicate(s) moved to '_Verwijderde dubbels'.",
    '{0} bestand(en) hernoemd of verplaatst':
        '{0} file(s) renamed or moved',
    '{0} nummer(s) opgekuist':
        '{0} track(s) cleaned up',
    '{0} nummer(s) verwijderd of als dubbel opzij gezet':
        '{0} track(s) deleted or set aside as duplicate',
    'gegevens geschreven in {0} bestand(en)':
        'data written in {0} file(s)',
    'afbeelding gehaald uit {0} bestand(en)':
        'image extracted from {0} file(s)',
    'voorkant gezet in {0} bestand(en)':
        'front cover set in {0} file(s)',
    'Deze actie van {0} terugdraaien?\n\n':
        'Undo this action from {0}?\n\n',
    '{0} nummer(s) teruggezet.':
        '{0} track(s) restored.',
    "Om een nummer aan zijn geluid te herkennen maak ik een 'vingerafdruk' met het gratis programmaatje fpcalc (van Chromaprint, de makers van AcoustID).\n\nZal ik het nu downloaden (1,5 MB, van github.com/acoustid/chromaprint)? Het komt in de map:\n{0}\nen wordt eerst gecontroleerd.":
        "To recognise a track by its sound I make a 'fingerprint' with the free little program fpcalc (from Chromaprint, the makers of AcoustID).\n\nShall I download it now (1.5 MB, from github.com/acoustid/chromaprint)? It goes into the folder:\n{0}\nand is checked first.",
    'Downloaden mislukt':
        'Download failed',
    '{0} nummer(s) gaven vorige keer niets op.\nOok opnieuw proberen? (Zinvol als AcoustID er intussen meer bij heeft.)':
        '{0} track(s) gave nothing last time.\nTry again as well? (Worth it if AcoustID has added more in the meantime.)',
    '⬆ Nieuwe versie beschikbaar: {0}':
        '⬆ New version available: {0}',
    'Music Center {0} is beschikbaar (zie het Help-menu).':
        'Music Center {0} is available (see the Help menu).',
    '⚠ Bestand niet gevonden: {0}':
        '⚠ File not found: {0}',
    '{0} kbps':
        '{0} kbps',
    '{0} bestand(en) niet bereikbaar.':
        '{0} file(s) not reachable.',
    'Alle {0} albums hebben hun hoezen al.\nWil je er toch een opnieuw opzoeken, klik dan met de rechtermuisknop op dat album.':
        'All {0} albums already have their covers.\nIf you still want to look one up again, right-click that album.',
    'Ik kon niet controleren (geen internet of GitHub antwoordt niet).\n\nJe kan altijd kijken op:\n{0}':
        'I could not check (no internet, or GitHub is not answering).\n\nYou can always look at:\n{0}',
    'Je hebt de nieuwste versie ({0}).':
        'You have the latest version ({0}).',
    '{0} moet een getal zijn.':
        '{0} must be a number.',
    'Kon de afbeelding niet bewaren:\n{0}':
        'Could not save the image:\n{0}',
    '{0}\n\nJe kan fpcalc.exe ook zelf downloaden (github.com/acoustid/chromaprint/releases, het windows-x86_64 zipje) en in deze map zetten:\n{1}':
        '{0}\n\nYou can also download fpcalc.exe yourself (github.com/acoustid/chromaprint/releases, the windows-x86_64 zip) and put it in this folder:\n{1}',
    'geen albumnaam of artiest':
        'no album name or artist',
    'niets gevonden met die naam en genoeg nummers':
        'nothing found with that name and enough tracks',
    'deze uitgave bestaat niet meer':
        'this release no longer exists',
    'onleesbaar antwoord van de dienst':
        'unreadable answer from the service',
    'gevonden, maar hoogstens {0} nummers kloppen':
        'found, but at most {0} tracks match',
    'Info en hoezen online zoeken':
        'Look up info and covers online',
    'Zoeken':
        'Search',
    "Ik ben zeker dat dit het juiste album is: koppel mijn nummers op cd- en tracknummer (ook als hun titel nu 'Track 1' of 'CD1' is) en neem ook de hoes over":
        "I am sure this is the right album: match my tracks by disc and track number (even if their title is now 'Track 1' or 'CD1') and also take over the cover",
    'Ook gegevens vervangen die al ingevuld zijn (anders alleen lege vakjes, en hoofdletters in titels)':
        'Also replace data that is already filled in (otherwise only empty fields, and capital letters in titles)',
    'Na het sluiten de nieuwe gegevens ook in de bestanden zelf schrijven':
        'After closing, also write the new data into the files themselves',
    "Bij 'Alles automatisch' ook losse liedjes opzoeken (minder dan 40% van de cd), duurt langer":
        "With 'Everything automatic' also look up single songs (less than 40% of the CD), takes longer",
    '⚡ Alles automatisch (alleen zekere)':
        '⚡ Everything automatic (only the sure ones)',
    'Overnemen en volgende':
        'Accept and next',
    'Overslaan':
        'Skip',
    'Zoeken bij MusicBrainz ...':
        'Searching MusicBrainz ...',
    'Gegevens en hoezen ophalen ...':
        'Fetching data and covers ...',
    'Alles automatisch':
        'Everything automatic',
    'Nog de laatste hoezen binnenhalen ...':
        'Fetching the last covers ...',
    'Artiest:':
        'Artist:',
    'Album:':
        'Album:',
    'Land':
        'Country',
    'Drager':
        'Medium',
    'Nummers':
        'Tracks',
    'Toelichting':
        'Notes',
    'Vul een albumnaam in en klik op Zoeken.':
        'Enter an album name and click Search.',
    'Niets gevonden. Pas artiest of album aan (of maak Artiest leeg) en klik op Zoeken.':
        'Nothing found. Adjust the artist or album (or leave Artist empty) and click Search.',
    " Titels als 'Track 1' kunnen niet gekoppeld worden: ben je zeker van het album, vink dan 'Ik ben zeker' aan.":
        " Titles like 'Track 1' cannot be matched: if you are sure of the album, tick 'I am sure'.",
    '\nDe hele lijst staat in data\\na_te_kijken.txt':
        '\nThe whole list is in data\\na_te_kijken.txt',
    'niet gevonden':
        'not found',
    'vervang mijn huidige':
        'replace my current',
    'Volgorde: albums met de meeste nummers eerst, losse liedjes laatst.\nWat al eerder bekeken is, wordt overgeslagen.\n':
        'Order: albums with the most tracks first, single songs last.\nWhat has been looked at before is skipped.\n',
    'Na het sluiten worden de gegevens in de bestanden geschreven.':
        'After closing, the data is written into the files.',
    'Je bestanden zelf krijgen geen nieuwe gegevens.':
        'Your files themselves get no new data.',
    '{0} overgenomen, {1} al eerder, {2} niet zeker, {3} los':
        '{0} accepted, {1} earlier, {2} not sure, {3} single',
    'Album {0} van {1}: {2}':
        'Album {0} of {1}: {2}',
    '<b>Album {0} van {1}</b>: {2} nummer(s) in {3}':
        '<b>Album {0} of {1}</b>: {2} track(s) in {3}',
    ' ({0} daarvan op cd- en tracknummer)':
        ' ({0} of them by disc and track number)',
    '{0} album(s) {1}.':
        '{0} album(s) {1}.',
    '<br>{0} album(s) die hun hoezen al hebben staan niet in de lijst.':
        '<br>{0} album(s) that already have their covers are not in the list.',
    '⚠ Niet gelukt: {0}':
        '⚠ Failed: {0}',
    '⚠ Onverwacht antwoord: {0!r}':
        '⚠ Unexpected answer: {0!r}',
    '{0} van je {1} nummer(s) herkend op deze uitgave{2} (die telt er {3}). Geel wordt aangepast; niet herkende nummers blijven zoals ze zijn.':
        '{0} of your {1} track(s) recognised on this release{2} (it has {3}). Yellow will be changed; tracks that were not recognised stay as they are.',
    'Hoezen: een hoes die al in de map staat of die je zelf koos, blijft.\n':
        'Covers: a cover that is already in the folder or that you chose yourself stays.\n',
    'Losse liedjes (minder dan 40% van de cd): ook opzoeken.\n':
        'Single songs (less than 40% of the CD): also look them up.\n',
    'Losse liedjes (minder dan 40% van de cd, en minder dan 10): overslaan.\n':
        'Single songs (less than 40% of the CD, and fewer than 10): skip.\n',
    'nu overgenomen':
        'just accepted',
    'al eerder gelukt':
        'succeeded earlier',
    'niet zeker genoeg of niets gevonden':
        'not sure enough or nothing found',
    'overgeslagen: je hebt er maar losse liedjes van':
        'skipped: you only have single songs of them',
    'nog niet bekeken (gestopt of fout), die komen een volgende keer':
        'not looked at yet (stopped or error), those come next time',
    '{0}\nDe dienst heeft het druk, ik wacht even ...':
        '{0}\nThe service is busy, I will wait a moment ...',
    'Gestopt: vijf albums op rij mislukt ({0})':
        'Stopped: five albums in a row failed ({0})',
    'was: {0}':
        'was: {0}',
    '(leeg)':
        '(empty)',
    '\n\n{0} nummer(s) wijken af; titel, nummer en artiest bleven zoals ze waren:\n':
        '\n\n{0} track(s) deviate; title, number and artist stayed as they were:\n',
    'Gegevens: ook wat al ingevuld is wordt vervangen (ook genre en jaar).\n':
        'Data: what is already filled in is also replaced (also genre and year).\n',
    'Gegevens: alleen lege vakjes, en hoofdletters in titels.\n':
        'Data: only empty fields, and capital letters in titles.\n',
    '{0} album(s) zonder verder te vragen afwerken?\n\nAlleen als de albumnaam klopt en minstens 90% van je nummers (titel, tracknummer,\nartiest). Wat afwijkt krijgt alleen de albumgegevens en komt in een lijstje.\n':
        'Process {0} album(s) without asking further?\n\nOnly if the album name matches and at least 90% of your tracks (title, track number,\nartist). What deviates only gets the album data and goes on a short list.\n',
    'Exact hetzelfde bestand':
        'Exactly the same file',
    'Fout jaartal':
        'Wrong year',
    'Vreemde tekens':
        'Strange characters',
    'Nietszeggend genre':
        'Meaningless genre',
    'exact hetzelfde bestand':
        'exactly the same file',
    'Zelfde album':
        'Same album',
    'Zelfde nummer, ander of geen album':
        'Same track, other or no album',
    'Artiest staat in de titel':
        'Artist is in the title',
    'Nummer voor de titel':
        'Number before the title',
    'beste kwaliteit':
        'best quality',
    'ander of geen album':
        'other or no album',
    'zelfde album':
        'same album',
    "Links wat er nu staat, rechts wat het wordt. Dubbelklik op 'Wordt' om zelf de juiste naam te typen.":
        "Left what it is now, right what it becomes. Double-click 'Becomes' to type the correct name yourself.",
    'Zoek een naam ...':
        'Search a name ...',
    'Ook namen zonder verschillen tonen':
        'Also show names without differences',
    'Alles hierin aanvinken':
        'Tick everything in here',
    'Alles hierin uitvinken':
        'Untick everything in here',
    'Getoonde aanvinken':
        'Tick those shown',
    'Getoonde uitvinken':
        'Untick those shown',
    'Je ziet hoe het album eruit gaat zien. Geel verandert (hou je muis erop voor de oude waarde). Dubbelklik op een vakje om zelf te verbeteren, of klik met de rechtermuisknop om die waarde aan het hele album te geven. Vink de albums aan die je wilt aanpassen.':
        'You see what the album will look like. Yellow changes (hover over it for the old value). Double-click a cell to correct it yourself, or right-click to give that value to the whole album. Tick the albums you want to change.',
    'Zoek een album, artiest of map ...':
        'Search an album, artist or folder ...',
    'Getoonde zonder ⚠ aanvinken':
        'Tick those shown without ⚠',
    'Alle getoonde aanvinken':
        'Tick all shown',
    'Openklappen':
        'Expand',
    'Dichtklappen':
        'Collapse',
    'Daarna meteen in de bestanden zelf schrijven (je krijgt eerst nog een voorbeeld)':
        'Then write straight into the files themselves (you first get a preview)',
    "Aangevinkt gaat weg. Er wordt niets gewist: de bestanden verhuizen naar de map '_Verwijderde dubbels' in je muziekmap. Dubbelklik om te beluisteren.\nHetzelfde lied op een ander album (verzamel-cd) staat niet aangevinkt.":
        "Ticked ones go away. Nothing is erased: the files move to the folder '_Verwijderde dubbels' in your music folder. Double-click to listen.\nThe same song on another album (compilation CD) is not ticked.",
    'Getoonde: hou alleen de beste':
        'Shown: keep only the best',
    'Getoonde: niets wegdoen':
        'Shown: remove nothing',
    'Nu (aantal nummers)':
        'Now (number of tracks)',
    'Wordt':
        'Becomes',
    'Totaal':
        'Total',
    'Gelijktrekken':
        'Make consistent',
    'Map':
        'Folder',
    'Soort':
        'Kind',
    'Nu':
        'Now',
    'Aanpassen':
        'Change',
    '   (staat ook in een andere map: dubbel?)':
        '   (also in another folder: duplicate?)',
    'Nummer / bestand':
        'Track / file',
    'Waarom':
        'Why',
    'Aangevinkte wegdoen':
        'Remove ticked',
    'Schrijfwijzen gelijktrekken ({0})':
        'Make spellings consistent ({0})',
    "Aangevinkt = vrij zeker. De rest kijk je beter even na. Alleen de velden bij 'Wordt' veranderen, al het andere (zoals het tracknummer) blijft.":
        "Ticked = fairly sure. Better check the rest. Only the fields under 'Becomes' change, everything else (like the track number) stays.",
    'Alle soorten ({0})':
        'All kinds ({0})',
    'Albums nakijken ({0})':
        'Check albums ({0})',
    'Album / bestand':
        'Album / file',
    "'{0}' voor heel dit album":
        "'{0}' for this whole album",
    'Dubbele nummers ({0})':
        'Duplicate tracks ({0})',
    'Alle groepen ({0})':
        'All groups ({0})',
    '{0} bestand(en) aangevinkt, samen {1:.0f} MB.':
        '{0} file(s) ticked, {1:.0f} MB in total.',
    '{0} ({1} met verschillen)':
        '{0} ({1} with differences)',
    "Bij '{0}' staat alles aangevinkt. Laat er minstens een staan.":
        "For '{0}' everything is ticked. Leave at least one.",
    "{0} bestand(en) naar '_Verwijderde dubbels' verplaatsen?":
        "Move {0} file(s) to '_Verwijderde dubbels'?",
    'Gegevens in de bestanden schrijven':
        'Write data into the files',
    'Ook de voorkant in de bestanden zelf zetten (alleen waar nog geen afbeelding in zit)':
        'Also put the front cover in the files themselves (only where there is no image yet)',
    'Wegschrijven':
        'Write',
    'Bestanden hernoemen':
        'Rename files',
    'In mappen ordenen':
        'Arrange in folders',
    'Nieuwe mappen komen in':
        'New folders go in',
    'Kies of maak een map ...':
        'Choose or make a folder ...',
    "Typ gerust zelf. Tussen { } komt het gegeven, de rest blijft letterlijk staan. Met / maak je een submap. {cd} wordt 'CD 1', 'CD 2' ... en alleen bij albums met meerdere cd's. Zonder artiest of album: de map ---ONBEKEND---. Bovenaan kies je zelf waar de nieuwe mappen komen.":
        "Type freely. The data goes between { }, the rest stays literally. Use / to make a subfolder. {cd} becomes 'CD 1', 'CD 2' ... and only for albums with several CDs. Without artist or album: the folder ---ONBEKEND---. At the top you choose where the new folders go. Field names: {title} {artist} {albumartist} {album} {year} {genre} {track} {disc} {cd} {composer}.",
    "Alleen nodig als je patroon {jaar}, {genre} ... bevat: ontbrekende gegevens invullen met 'Onbekend' (anders wordt dat nummer overgeslagen)":
        "Only needed if your pattern contains {year}, {genre} ...: fill missing data with 'Onbekend' (otherwise that track is skipped)",
    'Hernoemen':
        'Rename',
    "Kies de map voor de nieuwe mappen (met 'Nieuwe map' maak je er een)":
        "Choose the folder for the new folders (use 'New folder' to make one)",
    'Gegeven':
        'Field',
    'Nu in het bestand':
        'Now in the file',
    '{0} bestand(en) krijgen nieuwe gegevens.':
        '{0} file(s) get new data.',
    'Invoegen:':
        'Insert:',
    'Status':
        'Status',
    '{0} van {1} bestand(en) krijgen een nieuwe naam of plaats.':
        '{0} of {1} file(s) get a new name or location.',
    'geen afbeelding':
        'no image',
    ' {0} bestand(en) krijgen een voorkant, samen +{1:.1f} MB.':
        ' {0} file(s) get a front cover, +{1:.1f} MB in total.',
    '(eerste {0} van {1} regels)':
        '(first {0} of {1} lines)',
    'Namen en mappen ({0} nummers)':
        'Names and folders ({0} tracks)',
    ' Het voorbeeld toont de eerste {0}.':
        ' The preview shows the first {0}.',
    '(wissen)':
        '(clear)',
    'toevoegen (+{0} kB)':
        'add (+{0} kB)',
    '7 december 2026':
        '7 December 2026',
    '10 december 2026':
        '10 December 2026',
    'tracknummer':
        'track number',
    'cd-nummer':
        'disc number',
    'album':
        'album',
    'artiest':
        'artist',
    'titel':
        'title',
    'Taal wisselen':
        'Change language',
    'Music Center moet opnieuw opstarten om de taal te wisselen. Nu opnieuw opstarten?':
        'Music Center has to restart to change the language. Restart now?',
    'Opnieuw opstarten':
        'Restart',
    'Opnieuw opstarten lukte niet. Sluit Music Center en start het zelf opnieuw: de taal is bewaard.':
        'Restarting did not work. Close Music Center and start it again yourself: the language has been saved.',
}
