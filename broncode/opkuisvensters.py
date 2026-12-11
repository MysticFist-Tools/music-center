# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. Zie LICENSE en NOTICE.txt.
"""De vensters bij het opkuisen: jij vinkt aan wat er mag gebeuren."""

import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QMenu, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QTreeWidget,
    QTreeWidgetItem, QVBoxLayout)

from albums import VELDEN
from opkuisen import TEKSTVELDEN, schrijfwijzen
from vergelijken import zoektekst
from taal import tr

AAN, UIT = Qt.CheckState.Checked, Qt.CheckState.Unchecked
GEGEVEN = Qt.ItemDataRole.UserRole


def _knoppen(venster, tekst):
    vak = QDialogButtonBox()
    vak.addButton(tekst, QDialogButtonBox.ButtonRole.AcceptRole).setAutoDefault(False)
    vak.addButton(tr("button_cancel"), QDialogButtonBox.ButtonRole.RejectRole)
    vak.accepted.connect(venster.accept)
    vak.rejected.connect(venster.reject)
    return vak


def _knop(tekst, functie, rij):
    knop = QPushButton(tekst)
    knop.setAutoDefault(False)
    knop.clicked.connect(lambda _=False: functie())
    rij.addWidget(knop)


class SchrijfwijzenVenster(QDialog):
    """Een rij per naam die op meerdere manieren geschreven is."""

    def __init__(self, nummers, namen, titel, ouder=None):
        super().__init__(ouder)
        self.setWindowTitle(tr("title_make_spellings_consistent").format(titel))
        self.resize(950, 620)
        self.groepen = {veld: schrijfwijzen(nummers, veld) for veld in TEKSTVELDEN}
        for groepen in self.groepen.values():
            for g in groepen:
                g["aan"] = len(g["varianten"]) > 1 or g.get("vast", False)

        opmaak = QVBoxLayout(self)
        uitleg = QLabel(tr("label_left_what_it_is_now"))
        uitleg.setWordWrap(True)
        opmaak.addWidget(uitleg)
        rij = QHBoxLayout()
        self.veld = QComboBox()
        for veld in TEKSTVELDEN:
            aantal = sum(g["aan"] for g in self.groepen[veld])
            self.veld.addItem(tr("text_with_differences").format(namen[veld], aantal), veld)
        rij.addWidget(self.veld)
        self.zoek = QLineEdit()
        self.zoek.setPlaceholderText(tr("placeholder_search_a_name"))
        rij.addWidget(self.zoek, 1)
        self.alles = QCheckBox(tr("check_also_show_names_without_differences"))
        rij.addWidget(self.alles)
        opmaak.addLayout(rij)

        self.tabel = QTableWidget(0, 3)
        self.tabel.setHorizontalHeaderLabels([tr("item_now_number_of_tracks"), tr("item_becomes"), tr("item_total")])
        self.tabel.verticalHeader().setVisible(False)
        kop = self.tabel.horizontalHeader()
        kop.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        kop.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        opmaak.addWidget(self.tabel, 1)

        onder = QHBoxLayout()
        _knop(tr("text_tick_everything_in_here"), lambda: self.vink(True), onder)
        _knop(tr("text_untick_everything_in_here"), lambda: self.vink(False), onder)
        onder.addStretch()
        onder.addWidget(_knoppen(self, tr("text_make_consistent")))
        opmaak.addLayout(onder)

        self.veld.currentIndexChanged.connect(lambda _: self.vul())
        self.zoek.textChanged.connect(lambda _: self.vul())
        self.alles.toggled.connect(lambda _: self.vul())
        self.tabel.itemChanged.connect(self._gewijzigd)
        self.vul()

    def vul(self):
        zoek = zoektekst(self.zoek.text())
        self.getoond = [
            g for g in self.groepen[self.veld.currentData()]
            if (self.alles.isChecked() or len(g["varianten"]) > 1 or g["aan"])
            and zoek in zoektekst(" ".join(g["varianten"]) + " " + g["wordt"])]
        self.tabel.blockSignals(True)
        self.tabel.setRowCount(len(self.getoond))
        for r, g in enumerate(self.getoond):
            nu = QTableWidgetItem("  |  ".join(
                f"{w} ({a})" for w, a in g["varianten"].most_common()))
            nu.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
            nu.setCheckState(AAN if g["aan"] else UIT)
            nu.setToolTip(nu.text())
            totaal = QTableWidgetItem(str(len(g["leden"])))
            totaal.setFlags(Qt.ItemFlag.ItemIsEnabled)
            self.tabel.setItem(r, 0, nu)
            self.tabel.setItem(r, 1, QTableWidgetItem(g["wordt"]))
            self.tabel.setItem(r, 2, totaal)
        self.tabel.blockSignals(False)

    def _gewijzigd(self, cel):
        g = self.getoond[cel.row()]
        if cel.column() == 0:
            g["aan"] = cel.checkState() == AAN
        elif cel.column() == 1 and cel.text().strip() != g["wordt"]:
            g["wordt"] = cel.text().strip()
            g["aan"] = True
            self.tabel.item(cel.row(), 0).setCheckState(AAN)

    def vink(self, aan):
        for r in range(self.tabel.rowCount()):
            self.tabel.item(r, 0).setCheckState(AAN if aan else UIT)

    def gekozen(self):
        return [g for groepen in self.groepen.values() for g in groepen if g["aan"]]


