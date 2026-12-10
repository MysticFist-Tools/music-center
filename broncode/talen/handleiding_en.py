# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. See LICENSE and NOTICE.txt.
"""The English manual. Same chapters as handleiding.py (Dutch), in the same order."""


def tip(tekst):
    return f'<table width="100%"><tr><td class="tip">💡 <b>Tip.</b> {tekst}</td></tr></table>'


def let_op(tekst):
    return f'<table width="100%"><tr><td class="let-op">⚠ <b>Note.</b> {tekst}</td></tr></table>'


HOOFDSTUKKEN = []


def hoofdstuk(titel):
    def maak(functie):
        HOOFDSTUKKEN.append((titel, functie))
        return functie
    return maak


@hoofdstuk("Welcome")
def _welkom():
    return f"""
<h1>Welcome to Music Center</h1>
<p>Music Center is a program to <b>manage</b> a large music collection: see and search everything in
one overview, play it, and make the data (artist, album, title, track number, cover ...) and the
names of files and folders tidy and consistent.</p>

<h2>What is it for?</h2>
<ul>
<li><b>Overview:</b> all your music in one list, quick searching and filtering by artist, album,
genre and year, viewing covers and playing tracks.</li>
<li><b>Cleaning up:</b> filling in and repairing missing or wrong data, making different spellings
of the same artist consistent, finding duplicate tracks.</li>
<li><b>Completing:</b> extracting covers from the files, looking up info and covers online, and
recognising tracks without usable data by their sound.</li>
<li><b>Organising:</b> writing the data into the files themselves, and renaming files and putting
them in folders according to a fixed layout, for example
<code>Artist\\Album\\CD 1\\01 - Title.mp3</code>.</li>
</ul>

<h2>The main rules</h2>
<ul>
<li><b>Nothing changes without a preview.</b> Before a change you see what is going to happen.
It only happens after you confirm.</li>
<li><b>Everything can be undone.</b> Every change goes into a log. With <b>Undo</b> you reverse the
last action.</li>
<li><b>Nothing is ever simply erased.</b> Deleted tracks and duplicates move to a separate folder
that you empty yourself whenever you want.</li>
<li><b>First the database, then the files.</b> Most actions first change only the Music Center
database (where you can check everything calmly). Your music files themselves are only changed by
<b>9. Write to files</b> and <b>10. Names and folders</b>.</li>
<li><b>Your originals stay your originals.</b> If you have a backup (for example on a NAS), Music
Center never touches it.</li>
</ul>
{tip("First read the chapter <b>Recommended order</b>. In five minutes it tells you what to do in "
     "which order.")}
"""


@hoofdstuk("Getting started")
def _aan_de_slag():
    return """
<h1>Getting started</h1>

<h2>Starting</h2>
<p>If you downloaded the version with Python included, double-click <b>MusicCenter.exe</b>. If you use the
loose files, double-click <b>Start Music Center.bat</b>. The first time, the required components
(PySide6 for the screen and sound, tinytag to read music data, mutagen to write it) are downloaded
automatically. That takes a few minutes and you only need it once. Python 3 must be installed on the
computer.</p>

<h2>Adding your music folder</h2>
<ol>
<li>Open the <b>📁 File</b> menu, click <b>➕ Add folder</b> and choose the folder where your music is. Subfolders count.</li>
<li>Music Center now reads all music files. You see the progress at the bottom in the status bar.
With 10,000 tracks the first time takes a while; meanwhile you can already search and play.
With <b>✋ Stop</b> you cancel the reading.</li>
<li>Done? At the bottom you see how many tracks there are and how long they last together.</li>
</ol>
<p>Supported file types: <b>mp3, flac, m4a, ogg, opus, wav, wma, aif and aiff</b>.</p>

<h2>Rescanning later</h2>
<p><b>📁 File → 🔄 Rescan</b> (F5) looks for new, changed and vanished files. Files that did not
change are skipped, so it is quick. Your own changes in the database are kept. If a folder or NAS
is temporarily unreachable, the tracks from that folder simply stay in the database.</p>

<h2>Removing a folder from the database</h2>
<p><b>📁 File → ➖ Remove folder</b> removes a folder from Music Center. <b>The files themselves stay
where they are.</b> The log of those tracks also disappears from the database.</p>
"""


