# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. Zie LICENSE en NOTICE.txt.
"""Het Help-menu: 'About Music Center' en de volledige handleiding.

De handleiding staat per taal in de map talen\\manual_<taal> (bijvoorbeeld manual_en): elk hoofdstuk
is een eigen html-bestand, op volgorde van de bestandsnaam. De eerste regel van een bestand is
<!-- title: ... --> met de titel van het hoofdstuk. Bestaat er geen handleiding in de gekozen taal,
dan wordt de Engelse getoond. Een nieuwe functie krijgt een eigen hoofdstuk of een alinea in een
bestaand hoofdstuk, in elke taal.
"""

import html
import re

from taal import taal as _taal, talenmap, tr
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                               QPushButton, QSplitter, QTextBrowser, QVBoxLayout)

GEMAAKT_DOOR = "MysticFist"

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


DONATIE_ZIN = (
    "<p>" + tr("text_music_center_is_free_and") + "</p>")


def over_tekst(versie, datamap="", donatie=False):
    """De tekst van 'About Music Center' (html)."""
    rijen = [
        (tr("item_made_by"), html.escape(GEMAAKT_DOOR)),
        (tr("item_first_version"), html.escape(tr("date_first_version"))),
        (tr("item_this_version"), tr("item_of").format(html.escape(versie), html.escape(tr("date_this_version")))),
        (tr("item_built_with"), tr("item_python_3_pyside6_qt_sqlite")),
        (tr("item_online_services"), "MusicBrainz, Cover Art Archive, AcoustID (Chromaprint)"),
    ]
    if datamap:
        rijen.append((tr("item_data"), html.escape(str(datamap))))
    tabel = "".join(f"<tr><td><b>{naam}</b></td><td>{waarde}</td></tr>\n" for naam, waarde in rijen)
    licentie = tr("text_music_center_is_free_software")
    return (f"<h2>Music Center {html.escape(versie)}</h2>\n"
            f"<p>{tr("text_a_program_to_manage_clean")}</p>\n"
            f"<table>\n{tabel}</table>\n"
            f'<p style="font-size:9pt;">{licentie}</p>\n'
            f"{DONATIE_ZIN if donatie else ''}")


class OverVenster(QDialog):
    def __init__(self, versie, datamap="", ouder=None, open_handleiding=None, donatie_url=""):
        super().__init__(ouder)
        self.setWindowTitle(tr("title_about_music_center"))
        self.setMinimumWidth(520)
        opmaak = QVBoxLayout(self)
        tekst = QLabel(over_tekst(versie, datamap, bool(donatie_url)))
        tekst.setTextFormat(Qt.TextFormat.RichText)
        tekst.setWordWrap(True)
        tekst.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        opmaak.addWidget(tekst)
        rij = QHBoxLayout()
        if donatie_url:
            steun = QPushButton(tr("button_support_music_center"))
            steun.setAutoDefault(False)
            steun.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(donatie_url)))
            rij.addWidget(steun)
        rij.addStretch()
        if open_handleiding:
            knop = QPushButton(tr("button_manual"))
            knop.clicked.connect(lambda: (self.accept(), open_handleiding()))
            rij.addWidget(knop)
        sluit = QPushButton(tr("button_close"))
        sluit.setDefault(True)
        sluit.clicked.connect(self.accept)
        rij.addWidget(sluit)
        opmaak.addLayout(rij)


_TITEL = re.compile(r"^\s*<!--\s*title:\s*(.*?)\s*-->[ \t]*\r?\n?", re.S)


def kies_hoofdstukken():
    """De hoofdstukken (titel, html) in de gekozen taal; zonder handleiding in die taal Engels."""
    for code in (_taal(), "en"):
        lijst = []
        try:
            for pad in sorted((talenmap() / f"manual_{code}").glob("*.html")):
                tekst = pad.read_text(encoding="utf-8-sig")
                m = _TITEL.match(tekst)
                lijst.append((m.group(1) if m else pad.stem, tekst[m.end():] if m else tekst))
        except OSError:
            lijst = []
        if lijst:
            return lijst
    return [(tr("msg_manual_not_found"), "<p>" + html.escape(tr("msg_manual_not_found")) + "</p>")]


class HandleidingVenster(QDialog):
    """Links de hoofdstukken, rechts de tekst. Blijft open naast het programma."""

    def __init__(self, ouder=None):
        super().__init__(ouder)
        self.setWindowTitle(tr("title_music_center_manual"))
        self.resize(1050, 720)
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint)
        self.setModal(False)
        self.hoofdstukken = kies_hoofdstukken()

        opmaak = QVBoxLayout(self)
        zoekrij = QHBoxLayout()
        self.zoek = QLineEdit()
        self.zoek.setPlaceholderText(tr("placeholder_search_the_manual"))
        self.zoek.setClearButtonEnabled(True)
        zoekrij.addWidget(self.zoek, 1)
        self.volgende = QPushButton(tr("button_next_match"))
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
        sluit = QPushButton(tr("button_close"))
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