class FoutenVenster(QDialog):
    """Voorstellen voor foute jaartallen, vreemde tekens enzovoort."""

    def __init__(self, voorstellen, namen, titel, ouder=None, kop=tr("title_faulty_info"), uitleg=None,
                 negeren=None):
        super().__init__(ouder)
        self.setWindowTitle(f"{kop} ({titel})")
        self.resize(1300, 680)
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint)
        self.voorstellen = voorstellen
        self.namen = namen
        opmaak = QVBoxLayout(self)
        opmaak.addWidget(QLabel(
            uitleg or tr("text_ticked_fairly_sure_better_check")))
        rij = QHBoxLayout()
        self.soort = QComboBox()
        self.soort.addItem(tr("text_all_kinds").format(len(voorstellen)), "")
        for soort in sorted({v["soort"] for v in voorstellen}):
            self.soort.addItem(
                f"{soort} ({sum(v['soort'] == soort for v in voorstellen)})", soort)
        rij.addWidget(self.soort)
        _knop(tr("text_tick_those_shown"), lambda: self.vink(AAN), rij)
        _knop(tr("text_untick_those_shown"), lambda: self.vink(UIT), rij)
        rij.addStretch()
        self.negeren = negeren
        if negeren:  # voorstellen wegzetten zodat ze niet blijven terugkomen
            _knop(tr("button_ignore_unticked_shown"), self.negeer, rij)
        opmaak.addLayout(rij)

        self.boom = QTreeWidget()
        self.boom.setRootIsDecorated(False)
        self.boom.setUniformRowHeights(True)
        self.boom.setHeaderLabels([tr("item_file"), tr("item_folder"), tr("item_kind"), tr("item_now"), tr("item_becomes")])
        for kolom, breedte in enumerate([260, 200, 170, 300, 320]):
            self.boom.setColumnWidth(kolom, breedte)
        self.regels = []
        for nummer, v in enumerate(voorstellen):
            def tekst(waarden):
                return ", ".join(
                    f"{namen[veld]}: {tr("text_empty") if w in (None, '') else w}"
                    for veld, w in waarden.items())
            korte_map = os.sep.join(v["map"].split(os.sep)[-2:])
            regel = QTreeWidgetItem([v["bestand"], korte_map, v["soort"], tekst(v["oud"]),
                                     tekst(v["wijzigingen"])])
            regel.setData(0, GEGEVEN, nummer)
            regel.setCheckState(0, AAN if v["zeker"] else UIT)
            for kolom in (0, 3, 4):
                regel.setToolTip(kolom, regel.text(kolom))
            regel.setToolTip(1, v["map"])
            self.regels.append(regel)
        self.boom.addTopLevelItems(self.regels)
        opmaak.addWidget(self.boom, 1)
        opmaak.addWidget(_knoppen(self, tr("text_change")))
        self.soort.currentIndexChanged.connect(lambda _: self.filter())

    def filter(self):
        soort = self.soort.currentData()
        for regel in self.regels:
            regel.setHidden(bool(soort) and regel.text(2) != soort)

    def vink(self, stand):
        for regel in self.regels:
            if not regel.isHidden():
                regel.setCheckState(0, stand)

    def negeer(self):
        """De getoonde, niet-aangevinkte voorstellen wegzetten: ze komen niet meer terug."""
        weg = [r for r in self.regels if not r.isHidden() and r.checkState(0) != AAN]
        if not weg:
            return
        antwoord = QMessageBox.question(
            self, self.windowTitle(), tr("msg_ignore_unticked_proposals").format(len(weg)),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if antwoord != QMessageBox.StandardButton.Yes:
            return
        self.negeren([self.voorstellen[r.data(0, GEGEVEN)] for r in weg])
        for r in weg:
            self.boom.takeTopLevelItem(self.boom.indexOfTopLevelItem(r))
            self.regels.remove(r)

    def gekozen(self):
        """{nummer_id: {veld: waarde}} van alles wat aangevinkt is."""
        resultaat = {}
        for regel in self.regels:
            if regel.checkState(0) == AAN:
                v = self.voorstellen[regel.data(0, GEGEVEN)]
                resultaat.setdefault(v["id"], {}).update(v["wijzigingen"])
        return resultaat


class AlbumsVenster(QDialog):
    """Per album het eindresultaat. Geel = wordt aangepast."""

    GEEL = QBrush(QColor(255, 232, 130))
    ZWART = QBrush(QColor(0, 0, 0))

    def __init__(self, albums, namen, titel, ouder=None):
        super().__init__(ouder)
        self.setWindowTitle(tr("title_check_albums_2").format(titel))
        self.resize(1300, 700)
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint)
        self.albums = albums
        opmaak = QVBoxLayout(self)
        uitleg = QLabel(
            tr("label_you_see_what_the_album"))
        uitleg.setWordWrap(True)
        opmaak.addWidget(uitleg)
        rij = QHBoxLayout()
        self.zoek = QLineEdit()
        self.zoek.setPlaceholderText(tr("placeholder_search_an_album_artist_or"))
        rij.addWidget(self.zoek, 1)
        _knop(tr("text_tick_those_shown_without"), self.vink_veilige, rij)
        _knop(tr("text_tick_all_shown"), self.vink_alles, rij)
        _knop(tr("text_untick_those_shown"), self.uitvinken, rij)
        _knop(tr("text_expand"), lambda: self.klap(True), rij)
        _knop(tr("text_collapse"), lambda: self.klap(False), rij)
        opmaak.addLayout(rij)

        self.boom = QTreeWidget()
        self.boom.setUniformRowHeights(True)
        self.boom.setHeaderLabels([tr("item_album_file")] + [
            "CD" if v == "schijf" else tr("item_no") if v == "nummer" else namen[v] for v in VELDEN])
        for kolom, breedte in enumerate([340, 40, 40, 180, 240, 150, 200, 50]):
            self.boom.setColumnWidth(kolom, breedte)
        self.boom.setEditTriggers(QTreeWidget.EditTrigger.NoEditTriggers)
        self.regels = []
        for album in albums:
            tekst = f"{album['titel']}   —   {album['verdeling']}"
            if album["waarschuwingen"]:
                tekst += "   ⚠ " + "; ".join(album["waarschuwingen"])
            if album["opmerking"]:
                tekst += f"   ({album['opmerking']})"
            if album["ook_elders"]:
                tekst += tr("text_also_in_another_folder_duplicate")
            tekst += f"   —   {album['map']}"
            boven = QTreeWidgetItem([tekst])
            boven.setToolTip(0, tekst)
            boven.setCheckState(0, UIT)
            for r in album["regels"]:
                kind = QTreeWidgetItem([r["bestand"]] + [
                    str(r["nieuw"][v] or "") for v in VELDEN])
                kind.setFlags(kind.flags() | Qt.ItemFlag.ItemIsEditable)
                kind.setData(0, GEGEVEN, r)
                kind.setToolTip(0, r["bestand"])
                for kolom, veld in enumerate(VELDEN, 1):
                    self._markeer(kind, kolom, r["oud"][veld])
                boven.addChild(kind)
            self.regels.append(boven)
        self.boom.addTopLevelItems(self.regels)
        for boven in self.regels:
            boven.setFirstColumnSpanned(True)
        if len(self.regels) <= 3:
            self.klap(True)
        opmaak.addWidget(self.boom, 1)

        self.schrijven = QCheckBox(tr("check_then_write_straight_into_the"))
        onder = QHBoxLayout()
        onder.addWidget(self.schrijven)
        onder.addStretch()
        onder.addWidget(_knoppen(self, tr("text_change")))
        opmaak.addLayout(onder)

        self.boom.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.boom.customContextMenuRequested.connect(self._rechtermuis)
        self.zoek.textChanged.connect(self.filter)
        self.boom.itemDoubleClicked.connect(self._bewerk)
        self.boom.itemChanged.connect(self._gewijzigd)

    def _markeer(self, kind, kolom, oud):
        veranderd = kind.text(kolom) != str(oud or "")
        kind.setBackground(kolom, self.GEEL if veranderd else QBrush())
        kind.setForeground(kolom, self.ZWART if veranderd else QBrush())
        kind.setToolTip(kolom, tr("tip_was").format(oud or tr("text_empty")) if veranderd else kind.text(kolom))

    def _rechtermuis(self, punt):
        item = self.boom.itemAt(punt)
        kolom = self.boom.columnAt(punt.x())
        if not item or not item.parent() or kolom < 1:
            return
        if VELDEN[kolom - 1] in ("titel", "nummer"):  # die zijn per nummer verschillend
            return
        menu = QMenu(self)
        waarde = item.text(kolom)
        menu.addAction(tr("action_for_this_whole_album").format(waarde or tr("text_empty")),
                       lambda: self.voor_heel_album(item, kolom))
        menu.exec(self.boom.viewport().mapToGlobal(punt))

    def voor_heel_album(self, item, kolom):
        boven = item.parent()
        for i in range(boven.childCount()):
            boven.child(i).setText(kolom, item.text(kolom))

    def _bewerk(self, item, kolom):
        if kolom > 0 and item.parent():
            self.boom.editItem(item, kolom)

    def _gewijzigd(self, item, kolom):
        if kolom == 0 or not item.parent():
            return
        veld = VELDEN[kolom - 1]
        tekst = item.text(kolom).strip()
        if veld in ("schijf", "nummer") and not tekst.isdigit():
            tekst = ""
        self.boom.blockSignals(True)
        item.setText(kolom, tekst)
        self._markeer(item, kolom, item.data(0, GEGEVEN)["oud"][veld])
        item.parent().setCheckState(0, AAN)
        self.boom.blockSignals(False)

    def filter(self, tekst):
        zoek = zoektekst(tekst)
        for boven, album in zip(self.regels, self.albums):
            alles = zoektekst(boven.text(0) + " " + " ".join(
                r["bestand"] for r in album["regels"]))
            boven.setHidden(zoek not in alles)

    def vink_veilige(self):
        for boven, album in zip(self.regels, self.albums):
            if not boven.isHidden() and not album["waarschuwingen"]:
                boven.setCheckState(0, AAN)

    def vink_alles(self):
        """Ook die met een waarschuwing: kijk ze dan wel eerst even na."""
        for boven in self.regels:
            if not boven.isHidden():
                boven.setCheckState(0, AAN)

    def uitvinken(self):
        for boven in self.regels:
            if not boven.isHidden():
                boven.setCheckState(0, UIT)

    def klap(self, open_):
        for boven in self.regels:
            boven.setExpanded(open_)

    def gekozen(self):
        """{nummer_id: {veld: waarde}} van de aangevinkte albums, alleen wat verandert."""
        resultaat = {}
        for boven in self.regels:
            if boven.checkState(0) != AAN:
                continue
            for i in range(boven.childCount()):
                kind = boven.child(i)
                r = kind.data(0, GEGEVEN)
                for kolom, veld in enumerate(VELDEN, 1):
                    tekst = kind.text(kolom)
                    if tekst == str(r["oud"][veld] or ""):
                        continue
                    if veld in ("schijf", "nummer"):
                        tekst = int(tekst) if tekst else None
                    resultaat.setdefault(r["id"], {})[veld] = tekst
        return resultaat

    def ids(self):
        """Alle nummers van de aangevinkte albums."""
        return [boven.child(i).data(0, GEGEVEN)["id"] for boven in self.regels
                if boven.checkState(0) == AAN for i in range(boven.childCount())]