@hoofdstuk("The main screen")
def _hoofdscherm():
    return """
<h1>The main screen</h1>

<h2>The toolbar at the top</h2>
<table border="1" cellspacing="0">
<tr><th align="left">Button</th><th align="left">What it does</th></tr>
<tr><td>📁 File</td><td>Manage your music folders: <b>➕ Add folder</b> (put a music folder in Music
Center and read it), <b>➖ Remove folder</b> (remove a folder from the database, the files
stay) and <b>🔄 Rescan</b> (F5; look for new, changed and vanished files).</td></tr>
<tr><td>🎵 Songs</td><td>Work with the selected tracks: <b>✏️ Edit</b> (F2; change data) and
<b>🗑 Delete</b> (set aside, see chapter Deleting).</td></tr>
<tr><td>🧰 Actions</td><td>All numbered actions 1 to 11, in sections.</td></tr>
<tr><td>↩ Undo</td><td>Reverse the last action.</td></tr>
<tr><td>✋ Stop</td><td>Only appears when something is running in the background (scanning or
recognising).</td></tr>
<tr><td>🌐 Language (right)</td><td>Choose the language of the program. Music Center restarts to apply it.</td></tr>
<tr><td>❓ Help (right)</td><td>This manual and About Music Center.</td></tr>
</table>

<h2>Searching and filtering</h2>
<p>Below the toolbar is a <b>search box</b>. Type part of a title, artist, album, genre, year or
folder name. Capitals and accents do not matter: <i>beyonce</i> also finds <i>Beyoncé</i>.</p>
<p>Next to it you choose a single <b>artist</b>, <b>album</b>, <b>genre</b> or <b>year</b> in
drop-down lists. If you choose an artist first, the album list only shows that artist's albums.
Different spellings of the same name (<i>AC/DC</i> and <i>ACDC</i>) count as one. With
<b>Clear</b> you reset all filters.</p>

<h2>The list</h2>
<p>Every row is a track, with the columns Title, Artist, Album, No., Year, Genre, Length and Type.
Click a column header to sort (click again = reverse). You can drag the column widths.</p>
<ul>
<li><b>Selecting:</b> click a row. With <b>Ctrl</b> you add rows, with <b>Shift</b> you select a
range, with <b>Ctrl+A</b> everything that is in the list.</li>
<li><b>Double-click</b> plays the track, then the rest of the list as you see it now.</li>
<li><b>Right-click</b> gives a menu with the handiest actions for your selection.</li>
</ul>

<h2>The panel on the right</h2>
<p>For the selected track you see the <b>cover</b> (Front tab and Back tab) and below it all the
<b>details</b>: the data, length, bitrate, sample rate, size and the full name of the file.
The cover is looked for in this order:</p>
<ol>
<li>a cover that you saved in Music Center itself (for example via online searching),</li>
<li>the image that is in the music file itself,</li>
<li>an image in the folder: <code>folder.jpg</code>, <code>cover.jpg</code>,
<code>front.jpg</code>, <code>voorkant.jpg</code> or <code>albumart.jpg</code> for the
front; <code>back.jpg</code>, <code>achterkant.jpg</code> or <code>backcover.jpg</code> for
the back (jpg, jpeg or png). If the tracks are in a folder <i>CD 1</i> or <i>Disc 2</i>, the
folder above it is also checked.</li>
</ol>
<p>The <b>Choose your own scan ...</b> button lets you choose an image (jpg or png) yourself for the
album of the selected track. First choose the Front or Back tab.</p>

<h2>The status bar</h2>
<p>At the bottom you see how many tracks are shown, the total playing time, and while working the
progress or a short message about what just happened.</p>
"""


@hoofdstuk("Playing music")
def _afspelen():
    return """
<h1>Playing music</h1>
<ul>
<li><b>Double-click</b> a track to start it. The rest of the list then plays on, in the order in
which you see the list (so sort or filter first as you like).</li>
<li>At the bottom are the buttons <b>Previous</b>, <b>Play/pause</b>, <b>Stop</b> and
<b>Next</b>, a time bar that you can click or drag to wind forward or back, and
a <b>volume knob</b> (🔊) that is remembered.</li>
<li>Above the buttons it says which track is playing.</li>
</ul>
<p>When you rename, move or write a file, Music Center lets go of it for a moment so that
the file is not "in use". You will not notice anything else.</p>
"""


@hoofdstuk("Editing and restoring")
def _bewerken():
    return """
<h1>Editing data</h1>

<h2>Edit (F2)</h2>
<p>Select one or more tracks and click <b>🎵 Songs → ✏️ Edit</b> (or press F2). You can change title, artist,
album artist, album, track number, disc number, year, genre, composer and comment.</p>
<ul>
<li><b>One track:</b> all fields are filled in; change what you want.</li>
<li><b>Several tracks:</b> fields that are the same for all tracks are filled in; where they
differ it says "different". If you leave such a box empty, it stays as it is. Title and
track number can only be changed per track.</li>
<li>Track number and disc number must be a number.</li>
</ul>

<h2>Where is it saved?</h2>
<p>A change is saved <b>in the Music Center database</b>, not straight into the
music file. That way you can work calmly and always go back. If you also want the change in the file
itself, use <b>9. Write to files</b>.</p>
<p>Fields you changed by hand are protected: the next time you scan, your
change stays, even if the file changed in the meantime.</p>

<h2>Restoring</h2>
<p>Right-click &gt; <b>Restore data from the file</b> erases your own changes to the
selected tracks and reads the data from the file again.</p>
"""


@hoofdstuk("Deleting")
def _verwijderen():
    return """
<h1>Deleting tracks</h1>
<p>Select tracks and click <b>🎵 Songs → 🗑 Delete</b> (or press <b>Delete</b> while the list is
active). You must have selected something first; deleting never happens on "everything".</p>
<p>The files are <b>not erased</b>. They move to the folder
<code>_Verwijderde nummers</code> in your music folder (the name is Dutch in all languages). With <b>Undo</b> you bring them back. They
are only really gone from your disk when you empty that folder yourself.</p>
@@
""".replace("@@", let_op("On some drives there is no recycle bin. That is why Music Center "
                  "first puts everything in a folder of its own instead of erasing it straight away."))


@hoofdstuk("How the actions work")
def _hoe_acties():
    return """
<h1>How the actions work</h1>
<p>The <b>🧰 Actions</b> menu has eleven numbered actions in four sections:</p>
<table border="1" cellspacing="0">
<tr><th align="left">Section</th><th align="left">Actions</th></tr>
<tr><td><b>Clean up</b></td><td>1 Check albums · 2 Faulty info · 3 Spellings · 4 Duplicate tracks</td></tr>
<tr><td><b>Complete</b></td><td>5 Extract covers from the files · 6 Look up info and covers online ·
7 Recognise tracks by sound · 8 Check recognised tracks</td></tr>
<tr><td><b>To your files</b></td><td>9 Write to files · 10 Names and folders</td></tr>
<tr><td><b>Settings</b></td><td>11 Set AcoustID key</td></tr>
</table>

<h2>Which tracks does an action work on?</h2>
<ul>
<li><b>Two or more tracks selected:</b> the action works only on those tracks.</li>
<li><b>Nothing or one track selected:</b> the action works on the <b>whole list</b> (so on what
is still visible through your search box and filters). At the top of the action's window it says
what it works on, for example "all 10013 tracks" or "37 selected tracks".</li>
<li><b>Right-click:</b> there an action always does only what you selected. If nothing is
selected, you get a message.</li>
</ul>
@@

<h2>The preview</h2>
<p>Almost every action first shows a window with a <b>preview</b>. There you tick what you want to
carry out, and only with the button at the bottom (Change, Write, Rename ...) does it really
happen. With <b>Cancel</b> nothing changes.</p>

<h2>One step back</h2>
<p>Everything you do with an action together forms <b>one step</b>. <b>↩ Undo</b> reverses the
last step completely, and first says what will be reversed.</p>

<h2>When something is running in the background</h2>
<p>While scanning and recognising, the buttons that change anything are disabled. Searching,
filtering and playing keep working. With <b>✋ Stop</b> you cancel; whatever was already done stays
saved.</p>
""".replace("@@", tip("Want to try an action on a few tracks? Select two or three. "
                "That way you see how it works before you let it loose on everything."))


