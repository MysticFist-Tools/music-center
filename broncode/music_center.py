# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. Zie LICENSE en NOTICE.txt.
"""Music Center: het scherm. Starten doe je met 'Start Music Center.bat'."""

import json
import logging
import os
import re
import subprocess
import sys
import threading
import time
from datetime import date
from pathlib import Path

from PySide6.QtCore import (QAbstractTableModel, QItemSelection, QItemSelectionRange,
                            QLibraryInfo, QLocale, QModelIndex, QObject, QProcess,
                            QSettings, Qt, QThread, QTimer, QTranslator, QUrl, Signal)
from PySide6.QtGui import QAction, QDesktopServices, QIcon, QKeySequence, QPixmap, QShortcut
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
    QFormLayout, QHBoxLayout, QHeaderView, QInputDialog, QLabel, QLineEdit, QMainWindow,
    QMenu, QMessageBox, QPushButton, QSizePolicy, QSlider, QSplitter, QStyle, QTableView,
    QTabWidget, QTextEdit, QToolBar, QToolButton, QVBoxLayout, QWidget)

import aanpassen
import albums
import bijwerken
import herkennen
import online
import opkuisen
from bibliotheek import BEWERKBAAR, VERWIJDERDMAP, Bibliotheek
from handleiding import HandleidingVenster, OverVenster
from onlinevenster import OnlineVenster, op_achtergrond
from opkuisvensters import (AlbumsVenster, DubbelsVenster, FoutenVenster,
                            SchrijfwijzenVenster)
from vergelijken import sleutel as vergelijksleutel, voorkeur, zoektekst
from vensters import NaamVenster, TagVenster, voortgangsvenster
import taal
from taal import tr

VERSIE = "1.0.1"
if getattr(sys, "frozen", False):          # de versie met Python erin (MusicCenter.exe)
    PROGRAMMAMAP = Path(sys.executable).resolve().parent
else:                                       # de map boven 'broncode'
    PROGRAMMAMAP = Path(__file__).resolve().parent.parent
DATAMAP = PROGRAMMAMAP / "data"

KOLOMMEN = [(tr("Titel"), "titel"), (tr("Artiest"), "artiest"), ("Album", "album"),
            (tr("Nr"), "nummer"), (tr("Jaar"), "jaar"), (tr("Genre"), "genre"),
            (tr("Duur"), "duur"), (tr("Type"), "formaat")]
BREEDTES = [220, 160, 180, 40, 50, 100, 55, 55]

NAMEN = {"titel": tr("Titel"), "artiest": tr("Artiest"), "albumartiest": tr("Albumartiest"),
         "album": "Album", "nummer": tr("Nummer"), "schijf": tr("Schijf"), "jaar": tr("Jaar"),
         "genre": tr("Genre"), "componist": tr("Componist"), "opmerking": tr("Opmerking")}


def tijd(seconden):
    if not seconden:
        return ""
    uren, rest = divmod(int(round(seconden)), 3600)
    minuten, sec = divmod(rest, 60)
    return f"{uren}:{minuten:02}:{sec:02}" if uren else f"{minuten}:{sec:02}"


class NummerModel(QAbstractTableModel):
    """De gegevens achter de tabel: alle nummers en welke er zichtbaar zijn."""

    def __init__(self):
        super().__init__()
        self.alles = []
        self.zichtbaar = []
        self.zoek = ""
        self.filters = {}
        self.sorteer_kolom = 1
        self.volgorde = Qt.SortOrder.AscendingOrder

    def laad(self, nummers):
        for n in nummers:
            n["_zoek"] = zoektekst(" ".join(str(n[v] or "") for v in (
                "titel", "artiest", "albumartiest", "album", "genre", "jaar",
                "componist", "opmerking")) + " " + n["pad"])  # ook op mapnaam
            # hoofdletters en leestekens tellen niet mee bij het filteren
            n["_sleutel"] = {v: vergelijksleutel(v, n[v])
                             for v in ("artiest", "album", "genre", "jaar")}
        self.alles = nummers
        self.ververs()

    def past(self, nummer):
        if any(waarde and nummer["_sleutel"][veld] != waarde
               for veld, waarde in self.filters.items()):
            return False
        return all(woord in nummer["_zoek"] for woord in zoektekst(self.zoek).split())

    def ververs(self):
        self.beginResetModel()
        veld = KOLOMMEN[self.sorteer_kolom][1]

        def sleutel(n):
            hoofd = n[veld]
            if veld in ("nummer", "duur"):
                hoofd = hoofd or 0
            else:
                hoofd = zoektekst(hoofd or "")
            # binnen dezelfde waarde: per album in de juiste volgorde
            return (hoofd, zoektekst(n["album"] or ""), n["schijf"] or 0,
                    n["nummer"] or 0, zoektekst(n["titel"]))

        self.zichtbaar = sorted(
            (n for n in self.alles if self.past(n)), key=sleutel,
            reverse=self.volgorde == Qt.SortOrder.DescendingOrder)
        self.endResetModel()

    def rowCount(self, ouder=QModelIndex()):
        return 0 if ouder.isValid() else len(self.zichtbaar)

    def columnCount(self, ouder=QModelIndex()):
        return 0 if ouder.isValid() else len(KOLOMMEN)

    def data(self, index, rol=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        veld = KOLOMMEN[index.column()][1]
        waarde = self.zichtbaar[index.row()][veld]
        if rol == Qt.ItemDataRole.DisplayRole:
            return tijd(waarde) if veld == "duur" else ("" if waarde is None else str(waarde))
        if rol == Qt.ItemDataRole.TextAlignmentRole and veld in ("nummer", "duur"):
            return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        return None

    def headerData(self, sectie, richting, rol=Qt.ItemDataRole.DisplayRole):
        if richting == Qt.Orientation.Horizontal and rol == Qt.ItemDataRole.DisplayRole:
            return KOLOMMEN[sectie][0]
        return None

    def sort(self, kolom, volgorde=Qt.SortOrder.AscendingOrder):
        self.sorteer_kolom, self.volgorde = kolom, volgorde
        self.ververs()


class Scanner(QThread):
    """Leest muziek in op de achtergrond, zodat het scherm blijft reageren."""

    voortgang = Signal(int, int, str)
    klaar = Signal(dict)
    mislukt = Signal(str)

    def run(self):
        try:
            bib = Bibliotheek(DATAMAP)  # een thread heeft een eigen verbinding nodig
            try:
                self.klaar.emit(bib.scan(self.voortgang.emit, self.isInterruptionRequested))
            finally:
                bib.sluit()
        except Exception as fout:
            logging.exception("Inlezen mislukt")
            self.mislukt.emit(str(fout))


class Herkenwerker(QThread):
    """Herkent nummers aan hun geluid op de achtergrond (AcoustID)."""

    voortgang = Signal(int, int, str, dict)
    klaar = Signal(dict)
    mislukt = Signal(str)

    def __init__(self, ids, fpcalc, sleutel_, ouder=None):
        super().__init__(ouder)
        self.ids, self.fpcalc, self.sleutel_ = ids, fpcalc, sleutel_

    def run(self):
        try:
            bib = Bibliotheek(DATAMAP)  # een thread heeft een eigen verbinding nodig
            try:
                herkenner = herkennen.Herkenner(self.sleutel_, VERSIE)
                self.klaar.emit(herkennen.herken_nummers(
                    bib, self.ids, self.fpcalc, herkenner, self.voortgang.emit,
                    self.isInterruptionRequested))
            finally:
                bib.sluit()
        except Exception as fout:
            logging.exception("Herkennen mislukt")
            self.mislukt.emit(str(fout))


class BewerkVenster(QDialog):
    """Een of meerdere nummers tegelijk aanpassen."""

    def __init__(self, nummers, ouder=None):
        super().__init__(ouder)
        self.setWindowTitle(tr("Bewerken") if len(nummers) == 1
                            else tr("{0} nummers bewerken").format(len(nummers)))
        self.setMinimumWidth(460)
        velden = BEWERKBAAR if len(nummers) == 1 else [
            v for v in BEWERKBAAR if v not in ("titel", "nummer")]
        self.invoer = {}
        self.begin = {}
        formulier = QFormLayout()
        for veld in velden:
            waarden = {"" if n[veld] is None else str(n[veld]) for n in nummers}
            vak = QLineEdit()
            if len(waarden) == 1:
                vak.setText(waarden.pop())
            else:
                vak.setPlaceholderText(tr("(verschillend, leeg laten = niet aanpassen)"))
            self.invoer[veld] = vak
            self.begin[veld] = vak.text()
            formulier.addRow(NAMEN[veld], vak)
        uitleg = QLabel(tr("De aanpassing wordt in de database bewaard. Wil je ze ook in de "
                        "bestanden zelf, kies dan daarna 'Naar bestanden schrijven'."))
        uitleg.setWordWrap(True)
        knoppen = QDialogButtonBox()
        knoppen.addButton(tr("Bewaren"), QDialogButtonBox.ButtonRole.AcceptRole)
        knoppen.addButton(tr("Annuleren"), QDialogButtonBox.ButtonRole.RejectRole)
        knoppen.accepted.connect(self.controleer)
        knoppen.rejected.connect(self.reject)
        opmaak = QVBoxLayout(self)
        opmaak.addLayout(formulier)
        opmaak.addWidget(uitleg)
        opmaak.addWidget(knoppen)

    def controleer(self):
        for veld in ("nummer", "schijf"):
            if veld in self.invoer:
                tekst = self.invoer[veld].text().strip()
                if tekst and not (tekst.isascii() and tekst.isdigit() and len(tekst) < 6):
                    QMessageBox.warning(self, tr("Bewerken"), tr("{0} moet een getal zijn.").format(NAMEN[veld]))
                    return
        self.accept()

    def wijzigingen(self):
        """Alleen de velden die je echt veranderd hebt."""
        resultaat = {}
        for veld, vak in self.invoer.items():
            if vak.text() != self.begin[veld]:
                tekst = vak.text().strip()
                if veld in ("nummer", "schijf"):
                    resultaat[veld] = int(tekst) if tekst else None
                else:
                    resultaat[veld] = tekst
        return resultaat


class Hoes(QLabel):
    """Toont een afbeelding, netjes meeschalend."""

    def __init__(self):
        super().__init__()
        self.beeld = QPixmap()
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(240, 240)

    def toon(self, data, leeg=tr("Geen afbeelding")):
        self.beeld = QPixmap()
        if data:
            self.beeld.loadFromData(data)
        if self.beeld.isNull():
            self.setText(leeg)
        else:
            self.schaal()

    def schaal(self):
        if not self.beeld.isNull():
            self.setPixmap(self.beeld.scaled(
                self.size(), Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))

    def resizeEvent(self, gebeurtenis):
        super().resizeEvent(gebeurtenis)
        self.schaal()


ACOUSTID_AANVRAAG = "https://acoustid.org/new-application"


def donatie_adres(programmamap):
    """De link voor een vrijwillige gift, uit hulp\\donatie.txt (eerste regel, zonder #), of ''.

    Alleen een https-adres telt. Is het bestand er niet of leeg, dan is er geen knop.
    """
    try:
        with open(os.path.join(str(programmamap), "hulp", "donatie.txt"),
                  encoding="utf-8-sig") as f:
            for regel in f:
                regel = regel.strip()
                if regel and not regel.startswith("#"):
                    return regel if re.fullmatch(r"https://\S+", regel) else ""
    except OSError:
        pass
    return ""


class SleutelVenster(QDialog):
    """Uitleg + invulveld voor de gratis AcoustID-sleutel (stap 11)."""

    UITLEG = (
        tr("<p><b>Waarvoor?</b> Om nummers op geluid te herkennen (actie 7) gebruikt Music Center een "
        "sleutel van AcoustID. Er wordt er <b>één meegeleverd</b>, dus normaal hoef je hier niets "
        "te doen. Werkt het herkennen niet (bijvoorbeeld \"invalid API key\") of wil je liever je "
        "eigen sleutel, dan vraag je er gratis één aan; dat duurt ongeveer twee minuten. "
        "Een eigen sleutel gaat altijd voor.</p>"
        "<p><b>Zo doe je dat:</b></p>"
        "<ol>"
        "<li>Klik op de knop <b>Website van AcoustID openen</b> hieronder.</li>"
        "<li>Meld je aan. Er is <i>geen apart wachtwoord</i>: kies <b>Continue with Google</b>, "
        "of vul je e-mailadres in en klik op de link in de mail die je krijgt "
        "(<b>Continue with MusicBrainz</b> kan ook, als je daar een account hebt).</li>"
        "<li>Je komt op een formulier om <b>je toepassing te registreren</b>. Vul een naam in "
        "(bijvoorbeeld <i>Music Center</i>) en een versie (bijvoorbeeld <i>1.0</i>) en bevestig.</li>"
        "<li>Je krijgt nu een <b>Application key</b> te zien: een korte rij letters en cijfers. "
        "Kopieer die en plak ze in het vak hieronder.</li>"
        "</ol>"
        "<p><b>Let op:</b> AcoustID toont ook een sleutel op de pagina <i>Your account</i> "
        "(\"API key\"). Dat is <b>een andere sleutel</b> en die werkt hier <b>niet</b> "
        "(je krijgt dan \"invalid API key\"). Je hebt de <b>Application key</b> nodig.</p>"
        "<p style='color:#666'>Alleen de vingerafdruk van het geluid gaat naar AcoustID, geen "
        "bestandsnaam of tags. De sleutel wordt bewaard in data\\instellingen.ini. "
        "Het vak leeg laten en op OK klikken wist de sleutel.</p>"))

    def __init__(self, huidig="", ouder=None):
        super().__init__(ouder)
        self.setWindowTitle(tr("AcoustID-sleutel instellen"))
        opmaak = QVBoxLayout(self)
        opmaak.setSizeConstraint(QVBoxLayout.SizeConstraint.SetFixedSize)  # past zich aan de tekst aan
        uitleg = QLabel(self.UITLEG)
        uitleg.setWordWrap(True)
        uitleg.setTextFormat(Qt.TextFormat.RichText)
        uitleg.setMinimumWidth(560)
        opmaak.addWidget(uitleg)
        web = QPushButton(tr("🌐 Website van AcoustID openen"))
        web.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(ACOUSTID_AANVRAAG)))
        opmaak.addWidget(web)
        opmaak.addWidget(QLabel(tr("<b>Application key:</b>")))
        self.veld = QLineEdit(huidig)
        self.veld.setPlaceholderText(tr("Plak hier de sleutel"))
        opmaak.addWidget(self.veld)
        knoppen = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        knoppen.accepted.connect(self.accept)
        knoppen.rejected.connect(self.reject)
        opmaak.addWidget(knoppen)

    @staticmethod
    def vraag(ouder, huidig=""):
        """Geeft (tekst, ok), zoals QInputDialog.getText."""
        venster = SleutelVenster(huidig, ouder)
        ok = venster.exec() == QDialog.DialogCode.Accepted
        return venster.veld.text().strip(), ok


