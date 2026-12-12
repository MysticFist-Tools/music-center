# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. Zie LICENSE en NOTICE.txt.
"""Music Center: het scherm. Starten doe je met 'Start Music Center.bat'."""

import json
import logging
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import date
from pathlib import Path

from PySide6.QtCore import (QAbstractTableModel, QEvent, QItemSelection, QItemSelectionRange,
                            QLibraryInfo, QLocale, QModelIndex, QObject, QProcess,
                            QPoint, QRect, QRectF, QSettings, QSize, QStandardPaths, Qt, QThread, QTimer, QTranslator, QUrl, Signal)
from PySide6.QtGui import (QAction, QColor, QDesktopServices, QIcon, QKeySequence, QPainter,
                           QPen, QPixmap, QShortcut)
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
    QFormLayout, QHBoxLayout, QHeaderView, QInputDialog, QLabel, QLayout, QLineEdit, QMainWindow,
    QMenu, QMessageBox, QProgressDialog, QProxyStyle, QPushButton, QSizePolicy, QSlider, QSplitter, QStyle, QTableView,
    QScrollArea, QTabWidget, QTextEdit, QToolBar, QToolButton, QVBoxLayout, QWidget)

import aanpassen
import albums
import assistent
import bijwerken
import herkennen
import kolommen
import online
import opkuisen
from bibliotheek import BEWERKBAAR, VERWIJDERDMAP, Bibliotheek
from handleiding import HandleidingVenster, OverVenster
from instellingenvenster import InstellingenVenster
from onlinevenster import OnlineVenster, op_achtergrond
from opkuisvensters import (AlbumsVenster, DubbelsVenster, FoutenVenster,
                            SchrijfwijzenVenster)
from vergelijken import voorkeur, zoektekst
from vensters import NaamVenster, TagVenster, voortgangsvenster
import taal
from taal import tr

VERSIE = "1.5"
if getattr(sys, "frozen", False):          # de versie met Python erin (MusicCenter.exe)
    PROGRAMMAMAP = Path(sys.executable).resolve().parent
else:                                       # de map boven 'broncode'
    PROGRAMMAMAP = Path(__file__).resolve().parent.parent
DATAMAP = PROGRAMMAMAP / "data"

_LICHT = {True: "#4fb26b", False: "#e36b6b", None: "#cfcfcf"}  # ja / nee / weten we niet
_LICHTEN = {}


def hoeslichten(voor, achter, bestand):
    """Een plat liggend verkeerslicht: voorkant, achterkant, in het bestand zelf."""
    sleutel = (voor, achter, bestand)
    if sleutel not in _LICHTEN:
        schaal, b, h = 2, 34, 12
        kaart = QPixmap(b * schaal, h * schaal)
        kaart.setDevicePixelRatio(schaal)
        kaart.fill(Qt.GlobalColor.transparent)
        tekenaar = QPainter(kaart)
        tekenaar.setRenderHint(QPainter.RenderHint.Antialiasing)
        tekenaar.setPen(QPen(QColor("#a8a8a8"), 0.7))  # alleen een dun randje, geen donker kader
        tekenaar.setBrush(Qt.BrushStyle.NoBrush)
        tekenaar.drawRoundedRect(QRectF(0.5, 0.5, b - 1, h - 1), 5.5, 5.5)
        tekenaar.setPen(Qt.PenStyle.NoPen)
        for i, toestand in enumerate((voor, achter, bestand)):
            tekenaar.setBrush(QColor(_LICHT[toestand]))
            tekenaar.drawEllipse(QRectF(3 + i * 10.5, 2.5, 7, 7))
        tekenaar.end()
        _LICHTEN[sleutel] = kaart
    return _LICHTEN[sleutel]

NAMEN = {"titel": tr("text_title_2"), "artiest": tr("text_artist"), "albumartiest": tr("text_album_artist"),
         "album": "Album", "nummer": tr("text_track"), "schijf": tr("text_disc_2"), "jaar": tr("text_year"),
         "genre": tr("text_genre"), "componist": tr("text_composer"), "opmerking": tr("text_comment")}


tijd = kolommen.tijd