@hoofdstuk("1. Check albums")
def _stap1():
    return """
<h1>1. Check and complete albums</h1>
<p><b>What for:</b> an album is looked at as a whole, and what is missing or wrong is
filled in: disc number, track number, title, artist, album name, album artist. This is done from the
other tracks of the album and from file and folder names.</p>

<h2>What does it do exactly?</h2>
<ul>
<li>A track without a track number gets the number from its file name
(<code>07 - Title.mp3</code>).</li>
<li>If the title contains <code>Artist - Title</code> or <code>01 Title</code>, artist,
number and title are separated. So the track number is never left in the title.</li>
<li>Two CDs in one box become one album with disc 1 and disc 2. A (Disc 2) in the album name
is recognised.</li>
<li>An album with many different artists (no main act) gets the album artist
<b>Various Artists</b>. Soundtracks and compilations are recognised. An album artist
that consists of nothing but symbols (like <code>+/-</code>) does not count and is replaced.</li>
<li>The album is made consistent: the same album name and album artist on all tracks.</li>
</ul>

<h2>The window</h2>
<p>Every album is a row that you can expand. <b>Yellow</b> changes (hover over it for the
old value). Double-click a cell to correct it yourself, or right-click to give a
value to the whole album. <b>Tick the albums</b> you want to change.</p>
<ul>
<li><b>⚠ on an album</b> means: please check this one (for example the same
track number twice, or the file name contradicts the tags).</li>
<li>The <b>Tick those shown without ⚠</b> button: all the safe albums in one go.</li>
<li>Tick box at the bottom: <b>Then write straight into the files themselves</b> (you first get
a preview, see 9).</li>
</ul>
@@
<h2>What to expect?</h2>
<p>This is the biggest clean-up step. If your data is already mostly right, the list is short.
If it is bad, the list is long: do not let that put you off, look at it in parts.
After applying, the same suggestions do not come back.</p>
""".replace("@@", tip("Start with this step. Many other actions work better when the albums are in order "
                "first."))


@hoofdstuk("2. Faulty info")
def _stap2():
    return """
<h1>2. Find faulty info</h1>
<p><b>What for:</b> finding and repairing small, obvious mistakes in the data.</p>
<table border="1" cellspacing="0">
<tr><th align="left">Kind</th><th align="left">Example</th></tr>
<tr><td>Wrong year</td><td>a year that is not a valid year (a date, a typo) is repaired where that is obvious</td></tr>
<tr><td>Strange characters</td><td><code>&amp;amp;</code>, underscores and double spaces in titles and albums</td></tr>
<tr><td>Number before the title</td><td>"01 Title" becomes "Title" with track number 1</td></tr>
<tr><td>Artist is in the title</td><td>no artist filled in and title "Artist - Title"</td></tr>
</table>
<h2>The window</h2>
<p>Every line is one suggestion, with "Now" and "Becomes". <b>Ticked</b> = fairly sure. Better check
the rest. You can filter by kind. Only the fields under "Becomes" change; everything else
stays as it was.</p>
"""


@hoofdstuk("3. Spellings")
def _stap3():
    return """
<h1>3. Make spellings consistent</h1>
<p><b>What for:</b> the same artist, album or genre is sometimes written in different
ways: <i>adele</i> and <i>Adele</i>, <i>AC-DC</i>, <i>AC/DC</i> and <i>ACDC</i>. That gives double
entries in your list and in your folders. This step picks one spelling per name.</p>
<h2>The window</h2>
<ul>
<li>At the top you choose the <b>field</b>: Artist, Album artist, Album, Genre or Composer. Behind it
it says how many names differ.</li>
<li>On the left is what it is now (with how many tracks), on the right <b>what it becomes</b>. Double-click
"Becomes" to type the correct name yourself.</li>
<li>Find a name with the search box. With the tick box you also show names without differences.</li>
<li>Tick what you want to carry out, or use "Tick everything in here".</li>
</ul>
<p>For artists and album artists, <b>Various, VA, V.A. and Diverse artiesten</b> always become
<b>Various Artists</b>. Capitals, accents and punctuation do not count when comparing.</p>
@@
""".replace("@@", tip("Do this step for Artist and for Album artist. That way all tracks of "
                "an artist end up in one folder later."))


@hoofdstuk("4. Duplicate tracks")
def _stap4():
    return """
<h1>4. Find duplicate tracks</h1>
<p><b>What for:</b> the same track is sometimes in your collection twice or more.</p>
<h2>How is it searched?</h2>
<ul>
<li><b>Exactly the same file:</b> files of the same size are compared by content.</li>
<li><b>Same album:</b> the same track on the same album, for example in mp3 and in flac.</li>
<li><b>Same track, other or no album:</b> for example on a compilation CD. Those are
<b>never</b> ticked automatically, because you may want to keep both.</li>
</ul>
<h2>The window</h2>
<p>Per group you see the files, with a reason. <b>Ticked ones go away.</b> Music Center suggests
keeping the best file: lossless (flac, wav) beats mp3, a higher bitrate beats
a lower one, and a file with complete data beats one with empty fields. <b>Double-click to
listen</b> and decide for yourself.</p>
<p>Nothing is erased: the files move to the folder <code>_Verwijderde dubbels</code> in
your music folder (the name is Dutch in all languages). With Undo they are straight back.</p>
"""