class UpdateMelder(QObject):
    """Brengt het antwoord van een achtergrondvraag naar het scherm."""
    klaar = Signal(object, object, str)     # (versie, adres, foutmelding)


class MusicCenter(QMainWindow):
    def __init__(self):
        super().__init__()
        self.bib = Bibliotheek(DATAMAP)
        self.instellingen = QSettings(str(DATAMAP / "instellingen.ini"),
                                      QSettings.Format.IniFormat)
        self.scanner = None
        self.wachtrij = []       # id's in de volgorde waarin ze spelen
        self.speelt_id = None

        self.setWindowTitle(tr("Music Center {0}").format(VERSIE))
        self.resize(1250, 760)

        self.speler = QMediaPlayer(self)
        self.geluid = QAudioOutput(self)
        self.speler.setAudioOutput(self.geluid)

        self._maak_werkbalk()
        midden = QWidget()
        opmaak = QVBoxLayout(midden)
        opmaak.addLayout(self._maak_filters())
        splitter = QSplitter()
        splitter.addWidget(self._maak_tabel())
        splitter.addWidget(self._maak_zijpaneel())
        splitter.setStretchFactor(0, 1)
        splitter.setSizes([930, 320])
        opmaak.addWidget(splitter, 1)
        opmaak.addLayout(self._maak_speelbalk())
        self.setCentralWidget(midden)

        self.speler.positionChanged.connect(self._positie)
        self.speler.durationChanged.connect(lambda ms: self.balk.setRange(0, ms))
        self.speler.mediaStatusChanged.connect(self._status_speler)
        self.speler.playbackStateChanged.connect(self._knop_bijwerken)
        self.speler.errorOccurred.connect(self._speelfout)

        geometrie = self.instellingen.value("venster")
        if geometrie:
            self.restoreGeometry(geometrie)
        self.volume.setValue(int(self.instellingen.value("volume", 70)))
        self.geluid.setVolume(self.volume.value() / 100)

        self.herlaad()
        if self.bib.opnieuw_te_lezen:
            QTimer.singleShot(0, self.inlezen)
        QTimer.singleShot(4000, self.automatisch_controleren)

    # ---------- opbouw van het scherm ----------

    def _actie(self, tekst, functie, toets=None):
        actie = QAction(tekst, self)
        actie.triggered.connect(lambda _=False: functie())
        if toets:
            actie.setShortcut(QKeySequence(toets))
        return actie

    def _maak_werkbalk(self):
        balk = QToolBar()
        balk.setMovable(False)
        self.addToolBar(balk)
        self.actie_toevoegen = self._actie(tr("➕ Map toevoegen"), self.map_toevoegen)
        self.actie_inlezen = self._actie(tr("🔄 Opnieuw inlezen"), self.inlezen, "F5")
        self.actie_verwijderen = self._actie(tr("➖ Map verwijderen"), self.map_verwijderen)
        self.actie_bewerken = self._actie(tr("✏️ Bewerken"), self.bewerken, "F2")
        self.actie_weg = self._actie(tr("🗑 Verwijderen"), self.nummers_verwijderen)
        self.actie_albums = self._actie(tr("1. Albums nakijken en vervolledigen ..."), self.albums_nakijken)
        self.actie_fouten = self._actie(tr("2. Foute info zoeken ..."), self.foute_info)
        self.actie_schrijfwijzen = self._actie(tr("3. Schrijfwijzen gelijktrekken ..."),
                                               self.gelijktrekken)
        self.actie_dubbels = self._actie(tr("4. Dubbele nummers zoeken ..."), self.dubbels)
        self.actie_schrijven = self._actie(tr("9. Naar bestanden schrijven ..."), self.schrijven)
        self.actie_namen = self._actie(tr("10. Namen en mappen ..."), self.namen_en_mappen)
        self.actie_uithalen = self._actie(tr("5. Hoezen uit de bestanden halen ..."),
                                          self.hoezen_uithalen)
        self.actie_online = self._actie(tr("6. Info en hoezen online zoeken ..."),
                                        self.online_zoeken)
        self.actie_herkennen = self._actie(tr("7. Nummers herkennen op geluid (AcoustID) ..."),
                                           self.herkennen_starten)
        self.actie_herkend = self._actie(tr("8. Herkende nummers nakijken ..."),
                                         self.herkende_nakijken)
        self.actie_sleutel = self._actie(tr("11. AcoustID-sleutel instellen ..."),
                                         self.acoustid_sleutel_instellen)
        self.actie_ongedaan = self._actie(tr("↩ Ongedaan maken"), self.ongedaan)
        self.actie_stop_inlezen = self._actie(tr("✋ Stoppen"), self.stop_inlezen)
        self.actie_stop_inlezen.setVisible(False)
        self.actie_handleiding = self._actie(tr("📖 Handleiding"), self.handleiding_openen, "F1")
        self.actie_over = self._actie(tr("ℹ️ About Music Center"), self.over_tonen)
        self.actie_nieuw = self._actie(tr("⬆ Nieuwe versie beschikbaar"), self.nieuwe_openen)
        self.actie_nieuw.setVisible(False)
        self.actie_controle = self._actie(tr("Nu op een nieuwe versie controleren"),
                                          self.nu_controleren)
        self.actie_auto = QAction(tr("Automatisch controleren (hooguit 1 keer per dag)"), self)
        self.actie_auto.setCheckable(True)
        self.actie_auto.setChecked(
            str(self.instellingen.value("bijwerken_automatisch", "true")).lower() != "false")
        self.actie_auto.toggled.connect(self.auto_controle_zetten)
        self.nieuwe_url = ""
        self.melder = UpdateMelder(self)
        self.melder.klaar.connect(self._controle_klaar)
        self.donatie_url = donatie_adres(PROGRAMMAMAP)
        self.actie_steun = self._actie(tr("❤ Steun Music Center (vrijwillig)"), self.steun_openen)
        # links: Bestand (de mappen van je collectie) en Liedjes (de gekozen nummers)
        bestandmenu = QMenu(self)
        bestandmenu.addActions([self.actie_toevoegen, self.actie_verwijderen])
        bestandmenu.addSeparator()
        bestandmenu.addAction(self.actie_inlezen)
        self.knop_bestand = QToolButton()
        self.knop_bestand.setText(tr("📁 Bestand"))
        self.knop_bestand.setMenu(bestandmenu)
        self.knop_bestand.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        balk.addWidget(self.knop_bestand)
        liedjesmenu = QMenu(self)
        liedjesmenu.addActions([self.actie_bewerken, self.actie_weg])
        self.knop_liedjes = QToolButton()
        self.knop_liedjes.setText(tr("🎵 Liedjes"))
        self.knop_liedjes.setMenu(liedjesmenu)
        self.knop_liedjes.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        balk.addWidget(self.knop_liedjes)
        menu = QMenu(self)
        # rubrieken; een nieuwe actie krijgt gewoon het volgende nummer in zijn rubriek
        menu.addSection(tr("Opkuisen"))
        menu.addActions([self.actie_albums, self.actie_fouten,
                         self.actie_schrijfwijzen, self.actie_dubbels])
        menu.addSection(tr("Aanvullen"))
        menu.addActions([self.actie_uithalen, self.actie_online,
                         self.actie_herkennen, self.actie_herkend])
        menu.addSection(tr("Naar je bestanden"))
        menu.addActions([self.actie_schrijven, self.actie_namen])
        menu.addSection(tr("Instellingen"))
        menu.addAction(self.actie_sleutel)
        self.knop_acties = QToolButton()
        self.knop_acties.setText(tr("🧰 Acties"))
        self.knop_acties.setMenu(menu)
        self.knop_acties.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        balk.addWidget(self.knop_acties)
        balk.addAction(self.actie_ongedaan)
        balk.addAction(self.actie_stop_inlezen)
        # helemaal rechts: het Help-menu, zoals in de meeste programma's
        afstand = QWidget()
        afstand.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        balk.addWidget(afstand)
        helpmenu = QMenu(self)
        helpmenu.addActions([self.actie_handleiding, self.actie_over])
        helpmenu.addSeparator()
        helpmenu.addActions([self.actie_nieuw, self.actie_controle, self.actie_auto])
        if self.donatie_url:  # zonder link in hulp\\donatie.txt is er geen knop
            helpmenu.addSeparator()
            helpmenu.addAction(self.actie_steun)
        if len(taal.beschikbaar()) > 1:  # de taalkeuze staat naast Help
            taalmenu = QMenu(self)
            self.taalacties = {}
            for code in taal.beschikbaar():
                actie = taalmenu.addAction(taal.TALEN[code])
                actie.setCheckable(True)
                actie.setChecked(code == taal.taal())
                actie.triggered.connect(lambda _=False, c=code: self.taal_kiezen(c))
                self.taalacties[code] = actie
            self.knop_taal = QToolButton()
            self.knop_taal.setText("🌐 " + taal.TALEN[taal.taal()])
            self.knop_taal.setMenu(taalmenu)
            self.knop_taal.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
            balk.addWidget(self.knop_taal)
        self.knop_help = QToolButton()
        self.knop_help.setText(tr("❓ Help"))
        self.knop_help.setMenu(helpmenu)
        self.knop_help.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        balk.addWidget(self.knop_help)

    def _maak_filters(self):
        rij = QHBoxLayout()
        self.zoekvak = QLineEdit()
        self.zoekvak.setPlaceholderText(tr("🔍 Zoeken op titel, artiest, album, genre, jaar, map ..."))
        self.zoekvak.setClearButtonEnabled(True)
        self.zoekvak.setMinimumWidth(220)
        self.zoekvak.textChanged.connect(lambda _: self.filter_toepassen())
        rij.addWidget(self.zoekvak, 2)
        self.keuzes = {}
        for veld, tekst in [("artiest", tr("Alle artiesten")), ("album", tr("Alle albums")),
                            ("genre", tr("Alle genres")), ("jaar", tr("Alle jaren"))]:
            keuze = QComboBox()
            keuze.setSizeAdjustPolicy(
                QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            keuze.setMinimumContentsLength(14)
            keuze.setProperty("alle", tekst)
            keuze.activated.connect(lambda _, v=veld: self.filter_gekozen(v))
            self.keuzes[veld] = keuze
            rij.addWidget(keuze, 1)
        wis = QPushButton(tr("Wissen"))
        wis.clicked.connect(self.filters_wissen)
        rij.addWidget(wis)
        return rij

    def _maak_tabel(self):
        self.model = NummerModel()
        self.tabel = QTableView()
        self.tabel.setModel(self.model)
        self.tabel.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabel.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.tabel.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabel.setAlternatingRowColors(True)
        self.tabel.setShowGrid(False)
        self.tabel.setWordWrap(False)
        self.tabel.verticalHeader().setVisible(False)
        kop = self.tabel.horizontalHeader()
        kop.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        kop.setStretchLastSection(True)
        for i, breedte in enumerate(BREEDTES):
            self.tabel.setColumnWidth(i, breedte)
        kop.setSortIndicator(1, Qt.SortOrder.AscendingOrder)
        self.tabel.setSortingEnabled(True)
        self.tabel.doubleClicked.connect(lambda i: self.speel_vanaf(i.row()))
        self.tabel.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tabel.customContextMenuRequested.connect(self._menu)
        # de Delete-toets werkt alleen in de lijst, niet terwijl je in een zoekvak typt
        toets = QShortcut(QKeySequence(QKeySequence.StandardKey.Delete), self.tabel)
        toets.setContext(Qt.ShortcutContext.WidgetShortcut)
        toets.activated.connect(self.nummers_verwijderen)
        self.tabel.selectionModel().selectionChanged.connect(lambda *_: self.toon_details())
        self.model.modelReset.connect(lambda: self.toon_details())
        return self.tabel

    def _maak_zijpaneel(self):
        paneel = QWidget()
        opmaak = QVBoxLayout(paneel)
        opmaak.setContentsMargins(0, 0, 0, 0)
        self.tabbladen = QTabWidget()
        self.hoes_voor = Hoes()
        self.hoes_achter = Hoes()
        self.tabbladen.addTab(self.hoes_voor, tr("Voorkant"))
        self.tabbladen.addTab(self.hoes_achter, tr("Achterkant"))
        opmaak.addWidget(self.tabbladen, 1)
        self.knop_hoes = QPushButton(tr("Eigen scan kiezen ..."))
        self.knop_hoes.clicked.connect(self.kies_hoes)
        opmaak.addWidget(self.knop_hoes)
        self.details = QTextEdit()
        self.details.setReadOnly(True)
        opmaak.addWidget(self.details, 1)
        return paneel

    def _maak_speelbalk(self):
        buiten = QVBoxLayout()
        self.nu_speelt = QLabel(tr("Dubbelklik op een nummer om het te beluisteren"))
        self.nu_speelt.setTextFormat(Qt.TextFormat.PlainText)
        buiten.addWidget(self.nu_speelt)
        rij = QHBoxLayout()
        stijl = self.style()

        def knop(icoon, hint, functie):
            k = QPushButton()
            k.setIcon(stijl.standardIcon(icoon))
            k.setToolTip(hint)
            k.clicked.connect(lambda _=False: functie())
            rij.addWidget(k)
            return k

        knop(QStyle.StandardPixmap.SP_MediaSkipBackward, tr("Vorige"), self.vorige)
        self.knop_speel = knop(QStyle.StandardPixmap.SP_MediaPlay, tr("Afspelen / pauze"),
                               self.speel_pauze)
        knop(QStyle.StandardPixmap.SP_MediaStop, tr("Stoppen"), self.speler.stop)
        knop(QStyle.StandardPixmap.SP_MediaSkipForward, tr("Volgende"), self.volgende)
        self.balk = QSlider(Qt.Orientation.Horizontal)
        self.balk.setRange(0, 0)
        self.balk.actionTriggered.connect(
            lambda _: self.speler.setPosition(self.balk.sliderPosition()))
        rij.addWidget(self.balk, 1)
        self.tijd_label = QLabel("0:00 / 0:00")
        rij.addWidget(self.tijd_label)
        rij.addWidget(QLabel("🔊"))
        self.volume = QSlider(Qt.Orientation.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setFixedWidth(110)
        self.volume.valueChanged.connect(lambda w: self.geluid.setVolume(w / 100))
        rij.addWidget(self.volume)
        buiten.addLayout(rij)
        return buiten

    # ---------- lijst en filters ----------

    def herlaad(self):
        gekozen = {n["id"] for n in self.selectie()}
        nummers = self.bib.alle_nummers()
        self.vul_keuzes(nummers)
        self.model.laad(nummers)
        self.selecteer(gekozen)
        self.toon_aantal()

    def vul_keuzes(self, nummers):
        for veld, keuze in self.keuzes.items():
            huidige = self.model.filters.get(veld, "")
            bron = nummers
            artiest = self.model.filters.get("artiest")
            if veld == "album" and artiest:
                bron = [n for n in nummers
                        if vergelijksleutel("artiest", n["artiest"]) == artiest]
            groepen = {}
            for n in bron:
                if n[veld]:
                    teller = groepen.setdefault(vergelijksleutel(veld, n[veld]), {})
                    teller[n[veld]] = teller.get(n[veld], 0) + 1
            waarden = sorted(((voorkeur(t), k) for k, t in groepen.items()),
                             key=lambda paar: zoektekst(paar[0]))
            keuze.clear()
            keuze.addItem(keuze.property("alle"), "")
            for naam, k in waarden:
                keuze.addItem(naam, k)
            plaats = keuze.findData(huidige, flags=Qt.MatchFlag.MatchExactly
                                    | Qt.MatchFlag.MatchCaseSensitive)
            keuze.setCurrentIndex(max(plaats, 0))
            if plaats < 0:
                self.model.filters.pop(veld, None)

    def filter_gekozen(self, veld):
        self.model.filters[veld] = self.keuzes[veld].currentData()
        if veld == "artiest":
            self.vul_keuzes(self.model.alles)
        self.filter_toepassen()

    def filter_toepassen(self):
        self.model.zoek = self.zoekvak.text()
        self.model.ververs()
        self.toon_aantal()

    def filters_wissen(self):
        self.model.filters.clear()
        self.zoekvak.blockSignals(True)
        self.zoekvak.clear()
        self.zoekvak.blockSignals(False)
        self.vul_keuzes(self.model.alles)
        self.filter_toepassen()

    def toon_aantal(self):
        totaal = sum(n["duur"] or 0 for n in self.model.zichtbaar)
        if not self.bib.mappen():
            tekst = tr("Begin met Bestand → 'Map toevoegen' en kies de map waar je muziek staat.")
        else:
            tekst = (tr("{0} van {1} nummers   |   speelduur {2}").format(len(self.model.zichtbaar), len(self.model.alles), tijd(totaal) or '0:00'))
        self.statusBar().showMessage(tekst)

    def selectie(self):
        if not hasattr(self, "tabel"):
            return []
        # per blok rijen opvragen: dat blijft snel, ook met duizenden nummers
        rijen = set()
        for blok in self.tabel.selectionModel().selection():
            rijen.update(range(blok.top(), blok.bottom() + 1))
        return [self.model.zichtbaar[rij] for rij in sorted(rijen)]

    def selecteer(self, ids):
        """Alles in één keer selecteren. Nummer per nummer liep bij duizenden vast."""
        blokken = []  # aansluitende rijen als [eerste, laatste]
        for rij, nummer in enumerate(self.model.zichtbaar):
            if nummer["id"] in ids:
                if blokken and blokken[-1][1] == rij - 1:
                    blokken[-1][1] = rij
                else:
                    blokken.append([rij, rij])
        if not blokken:
            return
        alles = QItemSelection()
        for eerste, laatste in blokken:
            alles.append(QItemSelectionRange(self.model.index(eerste, 0),
                                             self.model.index(laatste, 0)))
        keuze = self.tabel.selectionModel()
        keuze.select(alles, keuze.SelectionFlag.Select | keuze.SelectionFlag.Rows)

    # ---------- details en hoes ----------

    def toon_details(self):
        gekozen = self.selectie()
        self.knop_hoes.setEnabled(bool(gekozen) and not self.bezig())
        if not gekozen:
            self.hoes_voor.toon(None, "")
            self.hoes_achter.toon(None, "")
            self.details.clear()
            return
        nummer = gekozen[0]
        self.hoes_voor.toon(self.bib.zoek_hoes(nummer, "voor"))
        self.hoes_achter.toon(self.bib.zoek_hoes(nummer, "achter"))

        regels = [(NAMEN[v], nummer[v]) for v in BEWERKBAAR]
        regels += [(tr("Duur"), tijd(nummer["duur"])),
                   (tr("Bitrate"), tr("{0} kbps").format(nummer['bitrate']) if nummer["bitrate"] else ""),
                   (tr("Samplerate"), f"{nummer['samplerate']} Hz" if nummer["samplerate"] else ""),
                   (tr("Grootte"), f"{(nummer['grootte'] or 0) / 1048576:.1f} MB")]
        regels += list(json.loads(nummer["extra"] or "{}").items())
        regels.append((tr("Bestand"), nummer["pad"]))
        self.details.setPlainText("\n".join(
            f"{naam}: {waarde}" for naam, waarde in regels if waarde not in (None, "")))

    def kies_hoes(self):
        gekozen = self.selectie()
        if not gekozen or self.bezig():
            return
        kant = "voor" if self.tabbladen.currentIndex() == 0 else "achter"
        bestand, _ = QFileDialog.getOpenFileName(
            self, tr("Scan van de {0}kant").format(kant), "", tr("Afbeeldingen (*.jpg *.jpeg *.png)"))
        if bestand:
            try:
                album = online.groepeer(gekozen[:1], self.model.alles)[0]
                actie = aanpassen.nieuwe_actie(self.bib)
                bron = aanpassen.zet_hoes(self.bib, actie, album, kant,
                                          Path(bestand).read_bytes())
                map_ = aanpassen.eigen_albummap(self.bib, album)
                if map_:
                    aanpassen.bewaar_in_albummap(self.bib, actie, map_, kant, bron, True)
            except OSError as fout:
                QMessageBox.warning(self, tr("Hoes"), tr(("Kon de afbeelding niet bewaren:\n"
                    "{0}")).format(fout))
            self.toon_details()

    # ---------- bewerken ----------

    def _menu(self, punt):
        rij = self.tabel.indexAt(punt).row()
        if rij < 0:
            return
        menu = QMenu(self)
        menu.addAction(tr("▶ Afspelen"), lambda: self.speel_vanaf(rij))
        bewerken = menu.addAction(tr("✏️ Bewerken"), self.bewerken)
        herstel = menu.addAction(tr("↩ Gegevens uit het bestand terugzetten"), self.herstellen)
        schrijven = menu.addAction(tr("💾 Naar bestanden schrijven"), self.schrijven_selectie)
        namen = menu.addAction(tr("🗂 Namen en mappen"), self.namen_en_mappen_selectie)
        uithalen = menu.addAction(tr("🖼 Hoezen uit de bestanden halen"), self.hoezen_uithalen_selectie)
        zoek_online = menu.addAction(tr("🌐 Info en hoezen online zoeken"), self.online_zoeken_selectie)
        herken = menu.addAction(tr("🎧 Herkennen op geluid (AcoustID)"), self.herkennen_selectie)
        weg = menu.addAction(tr("🗑 Verwijderen (Delete)"), self.nummers_verwijderen)
        for keuze in (bewerken, herstel, schrijven, namen, uithalen, zoek_online, herken, weg):
            keuze.setEnabled(not self.bezig())
        menu.addAction(tr("📂 Map openen"), self.open_map)
        menu.exec(self.tabel.viewport().mapToGlobal(punt))

    def bewerken(self):
        gekozen = self.selectie()
        if not gekozen or self.bezig():
            return
        venster = BewerkVenster(gekozen, self)
        if venster.exec():
            self.bib.bewerk([n["id"] for n in gekozen], venster.wijzigingen())
            self.herlaad()

    def herstellen(self):
        gekozen = self.selectie()
        if not gekozen or self.bezig():
            return
        antwoord = QMessageBox.question(
            self, tr("Terugzetten"),
            tr("Je eigen aanpassingen van {0} nummer(s) wissen?").format(len(gekozen)))
        if antwoord == QMessageBox.StandardButton.Yes:
            mislukt = self.bib.herstel([n["id"] for n in gekozen])
            self.herlaad()
            if mislukt:
                QMessageBox.warning(self, tr("Terugzetten"),
                                    tr("{0} bestand(en) niet bereikbaar.").format(mislukt))

    # ---------- de bestanden zelf aanpassen ----------

    def _keuze_voor_aanpassen(self):
        gekozen = self.selectie()
        if not gekozen and not self.bezig():
            QMessageBox.information(
                self, tr("Music Center"),
                tr("Selecteer eerst een of meer nummers.\n(Ctrl+A kiest alles wat in de lijst staat.)"))
        return [] if self.bezig() else gekozen

    def nummers_verwijderen(self):
        gekozen = self._keuze_voor_aanpassen()
        if not gekozen:
            return
        lijst = "\n".join(os.path.basename(n["pad"]) for n in gekozen[:10])
        if len(gekozen) > 10:
            lijst += tr(("\n"
                "... en nog {0}")).format(len(gekozen) - 10)
        antwoord = QMessageBox.question(
            self, tr("Verwijderen"),
            tr(("{0} nummer(s) verwijderen?\n"
                "\n"
                "{1}\n"
                "\n"
                "Ze gaan naar de map '{2}' in je muziekmap. Met 'Ongedaan maken' haal je ze "
                "terug.")).format(len(gekozen), lijst, VERWIJDERDMAP),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if antwoord != QMessageBox.StandardButton.Yes:
            return
        if self.speelt_id in {n["id"] for n in gekozen}:
            self._speler_loslaten()
        plaats = self.tabel.verticalScrollBar().value()
        venster, stap = voortgangsvenster(self, tr("Verwijderen ..."), len(gekozen))
        gelukt, fouten = aanpassen.zet_dubbels_opzij(self.bib, gekozen, stap, VERWIJDERDMAP)
        venster.close()
        self._meld(tr("{0} nummer(s) verwijderd.").format(gelukt), fouten)
        self.tabel.verticalScrollBar().setValue(plaats)  # blijf waar je was

    def _speler_loslaten(self):
        """Windows kan een bestand niet aanpassen zolang het afspeelt."""
        self.speler.stop()
        self.speler.setSource(QUrl())
        self.speelt_id = None
        self.nu_speelt.setText("")

    def _meld(self, tekst, fouten):
        self.herlaad()
        self.statusBar().showMessage(tekst)
        if fouten:
            QMessageBox.warning(self, tr("Niet alles is gelukt"),
                                tekst + "\n\n" + "\n".join(fouten[:15]))

    def schrijven(self):
        """Via Acties: zelfde regel als de andere acties."""
        if not self.bezig():
            self._schrijf(self._bereik()[0])

    def schrijven_selectie(self):
        """Via de rechtermuisknop: alleen wat je koos."""
        gekozen = self._keuze_voor_aanpassen()
        if gekozen:
            self._schrijf(gekozen)

    def _nog_te_schrijven(self, nummers):
        """Het plan om weg te schrijven, of None als je op Stoppen klikte."""
        venster, stap = voortgangsvenster(self, tr("Bestanden vergelijken ..."), len(nummers))
        plan = aanpassen.plan_tags(nummers, stap)
        gestopt = venster.wasCanceled()
        venster.close()
        return None if gestopt else plan

    def _schrijf(self, nummers):
        """Voorbeeld tonen en wegschrijven. Geeft True als er geschreven is."""
        plan = self._nog_te_schrijven(nummers)
        if plan is None:
            return False
        dialoog = TagVenster(plan, NAMEN, self,
                             lambda ouder: self._hoezen_te_schrijven(ouder, nummers))
        if not dialoog.exec():
            return False
        self._speler_loslaten()
        actie = aanpassen.nieuwe_actie(self.bib)  # samen een stap om terug te draaien
        meldingen, fouten = [], []
        for taken, schrijver, wat in (
                (plan, aanpassen.schrijf_tags, tr("bestand(en) bijgewerkt")),
                (dialoog.hoezen, aanpassen.schrijf_hoezen, tr("voorkant(en) toegevoegd"))):
            if not taken:
                continue
            venster, stap = voortgangsvenster(self, tr("Bestanden schrijven ..."), len(taken))
            gelukt, mislukt = schrijver(self.bib, taken, stap, actie)
            gestopt = venster.wasCanceled()
            venster.close()
            meldingen.append(f"{gelukt} {wat}.")
            fouten += mislukt
            if gestopt:
                break
        self._meld(" ".join(meldingen), fouten)
        return True

    def _hoezen_te_schrijven(self, ouder, nummers):
        """Welke bestanden een voorkant kunnen krijgen, of None bij Stoppen."""
        venster, stap = voortgangsvenster(ouder, tr("Kijken waar nog geen hoes in zit ..."),
                                          len(nummers))
        plan = aanpassen.plan_hoezen(self.bib, nummers, stap)
        gestopt = venster.wasCanceled()
        venster.close()
        return None if gestopt else plan

    def hoezen_uithalen(self):
        """Via Acties: zelfde regel als de andere acties."""
        if not self.bezig():
            self._hoezen_uithalen(self._bereik()[0])

    def hoezen_uithalen_selectie(self):
        """Via de rechtermuisknop: alleen wat je koos."""
        self._hoezen_uithalen(self._keuze_voor_aanpassen())

    def _hoezen_uithalen(self, gekozen):
        if not gekozen:
            return
        venster, stap = voortgangsvenster(self, tr("Kijken waar een hoes in zit ..."), len(gekozen))
        plan = aanpassen.plan_uithalen(self.bib, gekozen, stap)
        gestopt = venster.wasCanceled()
        venster.close()
        if gestopt:
            return
        if not plan:
            QMessageBox.information(self, tr("Music Center"),
                                    tr("In deze bestanden zit geen afbeelding."))
            return
        in_map = sum(len(r["in_map"]) for r in plan)
        in_programma = sum(len(r["in_programma"]) for r in plan)
        mb = sum(r["bytes"] for r in plan) / 1048576
        antwoord = QMessageBox.question(
            self, tr("Hoezen uit de bestanden halen"),
            tr(("Uit {0} bestand(en) de afbeelding halen? Samen {1:.1f} MB.\n"
                "\n"
                "Eerst bewaar ik wat nog nergens anders staat:\n"
                "- {2} afbeelding(en) in de albummap (folder.jpg / back.jpg)\n"
                "- {3} alleen in Music Center (nummers in verzamelmappen)\n"
                "\n"
                "Met Ongedaan maken komen ze terug in de bestanden.")).format(len(plan), mb, in_map, in_programma))
        if antwoord != QMessageBox.StandardButton.Yes:
            return
        self._speler_loslaten()
        venster, stap = voortgangsvenster(self, tr("Afbeeldingen uit de bestanden halen ..."),
                                          len(plan))
        gelukt, fouten = aanpassen.haal_beelden_uit(self.bib, plan, stap)
        venster.close()
        self._meld(tr("{0} bestand(en) zonder afbeelding gemaakt.").format(gelukt), fouten)

    def _op_id(self, ids):
        ids = set(ids)
        return [n for n in self.model.alles if n["id"] in ids]

    def namen_en_mappen(self):
        """Via Acties: zelfde regel als de andere acties."""
        if not self.bezig():
            self._namen_en_mappen(self._bereik()[0])

    def namen_en_mappen_selectie(self):
        """Via de rechtermuisknop: alleen wat je koos."""
        self._namen_en_mappen(self._keuze_voor_aanpassen())

    def _namen_en_mappen(self, gekozen):
        if not gekozen:
            return
        ids = [n["id"] for n in gekozen]
        plan = self._nog_te_schrijven(gekozen)
        if plan is None:
            return
        if plan:
            antwoord = QMessageBox.question(
                self, tr("Eerst wegschrijven"),
                tr(("Bij {0} bestand(en) staan je aanpassingen nog niet in het bestand zelf. Die "
                    "schrijven we eerst weg, anders raak je bij het hernoemen info kwijt.\n"
                    "\n"
                    "Doorgaan?")).format(len(plan)),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel)
            if antwoord != QMessageBox.StandardButton.Yes or not self._schrijf(gekozen):
                return
            gekozen = self._op_id(ids)
            plan = self._nog_te_schrijven(gekozen)
            if plan is None:
                return
        dialoog = NaamVenster(self.bib, gekozen, self.instellingen, self,
                              [regel["id"] for regel in plan])
        if not dialoog.exec():
            return
        self._speler_loslaten()
        venster, stap = voortgangsvenster(self, tr("Hernoemen ..."), len(dialoog.plan))
        gelukt, fouten = aanpassen.voer_namen_uit(self.bib, dialoog.plan, stap)
        venster.close()
        self._meld(tr("{0} bestand(en) hernoemd of verplaatst.").format(gelukt), fouten)

    # ---------- opkuisen ----------

    def _bereik(self):
        """Twee of meer geselecteerd = die nummers, anders alles."""
        gekozen = self.selectie()
        if len(gekozen) > 1:
            return gekozen, tr("{0} geselecteerde nummers").format(len(gekozen))
        return list(self.model.alles), tr("alle {0} nummers").format(len(self.model.alles))

    def _pas_database_aan(self, per_nummer, melden=True):
        if not per_nummer:
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            aantal = opkuisen.pas_toe(self.bib, per_nummer, aanpassen.nieuwe_actie(self.bib))
            self.herlaad()
        finally:
            QApplication.restoreOverrideCursor()
        self.statusBar().showMessage(tr("{0} nummer(s) aangepast.").format(aantal))
        if not melden:
            return
        QMessageBox.information(
            self, tr("Music Center"),
            tr(("{0} nummer(s) aangepast in de database.\n"
                "\n"
                "Wil je dit ook in de bestanden zelf? Selecteer ze (Ctrl+A) en kies Acties > "
                "Naar bestanden schrijven.")).format(aantal))

    def albums_nakijken(self):
        if self.bezig():
            return
        nummers, titel = self._bereik()
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            gevonden = albums.zoek_albums(nummers, self.bib.mappen())
            venster = AlbumsVenster(gevonden, NAMEN, titel, self) if gevonden else None
        finally:
            QApplication.restoreOverrideCursor()
        if not venster:
            QMessageBox.information(self, tr("Albums nakijken"), tr("Niets aan te vullen."))
            return
        if not venster.exec():
            return
        schrijven = venster.schrijven.isChecked()
        self._pas_database_aan(venster.gekozen(), melden=not schrijven)
        if schrijven and venster.ids():
            self._schrijf(self._op_id(venster.ids()))

    def online_zoeken(self):
        """Via Acties: zelfde regel als de andere acties."""
        if not self.bezig():
            self._zoek_online(self._bereik()[0])

    def online_zoeken_selectie(self):
        """Via de rechtermuisknop: alleen wat je koos."""
        self._zoek_online(self._keuze_voor_aanpassen())

    def _zoek_online(self, gekozen):
        if not gekozen:
            return
        contact = str(self.instellingen.value("contact", "") or "")
        if not contact:
            contact, ok = QInputDialog.getText(
                self, tr("Eenmalig: contactadres"),
                tr("MusicBrainz vraagt bij elke aanvraag een e-mailadres of website, zodat ze\n"
                "je kunnen bereiken als er iets misloopt. Het gaat alleen naar MusicBrainz\n"
                "en het Cover Art Archive en staat bij jou in data\\instellingen.ini.\n\n"
                "E-mailadres of website:"))
            contact = contact.strip()
            if not ok or not contact:
                return
            self.instellingen.setValue("contact", contact)
        groepen = online.groepeer(gekozen, self.model.alles)
        weggelaten = 0
        if len(groepen) > 1:  # vraag je een enkel album, dan zoeken we altijd
            groepen, weggelaten = self._zonder_hoezen_in_orde(groepen)
            if groepen is None:
                return
            if not groepen:
                QMessageBox.information(
                    self, tr("Music Center"),
                    tr(("Alle {0} albums hebben hun hoezen al.\n"
                        "Wil je er toch een opnieuw opzoeken, klik dan met de rechtermuisknop op dat "
                        "album.")).format(weggelaten))
                return
        venster = OnlineVenster(self.bib, online.Zoeker(contact, VERSIE), groepen, NAMEN, self)
        venster.weggelaten = weggelaten
        venster.exec()
        if not venster.gewijzigd:
            return
        self.herlaad()
        if venster.nog_niet_in_map:
            QMessageBox.information(
                self, tr("Hoezen"),
                tr(("Bij {0} album(s) staat de hoes nog niet in de map, omdat daar ook andere muziek "
                    "staat. Dat gebeurt bij 10. Namen en mappen.")).format(venster.nog_niet_in_map))
        if venster.schrijven.isChecked() and venster.aangepast:
            self._schrijf(self._op_id(venster.aangepast))

    def _zonder_hoezen_in_orde(self, groepen):
        """(albums waar nog een hoes voor te zoeken is, aantal weggelaten)."""
        venster, stap = voortgangsvenster(self, tr("Kijken welke hoezen er al zijn ..."),
                                          len(groepen))
        gevonden = aanpassen.online_gevonden(self.bib)
        over = []
        for i, leden in enumerate(groepen):
            if not stap(i):
                venster.close()
                return None, 0
            if not aanpassen.hoezen_in_orde(self.bib, leden, gevonden):
                over.append(leden)
        venster.close()
        return over, len(groepen) - len(over)

    def foute_info(self):
        if self.bezig():
            return
        nummers, titel = self._bereik()
        voorstellen = opkuisen.zoek_foute_info(nummers)
        if not voorstellen:
            QMessageBox.information(self, tr("Foute info"), tr("Niets verdachts gevonden."))
            return
        venster = FoutenVenster(voorstellen, NAMEN, titel, self)
        if venster.exec():
            self._pas_database_aan(venster.gekozen())

    def gelijktrekken(self):
        if self.bezig():
            return
        nummers, titel = self._bereik()
        venster = SchrijfwijzenVenster(nummers, NAMEN, titel, self)
        if venster.exec():
            self._pas_database_aan(opkuisen.wijzigingen_schrijfwijzen(venster.gekozen()))

    def dubbels(self):
        if self.bezig():
            return
        nummers, titel = self._bereik()
        venster, stap = voortgangsvenster(self, tr("Bestanden vergelijken ..."), 100)
        groepen = opkuisen.zoek_dubbels(
            nummers, lambda klaar, totaal: stap(int(klaar * 100 / totaal)))
        gestopt = venster.wasCanceled()
        venster.close()
        if gestopt:
            return
        if not groepen:
            QMessageBox.information(self, tr("Dubbele nummers"), tr("Geen dubbels gevonden."))
            return
        dialoog = DubbelsVenster(groepen, self.beluister, titel, self)
        akkoord = dialoog.exec()
        self._speler_loslaten()
        if akkoord:
            weg = dialoog.gekozen()
            venster, stap = voortgangsvenster(self, tr("Opzij zetten ..."), len(weg))
            gelukt, fouten = aanpassen.zet_dubbels_opzij(self.bib, weg, stap)
            venster.close()
            self._meld(tr("{0} dubbel(s) verplaatst naar '_Verwijderde dubbels'.").format(gelukt), fouten)

    def beluister(self, pad):
        nummer = next((n for n in self.model.alles if n["pad"] == pad), None)
        if nummer:
            self.wachtrij = []
            self.speel(nummer["id"])

    def ongedaan(self):
        if self.bezig():
            return
        laatste = aanpassen.laatste_actie(self.bib)
        if not laatste:
            QMessageBox.information(self, tr("Ongedaan maken"), tr("Er is niets om terug te draaien."))
            return
        wanneer = time.strftime(tr("%d/%m/%Y om %H:%M"), time.localtime(laatste["tijd"]))
        wat = []
        if laatste["verplaatst"]:
            wat.append(tr("{0} bestand(en) hernoemd of verplaatst").format(laatste['verplaatst']))
        if laatste["opgekuist"]:
            wat.append(tr("{0} nummer(s) opgekuist").format(laatste['opgekuist']))
        if laatste["dubbels"]:
            wat.append(tr("{0} nummer(s) verwijderd of als dubbel opzij gezet").format(laatste['dubbels']))
        if laatste["hoezen"]:
            wat.append(tr("hoes(zen) toegevoegd"))
        if laatste["geschreven"]:
            wat.append(tr("gegevens geschreven in {0} bestand(en)").format(laatste['geschreven']))
        if laatste["uitgehaald"]:
            wat.append(tr("afbeelding gehaald uit {0} bestand(en)").format(laatste['uitgehaald']))
        if laatste["beelden"]:
            wat.append(tr("voorkant gezet in {0} bestand(en)").format(laatste['beelden']))
        antwoord = QMessageBox.question(
            self, tr("Ongedaan maken"),
            tr(("Deze actie van {0} terugdraaien?\n"
                "\n")).format(wanneer) + (", ".join(wat) or "restant"))
        if antwoord != QMessageBox.StandardButton.Yes:
            return
        self._speler_loslaten()
        gelukt, fouten = aanpassen.maak_ongedaan(self.bib)
        self._meld(tr("{0} nummer(s) teruggezet.").format(gelukt) if gelukt else tr("Teruggezet."), fouten)

    def open_map(self):
        gekozen = self.selectie()
        if not gekozen:
            return
        pad = gekozen[0]["pad"]
        if sys.platform == "win32" and os.path.isfile(pad):
            subprocess.Popen(f'explorer /select,"{os.path.normpath(pad)}"')
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(pad)))

    # ---------- mappen en inlezen ----------

    def bezig(self):
        return getattr(self, "scanner", None) is not None

    def map_toevoegen(self):
        pad = QFileDialog.getExistingDirectory(self, tr("Kies je muziekmap"))
        if pad:
            self.bib.voeg_map_toe(pad)
            self.inlezen()

    def map_verwijderen(self):
        mappen = self.bib.mappen()
        if not mappen:
            return
        pad, ok = QInputDialog.getItem(
            self, tr("Map verwijderen"),
            tr("Welke map uit de database halen?\n(De bestanden zelf blijven staan.)"),
            mappen, 0, False)
        if ok:
            self.bib.verwijder_map(pad)
            self.herlaad()

    def _knoppen_bij_scan(self, bezig):
        for actie in (self.actie_toevoegen, self.actie_inlezen,
                      self.actie_verwijderen, self.actie_bewerken, self.actie_weg,
                      self.actie_albums, self.actie_fouten,
                      self.actie_schrijfwijzen, self.actie_dubbels,
                      self.actie_schrijven, self.actie_namen, self.actie_online,
                      self.actie_herkennen, self.actie_herkend, self.actie_sleutel,
                      self.actie_uithalen,
                      self.actie_ongedaan):
            actie.setEnabled(not bezig)
        self.actie_stop_inlezen.setVisible(bezig)
        self.toon_details()

    def inlezen(self):
        if self.bezig() or not self.bib.mappen():
            return
        self.scanner = Scanner(self)
        self.scanner.voortgang.connect(self._scan_voortgang)
        self.scanner.klaar.connect(self._scan_klaar)
        self.scanner.mislukt.connect(
            lambda t: QMessageBox.warning(self, tr("Inlezen mislukt"), t))
        self.scanner.finished.connect(self._scan_einde)
        self._knoppen_bij_scan(True)
        self.statusBar().showMessage(tr("Muziek zoeken ..."))
        self.scanner.start()

    def stop_inlezen(self):
        if self.scanner:
            self.scanner.requestInterruption()

    def _scan_voortgang(self, klaar, totaal, pad):
        self.statusBar().showMessage(tr("Inlezen {0}/{1}: {2}").format(klaar, totaal, os.path.basename(pad)))

    def _scan_klaar(self, r):
        self.herlaad()
        tekst = (tr("{0}: {1} nieuw, {2} gewijzigd, {3} verdwenen. Totaal {4} nummers.").format(tr('Gestopt') if r['gestopt'] else tr('Klaar'), r['nieuw'], r['aangepast'], r['verwijderd'], len(self.model.alles)))
        self.statusBar().showMessage(tekst)
        if r["onbereikbaar"]:
            QMessageBox.information(
                self, tr("Niet alles was bereikbaar"),
                tr("Deze mappen kon ik niet lezen (de nummers blijven in de database):\n\n")
                + "\n".join(r["onbereikbaar"][:10]))

    # ---------- nummers herkennen op geluid ----------

    def herkennen_starten(self):
        """Via Acties: zelfde regel als de andere acties."""
        if not self.bezig():
            self._herken(self._bereik()[0])

    def herkennen_selectie(self):
        """Via de rechtermuisknop: alleen wat je koos."""
        self._herken(self._keuze_voor_aanpassen())

    def _herken(self, gekozen):
        if not gekozen:
            return
        hulpmap = PROGRAMMAMAP / "hulp"
        fpcalc = herkennen.zoek_fpcalc(str(PROGRAMMAMAP))
        if not fpcalc:
            antwoord = QMessageBox.question(
                self, tr("Nog één hulpprogramma nodig"),
                tr(("Om een nummer aan zijn geluid te herkennen maak ik een 'vingerafdruk' met het "
                    "gratis programmaatje fpcalc (van Chromaprint, de makers van AcoustID).\n"
                    "\n"
                    "Zal ik het nu downloaden (1,5 MB, van github.com/acoustid/chromaprint)? Het "
                    "komt in de map:\n"
                    "{0}\n"
                    "en wordt eerst gecontroleerd.")).format(hulpmap),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if antwoord != QMessageBox.StandardButton.Yes:
                return
            try:
                fpcalc = op_achtergrond(self, tr("fpcalc downloaden ..."),
                                        lambda: herkennen.download_fpcalc(str(hulpmap)))
            except herkennen.HerkenFout as fout:
                QMessageBox.warning(
                    self, tr("Downloaden mislukt"),
                    tr(("{0}\n"
                        "\n"
                        "Je kan fpcalc.exe ook zelf downloaden (github.com/acoustid/chromaprint/releases, het windows-x86_64 zipje) en in deze map zetten:\n"
                        "{1}")).format(fout, hulpmap))
                return
            if not fpcalc:  # je klikte op Stoppen
                return
        te_doen = herkennen.te_proberen(self.bib, gekozen)
        opnieuw = len(herkennen.te_proberen(self.bib, gekozen, opnieuw=True)) - len(te_doen)
        if not te_doen and not opnieuw:
            QMessageBox.information(
                self, tr("Herkennen"),
                tr("Geen enkel van deze nummers heeft nog iets nodig (artiest en titel staan er, "
                "en ze staan niet in ---ONBEKEND---), of ze zijn al herkend.\n"
                "Heb je al herkend? Kijk de resultaten na met 8."))
            return
        sleutel_ = (str(self.instellingen.value("acoustid_sleutel", "") or "")
                    or herkennen.standaard_sleutel(str(PROGRAMMAMAP)))
        if not sleutel_:
            sleutel_ = self.acoustid_sleutel_instellen()
            if not sleutel_:
                return
        ook_opnieuw = False
        if opnieuw:
            antwoord = QMessageBox.question(
                self, tr("Herkennen"),
                tr(("{0} nummer(s) gaven vorige keer niets op.\n"
                    "Ook opnieuw proberen? (Zinvol als AcoustID er intussen meer bij heeft.)")).format(opnieuw),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            ook_opnieuw = antwoord == QMessageBox.StandardButton.Yes
        ids = [n["id"] for n in herkennen.te_proberen(self.bib, gekozen, ook_opnieuw)]
        if not ids:
            return
        minuten = max(1, round(len(ids) * 1.5 / 60))
        antwoord = QMessageBox.question(
            self, tr("Herkennen"),
            tr(("{0} nummer(s) herkennen? Dat duurt ongeveer {1} min.\n"
                "\n"
                "Het loopt op de achtergrond: je kan intussen zoeken en luisteren, maar niets "
                "aanpassen. Er verandert niets aan je nummers: je krijgt daarna eerst een lijst "
                "om na te kijken (8). Je kan altijd stoppen en later verder gaan.")).format(len(ids), minuten),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if antwoord != QMessageBox.StandardButton.Yes:
            return
        self._herken_uitslag = None
        self.scanner = Herkenwerker(ids, fpcalc, sleutel_, self)
        self.scanner.voortgang.connect(self._herken_voortgang)
        self.scanner.klaar.connect(lambda r: setattr(self, "_herken_uitslag", r))
        self.scanner.mislukt.connect(lambda t: QMessageBox.warning(self, tr("Herkennen mislukt"), t))
        self.scanner.finished.connect(self._herken_einde)
        self._knoppen_bij_scan(True)
        self.statusBar().showMessage(tr("Herkennen ..."))
        self.scanner.start()

    def acoustid_sleutel_instellen(self):
        """Vraag de sleutel en bewaar hem. Geeft de nieuwe sleutel ('' = leeg of geannuleerd)."""
        huidig = str(self.instellingen.value("acoustid_sleutel", "") or "")
        tekst, ok = SleutelVenster.vraag(self, huidig)
        if not ok:
            return ""
        tekst = tekst.strip()
        self.instellingen.setValue("acoustid_sleutel", tekst)
        self.statusBar().showMessage(tr("AcoustID-sleutel bewaard.") if tekst
                                     else tr("AcoustID-sleutel gewist."))
        return tekst

    def _herken_voortgang(self, klaar, totaal, pad, telling):
        self.statusBar().showMessage(
            tr("Herkennen {0}/{1}: {2}  ({3} herkend, {4} niets gevonden)").format(klaar, totaal, os.path.basename(pad), telling['gevonden'], telling['geen']))

    def _herken_einde(self):
        self._scan_einde()
        r, self._herken_uitslag = self._herken_uitslag, None
        if not r:
            return
        tekst = (tr("{0}: {1} herkend, {2} niets gevonden, {3} bestand(en) onleesbaar.").format(tr('Gestopt') if r['gestopt'] else tr('Klaar'), r['gevonden'], r['geen'], r['fout']))
        if r.get("beveiligd"):
            tekst += (tr(("\n"
                "{0} bestand(en) zijn kopieerbeveiligd (DRM, meestal oude Windows Media "
                "Player-rips). Die kunnen niet herkend worden; zoek ze op met 6 en vink daar 'Ik "
                "ben zeker' aan.")).format(r['beveiligd']))
        self.statusBar().showMessage(tekst)
        if r["reden"]:
            QMessageBox.warning(self, tr("Herkennen"), f"{r['reden']}\n\n{tekst}")
        if not r["gevonden"]:
            if not r["reden"]:
                QMessageBox.information(self, tr("Herkennen"), tekst)
            return
        antwoord = QMessageBox.question(
            self, tr("Herkennen"), tr(("{0}\n"
                "\n"
                "Nu de herkende nummers nakijken?")).format(tekst),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if antwoord == QMessageBox.StandardButton.Yes:
            self.herkende_nakijken()

    def herkende_nakijken(self):
        if self.bezig():
            return
        nummers, titel = self._bereik()
        lijst = herkennen.nakijklijst(self.bib, nummers)
        if not lijst:
            QMessageBox.information(
                self, tr("Herkende nummers"),
                tr("Niets na te kijken: er is niets herkend dat nog iets invult.\n"
                "(Eerst herkennen met 7, of alles is al aangepast.)"))
            return
        venster = FoutenVenster(
            lijst, NAMEN, titel, self, kop=tr("Herkende nummers"),
            uitleg=tr("Gevonden aan het geluid (AcoustID). Aangevinkt = score van 90% of meer. "
                   "Alleen lege velden worden ingevuld; een album is altijd een gok, dus dat "
                   "vink je zelf aan."))
        if venster.exec():
            self._pas_database_aan(venster.gekozen())

    # ---------- taal ----------

    def taal_kiezen(self, code):
        """Bewaar de taal en start opnieuw op: de teksten worden bij het opstarten geladen."""
        for c, actie in self.taalacties.items():
            actie.setChecked(c == taal.taal())
        if code == taal.taal():
            return
        vraag = QMessageBox(self)
        vraag.setIcon(QMessageBox.Icon.Question)
        vraag.setWindowTitle(taal.tr_in(code, "Taal wisselen"))
        vraag.setText(taal.tr_in(code, "Music Center moet opnieuw opstarten om de taal te wisselen. "
                                       "Nu opnieuw opstarten?"))
        ja = vraag.addButton(taal.tr_in(code, "Opnieuw opstarten"), QMessageBox.ButtonRole.AcceptRole)
        vraag.addButton(taal.tr_in(code, "Annuleren"), QMessageBox.ButtonRole.RejectRole)
        vraag.exec()
        if vraag.clickedButton() is not ja:
            return
        self.instellingen.setValue("taal", code)
        self.instellingen.sync()
        os.environ.pop("MUSIC_CENTER_TAAL", None)
        argumenten = sys.argv[1:] if getattr(sys, "frozen", False) else list(sys.argv)
        if not QProcess.startDetached(sys.executable, argumenten):
            QMessageBox.warning(self, "Music Center", taal.tr_in(code, "Opnieuw opstarten lukte niet. "
                                "Sluit Music Center en start het zelf opnieuw: de taal is bewaard."))
            return
        self.close()
        QApplication.quit()

    # ---------- help ----------

    def handleiding_openen(self, hoofdstuk=None):
        """De handleiding blijft open naast het programma, zodat je kan blijven werken."""
        if getattr(self, "handleiding", None) is None:
            self.handleiding = HandleidingVenster(self)
        if hoofdstuk:
            self.handleiding.ga_naar(hoofdstuk)
        self.handleiding.show()
        self.handleiding.raise_()
        self.handleiding.activateWindow()

    def over_tonen(self):
        OverVenster(VERSIE, str(DATAMAP), self, self.handleiding_openen,
                    self.donatie_url).exec()

    # ---------- nieuwe versie ----------

    def _vraag_github(self, handmatig):
        """Vraagt op de achtergrond wat de nieuwste versie is; het antwoord komt via de melder."""
        def werk():
            try:
                versie, adres = bijwerken.zoek_nieuwere(VERSIE)
                self.melder.klaar.emit(versie, adres, "")
            except Exception as fout:  # geen internet, GitHub traag, ...
                self.melder.klaar.emit(None, None, str(fout) or type(fout).__name__)
        threading.Thread(target=werk, daemon=True).start()

    def automatisch_controleren(self):
        if not self.actie_auto.isChecked():
            return
        if bijwerken.vandaag_al_gecontroleerd(self.instellingen.value("bijwerken_laatst", "")):
            return
        self._handmatig = False
        self._vraag_github(False)

    def nu_controleren(self):
        self._handmatig = True
        self.statusBar().showMessage(tr("Controleren op een nieuwe versie ..."))
        self._vraag_github(True)

    def _controle_klaar(self, versie, adres, fout):
        handmatig = getattr(self, "_handmatig", False)
        self._handmatig = False
        if fout:
            if handmatig:
                QMessageBox.information(
                    self, tr("Nieuwe versie"), tr(("Ik kon niet controleren (geen internet of GitHub antwoordt niet).\n"
                        "\n"
                        "Je kan altijd kijken op:\n"
                        "{0}")).format(bijwerken.RELEASES))
            if handmatig:
                self.statusBar().clearMessage()
            return
        self.instellingen.setValue("bijwerken_laatst", date.today().isoformat())
        if versie:
            self.nieuwe_url = adres
            self.actie_nieuw.setText(tr("⬆ Nieuwe versie beschikbaar: {0}").format(versie))
            self.actie_nieuw.setVisible(True)
            self.statusBar().showMessage(
                tr("Music Center {0} is beschikbaar (zie het Help-menu).").format(versie))
            if handmatig:
                self.nieuwe_openen()
        else:
            self.actie_nieuw.setVisible(False)
            if handmatig:
                self.statusBar().clearMessage()
                QMessageBox.information(self, tr("Nieuwe versie"),
                                        tr("Je hebt de nieuwste versie ({0}).").format(VERSIE))

    def nieuwe_openen(self):
        """Opent de downloadpagina in je browser. Er wordt niets geinstalleerd."""
        if self.nieuwe_url:
            QDesktopServices.openUrl(QUrl(self.nieuwe_url))

    def auto_controle_zetten(self, aan):
        self.instellingen.setValue("bijwerken_automatisch", "true" if aan else "false")

    def steun_openen(self):
        """Opent de pagina voor een vrijwillige gift in je browser. Er wordt niets verstuurd."""
        if self.donatie_url:
            QDesktopServices.openUrl(QUrl(self.donatie_url))

    def _scan_einde(self):
        self.scanner.deleteLater()
        self.scanner = None
        self._knoppen_bij_scan(False)

    # ---------- afspelen ----------

    def speel_vanaf(self, rij):
        """Speel dit nummer en daarna de rest van de lijst zoals je ze nu ziet."""
        self.wachtrij = [n["id"] for n in self.model.zichtbaar]
        self.speel(self.wachtrij[rij])

    def speel(self, nummer_id):
        nummer = next((n for n in self.model.alles if n["id"] == nummer_id), None)
        if nummer is None:
            return
        self.speelt_id = nummer_id
        self.speler.stop()
        if not os.path.isfile(nummer["pad"]):
            self.nu_speelt.setText(tr("⚠ Bestand niet gevonden: {0}").format(nummer['pad']))
            return
        self.speler.setSource(QUrl.fromLocalFile(nummer["pad"]))
        self.speler.play()
        wie = f"{nummer['artiest']} - " if nummer["artiest"] else ""
        self.nu_speelt.setText(f"♪ {wie}{nummer['titel']}")

    def speel_pauze(self):
        staat = self.speler.playbackState()
        if staat == QMediaPlayer.PlaybackState.PlayingState:
            self.speler.pause()
        elif self.speelt_id is not None:
            self.speler.play()
        elif self.model.zichtbaar:
            gekozen = self.tabel.selectionModel().selectedRows()
            self.speel_vanaf(min((i.row() for i in gekozen), default=0))

    def _spring(self, stap):
        if self.speelt_id in self.wachtrij:
            plaats = self.wachtrij.index(self.speelt_id) + stap
            if 0 <= plaats < len(self.wachtrij):
                self.speel(self.wachtrij[plaats])

    def volgende(self):
        self._spring(1)

    def vorige(self):
        self._spring(-1)

    def _status_speler(self, status):
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            QTimer.singleShot(0, self.volgende)

    def _knop_bijwerken(self, staat):
        speelt = staat == QMediaPlayer.PlaybackState.PlayingState
        self.knop_speel.setIcon(self.style().standardIcon(
            QStyle.StandardPixmap.SP_MediaPause if speelt
            else QStyle.StandardPixmap.SP_MediaPlay))

    def _positie(self, ms):
        if not self.balk.isSliderDown():
            self.balk.setValue(ms)
        self.tijd_label.setText(
            f"{tijd(ms / 1000) or '0:00'} / {tijd(self.speler.duration() / 1000) or '0:00'}")

    def _speelfout(self, _fout, tekst):
        logging.warning("Afspelen mislukt: %s", tekst)
        self.nu_speelt.setText(tr("⚠ Kan dit nummer niet afspelen: {0}").format(tekst))

    # ---------- afsluiten ----------

    def closeEvent(self, gebeurtenis):
        if self.scanner:
            self.scanner.requestInterruption()
            self.scanner.wait()
        self.speler.stop()
        self.instellingen.setValue("venster", self.saveGeometry())
        self.instellingen.setValue("volume", self.volume.value())
        self.bib.sluit()
        super().closeEvent(gebeurtenis)


def main():
    DATAMAP.mkdir(exist_ok=True)
    logging.basicConfig(filename=DATAMAP / "music_center.log", level=logging.WARNING,
                        format="%(asctime)s %(levelname)s %(message)s", encoding="utf-8")
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    if sys.platform == "win32":
        try:   # eigen taakbalkgroep met het eigen icoon, ook als het via python.exe draait
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MysticFist.MusicCenter")
        except Exception:
            pass
    icoon = PROGRAMMAMAP / "hulp" / "Music-Center.ico"
    if icoon.exists():
        app.setWindowIcon(QIcon(str(icoon)))
    # de standaardknoppen van Qt (Ja/Nee, bestandsdialogen) in dezelfde taal als de rest
    QLocale.setDefault(QLocale(taal.taal()))
    qt_vertaling = QTranslator()
    if qt_vertaling.load(QLocale(taal.taal()), "qtbase", "_",
                         QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        app.installTranslator(qt_vertaling)

    def onverwachte_fout(soort, fout, spoor):
        logging.error("Onverwachte fout", exc_info=(soort, fout, spoor))
        QMessageBox.critical(None, tr("Music Center"),
                             tr(("Er ging iets mis:\n"
                                 "{0}\n"
                                 "\n"
                                 "Details staan in {1}")).format(fout, DATAMAP / 'music_center.log'))

    sys.excepthook = onverwachte_fout
    venster = MusicCenter()
    venster.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