class NummerModel(QAbstractTableModel):
    """De gegevens achter de tabel: alle nummers en welke er zichtbaar zijn."""

    def __init__(self):
        super().__init__()
        self.alles = []
        self.zichtbaar = []
        self.zoek = ""
        self.filters = {}
        # op welke kolommen gesorteerd wordt: [(kolom, volgorde), ...], de eerste telt het zwaarst
        self.kolommen = list(kolommen.STANDAARD)   # de velden die als kolom getoond worden
        self.sortering = [("artiest", Qt.SortOrder.AscendingOrder)]
        self.bib = None  # nodig om te weten of een hoes er is
        self._hoes_cache = {}

    def hoes_toestand(self, nummer):
        """(voorkant, achterkant, in bestand zelf): True / False / None (onbekend)."""
        if self.bib is None:
            return False, False, None
        sleutel = (self.bib.hoes_sleutel(nummer), os.path.dirname(nummer["pad"]))
        if sleutel not in self._hoes_cache:
            try:
                self._hoes_cache[sleutel] = (aanpassen.heeft_hoes(self.bib, [nummer], "voor"),
                                             aanpassen.heeft_hoes(self.bib, [nummer], "achter"))
            except Exception:  # een onleesbare map mag de lijst niet stoppen
                logging.exception("Hoes controleren mislukt")
                self._hoes_cache[sleutel] = (False, False)
        voor, achter = self._hoes_cache[sleutel]
        bestand = nummer.get("beeld_in_bestand")
        return voor, achter, None if bestand is None else bool(bestand)

    def laad(self, nummers):
        self._hoes_cache = {}
        for n in nummers:
            n["_zoek"] = zoektekst(" ".join(str(n[v] or "") for v in (
                "titel", "artiest", "albumartiest", "album", "genre", "jaar",
                "componist", "opmerking")) + " " + n["pad"])  # ook op mapnaam
            n.setdefault("_sleutel", {})   # filtersleutels, pas berekend als een filter ze nodig heeft
        self.alles = nummers
        self.ververs()

    def leeg_caches(self):
        """Na een wijziging aan hoezen: de hoes-controle opnieuw doen."""
        self._hoes_cache = {}
        for n in self.alles:
            n.get("_sleutel", {}).pop("hoes", None)

    def filtersleutel(self, nummer, veld):
        """Waarmee dit nummer bij het filter op 'veld' vergeleken wordt. Hoofdletters en
        leestekens tellen niet mee (zie kolommen.filtersleutel)."""
        cache = nummer.setdefault("_sleutel", {})
        if veld not in cache:
            if veld == "hoes":
                voor, achter, _ = self.hoes_toestand(nummer)
                cache[veld] = ("beide" if voor and achter else "voor" if voor
                               else "achter" if achter else "geen")
            else:
                cache[veld] = kolommen.filtersleutel(veld, nummer)
        return cache[veld]

    def past_filters(self, nummer, behalve=None):
        """Past het nummer bij alle gekozen filters (behalve eventueel dat van 'behalve')?"""
        return all(not waarde or veld == behalve or self.filtersleutel(nummer, veld) == waarde
                   for veld, waarde in self.filters.items())

    def past(self, nummer):
        return self.past_filters(nummer) and all(
            woord in nummer["_zoek"] for woord in zoektekst(self.zoek).split())

    def _waarde(self, nummer, veld):
        if veld == "hoes":
            return tuple(t is True for t in self.hoes_toestand(nummer))  # zonder hoes eerst
        return kolommen.sorteerwaarde(veld, nummer)

    def ververs(self):
        self.beginResetModel()
        lijst = [n for n in self.alles if self.past(n)]
        # wat gelijk blijft, staat per album in de juiste volgorde
        lijst.sort(key=lambda n: (zoektekst(n["album"] or ""), n["schijf"] or 0,
                                  n["nummer"] or 0, zoektekst(n["titel"])))
        # van de minst naar de meest belangrijke kolom; sorteren is stabiel, dus de
        # belangrijkste kolom heeft het laatste woord
        for veld, volgorde in reversed(self.sortering):
            lijst.sort(key=lambda n: self._waarde(n, veld),
                       reverse=volgorde == Qt.SortOrder.DescendingOrder)
        self.zichtbaar = lijst
        self.endResetModel()

    def set_kolommen(self, velden):
        """Andere kolommen tonen. De sortering blijft zoals ze was, ook op een verborgen kolom."""
        velden = kolommen.lees_keuze(",".join(velden))
        if velden == self.kolommen:
            return
        if set(velden) == set(self.kolommen):   # alleen de volgorde wijzigt: selectie blijft staan
            self.layoutAboutToBeChanged.emit()
            self.kolommen = velden
            self.layoutChanged.emit()
            return
        self.beginResetModel()
        self.kolommen = velden
        self.endResetModel()

    def sorteer_op(self, kolom, extra=False):
        """Klik op een kolomkop. Met 'extra' (Shift) komt de kolom erbij als volgende sleutel;
        een kolom die er al bij zit draait om."""
        omgekeerd = {Qt.SortOrder.AscendingOrder: Qt.SortOrder.DescendingOrder,
                     Qt.SortOrder.DescendingOrder: Qt.SortOrder.AscendingOrder}
        veld = self.kolommen[kolom]
        velden = [v for v, _ in self.sortering]
        if extra and veld in velden:
            self.sortering = [(v, omgekeerd[o] if v == veld else o) for v, o in self.sortering]
        elif extra:
            self.sortering = self.sortering + [(veld, Qt.SortOrder.AscendingOrder)]
        elif velden == [veld]:
            self.sortering = [(veld, omgekeerd[self.sortering[0][1]])]
        else:
            self.sortering = [(veld, Qt.SortOrder.AscendingOrder)]
        self.headerDataChanged.emit(Qt.Orientation.Horizontal, 0, len(self.kolommen) - 1)
        self.ververs()

    def rowCount(self, ouder=QModelIndex()):
        return 0 if ouder.isValid() else len(self.zichtbaar)

    def columnCount(self, ouder=QModelIndex()):
        return 0 if ouder.isValid() else len(self.kolommen)

    def data(self, index, rol=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        veld = self.kolommen[index.column()]
        if veld == "hoes":
            toestand = self.hoes_toestand(self.zichtbaar[index.row()])
            if rol == Qt.ItemDataRole.DecorationRole:
                return hoeslichten(*toestand)
            if rol == Qt.ItemDataRole.ToolTipRole:
                woord = {True: tr("word_yes"), False: tr("word_no"), None: tr("word_unknown")}
                return tr("text_cover_lights_tip").format(*(woord[t] for t in toestand))
            return None
        if rol == Qt.ItemDataRole.DisplayRole:
            return kolommen.weergave(veld, self.zichtbaar[index.row()])
        if rol == Qt.ItemDataRole.TextAlignmentRole and veld in kolommen.RECHTS:
            return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        return None

    def headerData(self, sectie, richting, rol=Qt.ItemDataRole.DisplayRole):
        if richting == Qt.Orientation.Horizontal and rol == Qt.ItemDataRole.DisplayRole:
            veld = self.kolommen[sectie]
            naam = kolommen.naam(veld)
            if len(self.sortering) > 1:  # meerdere sleutels: pijl en volgorde in de kop zelf
                for plaats, (sleutelveld, volgorde) in enumerate(self.sortering, 1):
                    if sleutelveld == veld:
                        pijl = "▲" if volgorde == Qt.SortOrder.AscendingOrder else "▼"
                        return f"{naam} {pijl}{plaats}"
            return naam
        return None

    def sort(self, kolom, volgorde=Qt.SortOrder.AscendingOrder):
        self.sortering = [(self.kolommen[kolom], volgorde)]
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
        self.setWindowTitle(tr("text_edit") if len(nummers) == 1
                            else tr("text_edit_tracks").format(len(nummers)))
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
                vak.setPlaceholderText(tr("placeholder_different_leave_empty_do_not"))
            self.invoer[veld] = vak
            self.begin[veld] = vak.text()
            formulier.addRow(NAMEN[veld], vak)
        uitleg = QLabel(tr("label_the_change_is_saved_in"))
        uitleg.setWordWrap(True)
        knoppen = QDialogButtonBox()
        knoppen.addButton(tr("button_save"), QDialogButtonBox.ButtonRole.AcceptRole)
        knoppen.addButton(tr("button_cancel"), QDialogButtonBox.ButtonRole.RejectRole)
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
                    QMessageBox.warning(self, tr("text_edit"), tr("msg_must_be_a_number").format(NAMEN[veld]))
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


class StroomLayout(QLayout):
    """Zet widgets naast elkaar en gaat pas naar een nieuwe regel als de breedte op is."""

    def __init__(self, tussen=6):
        super().__init__()
        self._items = []
        self._tussen = tussen
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index):
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, breedte):
        return self._leg_uit(QRect(0, 0, breedte, 0), alleen_meten=True)

    def setGeometry(self, rechthoek):
        super().setGeometry(rechthoek)
        self._leg_uit(rechthoek, alleen_meten=False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        grootte = QSize()
        for item in self._items:
            grootte = grootte.expandedTo(item.minimumSize())
        m = self.contentsMargins()
        return grootte + QSize(m.left() + m.right(), m.top() + m.bottom())

    def _leg_uit(self, rechthoek, alleen_meten):
        m = self.contentsMargins()
        vak = rechthoek.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        x, y, regelhoogte = vak.x(), vak.y(), 0
        regel = []

        def regel_afwerken():
            if alleen_meten:
                return
            for item, ix, breedte, hoogte in regel:      # in de hoogte gecentreerd
                item.setGeometry(QRect(QPoint(ix, y + (regelhoogte - hoogte) // 2),
                                       QSize(breedte, hoogte)))

        for item in self._items:
            maat = item.sizeHint()
            if regel and x + maat.width() > vak.right() + 1:
                regel_afwerken()
                regel = []
                x = vak.x()
                y += regelhoogte + self._tussen
                regelhoogte = 0
            regel.append((item, x, maat.width(), maat.height()))
            x += maat.width() + self._tussen
            regelhoogte = max(regelhoogte, maat.height())
        regel_afwerken()
        return y + regelhoogte - rechthoek.y() + m.bottom()


class Lijst(QTableView):
    """De nummerlijst; meldt het als de zichtbare breedte verandert (venster, zijpaneel, schuifbalk)."""
    breedte_veranderd = Signal()

    def viewportEvent(self, gebeurtenis):
        if gebeurtenis.type() == QEvent.Type.Resize:
            self.breedte_veranderd.emit()
        return super().viewportEvent(gebeurtenis)


class KeuzelijstStijl(QProxyStyle):
    """Dezelfde stijl als de rest van het programma, maar een uitklaplijst opent onder de
    keuzelijst en toont een beperkt aantal regels (met schuifbalk), niet de hele schermhoogte."""

    def styleHint(self, hint, optie=None, widget=None, gegevens=None):
        if hint == QStyle.StyleHint.SH_ComboBox_Popup:
            return 0
        return super().styleHint(hint, optie, widget, gegevens)


class KlikLabel(QLabel):
    geklikt = Signal()

    def mouseReleaseEvent(self, gebeurtenis):
        if gebeurtenis.button() == Qt.MouseButton.LeftButton:
            self.geklikt.emit()
        super().mouseReleaseEvent(gebeurtenis)


class GrootBeeld(QDialog):
    """Een hoes groot, zodat je kleine letters kan lezen. De tekening schaalt mee als je het
    venster groter of kleiner maakt. Een klik wisselt tussen 'past in het venster' en 'ware
    grootte' (dan kan je scrollen); Esc sluit."""
    RUIMTE = 0.92        # deel van het scherm dat het venster in het begin mag innemen
    MAX_VERGROTING = 2   # in het begin wordt een klein beeld hooguit dubbel zo groot getoond

    def __init__(self, beeld, titel, ouder=None):
        super().__init__(ouder)
        self.setWindowTitle(titel)
        self.beeld = beeld
        self.passend = True
        scherm = (ouder.screen() if ouder is not None else QApplication.primaryScreen())
        self.beschikbaar = scherm.availableGeometry()
        self.limiet = QSize(int(self.beschikbaar.width() * self.RUIMTE),
                            int(self.beschikbaar.height() * self.RUIMTE))
        self.setMinimumSize(120, 120)
        opmaak = QVBoxLayout(self)
        opmaak.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label = KlikLabel()
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.label.setToolTip(tr("tip_big_cover_toggle"))
        self.label.geklikt.connect(self._wissel)
        self.scroll.setWidget(self.label)
        opmaak.addWidget(self.scroll)
        self._toon()

    def _wissel(self):
        self.passend = not self.passend
        self._toon()

    def _centreer(self, breed, hoog):
        self.resize(breed, hoog)
        midden = self.beschikbaar.center()
        self.move(midden.x() - breed // 2, midden.y() - hoog // 2)

    def _schaal_passend(self, grootte):
        """De tekening zo groot als het venster toelaat, met behoud van de verhoudingen."""
        if grootte.width() > 0 and grootte.height() > 0:
            self.label.setPixmap(self.beeld.scaled(
                grootte, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))

    def _toon(self):
        if self.passend:
            # het label volgt de grootte van het venster, ook als het beeld groter is
            self.label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
            self.label.setMinimumSize(1, 1)
            self.scroll.setWidgetResizable(True)
            self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            doel = self.limiet.boundedTo(self.beeld.size() * self.MAX_VERGROTING)
            doel = self.beeld.size().scaled(doel, Qt.AspectRatioMode.KeepAspectRatio)
            self._centreer(doel.width(), doel.height())
            self._schaal_passend(self.size())
        else:
            self.scroll.setWidgetResizable(False)
            self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            self.label.setPixmap(self.beeld)
            self.label.resize(self.beeld.size())
            self._centreer(min(self.beeld.width(), self.limiet.width()),
                           min(self.beeld.height(), self.limiet.height()))

    def resizeEvent(self, gebeurtenis):
        super().resizeEvent(gebeurtenis)
        if self.passend:
            self._schaal_passend(gebeurtenis.size())


class Hoes(QLabel):
    """Toont een afbeelding, netjes meeschalend. Een klik toont ze groot."""

    def __init__(self, titel_sleutel="title_cover"):
        super().__init__()
        self.beeld = QPixmap()
        self.titel_sleutel = titel_sleutel
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(240, 240)

    def toon(self, data, leeg=tr("text_no_image")):
        self.beeld = QPixmap()
        if data:
            self.beeld.loadFromData(data)
        if self.beeld.isNull():
            self.setText(leeg)
            self.setCursor(Qt.CursorShape.ArrowCursor)
            self.setToolTip("")
        else:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            self.setToolTip(tr("tip_click_to_enlarge"))
            self.schaal()

    def mouseReleaseEvent(self, gebeurtenis):
        if gebeurtenis.button() == Qt.MouseButton.LeftButton and not self.beeld.isNull():
            GrootBeeld(self.beeld, tr(self.titel_sleutel), self.window()).exec()
        super().mouseReleaseEvent(gebeurtenis)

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
    """Uitleg + invulveld voor de gratis AcoustID-sleutel. Komt vanzelf als je gaat herkennen
    zonder sleutel; anders vul je ze in via Instellingen > AcoustID."""

    UITLEG = (
        tr("text_p_b_what_for_b"))

    def __init__(self, huidig="", ouder=None):
        super().__init__(ouder)
        self.setWindowTitle(tr("title_set_acoustid_key"))
        opmaak = QVBoxLayout(self)
        opmaak.setSizeConstraint(QVBoxLayout.SizeConstraint.SetFixedSize)  # past zich aan de tekst aan
        uitleg = QLabel(self.UITLEG)
        uitleg.setWordWrap(True)
        uitleg.setTextFormat(Qt.TextFormat.RichText)
        uitleg.setMinimumWidth(560)
        opmaak.addWidget(uitleg)
        web = QPushButton(tr("button_open_the_acoustid_website"))
        web.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(ACOUSTID_AANVRAAG)))
        opmaak.addWidget(web)
        opmaak.addWidget(QLabel(tr("label_b_application_key_b")))
        self.veld = QLineEdit(huidig)
        self.veld.setPlaceholderText(tr("placeholder_paste_the_key_here"))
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


class Bijwerker(QThread):
    """Downloadt en controleert de update op de achtergrond; het scherm blijft bruikbaar."""
    voortgang = Signal(int, int)           # (bytes gedaan, bytes totaal)
    klaar = Signal(str, str, str)          # (werkmap, pakketmap, foutmelding); alles leeg = gestopt

    def __init__(self, info, programmamap, ouder=None):
        super().__init__(ouder)
        self.info = info
        self.programmamap = programmamap
        self._stop = False

    def stoppen(self):
        self._stop = True

    def run(self):
        def stap(gedaan, totaal):
            self.voortgang.emit(gedaan, totaal)
            return not self._stop
        try:
            werkmap, pakketmap = bijwerken.voorbereiden(self.info, self.programmamap, stap)
            self.klaar.emit(str(werkmap), str(pakketmap), "")
        except bijwerken.Geannuleerd:
            self.klaar.emit("", "", "")
        except Exception as fout:
            logging.getLogger(__name__).exception("Bijwerken voorbereiden mislukt")
            self.klaar.emit("", "", str(fout) or type(fout).__name__)


class MusicCenter(QMainWindow):
    def __init__(self):
        super().__init__()
        self.bib = Bibliotheek(DATAMAP)
        self.instellingen = QSettings(str(DATAMAP / "instellingen.ini"),
                                      QSettings.Format.IniFormat)
        self.scanner = None
        # opkuis-assistent: tijdens een stap werkt die op deze nummers ({"ids": None} = alles)
        self._assistent_bereik = None
        # hoe een actie afliep: "af", "half" (gestopt, geannuleerd) of None (niets te doen)
        self.stap_uitkomst = None
        self.assistent_herkent = False
        self.assistent_venster = None
        self._aanbod = None
        self.wachtrij = []       # id's in de volgorde waarin ze spelen
        self.speelt_id = None

        self.setWindowTitle(tr("title_music_center_2").format(VERSIE))
        self.resize(1250, 760)

        self.speler = QMediaPlayer(self)
        self.geluid = QAudioOutput(self)
        self.speler.setAudioOutput(self.geluid)

        self._maak_werkbalk()
        midden = QWidget()
        opmaak = QVBoxLayout(midden)
        bovenrij = QHBoxLayout()
        bovenrij.addLayout(self._maak_filters(), 1)
        self.knop_zijpaneel = self._maak_zijpaneelknop()
        bovenrij.addWidget(self.knop_zijpaneel, 0,
                           Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom)
        opmaak.addLayout(bovenrij)
        self.splitter = QSplitter()
        self.splitter.addWidget(self._maak_tabel())
        self.zijpaneel = self._maak_zijpaneel()
        self.splitter.addWidget(self.zijpaneel)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setSizes([930, 320])
        self._zij_maten = [930, 320]      # de verdeling zoals ze was toen het paneel nog zichtbaar was
        self.zijpaneel_aan = True
        opmaak.addWidget(self.splitter, 1)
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
        if str(self.instellingen.value("zijpaneel", "true")).lower() == "false":
            self.zijpaneel_tonen(False, bewaren=False)
        else:
            self.zijpaneel_tonen(True, bewaren=False)   # zet de pijl en de tip goed

        self.herlaad()
        if self.bib.opnieuw_te_lezen:
            QTimer.singleShot(0, self.inlezen)
        QTimer.singleShot(4000, self.automatisch_controleren)
        vorige = str(self.instellingen.value("laatst_gestarte_versie", "") or "")
        if vorige and vorige != VERSIE and bijwerken.is_nieuwer(VERSIE, vorige):
            self.statusBar().showMessage(tr("status_updated_to").format(VERSIE), 20000)
        self.instellingen.setValue("laatst_gestarte_versie", VERSIE)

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
        self.actie_toevoegen = self._actie(tr("action_add_folder"), self.map_toevoegen)
        self.actie_inlezen = self._actie(tr("action_rescan"), self.inlezen, "F5")
        self.actie_verwijderen = self._actie(tr("action_remove_folder"), self.map_verwijderen)
        self.actie_bewerken = self._actie(tr("action_edit"), self.bewerken, "F2")
        self.actie_weg = self._actie(tr("action_delete"), self.nummers_verwijderen)
        self.actie_albums = self._actie(tr("action_1_check_and_complete_albums"), self.albums_nakijken)
        self.actie_fouten = self._actie(tr("action_2_find_faulty_info"), self.foute_info)
        self.actie_schrijfwijzen = self._actie(tr("action_3_make_spellings_consistent"),
                                               self.gelijktrekken)
        self.actie_dubbels = self._actie(tr("action_4_find_duplicate_tracks"), self.dubbels)
        self.actie_schrijven = self._actie(tr("action_9_write_to_files"), self.schrijven)
        self.actie_namen = self._actie(tr("action_10_names_and_folders"), self.namen_en_mappen)
        self.actie_uithalen = self._actie(tr("action_5_extract_covers_from_the"),
                                          self.hoezen_uithalen)
        self.actie_online = self._actie(tr("action_6_look_up_info_and"),
                                        self.online_zoeken)
        self.actie_herkennen = self._actie(tr("action_7_recognise_tracks_by_sound"),
                                           self.herkennen_starten)
        self.actie_herkend = self._actie(tr("action_8_check_recognised_tracks"),
                                         self.herkende_nakijken)
        self.actie_hoezen_opruimen = self._actie(tr("action_11_clean_up_own_cover_copies"),
                                                 self.hoezen_opruimen)
        self.actie_ongedaan = self._actie(tr("action_undo"), self.ongedaan)
        self.actie_assistent = self._actie(tr("action_cleanup_assistant"), self.assistent_openen)
        self.actie_stop_inlezen = self._actie(tr("action_stop"), self.stop_inlezen)
        self.actie_stop_inlezen.setVisible(False)
        self.actie_handleiding = self._actie(tr("action_manual"), self.handleiding_openen, "F1")
        self.actie_over = self._actie(tr("action_about_music_center"), self.over_tonen)
        # eerst 'Controleren op updates'; zodra er een nieuwere versie is, wordt dit dezelfde
        # tekst als op de oranje knop ('Versie x.x.x beschikbaar') en opent het de downloadpagina
        self.actie_controle = self._actie(tr("action_check_for_a_new_version"),
                                          self.controle_of_nieuwe)
        self.actie_website = self._actie(
            tr("action_visit_website"), lambda: self._open_adres(bijwerken.WEBSITE))
        self.actie_versies = self._actie(
            tr("action_updates_versions"), lambda: self._open_adres(bijwerken.RELEASES))
        self.actie_probleem = self._actie(
            tr("action_report_a_problem"), lambda: self._open_adres(bijwerken.PROBLEMEN))
        self.auto_aan = str(self.instellingen.value("bijwerken_automatisch", "true")).lower() != "false"
        self.update_frequentie = bijwerken.lees_frequentie(self.instellingen.value("bijwerken_frequentie", ""))
        self.actie_instellingen = self._actie(tr("action_settings"), self.instellingen_openen)
        self.actie_exporteren = self._actie(tr("action_export_overview_to_text_file"), self.lijst_exporteren)
        self.nieuwe_url = ""
        self._update_info = None
        self._bijwerker = None
        self._bijwerk_venster = None
        self.melder = UpdateMelder(self)
        self.melder.klaar.connect(self._controle_klaar)
        self.donatie_url = donatie_adres(PROGRAMMAMAP)
        self.actie_steun = self._actie(tr("action_support_music_center_voluntary"), self.steun_openen)
        # links: Bestand (de mappen van je collectie) en Liedjes (de gekozen nummers)
        bestandmenu = QMenu(self)
        bestandmenu.addActions([self.actie_toevoegen, self.actie_verwijderen])
        bestandmenu.addSeparator()
        bestandmenu.addAction(self.actie_inlezen)
        bestandmenu.addSeparator()
        bestandmenu.addAction(self.actie_exporteren)
        bestandmenu.addSeparator()
        bestandmenu.addAction(self.actie_instellingen)
        self.knop_bestand = QToolButton()
        self.knop_bestand.setText(tr("text_file"))
        self.knop_bestand.setMenu(bestandmenu)
        self.knop_bestand.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        balk.addWidget(self.knop_bestand)
        liedjesmenu = QMenu(self)
        liedjesmenu.addActions([self.actie_bewerken, self.actie_weg])
        self.knop_liedjes = QToolButton()
        self.knop_liedjes.setText(tr("text_songs"))
        self.knop_liedjes.setMenu(liedjesmenu)
        self.knop_liedjes.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        balk.addWidget(self.knop_liedjes)
        menu = QMenu(self)
        # bovenaan: de assistent die alles in de goede volgorde aanbiedt
        menu.addAction(self.actie_assistent)
        # rubrieken; een nieuwe actie krijgt gewoon het volgende nummer in zijn rubriek
        menu.addSection(tr("text_clean_up"))
        menu.addActions([self.actie_albums, self.actie_fouten,
                         self.actie_schrijfwijzen, self.actie_dubbels])
        menu.addSection(tr("text_complete"))
        menu.addActions([self.actie_uithalen, self.actie_online,
                         self.actie_herkennen, self.actie_herkend])
        menu.addSection(tr("text_to_your_files"))
        menu.addActions([self.actie_schrijven, self.actie_namen])
        menu.addSection(tr("text_maintenance"))
        menu.addAction(self.actie_hoezen_opruimen)
        self.knop_acties = QToolButton()
        self.knop_acties.setText(tr("text_actions"))
        self.knop_acties.setMenu(menu)
        self.knop_acties.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        balk.addWidget(self.knop_acties)
        # ook als aparte knop: wie de handleiding niet leest, ziet hem zo toch
        self.knop_assistent = QToolButton()
        self.knop_assistent.setDefaultAction(self.actie_assistent)
        self.knop_assistent.setToolTip(tr("tooltip_cleanup_assistant"))
        balk.addWidget(self.knop_assistent)
        balk.addAction(self.actie_ongedaan)
        balk.addAction(self.actie_stop_inlezen)
        # helemaal rechts: het Help-menu, zoals in de meeste programma's
        afstand = QWidget()
        afstand.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        balk.addWidget(afstand)
        helpmenu = QMenu(self)
        helpmenu.addAction(self.actie_handleiding)
        helpmenu.addSeparator()
        helpmenu.addActions([self.actie_website, self.actie_versies, self.actie_probleem])
        if self.donatie_url:  # zonder link in hulp\\donatie.txt is er geen 'Steun'
            helpmenu.addAction(self.actie_steun)
        helpmenu.addSeparator()
        helpmenu.addAction(self.actie_controle)
        helpmenu.addSeparator()
        helpmenu.addAction(self.actie_over)
        # opvallende knop als er een nieuwere versie is (blijft weg zolang je de nieuwste hebt)
        self.knop_nieuw = QToolButton()
        self.knop_nieuw.setStyleSheet(
            "QToolButton { background-color: #f28c28; color: white; font-weight: bold;"
            " border-radius: 4px; padding: 3px 10px; }"
            "QToolButton:hover { background-color: #d97a1c; }")
        self.knop_nieuw.setToolTip(tr("tip_update_now"))
        self.knop_nieuw.clicked.connect(self.update_starten)
        self.actie_knop_nieuw = balk.addWidget(self.knop_nieuw)
        self.actie_knop_nieuw.setVisible(False)
        namen = taal.talennamen()
        if len(namen) > 1:  # de taalkeuze staat naast Help; de talen komen uit de map 'talen'
            taalmenu = QMenu(self)
            self.taalacties = {}
            for code, taalnaam in namen.items():
                actie = taalmenu.addAction(taalnaam)
                actie.setCheckable(True)
                actie.setChecked(code == taal.taal())
                actie.triggered.connect(lambda _=False, c=code: self.taal_kiezen(c))
                self.taalacties[code] = actie
            self.knop_taal = QToolButton()
            self.knop_taal.setText("🌐 " + namen.get(taal.taal(), taal.taal()))
            self.knop_taal.setMenu(taalmenu)
            self.knop_taal.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
            balk.addWidget(self.knop_taal)
        self.knop_help = QToolButton()
        self.knop_help.setText(tr("text_help"))
        self.knop_help.setMenu(helpmenu)
        self.knop_help.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        balk.addWidget(self.knop_help)

    ZOEKVAK_BREEDTE = 260       # het zoekvak blijft op deze breedte (in beeldpunten)
    KEUZE_BREEDTE = 12  # breedte van een keuzelijst, in tekens
    ZICHTBARE_REGELS = 15       # regels die een uitklaplijst tegelijk toont
    MAX_UITKLAP_BREEDTE = 340   # hoe breed een uitklaplijst hooguit wordt (in beeldpunten)

    def _maak_filters(self):
        self.filterbox = QVBoxLayout()
        self.filterrij = StroomLayout()          # zoekvak, keuzelijsten en Wissen: zo veel mogelijk op één rij
        self.zoekvak = QLineEdit()
        self.zoekvak.setPlaceholderText(tr("placeholder_search_by_title_artist_album"))
        self.zoekvak.setClearButtonEnabled(True)
        self.zoekvak.setFixedWidth(self.ZOEKVAK_BREEDTE)
        self.zoekvak.textChanged.connect(lambda _: self.filter_toepassen())
        self.filterrij.addWidget(self.zoekvak)
        self.wisknop = QPushButton(tr("button_clear"))
        self.wisknop.clicked.connect(self.filters_wissen)
        self.filterbox.addLayout(self.filterrij)
        self.keuzes = {}
        self.filtervelden = []
        self._keuzestijl = KeuzelijstStijl()     # één stijl voor alle keuzelijsten (blijft bewaard)
        self._filters_opbouwen(kolommen.lees_filters(self.instellingen.value("filters", None)))
        return self.filterbox

    def _leeg_layout(self, opmaak):
        while opmaak.count():
            item = opmaak.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()
            elif item.layout() is not None:
                self._leeg_layout(item.layout())
                item.layout().deleteLater()

    def _alle_tekst(self, veld):
        oud = {"artiest": "item_all_artists", "album": "item_all_albums",
               "genre": "item_all_genres", "jaar": "item_all_years"}
        if veld in oud:
            return tr(oud[veld])
        return tr("item_filter_all").format(kolommen.naam(veld))

    def _filters_opbouwen(self, velden):
        """Maakt de keuzelijsten voor deze velden (de lijsten zelf worden gevuld door vul_keuzes)."""
        for oud in list(self.keuzes.values()):
            self.filterrij.removeWidget(oud)
            oud.deleteLater()
        self.filterrij.removeWidget(self.wisknop)
        self.keuzes = {}
        self.filtervelden = list(velden)
        for veld in velden:
            keuze = QComboBox()
            keuze.setStyle(self._keuzestijl)
            keuze.setMaxVisibleItems(self.ZICHTBARE_REGELS)
            keuze.setSizeAdjustPolicy(
                QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            keuze.setMinimumContentsLength(self.KEUZE_BREEDTE)   # smal: elke lijst even breed
            keuze.setProperty("alle", self._alle_tekst(veld))
            keuze.activated.connect(lambda _, v=veld: self.filter_gekozen(v))
            self.keuzes[veld] = keuze
            self.filterrij.addWidget(keuze)
        self.filterrij.addWidget(self.wisknop)    # Wissen staat altijd achteraan
        self.filterrij.invalidate()

    def _kop_geklikt(self, kolom):
        extra = bool(QApplication.keyboardModifiers() & Qt.KeyboardModifier.ShiftModifier)
        self.model.sorteer_op(kolom, extra)
        kop = self.tabel.horizontalHeader()
        eerste, volgorde = self.model.sortering[0]
        kop.blockSignals(True)
        if eerste in self.model.kolommen:
            kop.setSortIndicator(self.model.kolommen.index(eerste), volgorde)
        kop.blockSignals(False)
        kop.setSortIndicatorShown(len(self.model.sortering) == 1)  # anders staat het in de koppen

    def _maak_tabel(self):
        self.model = NummerModel()
        self.model.bib = self.bib
        self.tabel = Lijst()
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
        kop.setStretchLastSection(False)      # de breedtes verdelen we zelf (kolommen.verdeel)
        # we sorteren zelf: een klik sorteert op die kolom, Shift+klik voegt een kolom toe
        self.tabel.setSortingEnabled(False)
        kop.setSectionsClickable(True)
        kop.setSectionsMovable(True)          # kolommen versleep je in de kop zelf
        kop.setSortIndicatorShown(True)
        self._kolommen_bezig = False
        self._verdelen_bezig = False
        self._verdelen_gepland = False
        # oude, vaste kolombreedtes (uit een eerdere opzet) zijn niet meer van toepassing
        self.instellingen.beginGroup("kolombreedte")
        self.instellingen.remove("")
        self.instellingen.endGroup()
        self._eigen_breedtes = {}             # alleen kolommen die de gebruiker zelf versleepte
        for veld in kolommen.VELDEN:
            waarde = self.instellingen.value(f"eigenbreedte/{veld}", None)
            try:
                self._eigen_breedtes[veld] = int(waarde)
            except (TypeError, ValueError):
                pass
        self._kolommen_toepassen()
        kop.sectionMoved.connect(self._kolom_verplaatst)
        kop.sectionResized.connect(self._kolom_gesleept)
        kop.sectionHandleDoubleClicked.connect(
            lambda i: QTimer.singleShot(0, lambda: self._eigen_breedte_vastleggen(i)))
        self.tabel.breedte_veranderd.connect(self._kolommen_verdelen_straks)
        kop.sectionClicked.connect(self._kop_geklikt)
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
        self.hoes_voor = Hoes("tab_front")
        self.hoes_achter = Hoes("tab_back")
        self.tabbladen.addTab(self.hoes_voor, tr("tab_front"))
        self.tabbladen.addTab(self.hoes_achter, tr("tab_back"))
        opmaak.addWidget(self.tabbladen, 1)
        self.knop_hoes = QPushButton(tr("button_choose_your_own_scan"))
        self.knop_hoes.clicked.connect(self.kies_hoes)
        opmaak.addWidget(self.knop_hoes)
        self.details = QTextEdit()
        self.details.setReadOnly(True)
        opmaak.addWidget(self.details, 1)
        return paneel

    def _maak_zijpaneelknop(self):
        knop = QToolButton()
        knop.setAutoRaise(True)
        knop.setFixedSize(28, 28)
        knop.setCursor(Qt.CursorShape.PointingHandCursor)
        knop.clicked.connect(lambda _=False: self.zijpaneel_tonen(not self.zijpaneel_aan))
        return knop

    def zijpaneel_tonen(self, aan, bewaren=True):
        """Toont of verbergt het paneel met de hoes en de details; de keuze blijft bewaard."""
        if not aan and self.zijpaneel_aan:
            maten = self.splitter.sizes()
            if len(maten) == 2 and maten[1] > 0:
                self._zij_maten = maten
        self.zijpaneel_aan = aan
        self.zijpaneel.setVisible(aan)
        if aan:
            self.splitter.setSizes(self._zij_maten)
        self.knop_zijpaneel.setArrowType(
            Qt.ArrowType.RightArrow if aan else Qt.ArrowType.LeftArrow)
        self.knop_zijpaneel.setToolTip(tr("tip_hide_side_panel") if aan else tr("tip_show_side_panel"))
        if bewaren:
            self.instellingen.setValue("zijpaneel", "true" if aan else "false")

    def _maak_speelbalk(self):
        buiten = QVBoxLayout()
        self.nu_speelt = QLabel(tr("label_double_click_a_track_to"))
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

        knop(QStyle.StandardPixmap.SP_MediaSkipBackward, tr("text_previous"), self.vorige)
        self.knop_speel = knop(QStyle.StandardPixmap.SP_MediaPlay, tr("text_play_pause"),
                               self.speel_pauze)
        knop(QStyle.StandardPixmap.SP_MediaStop, tr("text_stop"), self.speler.stop)
        knop(QStyle.StandardPixmap.SP_MediaSkipForward, tr("text_next"), self.volgende)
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
        self.model.leeg_caches()
        for n in nummers:
            n.setdefault("_sleutel", {})
        self.model.alles = nummers                   # de keuzelijsten kijken naar de nieuwe nummers
        self.vul_keuzes()
        self.model.laad(nummers)
        self.selecteer(gekozen)
        self.toon_aantal()

    def _keuzewaarden(self, veld, bron):
        """[(tekst, sleutel)] voor de keuzelijst van dit veld, gesorteerd."""
        if veld == "hoes":    # vaste keuzes; niets tellen, want dat vraagt alle mappen te lezen
            teksten = {"beide": tr("item_cover_both"), "voor": tr("item_cover_front_only"),
                       "achter": tr("item_cover_back_only"), "geen": tr("item_cover_none")}
            return [(teksten[k], k) for k in kolommen.HOES_SLEUTELS]
        groepen = {}
        for n in bron:
            k = self.model.filtersleutel(n, veld)
            if k:
                teller = groepen.setdefault(k, {})
                teller[n[veld]] = teller.get(n[veld], 0) + 1
        waarden = []
        for k, teller in groepen.items():
            naam = voorkeur(teller) if veld in kolommen.TEKSTFILTERS else kolommen.filtertekst(veld, k)
            waarden.append((naam, k))
        return sorted(waarden, key=lambda paar: kolommen.filtervolgorde(veld, paar[1], paar[0]))

    def vul_keuzes(self, nummers=None, behalve=None):
        """Vult de keuzelijsten. Elke lijst toont alleen wat past bij de keuzes in de andere
        lijsten; 'behalve' is de lijst waar je net in gekozen hebt."""
        nummers = self.model.alles if nummers is None else nummers
        for veld, keuze in self.keuzes.items():
            if veld == behalve:
                continue
            huidige = self.model.filters.get(veld, "")
            bron = [n for n in nummers if self.model.past_filters(n, veld)]
            keuze.clear()
            keuze.addItem(keuze.property("alle"), "")
            for naam, k in self._keuzewaarden(veld, bron):
                keuze.addItem(naam, k)
            # de uitklaplijst is zo breed als de langste regel, maar niet breder dan een maximum
            maat = keuze.fontMetrics()
            langste = max((maat.horizontalAdvance(keuze.itemText(i)) for i in range(keuze.count())),
                          default=0)
            keuze.view().setMinimumWidth(min(langste + 40, self.MAX_UITKLAP_BREEDTE))
            plaats = keuze.findData(huidige, flags=Qt.MatchFlag.MatchExactly
                                    | Qt.MatchFlag.MatchCaseSensitive)
            keuze.setCurrentIndex(max(plaats, 0))
            if plaats < 0:
                self.model.filters.pop(veld, None)

    def filter_gekozen(self, veld):
        self.model.filters[veld] = self.keuzes[veld].currentData()
        self.vul_keuzes(behalve=veld)
        self.filter_toepassen()

    def filters_instellen(self, velden):
        """Andere keuzelijsten boven de lijst (uit het instellingenvenster)."""
        velden = kolommen.lees_filters(",".join(velden))
        self.instellingen.setValue("filters", kolommen.bewaar_filters(velden))
        if velden == self.filtervelden:
            return
        self.model.filters = {v: w for v, w in self.model.filters.items() if v in velden}
        self._filters_opbouwen(velden)
        self.vul_keuzes()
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
        self.vul_keuzes()
        self.filter_toepassen()

    def toon_aantal(self):
        totaal = sum(n["duur"] or 0 for n in self.model.zichtbaar)
        if not self.bib.mappen():
            tekst = tr("text_start_with_file_add_folder")
        else:
            tekst = (tr("text_of_tracks_playing_time").format(len(self.model.zichtbaar), len(self.model.alles), tijd(totaal) or '0:00'))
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
        regels += [(tr("item_length"), tijd(nummer["duur"])),
                   (tr("item_bitrate"), tr("text_kbps").format(nummer['bitrate']) if nummer["bitrate"] else ""),
                   (tr("item_sample_rate"), f"{nummer['samplerate']} Hz" if nummer["samplerate"] else ""),
                   (tr("item_size"), f"{(nummer['grootte'] or 0) / 1048576:.1f} MB")]
        regels += list(json.loads(nummer["extra"] or "{}").items())
        regels.append((tr("item_file"), nummer["pad"]))
        self.details.setPlainText("\n".join(
            f"{naam}: {waarde}" for naam, waarde in regels if waarde not in (None, "")))

    def kies_hoes(self):
        gekozen = self.selectie()
        if not gekozen or self.bezig():
            return
        kant = "voor" if self.tabbladen.currentIndex() == 0 else "achter"
        bestand, _ = QFileDialog.getOpenFileName(
            self, tr("text_scan_of_the_side").format(kant), "", tr("text_images_jpg_jpeg_png"))
        if bestand:
            try:
                album = online.groepeer(gekozen[:1], self.model.alles)[0]
                actie = aanpassen.nieuwe_actie(self.bib)
                bron = aanpassen.zet_hoes(self.bib, actie, album, kant,
                                          Path(bestand).read_bytes())
                map_ = aanpassen.eigen_albummap(self.bib, album)
                if map_:
                    aanpassen.bewaar_in_albummap(self.bib, actie, map_, kant, bron, True)
                    aanpassen.geef_hoes_vrij(self.bib, album, kant, map_)
            except aanpassen.HoesGeweigerd as fout:
                QMessageBox.warning(self, tr("title_cover"), str(fout))
            except OSError as fout:
                QMessageBox.warning(self, tr("title_cover"), tr(("msg_could_not_save_the_image")).format(fout))
            self.toon_details()

    # ---------- bewerken ----------

    def _menu(self, punt):
        rij = self.tabel.indexAt(punt).row()
        if rij < 0:
            return
        menu = QMenu(self)
        menu.addAction(tr("action_play"), lambda: self.speel_vanaf(rij))
        bewerken = menu.addAction(tr("action_edit"), self.bewerken)
        herstel = menu.addAction(tr("action_restore_data_from_the_file"), self.herstellen)
        schrijven = menu.addAction(tr("action_write_to_files"), self.schrijven_selectie)
        namen = menu.addAction(tr("action_names_and_folders"), self.namen_en_mappen_selectie)
        uithalen = menu.addAction(tr("action_extract_covers_from_the_files"), self.hoezen_uithalen_selectie)
        zoek_online = menu.addAction(tr("action_look_up_info_and_covers"), self.online_zoeken_selectie)
        herken = menu.addAction(tr("action_recognise_by_sound_acoustid"), self.herkennen_selectie)
        weg = menu.addAction(tr("action_delete_delete"), self.nummers_verwijderen)
        for keuze in (bewerken, herstel, schrijven, namen, uithalen, zoek_online, herken, weg):
            keuze.setEnabled(not self.bezig())
        menu.addAction(tr("action_open_folder"), self.open_map)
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
            self, tr("title_restore"),
            tr("msg_delete_your_own_changes_to").format(len(gekozen)))
        if antwoord == QMessageBox.StandardButton.Yes:
            mislukt = self.bib.herstel([n["id"] for n in gekozen])
            self.herlaad()
            if mislukt:
                QMessageBox.warning(self, tr("title_restore"),
                                    tr("msg_file_s_not_reachable").format(mislukt))

    # ---------- de bestanden zelf aanpassen ----------

    def _keuze_voor_aanpassen(self):
        gekozen = self.selectie()
        if not gekozen and not self.bezig():
            QMessageBox.information(
                self, tr("title_music_center"),
                tr("msg_please_select_one_or_more"))
        return [] if self.bezig() else gekozen

    def nummers_verwijderen(self):
        gekozen = self._keuze_voor_aanpassen()
        if not gekozen:
            return
        lijst = "\n".join(os.path.basename(n["pad"]) for n in gekozen[:10])
        if len(gekozen) > 10:
            lijst += tr(("text_and_more")).format(len(gekozen) - 10)
        antwoord = QMessageBox.question(
            self, tr("title_delete"),
            tr(("msg_delete_track_s_they_go")).format(len(gekozen), lijst, VERWIJDERDMAP),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if antwoord != QMessageBox.StandardButton.Yes:
            return
        if self.speelt_id in {n["id"] for n in gekozen}:
            self._speler_loslaten()
        plaats = self.tabel.verticalScrollBar().value()
        venster, stap = voortgangsvenster(self, tr("text_deleting"), len(gekozen))
        gelukt, fouten = aanpassen.zet_dubbels_opzij(self.bib, gekozen, stap, VERWIJDERDMAP)
        venster.close()
        self._meld(tr("text_track_s_deleted").format(gelukt), fouten)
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
            QMessageBox.warning(self, tr("title_not_everything_worked"),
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
        venster, stap = voortgangsvenster(self, tr("text_comparing_files"), len(nummers))
        plan = aanpassen.plan_tags(nummers, stap)
        gestopt = venster.wasCanceled()
        venster.close()
        return None if gestopt else plan

    def _schrijf(self, nummers):
        """Voorbeeld tonen en wegschrijven. Geeft True als er geschreven is."""
        plan = self._nog_te_schrijven(nummers)
        if plan is None:
            self.stap_uitkomst = "half"
            return False
        dialoog = TagVenster(plan, NAMEN, self,
                             lambda ouder: self._hoezen_te_schrijven(ouder, nummers))
        if not dialoog.exec():
            self.stap_uitkomst = "half"
            return False
        self._speler_loslaten()
        actie = aanpassen.nieuwe_actie(self.bib)  # samen een stap om terug te draaien
        meldingen, fouten = [], []
        for taken, schrijver, wat in (
                (plan, aanpassen.schrijf_tags, tr("item_file_s_updated")),
                (dialoog.hoezen, aanpassen.schrijf_hoezen, tr("item_front_cover_s_added"))):
            if not taken:
                continue
            venster, stap = voortgangsvenster(self, tr("text_writing_files"), len(taken))
            gelukt, mislukt = schrijver(self.bib, taken, stap, actie)
            gestopt = venster.wasCanceled()
            venster.close()
            meldingen.append(f"{gelukt} {wat}.")
            fouten += mislukt
            if gestopt:
                break
        self.stap_uitkomst = "half" if gestopt else "af"
        self._meld(" ".join(meldingen), fouten)
        return True

    def _hoezen_te_schrijven(self, ouder, nummers):
        """Welke bestanden een voorkant kunnen krijgen, of None bij Stoppen."""
        venster, stap = voortgangsvenster(ouder, tr("text_checking_where_there_is_no"),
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
        venster, stap = voortgangsvenster(self, tr("text_checking_where_there_is_a"), len(gekozen))
        plan = aanpassen.plan_uithalen(self.bib, gekozen, stap)
        gestopt = venster.wasCanceled()
        venster.close()
        if gestopt:
            return
        if not plan:
            QMessageBox.information(self, tr("title_music_center"),
                                    tr("msg_these_files_contain_no_image"))
            return
        in_map = sum(len(r["in_map"]) for r in plan)
        in_programma = sum(len(r["in_programma"]) for r in plan)
        mb = sum(r["bytes"] for r in plan) / 1048576
        antwoord = QMessageBox.question(
            self, tr("title_extract_covers_from_the_files"),
            tr(("msg_extract_the_image_from_file")).format(len(plan), mb, in_map, in_programma))
        if antwoord != QMessageBox.StandardButton.Yes:
            return
        self._speler_loslaten()
        venster, stap = voortgangsvenster(self, tr("text_extracting_images_from_the_files"),
                                          len(plan))
        gelukt, fouten = aanpassen.haal_beelden_uit(self.bib, plan, stap)
        venster.close()
        self._meld(tr("text_file_s_made_without_image").format(gelukt), fouten)

    def hoezen_opruimen(self):
        """12. Eigen hoezenkopieen (data\\hoezen) wissen die al identiek in de albummap staan."""
        if self.bezig():
            return
        totaal = self.bib.db.execute("SELECT COUNT(*) FROM hoezen").fetchone()[0]
        venster, stap = voortgangsvenster(self, tr("text_checking_own_cover_copies"), max(totaal, 1))
        plan = aanpassen.plan_eigen_hoezen_opruimen(self.bib, stap)
        gestopt = venster.wasCanceled()
        venster.close()
        if gestopt:
            return
        aantal, bytes_ = aanpassen.eigen_hoezen_tellen(plan)
        if not aantal:
            QMessageBox.information(self, tr("title_clean_up_own_cover_copies"),
                                    tr("msg_own_covers_nothing_to_clean"))
            return
        dubbel = len({r["naam"] for r in plan["dubbel"]})
        antwoord = QMessageBox.question(
            self, tr("title_clean_up_own_cover_copies"),
            tr("msg_own_covers_clean_question").format(aantal, bytes_ / 1048576, dubbel,
                                                       len(plan["wees"])))
        if antwoord != QMessageBox.StandardButton.Yes:
            return
        venster, stap = voortgangsvenster(self, tr("text_cleaning_own_cover_copies"),
                                          len(plan["dubbel"]) + len(plan["wees"]))
        gewist, vrij = aanpassen.ruim_eigen_hoezen_op(self.bib, plan, stap)
        venster.close()
        self.toon_details()
        QMessageBox.information(self, tr("title_clean_up_own_cover_copies"),
                                tr("msg_own_covers_cleaned").format(gewist, vrij / 1048576))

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
            self.stap_uitkomst = "half"
            return
        if plan:
            antwoord = QMessageBox.question(
                self, tr("title_write_first"),
                tr(("msg_for_file_s_your_changes")).format(len(plan)),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel)
            if antwoord != QMessageBox.StandardButton.Yes or not self._schrijf(gekozen):
                self.stap_uitkomst = "half"
                return
            gekozen = self._op_id(ids)
            plan = self._nog_te_schrijven(gekozen)
            if plan is None:
                self.stap_uitkomst = "half"
                return
        dialoog = NaamVenster(self.bib, gekozen, self.instellingen, self,
                              [regel["id"] for regel in plan])
        if not dialoog.exec():
            self.stap_uitkomst = "half"
            return
        self._speler_loslaten()
        self.stap_uitkomst = "af"
        venster, stap = voortgangsvenster(self, tr("text_renaming"), len(dialoog.plan))
        gelukt, fouten = aanpassen.voer_namen_uit(self.bib, dialoog.plan, stap)
        venster.close()
        self._meld(tr("text_file_s_renamed_or_moved").format(gelukt), fouten)

    # ---------- opkuisen ----------

    def _bereik(self):
        """Twee of meer geselecteerd = die nummers, anders alles."""
        if self._assistent_bereik is not None:  # de assistent beslist, niet de selectie
            ids = self._assistent_bereik["ids"]
            if ids is None:
                return list(self.model.alles), tr("item_all_tracks").format(len(self.model.alles))
            gekozen = [n for n in self.model.alles if n["id"] in ids]
            return gekozen, tr("item_new_tracks").format(len(gekozen))
        gekozen = self.selectie()
        if len(gekozen) > 1:
            return gekozen, tr("item_selected_tracks").format(len(gekozen))
        return list(self.model.alles), tr("item_all_tracks").format(len(self.model.alles))

    def _pas_database_aan(self, per_nummer, melden=True):
        if not per_nummer:
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            aantal = opkuisen.pas_toe(self.bib, per_nummer, aanpassen.nieuwe_actie(self.bib))
            self.herlaad()
        finally:
            QApplication.restoreOverrideCursor()
        self.statusBar().showMessage(tr("status_track_s_changed").format(aantal))
        if not melden:
            return
        QMessageBox.information(
            self, tr("title_music_center"),
            tr(("msg_track_s_changed_in_the")).format(aantal))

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
            QMessageBox.information(self, tr("title_check_albums"), tr("msg_nothing_to_complete"))
            return
        if not venster.exec():
            self.stap_uitkomst = "half"
            return
        schrijven = venster.schrijven.isChecked()
        self._pas_database_aan(venster.gekozen(), melden=not schrijven)
        if schrijven and venster.ids():
            self._schrijf(self._op_id(venster.ids()))
        self.stap_uitkomst = "af"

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
                self, tr("text_one_time_contact_address"),
                tr("text_musicbrainz_asks_for_an_e"))
            contact = contact.strip()
            if not ok or not contact:
                self.stap_uitkomst = "half"
                return
            self.instellingen.setValue("contact", contact)
        groepen = online.groepeer(gekozen, self.model.alles)
        weggelaten = zelf = 0
        if len(groepen) > 1:  # vraag je een enkel album, dan zoeken we altijd
            groepen, weggelaten, zelf = self._zonder_hoezen_in_orde(groepen)
            if groepen is None:
                self.stap_uitkomst = "half"
                return
            if not groepen:
                QMessageBox.information(
                    self, tr("title_music_center"),
                    tr("msg_all_albums_already_handled").format(weggelaten + zelf))
                return
        venster = OnlineVenster(self.bib, online.Zoeker(contact, VERSIE), groepen, NAMEN, self)
        venster.weggelaten = weggelaten
        venster.zelf_gedaan = zelf
        venster.exec()
        # gestopt voor het laatste album: de assistent laat deze stap op half staan
        uitkomst = "af" if venster.helemaal_af else "half"
        self.stap_uitkomst = uitkomst
        if not venster.gewijzigd:
            return
        self.herlaad()
        if venster.nog_niet_in_map:
            QMessageBox.information(
                self, tr("title_covers"),
                tr(("msg_for_album_s_the_cover")).format(venster.nog_niet_in_map))
        if venster.schrijven.isChecked() and venster.aangepast:
            self._schrijf(self._op_id(venster.aangepast))
        self.stap_uitkomst = uitkomst

    def _zonder_hoezen_in_orde(self, groepen):
        """(albums waar nog iets te zoeken is, aantal met hoezen in orde, aantal door jou behandeld)."""
        venster, stap = voortgangsvenster(self, tr("text_checking_which_covers_already_exist"),
                                          len(groepen))
        gevonden = aanpassen.online_gevonden(self.bib)
        over, hoezen, zelf = [], 0, 0
        for i, leden in enumerate(groepen):
            if not stap(i):
                venster.close()
                return None, 0, 0
            if aanpassen.hoezen_in_orde(self.bib, leden, gevonden):
                hoezen += 1
            elif aanpassen.zelf_bekeken(self.bib, leden):
                zelf += 1
            else:
                over.append(leden)
        venster.close()
        return over, hoezen, zelf

    def foute_info(self):
        if self.bezig():
            return
        nummers, titel = self._bereik()
        voorstellen = opkuisen.zoek_foute_info(nummers)
        if not voorstellen:
            QMessageBox.information(self, tr("title_faulty_info"), tr("msg_nothing_suspicious_found"))
            return
        venster = FoutenVenster(voorstellen, NAMEN, titel, self)
        if venster.exec():
            self._pas_database_aan(venster.gekozen())
            self.stap_uitkomst = "af"
        else:
            self.stap_uitkomst = "half"

    def gelijktrekken(self):
        if self.bezig():
            return
        nummers, titel = self._bereik()
        venster = SchrijfwijzenVenster(nummers, NAMEN, titel, self)
        if not any(g["aan"] for groepen in venster.groepen.values() for g in groepen):
            # niets gelijk te trekken: melden in plaats van een leeg venster te tonen
            QMessageBox.information(self, tr("title_make_spellings_consistent").format(titel),
                                    tr("msg_no_spelling_differences_found"))
            self.stap_uitkomst = "af"
            return
        if venster.exec():
            self._pas_database_aan(opkuisen.wijzigingen_schrijfwijzen(venster.gekozen()))
            self.stap_uitkomst = "af"
        else:
            self.stap_uitkomst = "half"

    def dubbels(self):
        if self.bezig():
            return
        nummers, titel = self._bereik()
        venster, stap = voortgangsvenster(self, tr("text_comparing_files"), 100)
        groepen = opkuisen.zoek_dubbels(
            nummers, lambda klaar, totaal: stap(int(klaar * 100 / totaal)))
        gestopt = venster.wasCanceled()
        venster.close()
        if gestopt:
            self.stap_uitkomst = "half"
            return
        if not groepen:
            QMessageBox.information(self, tr("title_duplicate_tracks"), tr("msg_no_duplicates_found"))
            return
        dialoog = DubbelsVenster(groepen, self.beluister, titel, self)
        akkoord = dialoog.exec()
        self._speler_loslaten()
        self.stap_uitkomst = "af" if akkoord else "half"
        if akkoord:
            weg = dialoog.gekozen()
            venster, stap = voortgangsvenster(self, tr("text_setting_aside"), len(weg))
            gelukt, fouten = aanpassen.zet_dubbels_opzij(self.bib, weg, stap)
            venster.close()
            self._meld(tr("text_duplicate_s_moved_to_verwijderde").format(gelukt), fouten)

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
            QMessageBox.information(self, tr("title_undo"), tr("msg_there_is_nothing_to_undo"))
            return
        wanneer = time.strftime(tr("text_d_m_y_at_h"), time.localtime(laatste["tijd"]))
        wat = []
        if laatste["verplaatst"]:
            wat.append(tr("text_file_s_renamed_or_moved_2").format(laatste['verplaatst']))
        if laatste["opgekuist"]:
            wat.append(tr("text_track_s_cleaned_up").format(laatste['opgekuist']))
        if laatste["dubbels"]:
            wat.append(tr("text_track_s_deleted_or_set").format(laatste['dubbels']))
        if laatste["hoezen"]:
            wat.append(tr("text_cover_s_added"))
        if laatste["geschreven"]:
            wat.append(tr("text_data_written_in_file_s").format(laatste['geschreven']))
        if laatste["uitgehaald"]:
            wat.append(tr("text_image_extracted_from_file_s").format(laatste['uitgehaald']))
        if laatste["beelden"]:
            wat.append(tr("text_front_cover_set_in_file").format(laatste['beelden']))
        antwoord = QMessageBox.question(
            self, tr("title_undo"),
            tr(("msg_undo_this_action_from")).format(wanneer) + (", ".join(wat) or "restant"))
        if antwoord != QMessageBox.StandardButton.Yes:
            return
        self._speler_loslaten()
        gelukt, fouten = aanpassen.maak_ongedaan(self.bib)
        self._meld(tr("text_track_s_restored").format(gelukt) if gelukt else tr("text_restored"), fouten)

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
        pad = QFileDialog.getExistingDirectory(self, tr("text_choose_your_music_folder"))
        if pad:
            self.bib.voeg_map_toe(pad)
            self.inlezen()

    def map_verwijderen(self):
        mappen = self.bib.mappen()
        if not mappen:
            return
        pad, ok = QInputDialog.getItem(
            self, tr("text_remove_folder"),
            tr("text_which_folder_should_be_removed"),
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
                      self.actie_herkennen, self.actie_herkend,
                      self.actie_uithalen, self.actie_assistent, self.actie_hoezen_opruimen,
                      self.actie_ongedaan):
            actie.setEnabled(not bezig)
        self.actie_stop_inlezen.setVisible(bezig)
        self.toon_details()

    def inlezen(self):
        if self.bezig() or not self.bib.mappen():
            return
        self._scan_begin = time.time()
        self._scan_was_leeg = not self.model.alles
        self.scanner = Scanner(self)
        self.scanner.voortgang.connect(self._scan_voortgang)
        self.scanner.klaar.connect(self._scan_klaar)
        self.scanner.mislukt.connect(
            lambda t: QMessageBox.warning(self, tr("title_scanning_failed"), t))
        self.scanner.finished.connect(self._scan_einde)
        self._knoppen_bij_scan(True)
        self.statusBar().showMessage(tr("status_searching_for_music"))
        self.scanner.start()

    def stop_inlezen(self):
        if self.scanner:
            self.scanner.requestInterruption()

    def _scan_voortgang(self, klaar, totaal, pad):
        self.statusBar().showMessage(tr("status_scanning").format(klaar, totaal, os.path.basename(pad)))

    def _scan_klaar(self, r):
        self.herlaad()
        tekst = (tr("text_new_changed_gone_tracks_in").format(tr("text_stopped") if r['gestopt'] else tr("text_done"), r['nieuw'], r['aangepast'], r['verwijderd'], len(self.model.alles)))
        self.statusBar().showMessage(tekst)
        if r["nieuw"] and not r["gestopt"]:
            self._aanbod = r["nieuw"]  # na het inlezen de assistent aanbieden
        if r["onbereikbaar"]:
            QMessageBox.information(
                self, tr("title_not_everything_was_reachable"),
                tr("msg_i_could_not_read_these")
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
                self, tr("title_one_more_helper_program_needed"),
                tr(("msg_to_recognise_a_track_by")).format(hulpmap),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if antwoord != QMessageBox.StandardButton.Yes:
                self.stap_uitkomst = "half"
                return
            try:
                fpcalc = op_achtergrond(self, tr("text_downloading_fpcalc"),
                                        lambda: herkennen.download_fpcalc(str(hulpmap)))
            except herkennen.HerkenFout as fout:
                QMessageBox.warning(
                    self, tr("title_download_failed"),
                    tr(("msg_you_can_also_download_fpcalc")).format(fout, hulpmap))
                self.stap_uitkomst = "half"
                return
            if not fpcalc:  # je klikte op Stoppen
                self.stap_uitkomst = "half"
                return
        te_doen = herkennen.te_proberen(self.bib, gekozen)
        opnieuw = len(herkennen.te_proberen(self.bib, gekozen, opnieuw=True)) - len(te_doen)
        volledig = len(herkennen.volledige(self.bib, gekozen))
        twijfel = len(herkennen.twijfelgevallen(self.bib, gekozen))
        if not te_doen and not opnieuw and not volledig and not twijfel:
            QMessageBox.information(
                self, tr("title_recognise"),
                tr("msg_none_of_these_tracks_needs"))
            return
        sleutel_ = (str(self.instellingen.value("acoustid_sleutel", "") or "")
                    or herkennen.standaard_sleutel(str(PROGRAMMAMAP)))
        if not sleutel_:
            sleutel_ = self.acoustid_sleutel_instellen()
            if not sleutel_:
                self.stap_uitkomst = "half"
                return
        ook_opnieuw = False
        if opnieuw:
            antwoord = QMessageBox.question(
                self, tr("title_recognise"),
                tr(("msg_track_s_gave_nothing_last")).format(opnieuw),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            ook_opnieuw = antwoord == QMessageBox.StandardButton.Yes
        ook_twijfel = False
        if twijfel:
            antwoord = QMessageBox.question(
                self, tr("title_recognise"),
                tr("msg_recheck_doubtful_tracks").format(twijfel),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes)
            ook_twijfel = antwoord == QMessageBox.StandardButton.Yes
        ook_volledige = False
        if volledig:
            # standaard Nee: wie gewoon wil aanvullen, merkt er niets van
            antwoord = QMessageBox.question(
                self, tr("title_recognise"),
                tr("msg_also_recognise_complete_tracks").format(volledig),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            ook_volledige = antwoord == QMessageBox.StandardButton.Yes
        ids = [n["id"] for n in herkennen.te_proberen(self.bib, gekozen, ook_opnieuw,
                                                      ook_volledige, ook_twijfel)]
        if not ids:
            return
        minuten = max(1, round(len(ids) * 1.5 / 60))
        antwoord = QMessageBox.question(
            self, tr("title_recognise"),
            tr(("msg_recognise_track_s_that_takes")).format(len(ids), minuten),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if antwoord != QMessageBox.StandardButton.Yes:
            self.stap_uitkomst = "half"
            return
        self._herken_uitslag = None
        self.scanner = Herkenwerker(ids, fpcalc, sleutel_, self)
        self.scanner.voortgang.connect(self._herken_voortgang)
        self.scanner.klaar.connect(lambda r: setattr(self, "_herken_uitslag", r))
        self.scanner.mislukt.connect(lambda t: QMessageBox.warning(self, tr("title_recognising_failed"), t))
        self.scanner.finished.connect(self._herken_einde)
        self._knoppen_bij_scan(True)
        self.statusBar().showMessage(tr("status_recognising"))
        self.scanner.start()

    def acoustid_sleutel_instellen(self):
        """Vraag de sleutel en bewaar hem. Geeft de nieuwe sleutel ('' = leeg of geannuleerd)."""
        huidig = str(self.instellingen.value("acoustid_sleutel", "") or "")
        tekst, ok = SleutelVenster.vraag(self, huidig)
        if not ok:
            return ""
        tekst = tekst.strip()
        self.instellingen.setValue("acoustid_sleutel", tekst)
        self.statusBar().showMessage(tr("text_acoustid_key_saved") if tekst
                                     else tr("text_acoustid_key_deleted"))
        return tekst

    def _herken_voortgang(self, klaar, totaal, pad, telling):
        self.statusBar().showMessage(
            tr("status_recognising_recognised_nothing_found").format(klaar, totaal, os.path.basename(pad), telling['gevonden'], telling['geen']))

    def _herken_einde(self):
        door_assistent, self.assistent_herkent = self.assistent_herkent, False
        r, self._herken_uitslag = self._herken_uitslag, None
        if door_assistent:  # gestopt of mislukt: de stap blijft half
            self.stap_uitkomst = "af" if r and not r["gestopt"] and not r["reden"] else "half"
        self._scan_einde()
        if not r:
            return
        tekst = (tr("text_recognised_nothing_found_file_s").format(tr("text_stopped") if r['gestopt'] else tr("text_done"), r['gevonden'], r['geen'], r['fout']))
        if r.get("beveiligd"):
            tekst += (tr(("text_file_s_are_copy_protected")).format(r['beveiligd']))
        self.statusBar().showMessage(tekst)
        if r["reden"]:
            QMessageBox.warning(self, tr("title_recognise"), f"{r['reden']}\n\n{tekst}")
        if not r["gevonden"]:
            if not r["reden"]:
                QMessageBox.information(self, tr("title_recognise"), tekst)
            return
        if door_assistent:
            return  # de assistent biedt zelf stap 8 aan
        antwoord = QMessageBox.question(
            self, tr("title_recognise"), tr(("msg_check_the_recognised_tracks_now")).format(tekst),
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
                self, tr("title_recognised_tracks"),
                tr("msg_nothing_to_check_nothing_was"))
            return
        venster = FoutenVenster(
            lijst, NAMEN, titel, self, kop=tr("title_recognised_tracks"),
            uitleg=tr("text_found_by_sound_acoustid_ticked"),
            negeren=lambda weg: herkennen.negeer(self.bib, weg))
        if venster.exec():
            self._pas_database_aan(venster.gekozen())
            self.stap_uitkomst = "af"
        else:
            self.stap_uitkomst = "half"

    # ---------- taal ----------

    def taal_kiezen(self, code):
        """Bewaar de taal en start opnieuw op: de teksten worden bij het opstarten geladen."""
        for c, actie in self.taalacties.items():
            actie.setChecked(c == taal.taal())
        if code == taal.taal():
            return
        vraag = QMessageBox(self)
        vraag.setIcon(QMessageBox.Icon.Question)
        vraag.setWindowTitle(taal.tr_in(code, "title_switch_language"))
        vraag.setText(taal.tr_in(code, "msg_restart_to_switch_language"))
        ja = vraag.addButton(taal.tr_in(code, "button_restart_now"), QMessageBox.ButtonRole.AcceptRole)
        vraag.addButton(taal.tr_in(code, "button_cancel"), QMessageBox.ButtonRole.RejectRole)
        vraag.exec()
        if vraag.clickedButton() is not ja:
            return
        self.instellingen.setValue("taal", code)
        self.instellingen.sync()
        os.environ.pop("MUSIC_CENTER_TAAL", None)
        argumenten = sys.argv[1:] if getattr(sys, "frozen", False) else list(sys.argv)
        if not QProcess.startDetached(sys.executable, argumenten):
            QMessageBox.warning(self, "Music Center", taal.tr_in(code, "msg_restart_failed_language_saved"))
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
                info = bijwerken.zoek_update(VERSIE)
                self._update_info = info
                self.melder.klaar.emit(info["versie"] if info else None,
                                       info["adres"] if info else None, "")
            except Exception as fout:  # geen internet, GitHub traag, ...
                self.melder.klaar.emit(None, None, str(fout) or type(fout).__name__)
        threading.Thread(target=werk, daemon=True).start()

    def automatisch_controleren(self):
        if not bijwerken.moet_controleren(self.auto_aan, self.update_frequentie,
                                          self.instellingen.value("bijwerken_laatst", "")):
            return
        self._handmatig = False
        self._vraag_github(False)

    def nu_controleren(self):
        self._handmatig = True
        self.statusBar().showMessage(tr("status_checking_for_a_new_version"))
        self._vraag_github(True)

    def _controle_klaar(self, versie, adres, fout):
        handmatig = getattr(self, "_handmatig", False)
        self._handmatig = False
        if fout:
            if handmatig:
                QMessageBox.information(
                    self, tr("title_new_version"), tr(("msg_i_could_not_check_no")).format(bijwerken.RELEASES))
            if handmatig:
                self.statusBar().clearMessage()
            return
        self.instellingen.setValue("bijwerken_laatst", date.today().isoformat())
        if versie:
            self.nieuwe_url = adres
            self.actie_controle.setText(tr("button_version_available").format(versie))
            self.knop_nieuw.setText(tr("button_version_available").format(versie))
            self.actie_knop_nieuw.setVisible(True)
            self.statusBar().showMessage(
                tr("status_music_center_is_available_see").format(versie))
            if handmatig:
                # alleen een melding: de browser gaat pas open als je zelf op de regel in het
                # Help-menu klikt
                QMessageBox.information(
                    self, tr("title_new_version"),
                    tr(("msg_there_is_a_newer_version")).format(versie))
        else:
            self.nieuwe_url = ""
            self.actie_controle.setText(tr("action_check_for_a_new_version"))
            self.actie_knop_nieuw.setVisible(False)
            if handmatig:
                self.statusBar().clearMessage()
                QMessageBox.information(self, tr("title_new_version"),
                                        tr("msg_you_have_the_latest_version").format(VERSIE))

    def controle_of_nieuwe(self):
        """Een regel voor twee dingen: controleren, of (als er al een nieuwe is) die openen."""
        if self.nieuwe_url:
            self.update_starten()
        else:
            self.nu_controleren()

    def _open_adres(self, adres):
        """Opent een webpagina in je browser. Er wordt niets verstuurd."""
        QDesktopServices.openUrl(QUrl(adres))

    def nieuwe_openen(self):
        """Opent de downloadpagina in je browser (terugvaloptie als bijwerken niet kan)."""
        if self.nieuwe_url:
            QDesktopServices.openUrl(QUrl(self.nieuwe_url))

    # ---- bijwerken: klik op "Versie x beschikbaar"
    def update_starten(self):
        """Eerst een vraag met OK/Annuleren; bij OK downloaden, sluiten, vervangen en herstarten."""
        info = self._update_info
        if not info or self._bijwerker:
            self.nieuwe_openen()
            return
        soort = tr("text_update_kind_exe") if info["soort"] == "exe" else tr("text_update_kind_bat")
        vraag = QMessageBox(self)
        vraag.setIcon(QMessageBox.Icon.Question)
        vraag.setWindowTitle(tr("title_new_version"))
        vraag.setText(tr("msg_update_confirm").format(info["versie"], VERSIE, soort))
        ok = vraag.addButton(tr("button_ok"), QMessageBox.ButtonRole.AcceptRole)
        vraag.addButton(tr("button_cancel"), QMessageBox.ButtonRole.RejectRole)
        vraag.setDefaultButton(ok)
        vraag.exec()
        if vraag.clickedButton() is not ok:
            return
        venster = QProgressDialog(tr("text_update_downloading").format(info["versie"]),
                                  tr("button_cancel"), 0, 100, self)
        venster.setWindowTitle(tr("title_new_version"))
        venster.setWindowModality(Qt.WindowModality.WindowModal)
        venster.setMinimumDuration(0)
        venster.setAutoClose(False)
        venster.setAutoReset(False)
        venster.setValue(0)
        werker = Bijwerker(info, PROGRAMMAMAP, self)
        venster.canceled.connect(werker.stoppen)
        werker.voortgang.connect(self._update_voortgang)
        werker.klaar.connect(self._update_gedownload)
        self._bijwerker, self._bijwerk_venster = werker, venster
        venster.show()
        werker.start()

    def _update_voortgang(self, gedaan, totaal):
        venster = self._bijwerk_venster
        if venster is None:
            return
        if totaal > 0:
            venster.setMaximum(100)
            venster.setValue(min(99, gedaan * 100 // totaal))
        else:
            venster.setMaximum(0)          # onbekende grootte: draaiende balk

    def _update_gedownload(self, werkmap, pakketmap, fout):
        werker, venster = self._bijwerker, self._bijwerk_venster
        self._bijwerker = self._bijwerk_venster = None
        if werker is not None:
            werker.wait()
            werker.deleteLater()
        if venster is not None:
            venster.close()
            venster.deleteLater()
        if not werkmap:
            if fout:                       # niet gestopt door jou: er ging iets mis
                self._update_mislukt(fout)
            return
        try:
            bijwerken.start_script(werkmap, pakketmap, PROGRAMMAMAP,
                                   self._update_info["soort"], DATAMAP)
        except Exception as probleem:
            logging.getLogger(__name__).exception("Updatescript starten mislukt")
            shutil.rmtree(werkmap, ignore_errors=True)
            self._update_mislukt(str(probleem) or type(probleem).__name__)
            return
        self.close()                       # netjes afsluiten; het script wacht tot we weg zijn
        QApplication.quit()

    def _update_mislukt(self, fout):
        QMessageBox.warning(self, tr("title_new_version"), tr("msg_update_failed").format(fout))
        self.nieuwe_openen()

    def instellingen_openen(self):
        venster = InstellingenVenster(
            self, kolommen.lijst_voor_venster(self.model.kolommen, self.filtervelden,
                                              str(self.instellingen.value("rijvolgorde", "") or "")),
            taal.talennamen(), taal.taal(), self.auto_aan,
            self.update_frequentie,
            str(self.instellingen.value("acoustid_sleutel", "") or ""),
            lambda: QDesktopServices.openUrl(QUrl(ACOUSTID_AANVRAAG)))
        if venster.exec() != QDialog.DialogCode.Accepted:
            return
        self.auto_aan = venster.auto_aan()
        self.update_frequentie = bijwerken.lees_frequentie(venster.frequentie())
        self.instellingen.setValue("bijwerken_automatisch", "true" if self.auto_aan else "false")
        self.instellingen.setValue("bijwerken_frequentie", self.update_frequentie)
        rijen = venster.rijen()
        self.instellingen.setValue("rijvolgorde", kolommen.volgorde_uit_venster(rijen))
        self._kolommen_toepassen(kolommen.keuze_uit_venster(rijen))
        self.filters_instellen(kolommen.filters_uit_venster(rijen))
        nieuwe_sleutel = venster.acoustid_sleutel()
        if nieuwe_sleutel != str(self.instellingen.value("acoustid_sleutel", "") or ""):
            self.instellingen.setValue("acoustid_sleutel", nieuwe_sleutel)
            self.statusBar().showMessage(tr("text_acoustid_key_saved") if nieuwe_sleutel
                                         else tr("text_acoustid_key_deleted"))
        self.instellingen.sync()
        if venster.taalcode() != taal.taal():
            self.taal_kiezen(venster.taalcode())   # vraagt om opnieuw te starten

    def lijst_exporteren(self):
        """Schrijft het overzicht zoals het nu is (filters, sortering, kolommen) naar een tekstbestand."""
        nummers = list(self.model.zichtbaar)
        if not nummers:
            QMessageBox.information(self, tr("title_export_overview"), tr("msg_nothing_to_export"))
            return
        map_ = str(self.instellingen.value("export_map", "") or "")
        if not map_ or not os.path.isdir(map_):
            map_ = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation) \
                or str(Path.home())
        pad, _ = QFileDialog.getSaveFileName(
            self, tr("title_export_overview"), os.path.join(map_, tr("text_export_file_name")),
            tr("text_text_files_txt"))
        if not pad:
            return
        if not os.path.splitext(pad)[1]:
            pad += ".txt"
        velden = list(self.model.kolommen)
        hoestekst = {"beide": tr("item_cover_both"), "voor": tr("item_cover_front_only"),
                     "achter": tr("item_cover_back_only"), "geen": tr("item_cover_none")}
        rijen = [[hoestekst[self.model.filtersleutel(n, "hoes")] if veld == "hoes"
                  else kolommen.weergave(veld, n) for veld in velden] for n in nummers]
        tekst = kolommen.tabel_als_tekst(
            [kolommen.naam(veld) for veld in velden], rijen,
            rechts={i for i, veld in enumerate(velden) if veld in kolommen.RECHTS},
            voet=tr("text_export_count").format(len(nummers)))
        try:
            with open(pad, "w", encoding="utf-8-sig", newline="\r\n") as bestand:
                bestand.write(tekst)
        except OSError as fout:
            QMessageBox.warning(self, tr("title_export_overview"), tr("msg_export_failed").format(fout))
            return
        self.instellingen.setValue("export_map", os.path.dirname(pad))
        self.statusBar().showMessage(
            tr("status_exported_tracks").format(len(nummers), os.path.basename(pad)), 15000)

    def _kolom_gesleept(self, kolom, _oud, nieuw):
        """Een kolomrand is door de gebruiker versleept: die breedte blijft dan zoals hij het wil."""
        if self._kolommen_bezig or self._verdelen_bezig:
            return
        if not (QApplication.mouseButtons() & Qt.MouseButton.LeftButton):
            return                                  # niet door de muis: dan is het automatisch
        self._eigen_breedte_vastleggen(kolom, nieuw)

    def _eigen_breedte_vastleggen(self, kolom, breedte=None):
        if not 0 <= kolom < len(self.model.kolommen):
            return
        veld = self.model.kolommen[kolom]
        if breedte is None:
            breedte = self.tabel.horizontalHeader().sectionSize(kolom)
        self._eigen_breedtes[veld] = int(breedte)
        self.instellingen.setValue(f"eigenbreedte/{veld}", int(breedte))

    def _kolommen_verdelen_straks(self):
        """Na een wijziging van de beschikbare breedte: één keer, even later."""
        if not self._verdelen_gepland:
            self._verdelen_gepland = True
            QTimer.singleShot(0, self._kolommen_verdelen)

    def _kolommen_verdelen(self):
        """Tekstkolommen nemen de vrije ruimte; smalle kolommen (CD, Nr, Hoes ...) blijven smal."""
        self._verdelen_gepland = False
        if self._kolommen_bezig or self._verdelen_bezig:
            return
        breedtes = kolommen.verdeel(self.model.kolommen, self.tabel.viewport().width(),
                                    self._eigen_breedtes)
        kop = self.tabel.horizontalHeader()
        self._verdelen_bezig = True
        try:
            for i, b in enumerate(breedtes):
                if i < kop.count() and kop.sectionSize(i) != b:
                    self.tabel.setColumnWidth(i, b)
        finally:
            self._verdelen_bezig = False

    def _kolommen_toepassen(self, velden=None):
        """Toont de gekozen kolommen en verdeelt de breedtes. Zonder velden: lees de keuze."""
        if velden is None:
            velden = kolommen.lees_keuze(self.instellingen.value("kolommen", ""))
        kop = self.tabel.horizontalHeader()
        self._kolommen_bezig = True           # de koppen staan weer in de volgorde van het model
        for i in range(kop.count()):
            kop.moveSection(kop.visualIndex(i), i)
        self.model.set_kolommen(velden)
        self.instellingen.setValue("kolommen", kolommen.bewaar_keuze(self.model.kolommen))
        eerste, volgorde = self.model.sortering[0]
        kop.blockSignals(True)
        if eerste in self.model.kolommen:
            kop.setSortIndicator(self.model.kolommen.index(eerste), volgorde)
        kop.blockSignals(False)
        kop.setSortIndicatorShown(len(self.model.sortering) == 1 and eerste in self.model.kolommen)
        self._kolommen_bezig = False
        self._kolommen_verdelen()

    def _kolom_verplaatst(self, *_):
        """Een kolomkop is versleept: bewaar de nieuwe volgorde (na het slepen, niet erdoor)."""
        if not self._kolommen_bezig:
            QTimer.singleShot(0, self._kolom_volgorde_overnemen)

    def _kolom_volgorde_overnemen(self):
        kop = self.tabel.horizontalHeader()
        if self._kolommen_bezig or kop.count() != len(self.model.kolommen):
            return
        volgorde = [self.model.kolommen[kop.logicalIndex(v)] for v in range(kop.count())]
        if volgorde != self.model.kolommen:
            self._kolommen_toepassen(volgorde)

    def steun_openen(self):
        """Opent de pagina voor een vrijwillige gift in je browser. Er wordt niets verstuurd."""
        if self.donatie_url:
            QDesktopServices.openUrl(QUrl(self.donatie_url))

    def _scan_einde(self):
        self.scanner.deleteLater()
        self.scanner = None
        self._knoppen_bij_scan(False)
        if self._aanbod:
            self._aanbod = None
            QTimer.singleShot(300, self._bied_assistent_aan)

    # ---------- opkuis-assistent ----------

    def _voortgang_assistent(self):
        return assistent.Voortgang(str(DATAMAP / "assistent.json"))

    def _bied_assistent_aan(self):
        """Na het eerste inlezen, of als er nieuwe nummers bij zijn: de assistent aanbieden."""
        if self.bezig() or str(self.instellingen.value("assistent_aanbieden", "true")).lower() == "false":
            return
        if self.assistent_venster is not None and self.assistent_venster.isVisible():
            return
        voortgang = self._voortgang_assistent()
        if self._scan_was_leeg:
            ids, vraag = None, tr("msg_assistant_offer_first").format(len(self.model.alles))
        else:
            if voortgang.bezig and voortgang.ids is None:
                return  # er loopt al een ronde voor alles: de nieuwe zitten daar al in
            nieuw = {r[0] for r in self.bib.db.execute(
                "SELECT id FROM nummers WHERE toegevoegd >= ?", (self._scan_begin - 1,))}
            if not nieuw:
                return
            ids = nieuw | set(voortgang.ids or []) if voortgang.bezig else nieuw
            vraag = tr("msg_assistant_offer_new").format(len(nieuw))
        doos = QMessageBox(QMessageBox.Icon.Question, tr("title_cleanup_assistant"), vraag,
                           QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, self)
        doos.setDefaultButton(QMessageBox.StandardButton.Yes)
        niet_meer = QCheckBox(tr("check_do_not_offer_the_assistant_again"))
        doos.setCheckBox(niet_meer)
        antwoord = doos.exec()
        if niet_meer.isChecked():
            self.instellingen.setValue("assistent_aanbieden", "false")
        if antwoord == QMessageBox.StandardButton.Yes:
            voortgang.begin(ids)
            self._toon_assistent(voortgang)

    def assistent_openen(self):
        """Via de knop: verder waar je was, of een nieuwe ronde voor alle nummers."""
        if self.assistent_venster is not None and self.assistent_venster.isVisible():
            self.assistent_venster.raise_()
            self.assistent_venster.activateWindow()
            return
        voortgang = self._voortgang_assistent()
        if not voortgang.bezig:
            voortgang.begin(None)
        self._toon_assistent(voortgang)

    def _toon_assistent(self, voortgang):
        if self.assistent_venster is not None:
            self.assistent_venster.close()
            self.assistent_venster.deleteLater()
        self.assistent_venster = assistent.AssistentVenster(self, voortgang)
        self.assistent_venster.show()

    def assistent_stap(self, methode, ids):
        """Een actie uitvoeren voor de assistent, op zijn nummers en niet op de selectie."""
        self._assistent_bereik = {"ids": set(ids) if ids is not None else None}
        self.assistent_herkent = methode == "herkennen_starten"
        self.stap_uitkomst = None
        try:
            getattr(self, methode)()
        finally:
            self._assistent_bereik = None
            if not self.bezig():
                self.assistent_herkent = False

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
            self.nu_speelt.setText(tr("text_file_not_found_2").format(nummer['pad']))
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
        self.nu_speelt.setText(tr("text_cannot_play_this_track").format(tekst))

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
        QMessageBox.critical(None, tr("title_music_center"),
                             tr(("msg_something_went_wrong_details_are")).format(fout, DATAMAP / 'music_center.log'))

    sys.excepthook = onverwachte_fout
    venster = MusicCenter()
    venster.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