@hoofdstuk("5. Covers from files")
def _stap5():
    return """
<h1>5. Extract covers from the files</h1>
<p><b>What for:</b> many music files have an image (the cover) <i>inside</i> the file.
With thousands of tracks that makes the files needlessly large, and not every program uses that
image. This action takes the image out of the files and saves it as an ordinary
image file next to the music.</p>
<h2>What exactly happens?</h2>
<ol>
<li>Music Center checks which files contain an image.</li>
<li>You get a summary: how many files, how many MB, and what is saved first.</li>
<li><b>First the image is secured</b>: as <code>folder.jpg</code> (front) or
<code>back.jpg</code> (back) in the album folder, or, if other music is in that folder too, in Music
Center itself. Only then is it taken out of the file.</li>
</ol>
<p>With <b>Undo</b> the images go back into the files.</p>
@@
""".replace("@@", let_op("A cover that is already in the folder stays. Music Center does not overwrite it "
                  "with a different one."))


@hoofdstuk("6. Info and covers online")
def _stap6():
    return """
<h1>6. Look up info and covers online</h1>
<p><b>What for:</b> looking up missing data and covers at <b>MusicBrainz</b> (a large,
free music database) and the <b>Cover Art Archive</b> (the matching covers).</p>

<h2>How does it work?</h2>
<p>Music Center searches per <b>album</b> (artist and album name), shows the releases it found and
puts your tracks next to the tracks of that release. Only artist and album names and your
contact address go online. The first time, Music Center asks once for an e-mail address or
website: MusicBrainz requires that with every request, so that they can reach you if something
goes wrong.</p>

<h2>The window, album by album</h2>
<ul>
<li>On the left a list of releases found (year, country, medium, number of tracks). On the right your
tracks next to those of the release. <b>Yellow will be changed.</b> Tracks that are not recognised
stay as they are.</li>
<li>You can type a different search term yourself if the first one is not good.</li>
<li>By default only <b>empty fields</b> are filled in (and capital letters in titles). Tick that
existing data may be replaced if you want that (also genre and year).</li>
<li>You can tick or untick the front and back of the cover. They arrive as <code>folder.jpg</code>
and <code>back.jpg</code> in the album folder. If other music is in there too, that only happens at
<b>10. Names and folders</b>.</li>
<li>A tick box to write straight into the files themselves afterwards.</li>
</ul>

<h2>Titles like "Track 1" or "CD1": I am sure</h2>
<p>Normally Music Center puts your tracks next to those of the release <b>by title</b>. If the title is
only "Track 1", "Track 2" or "CD1", there is nothing to compare and nothing is taken over.
If you are sure that the chosen release is the right album (you typed the album name at the top yourself and
they are the right tracks), tick <b>I am sure this is the right album</b>:</p>
<ul>
<li>Your tracks are matched by <b>disc number and track number</b>: track 3 of disc 1 gets the title
and artist of track 3 of disc 1 on the release.</li>
<li>The cover is ticked straight away, even if you already had a different cover.</li>
<li>Titles like "Track 1" or "CD1", and fields that say nothing ("artist" as artist, "+/-" as
album artist), count as <b>empty</b> and are therefore also filled in if you only let empty fields
be completed.</li>
<li>First look at the yellow overview: it shows what changes. The choice applies to one
album and is off again at the next album.</li>
</ul>
<p>Music Center never guesses: if a track has no track number, or it does not know which disc of a
release with several discs it is, it is not matched.</p>

<h2>Everything automatic</h2>
<p>For many albums at once there is the <b>Everything automatic</b> button. It takes a release over
only if it is sure enough:</p>
<ul>
<li>the album name matches (a series name at the front such as "Radio 538: ..." is allowed),</li>
<li>at least 90% of your tracks match on title, track number and artist (a different
spelling of the artist is allowed),</li>
<li>a cover that is already in the folder or that you chose yourself stays.</li>
</ul>
<p>What deviates only gets the album data (so that the album stays together) and goes on a
short list: <code>data\\na_te_kijken.txt</code>. Why an album did not work is in
<code>data\\music_center.log</code>. If you only have a few songs of a CD (less than 40% and
fewer than 10), it is skipped, unless you tick <b>also single songs</b>. Big
albums go first. If the service is too busy, the program waits by itself. What has been looked at
before is skipped next time.</p>
<p>The whole series forms one step: with <b>Undo</b> you reverse it in one go.</p>
@@
""".replace("@@", tip("Via the right mouse button you look up a single album. With one selected track the "
                "whole album comes along."))