class DubbelsVenster(QDialog):
    """Groepen dubbele nummers. Aangevinkt = gaat naar de map met dubbels."""

    def __init__(self, groepen, beluister, titel, ouder=None):
        super().__init__(ouder)
        self.setWindowTitle(tr("title_duplicate_tracks_2").format(titel))
        self.resize(1150, 660)
        self.groepen = groepen
        opmaak = QVBoxLayout(self)
        uitleg = QLabel(
            tr("label_ticked_ones_go_away_nothing"))
        uitleg.setWordWrap(True)
        opmaak.addWidget(uitleg)
        rij = QHBoxLayout()
        self.soort = QComboBox()
        self.soort.addItem(tr("text_all_groups").format(len(groepen)), "")
        for soort in sorted({g["soort"] for g in groepen}):
            self.soort.addItem(f"{soort} ({sum(g['soort'] == soort for g in groepen)})", soort)
        rij.addWidget(self.soort)
        _knop(tr("text_shown_keep_only_the_best"), lambda: self.vink(True), rij)
        _knop(tr("text_shown_remove_nothing"), lambda: self.vink(False), rij)
        rij.addStretch()
        opmaak.addLayout(rij)

        self.boom = QTreeWidget()
        self.boom.setUniformRowHeights(True)
        self.boom.setHeaderLabels([tr("item_track_file"), tr("item_why"), "Album", tr("item_type"),
                                   "kbps", tr("item_length")])
        for kolom, breedte in enumerate([560, 170, 220, 50, 50, 50]):
            self.boom.setColumnWidth(kolom, breedte)
        self.koppen = []
        for groep in groepen:
            kop = QTreeWidgetItem([f"{groep['naam']}  ({len(groep['leden'])}x)", groep["soort"]])
            kop.setData(0, GEGEVEN, groep["soort"])
            for lid in groep["leden"]:
                n = lid["nummer"]
                minuten, seconden = divmod(int(round(n["duur"] or 0)), 60)
                regel = QTreeWidgetItem([
                    n["pad"], lid["reden"], n["album"] or "", n["formaat"],
                    str(n["bitrate"] or ""), f"{minuten}:{seconden:02}"])
                regel.setData(0, GEGEVEN, n)
                regel.setCheckState(0, AAN if lid["weg"] else UIT)
                regel.setToolTip(0, n["pad"])
                kop.addChild(regel)
            self.koppen.append(kop)
        self.boom.addTopLevelItems(self.koppen)
        self.boom.expandAll()
        opmaak.addWidget(self.boom, 1)
        self.telling = QLabel()
        opmaak.addWidget(self.telling)
        opmaak.addWidget(_knoppen(self, tr("text_remove_ticked")))

        self.soort.currentIndexChanged.connect(lambda _: self.filter())
        self.boom.itemDoubleClicked.connect(
            lambda regel, _: regel.parent() and beluister(regel.data(0, GEGEVEN)["pad"]))
        self.boom.itemChanged.connect(lambda *_: self.tel())
        self.tel()

    def filter(self):
        soort = self.soort.currentData()
        for kop in self.koppen:
            kop.setHidden(bool(soort) and kop.data(0, GEGEVEN) != soort)

    def vink(self, alleen_beste):
        self.boom.blockSignals(True)
        for kop in self.koppen:
            if not kop.isHidden():
                for i in range(kop.childCount()):  # de eerste is de beste
                    kop.child(i).setCheckState(0, AAN if alleen_beste and i else UIT)
        self.boom.blockSignals(False)
        self.boom.viewport().update()
        self.tel()

    def gekozen(self):
        return [kop.child(i).data(0, GEGEVEN) for kop in self.koppen
                for i in range(kop.childCount()) if kop.child(i).checkState(0) == AAN]

    def tel(self):
        gekozen = self.gekozen()
        mb = sum(n["grootte"] or 0 for n in gekozen) / 1048576
        self.telling.setText(tr("text_file_s_ticked_1_0f").format(len(gekozen), mb))

    def accept(self):
        for kop in self.koppen:
            if all(kop.child(i).checkState(0) == AAN for i in range(kop.childCount())):
                self.boom.scrollToItem(kop)
                QMessageBox.warning(
                    self, tr("title_duplicate_tracks"),
                    tr("msg_for_everything_is_ticked_leave").format(kop.text(0)))
                return
        gekozen = self.gekozen()
        if gekozen and QMessageBox.question(
                self, tr("title_duplicate_tracks"),
                tr("msg_move_file_s_to_verwijderde").format(len(gekozen))
        ) == QMessageBox.StandardButton.Yes:
            super().accept()