@hoofdstuk("7. Recognise tracks")
def _stap7():
    return """
<h1>7. Recognise tracks by sound</h1>
<p><b>What for:</b> some tracks have no usable data: no artist, no title
("Track 05", "CD1"), or they are in <code>---ONBEKEND---</code>. File names give nothing to go on there. This
action <b>listens</b> to the track, just like the Shazam app, and finds out what it is.</p>

<h2>How does it work?</h2>
<ol>
<li>A <b>fingerprint</b> is made of the track: a short code that describes the sound
(with the small program <b>fpcalc</b>).</li>
<li>That code is looked up at <b>AcoustID</b>, a free service linked to
MusicBrainz. The answer is artist, title and often an album.</li>
<li>The result goes into a list to check (action 8). Nothing changes in your tracks
until you approve it.</li>
</ol>
<p>Only the fingerprint goes online, <b>not</b> a file name or tags.</p>

<h2>Which tracks are tried?</h2>
<p>Only tracks where something important is missing: no artist, no real title, or a place
in <code>---ONBEKEND---</code>. Tracks that are complete are skipped. What has already been tried
is not done again. If there was an earlier round in which nothing was found, Music
Center asks whether those may be tried again.</p>

<h2>One-time setup</h2>
<ul>
<li><b>fpcalc:</b> the first time, Music Center asks whether it may download this free little program
(about 1.5 MB, from the official Chromaprint page on GitHub). It is
checked before it is used and goes into the <code>hulp</code> folder.</li>
<li><b>API key:</b> a key from AcoustID is included, so you do not have to do anything.
If you prefer your own key, see <b>11. Set AcoustID key</b>.</li>
</ul>

<h2>In the background</h2>
<p>Recognising runs in the background. Meanwhile you can search and listen, but not change
anything. The progress is in the status bar. With <b>✋ Stop</b> you stop; next time
it continues where it left off. Count on about a second or two per track: for
400 tracks that is about ten minutes.</p>

<h2>What to expect?</h2>
<p>AcoustID mainly knows commercial releases. Remixes, DJ mixes and your own recordings are recognised
less often. What yields nothing gets the status "nothing found". A file that cannot be read
counts as "unreadable".</p>
<h3>Copy-protected files</h3>
<p>Old <code>.wma</code> files that were ripped from CDs in the days of Windows Media Player 9 and 10 (around 2005)
are often <b>copy-protected (DRM)</b>. Nobody can read the sound of such a
file without the licence, so Music Center cannot either. They are reported as
"copy-protected", not tried again and do not go to AcoustID.</p>
<p>You can still organise them: look the album up with <b>6. Look up info and covers online</b> and tick
<b>I am sure</b>, then titles and artists come in by track number. Leave the tick box
<i>After closing, also write into the files themselves</i> off for such files. Music Center
does not break the protection: the proper solution is to rip the CD again without
copy protection.</p>
"""


@hoofdstuk("8. Check recognised tracks")
def _stap8():
    return """
<h1>8. Check recognised tracks</h1>
<p><b>What for:</b> here you decide what happens with the results of action 7.</p>
<p>Every line is a suggestion with <b>Now</b> and <b>Becomes</b>. The kind gives the certainty, for example
"Recognised (97%)".</p>
<ul>
<li><b>Ticked</b> = certainty of 90% or more.</li>
<li>Between 70% and 90% a suggestion is there too, but <b>not ticked</b>: listen to it
first (double-click in the main list) and then tick it yourself. Below 70% nothing is suggested.</li>
<li><b>Only empty fields are filled in.</b> An artist or title that is already there is not
overwritten. "Unknown Artist", "Artiste inconnu" and the field name itself also count as "empty"
(some programs leave <i>artist</i> as the artist and <i>title</i> as the album, or
<i>Track 04</i> as the title).</li>
<li><b>Album for recognised track</b> is always a guess (a track is often on several
albums) and is therefore always off. Only tick it if you are sure.</li>
</ul>
<p>After applying you can reverse everything with <b>Undo</b>. Afterwards it is best to go through
1 (Check albums) and 10 (Names and folders) again, so that the recognised tracks end up neatly in their
folder.</p>
"""


@hoofdstuk("9. Write to files")
def _stap9():
    return """
<h1>9. Write to files</h1>
<p><b>What for:</b> everything you changed in Music Center so far is only in the
database. With this action you also put it <b>in the music files themselves</b> (the "tags"), so that other
programs and players see it too: your phone, your car, your NAS.</p>

<h2>The preview</h2>
<p>Per file you see which field changes: <b>Now in the file</b> next to <b>Becomes</b>. Only what
differs is written. Below the preview it says how many files get new data.</p>
<ul>
<li>The tick box <b>Also put the front cover in the files themselves</b> (off by default) puts the cover in
the files, only where there is no image yet. The reverse of action 5.</li>
</ul>
<p>All file types are written in their own way (ID3 for mp3, Vorbis for flac and
ogg, MP4 for m4a, and so on). Everything is logged: with <b>Undo</b> the old
data is back in the files.</p>
@@
""".replace("@@", let_op("This changes your real files. Try it on a few tracks first (select "
                  "two or three), and do not let the preview go by unseen."))


@hoofdstuk("10. Names and folders")
def _stap10():
    return """
<h1>10. Names and folders</h1>
<p><b>What for:</b> renaming files and putting them in folders according to a fixed layout. That way
everything on your disk is clear, for example:</p>
<p><code>Music\\ABBA\\Arrival\\01 - When I Kissed The Teacher.mp3</code><br>
<code>Music\\Queen\\Greatest Hits\\CD 2\\05 - Under Pressure.mp3</code></p>

<h2>The default layout</h2>
<ul>
<li><b>Folder:</b> <code>{albumartist}/{album}/{cd}</code> — so Artist\\Album, and an extra folder
<b>CD 1</b>, <b>CD 2</b> ... only for albums with more than one CD.</li>
<li><b>File:</b> <code>{track} - {title}</code>, for example <code>07 - Title.mp3</code>. A
track without a track number is simply called <code>Title.mp3</code>.</li>
<li><b>Without artist or album:</b> the track goes into a folder <code>---ONBEKEND---</code>.</li>
</ul>

<h2>The window</h2>
<ul>
<li><b>Rename files</b> and <b>Arrange in folders</b> can be switched on or off separately.</li>
<li>Choose a pattern from the list or <b>type one yourself</b>. The data goes between { }, the rest
stays literally. With / you make a subfolder. With the <b>Insert:</b> buttons you put a
field at the cursor. Available: title, artist, albumartist, album, year, genre,
track, disc, cd and composer (the Dutch names titel, artiest, albumartiest, jaar, nummer, schijf and componist
work too).</li>
<li><b>New folders go in:</b> your music folder, or a folder inside it (also a new one, for example
<code>Music\\Sorted</code>).</li>
<li>The tick box about <b>'Onbekend'</b> is only needed if your pattern contains a field such as
{year} or {genre} that is sometimes missing. Otherwise such a track is skipped.</li>
<li>The table shows <b>Now</b>, <b>Becomes</b> and a <b>Status</b> per track. So you see everything
beforehand.</li>
</ul>

<h2>When is a track skipped?</h2>
<p>A track that cannot be moved safely simply stays where it is, with a reason in the
status column:</p>
<ul>
<li><i>skipped, disc number unknown</i>: the album has several discs but this track has no
disc number. Give it a disc number with Edit.</li>
<li><i>skipped, first 'Check albums'</i>: a piece of data is only in the old file name. It is not
lost: apply action 1 first.</li>
<li><i>skipped, missing: ...</i>, <i>empty name</i>, <i>path too long</i> (Windows allows at most 255
characters) and <i>file not found</i>.</li>
<li><i>already fine</i>: it is already the way it should be.</li>
</ul>
<p>Characters that Windows does not allow in a name (such as <code>? : * " &lt; &gt; |</code>) become a
dash, and if a name already exists, (2) is added. The data is put into the files first; whatever is only in the old
name is not thrown away.</p>

<h2>What to expect?</h2>
<p>With a large collection this can take a few minutes. Folders that are left empty are
cleaned up (never your music folder itself). With <b>Undo</b> everything goes back to where it was.</p>
@@
""".replace("@@", let_op("This moves your real files. Try it on a copy of a few "
                  "albums first and look at the preview."))


@hoofdstuk("11. AcoustID key")
def _stap11():
    return """
<h1>11. Set AcoustID key</h1>
<p>For action 7 (recognising tracks) Music Center uses a <b>key</b> from AcoustID, the
<b>Application key</b>. That is a short string of letters and digits that belongs to <i>a program</i>.
<b>One is included</b>, so normally you do not need to do anything here.</p>
<p>You need your own key if the included one no longer works (you then get "invalid API key"
or "AcoustID rejects your API key"), for example because it was blocked due to heavy use.
Your own key always takes priority over the included one. Requesting it is free and takes about
two minutes.</p>
<h2>How to get your own key</h2>
<ol>
<li>Choose <b>Actions &gt; 11. Set AcoustID key</b>. A window with this explanation opens.
Click <b>Open the AcoustID website</b> in it. (Or go yourself to
<code>acoustid.org/new-application</code>, without a full stop at the end.)</li>
<li>Sign in. AcoustID has <i>no separate password</i>: choose <b>Continue with Google</b>, or
enter your e-mail address and click the link in the mail you receive. <b>Continue with MusicBrainz</b>
also works, if you already have an account there.</li>
<li>You arrive at a form to <b>register your application</b>. Enter a name (for example
"Music Center") and a version (for example "1.0") and confirm.</li>
<li>You now see your <b>Application key</b>. Copy it, go back to Music Center and paste
it in the box.</li>
</ol>
@@
<p>You can always change or delete the key (leave the box empty and OK). It is stored on your computer in
<code>data\\instellingen.ini</code>.</p>
<h2>The included key</h2>
<p>That is the first line of the text file <code>hulp\\acoustid_sleutel.txt</code>. Whoever has not yet
entered their own key uses that one. It is an <b>Application key</b>, never the
personal key of an account.</p>
""".replace("@@", let_op("On the \"Your account\" page of AcoustID there is also a key (\"API key\"). "
                         "That is a <b>different</b> key and it does not work in Music Center: you then get "
                         "\"invalid API key\". You need the <b>Application key</b>."))


@hoofdstuk("Right mouse button")
def _rechtermuis():
    return """
<h1>The right-click menu</h1>
<p>Right-click a track for the actions you need most. They work only on what you have
selected.</p>
<table border="1" cellspacing="0">
<tr><th align="left">Option</th><th align="left">What it does</th></tr>
<tr><td>▶ Play</td><td>Plays this track and then the rest of the list.</td></tr>
<tr><td>✏️ Edit</td><td>Change data.</td></tr>
<tr><td>↩ Restore data from the file</td><td>Erase your own changes.</td></tr>
<tr><td>💾 Write to files</td><td>Action 9 for the selection.</td></tr>
<tr><td>🗂 Names and folders</td><td>Action 10 for the selection.</td></tr>
<tr><td>🖼 Extract covers from the files</td><td>Action 5 for the selection.</td></tr>
<tr><td>🌐 Look up info and covers online</td><td>Action 6 for the selection.</td></tr>
<tr><td>🎧 Recognise by sound (AcoustID)</td><td>Action 7 for the selection.</td></tr>
<tr><td>🗑 Delete (Delete)</td><td>Set tracks aside.</td></tr>
<tr><td>📂 Open folder</td><td>Shows the file in Explorer.</td></tr>
</table>
"""


@hoofdstuk("Undo and the log")
def _ongedaan():
    return """
<h1>Undo and the log</h1>
<p>Everything Music Center does to your data or files is written down in the
<b>log</b> (in the database): what changed, what it was, and when. That is why almost
everything can be reversed.</p>
<h2>Undo</h2>
<p>Click <b>↩ Undo</b>. Music Center first tells you what the last action was and
when it happened (for example "37 file(s) renamed or moved") and asks for confirmation.
Then everything of that one action is reversed: database, tagged files, moved
files, covers.</p>
<ul>
<li>An action that consists of many pieces (such as <i>Everything automatic</i> in online searching)
counts as one step.</li>
<li>You can undo several times in a row: each time the previous action.</li>
<li>Files that you moved or erased yourself in the meantime cannot be restored.
That is then reported in the message afterwards.</li>
</ul>
<h2>Is there anything that cannot be undone?</h2>
<p>A folder or file that you erase <b>yourself</b> outside Music Center (for example by emptying the folder
<code>_Verwijderde nummers</code>) can no longer be restored. Make sure first
that you no longer need it.</p>
"""


@hoofdstuk("The folder structure")
def _structuur():
    return """
<h1>The folder structure</h1>
<p>Music Center assumes the layout <b>ARTIST \\ ALBUM \\ CD n \\ No - Title</b>:</p>
<pre>
Music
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
 │       └─ Title without artist or album.mp3
 ├─ _Verwijderde dubbels
 └─ _Verwijderde nummers
</pre>
<ul>
<li>The folder <b>CD n</b> only exists for albums with more than one CD.</li>
<li>If there is no track number, the file is simply called <code>Title.mp3</code>.</li>
<li>Albums with many different artists are under <b>Various Artists</b>. Searching by
artist keeps working in Music Center, because the artist of every track is kept.</li>
<li>Unknown artist or unknown album: <b>---ONBEKEND---</b>.</li>
<li><code>_Verwijderde dubbels</code> and <code>_Verwijderde nummers</code> (Dutch for "deleted duplicates" and
"deleted tracks"): this is where what you set aside moves to. Music Center does not count those
folders in your collection.</li>
</ul>
<p>You can change the layout yourself in action 10. The default is recommended because many
programs (and your NAS) cope well with it.</p>
"""


@hoofdstuk("Recommended order")
def _volgorde():
    return """
<h1>Recommended order</h1>
<p>You do not have to do everything, and you may repeat steps. But in this order it works most
smoothly, because every step needs the previous one or benefits from it.</p>

<h2>Preparation</h2>
<ol>
<li><b>Make a backup</b> of your music (or be sure you have one on a NAS) and
of the Music Center folder <code>data</code>.</li>
<li>Add your music folder and wait until reading is done.</li>
</ol>

<h2>Cleaning up the database (nothing changes in your files yet)</h2>
<ol>
<li><b>1. Check albums</b>: the basis. First find the albums with a ⚠ and look at them.</li>
<li><b>3. Spellings</b>: first for Artist, then Album artist, then Album and Genre.</li>
<li><b>2. Faulty info</b>: the small mistakes that remain.</li>
<li><b>4. Duplicate tracks</b>: now that the data is in order, duplicates are recognised better.</li>
</ol>

<h2>Completing the database</h2>
<ol start="5">
<li><b>6. Info and covers online</b>: missing data and covers, album by album or automatically.</li>
<li><b>7 and 8. Recognise by sound</b>: for whatever is still without data.</li>
<li>Afterwards do 1 and 3 again for whatever has been added.</li>
</ol>

<h2>To your files</h2>
<ol start="8">
<li><b>9. Write to files</b>: the data into the files themselves.</li>
<li><b>10. Names and folders</b>: rename and organise the files. Try this first on a
copy of a few albums.</li>
<li>Afterwards check with a new <b>Rescan (F5)</b> that everything is right.</li>
</ol>

<h2>Later, with new music</h2>
<p>Add the new music (or Rescan) and do 1, 3, 6, 9 and 10 again. With a
selection of two or more tracks you work only on the new tracks.</p>
@@
""".replace("@@", tip("Every step asks for confirmation first and can be undone. So feel free to step out "
                "of the order for a moment if you want to try something."))


@hoofdstuk("What goes online?")
def _privacy():
    return """
<h1>What goes online?</h1>
<p>Music Center works entirely on your own computer. Only the actions below connect to
the internet. The rest (searching, playing, editing, writing, renaming)
happens locally.</p>
<table border="1" cellspacing="0">
<tr><th align="left">Action</th><th align="left">Service</th><th align="left">What is sent</th></tr>
<tr><td>6. Info and covers online</td><td>MusicBrainz, Cover Art Archive</td>
<td>artist and album names and your contact address (required by MusicBrainz)</td></tr>
<tr><td>7. Recognise by sound</td><td>AcoustID</td>
<td>the fingerprint of the sound and your API key; no file name, no tags</td></tr>
<tr><td>One time with 7</td><td>GitHub (Chromaprint)</td>
<td>nothing: only downloading the program fpcalc</td></tr>
<tr><td>At start-up (at most once a day)</td><td>GitHub</td>
<td>nothing of yours: only the question what the newest version is. As with any web page,
GitHub sees your IP address and that you use Music Center.</td></tr>
</table>
<p>That check for a new version only shows a notice and installs nothing. You switch it
off via <b>Help &gt; Check automatically</b>. With <b>Help &gt; Check for a new version
now</b> you can ask for it yourself.</p>
<p>Your music files themselves are never uploaded.</p>
<p>The <b>Support Music Center</b> button (if there is one) only opens a web page in your browser, and
only when you click it. Music Center sends nothing along.</p>
"""


@hoofdstuk("Where is what?")
def _bestanden():
    return """
<h1>Where is what?</h1>
<p>Everything of Music Center is in its own folder (where <b>MusicCenter.exe</b> or
<b>Start Music Center.bat</b> is):</p>
<table border="1" cellspacing="0">
<tr><th align="left">File or folder</th><th align="left">What it is</th></tr>
<tr><td><code>data\\muziek.db</code></td><td>The database: your tracks, your changes, the
log. <b>This is the most important one.</b></td></tr>
<tr><td><code>data\\hoezen</code></td><td>Covers saved in Music Center itself.</td></tr>
<tr><td><code>data\\instellingen.ini</code></td><td>Settings (window size, volume, patterns, language,
contact address, AcoustID key, check for new versions).</td></tr>
<tr><td><code>data\\music_center.log</code></td><td>Warnings and errors, handy when there are problems.</td></tr>
<tr><td><code>data\\na_te_kijken.txt</code></td><td>Tracks that deviated during online searching.</td></tr>
<tr><td><code>hulp</code></td><td>Helper programs (fpcalc), the included
<code>acoustid_sleutel.txt</code> and optionally <code>donatie.txt</code> (the link for a
voluntary gift; without a link there is no button).</td></tr>
<tr><td><code>broncode</code></td><td>The program code (Python files). Not needed to use it.</td></tr>
<tr><td><code>.venv</code></td><td>The own Python environment. Do not touch.</td></tr>
<tr><td><code>LEESMIJ.txt</code></td><td>Short explanation with the main points.</td></tr>
</table>
<h2>Making a backup</h2>
<p>Copy the folder <b>data</b>. That is all you need to be able to carry on (and to be able to
undo). Do not throw that folder away, otherwise you can no longer reverse anything.</p>
<h2>Moving to another computer</h2>
<p>Copy the whole Music Center folder, and leave the music folder in the same place (same
drive letter or network path). If the path of the music changes, add the folder again.</p>
"""


@hoofdstuk("Troubleshooting")
def _problemen():
    return """
<h1>Troubleshooting</h1>

<h3>The buttons are grey.</h3>
<p>Something is running in the background (scanning or recognising). Wait until it is done or click
<b>✋ Stop</b>.</p>

<h3>"Please select one or more tracks first."</h3>
<p>You chose an action via the right mouse button, or Delete, without a selection. Select
tracks (Ctrl+A selects everything in the list).</p>

<h3>A track is skipped in "Names and folders".</h3>
<p>Look at the reason in the status column (see 10. Names and folders). Usually: the disc number is missing
for an album with several discs, or a piece of data is only in the file name.</p>

<h3>My changes are not in other programs.</h3>
<p>Editing saves in the database. Use <b>9. Write to files</b> to put them in the
files too.</p>

<h3>A folder or NAS is not reachable.</h3>
<p>The tracks stay in the database. As soon as the drive is back, click Rescan.</p>

<h3>Recognising gives "AcoustID rejects your API key".</h3>
<p>If you entered a key yourself, you probably pasted the wrong one. On AcoustID's
<i>Your account</i> page there is also a key (<i>API key</i>), but that is your
<b>personal</b> key and it does not work in Music Center. You need the <b>Application key</b>,
which you request at <code>acoustid.org/new-application</code>. Check it via
11. Set AcoustID key (without spaces).</p>
<p>If you use the included key and this message appears, it has probably been blocked.
Then request your own key (chapter 11); it always takes priority.</p>

<h3>Recognising: "copy-protected" with old .wma files.</h3>
<p>Those are encrypted (DRM) and cannot be recognised. See chapter 7. Look the album up with 6
and tick "I am sure".</p>

<h3>Recognising: "no connection" or "failed five times in a row".</h3>
<p>Check your internet connection and try again later. What was already done stays saved.</p>

<h3>Downloading fpcalc failed.</h3>
<p>You can also get <code>fpcalc.exe</code> yourself: <code>github.com/acoustid/chromaprint/releases</code>,
the zip file for windows-x86_64. Put <code>fpcalc.exe</code> in the <code>hulp</code> folder.</p>

<h3>I want to reverse something I did a long time ago.</h3>
<p>Undo reverses the last action each time. You can repeat that until you are there.</p>

<h3>Something went wrong with an error message.</h3>
<p>Details are in <code>data\\music_center.log</code>. Keep that file if you look for help.</p>
"""


@hoofdstuk("Shortcuts")
def _toetsen():
    return """
<h1>Shortcuts</h1>
<table border="1" cellspacing="0">
<tr><th align="left">Key</th><th align="left">Does</th></tr>
<tr><td>F1</td><td>This manual</td></tr>
<tr><td>F2</td><td>Edit</td></tr>
<tr><td>F5</td><td>Rescan</td></tr>
<tr><td>Delete</td><td>Set the selected tracks aside (in the list)</td></tr>
<tr><td>Ctrl+A</td><td>Select everything in the list</td></tr>
<tr><td>Double-click</td><td>Play</td></tr>
</table>
"""


@hoofdstuk("Glossary")
def _woorden():
    return """
<h1>Glossary</h1>
<table border="1" cellspacing="0">
<tr><th align="left">Word</th><th align="left">Meaning</th></tr>
<tr><td><b>Tags</b></td><td>The data that is inside a music file itself: title, artist,
album, track, year, genre ...</td></tr>
<tr><td><b>Database</b></td><td>Music Center's own overview of your music (<code>muziek.db</code>).
Changes go in there first, before they go into the files.</td></tr>
<tr><td><b>Artist</b></td><td>Who sings this track.</td></tr>
<tr><td><b>Album artist</b></td><td>Who released the album. On a compilation that is
<i>Various Artists</i> while every track has its own artist. On an ordinary album it is the same
as the artist.</td></tr>
<tr><td><b>Disc / CD</b></td><td>The disc number for albums with several CDs.</td></tr>
<tr><td><b>Various Artists</b></td><td>Album artist for compilations.</td></tr>
<tr><td><b>---ONBEKEND---</b></td><td>(Dutch for "unknown") Folder for tracks without artist or album.</td></tr>
<tr><td><b>Suggestion / preview</b></td><td>What Music Center wants to do, before you approve it.</td></tr>
<tr><td><b>Log</b></td><td>The overview of everything that changed, which Undo works from.</td></tr>
<tr><td><b>MusicBrainz</b></td><td>A large free music database on the internet.</td></tr>
<tr><td><b>Cover Art Archive</b></td><td>The matching collection of album covers.</td></tr>
<tr><td><b>AcoustID / fingerprint</b></td><td>A short code that describes a sound; with it
a track can be recognised, even without tags.</td></tr>
<tr><td><b>fpcalc</b></td><td>The small program that makes the fingerprint (part of
Chromaprint).</td></tr>
<tr><td><b>Lossless</b></td><td>Formats like flac and wav, without loss of quality; mp3 and
others lose a little quality through compression.</td></tr>
</table>
"""
