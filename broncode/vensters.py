# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. Zie LICENSE en NOTICE.txt.
"""De vensters met een voorbeeld, voordat er iets aan je bestanden verandert."""

import os
from collections import Counter

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
    QFileDialog, QHBoxLayout, QHeaderView, QLabel, QProgressDialog, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout)

from aanpassen import PATROONVELDEN, patroon_in_taal, patroonnaam, plan_namen
from bibliotheek import valt_onder
from taal import tr

BESTANDSPATRONEN = [patroon_in_taal(p) for p in [
    "{nummer} - {titel}",
    "{artiest} - {titel}",
    "{album} - {artiest} - {titel}",
    "{jaar} - {artiest} - {album} - {titel}",
    "{titel} - {album} - {artiest}",
]]
MAPPATRONEN = [patroon_in_taal(p) for p in [
    "{albumartiest}/{album}/{cd}",
    "{albumartiest}/{album}",
    "{albumartiest}/{jaar} - {album}",
    "{genre}/{albumartiest}/{album}",
    "{jaar}/{albumartiest} - {album}",
]]
MAXIMUM_VOORBEELD = 500


def voortgangsvenster(ouder, tekst, aantal):
    """Geeft (venster, functie). De functie geeft False als je op Stoppen klikt."""
    venster = QProgressDialog(tekst, tr("text_stop"), 0, aantal, ouder)
    venster.setWindowModality(Qt.WindowModality.WindowModal)
    venster.setMinimumDuration(400)

    def stap(i):
        venster.setValue(i)
        QApplication.processEvents()
        return not venster.wasCanceled()

    return venster, stap


def _tabel(koppen, regels):
    tabel = QTableWidget(len(regels), len(koppen))
    tabel.setHorizontalHeaderLabels(koppen)
    tabel.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    tabel.verticalHeader().setVisible(False)
    tabel.setWordWrap(False)
    for r, regel in enumerate(regels):
        for k, waarde in enumerate(regel):
            cel = QTableWidgetItem(waarde)
            cel.setToolTip(waarde)
            tabel.setItem(r, k, cel)
    return tabel


def _knoppen(venster, tekst):
    vak = QDialogButtonBox()
    uitvoeren = vak.addButton(tekst, QDialogButtonBox.ButtonRole.AcceptRole)
    vak.addButton(tr("button_cancel"), QDialogButtonBox.ButtonRole.RejectRole)
    vak.accepted.connect(venster.accept)
    vak.rejected.connect(venster.reject)
    return vak, uitvoeren


class TagVenster(QDialog):
    """Toont welke gegevens in welke bestanden geschreven worden."""

    def __init__(self, plan, namen, ouder=None, zoek_hoezen=None):
        super().__init__(ouder)
        self.setWindowTitle(tr("title_write_data_into_the_files"))
        self.resize(900, 480)
        self.regels = []
        for item in plan:
            bestand = os.path.basename(item["pad"])
            if item["fout"]:
                self.regels.append((bestand, "", "", item["fout"]))
            for veld, (oud, nieuw) in item["wijzigingen"].items():
                self.regels.append((bestand, namen[veld], oud, nieuw or tr("text_clear")))
        self.aantal = sum(1 for item in plan if item["wijzigingen"])
        self.zoek_hoezen = zoek_hoezen
        self.hoezen = []  # leeg zolang het vinkje uit staat

        self.opmaak = QVBoxLayout(self)
        self.kop = QLabel()
        self.opmaak.addWidget(self.kop)
        self.tabel = _tabel([], [])
        self.opmaak.addWidget(self.tabel)
        self.voetnoot = QLabel()
        self.opmaak.addWidget(self.voetnoot)
        self.met_hoes = QCheckBox(tr("check_also_put_the_front_cover"))
        self.met_hoes.setVisible(zoek_hoezen is not None)
        self.met_hoes.toggled.connect(self._hoes_aan_uit)
        self.opmaak.addWidget(self.met_hoes)
        vak, self.uitvoeren = _knoppen(self, tr("text_write"))
        self.opmaak.addWidget(vak)
        self._toon()

    def _hoes_aan_uit(self, aan):
        self.hoezen = []
        if aan:
            gevonden = self.zoek_hoezen(self)
            if gevonden is None:  # op Stoppen geklikt
                self.met_hoes.setChecked(False)
                return
            self.hoezen = gevonden
        self._toon()

    def _toon(self):
        regels = [(os.path.basename(h["pad"]), tr("tab_front"), tr("item_no_image"),
                   tr("item_add_kb").format(h['bytes'] // 1024))
                  for h in self.hoezen[:MAXIMUM_VOORBEELD]] + self.regels
        tabel = _tabel([tr("item_file"), tr("item_field"), tr("item_now_in_the_file"), tr("item_becomes")],
                       regels[:MAXIMUM_VOORBEELD])
        tabel.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.opmaak.replaceWidget(self.tabel, tabel)
        self.tabel.hide()
        self.tabel.deleteLater()
        self.tabel = tabel

        tekst = tr("text_file_s_get_new_data").format(self.aantal)
        if self.met_hoes.isChecked():
            extra = sum(h["bytes"] for h in self.hoezen) / 1048576
            tekst += (tr("text_file_s_get_a_front").format(len(self.hoezen), extra))
        self.kop.setText(tekst)
        totaal = len(self.hoezen) + len(self.regels)
        self.voetnoot.setText(tr("text_first_of_lines").format(MAXIMUM_VOORBEELD, totaal))
        self.voetnoot.setVisible(totaal > MAXIMUM_VOORBEELD)
        self.uitvoeren.setEnabled(self.aantal > 0 or bool(self.hoezen))


class NaamVenster(QDialog):
    """Kies zelf hoe bestanden en mappen moeten heten, met een live voorbeeld."""

    def __init__(self, bib, nummers, instellingen, ouder=None, niet_in_bestand=()):
        super().__init__(ouder)
        self.bib, self.nummers, self.instellingen = bib, nummers, instellingen
        self.niet_in_bestand = set(niet_in_bestand)
        self.plan = []
        self.setWindowTitle(tr("title_names_and_folders_tracks").format(len(nummers)))
        self.resize(1000, 600)
        opmaak = QVBoxLayout(self)

        def keuze(vinkje, voorbeelden, sleutel, standaard_aan):
            rij = QHBoxLayout()
            aan = QCheckBox(vinkje)
            aan.setMinimumWidth(180)
            aan.setChecked(instellingen.value(f"{sleutel}_aan", standaard_aan) in (True, "true"))
            vak = QComboBox()
            vak.setEditable(True)
            vak.addItems(voorbeelden)
            vak.setCurrentText(instellingen.value(sleutel, voorbeelden[0]))
            vak.setEnabled(aan.isChecked())
            aan.toggled.connect(vak.setEnabled)
            aan.toggled.connect(lambda _: self.later_verversen())
            vak.currentTextChanged.connect(lambda _: self.later_verversen())
            rij.addWidget(aan)
            rij.addWidget(vak, 1)
            opmaak.addLayout(rij)
            return aan, vak

        self.naam_aan, self.naam = keuze(tr("text_rename_files"), BESTANDSPATRONEN,
                                         "bestandspatroon", True)
        self.map_aan, self.map = keuze(tr("text_arrange_in_folders"), MAPPATRONEN, "mappatroon", True)

        # waar komen de nieuwe mappen? Je muziekmap, of een map daarin (ook een nieuwe)
        doelrij = QHBoxLayout()
        self.doel_label = QLabel(tr("label_new_folders_go_in"))
        self.doel_label.setMinimumWidth(180)
        self.doel = QComboBox()
        self.doel.setEditable(True)
        muziekmappen = bib.mappen()
        self.doel.addItems(muziekmappen)
        onthouden = str(instellingen.value("doelmap", "") or "")
        if onthouden and any(valt_onder(onthouden, m) for m in muziekmappen):
            self.doel.setCurrentText(onthouden)
        elif muziekmappen:
            self.doel.setCurrentText(muziekmappen[0])
        self.doel.currentTextChanged.connect(lambda _: self.later_verversen())
        self.kies_doel = QPushButton(tr("button_choose_or_make_a_folder"))
        self.kies_doel.setAutoDefault(False)
        self.kies_doel.clicked.connect(self._kies_doelmap)
        doelrij.addWidget(self.doel_label)
        doelrij.addWidget(self.doel, 1)
        doelrij.addWidget(self.kies_doel)
        opmaak.addLayout(doelrij)
        for onderdeel in (self.doel_label, self.doel, self.kies_doel):
            onderdeel.setEnabled(self.map_aan.isChecked())
            self.map_aan.toggled.connect(onderdeel.setEnabled)

        velden = QHBoxLayout()
        velden.addWidget(QLabel(tr("label_insert")))
        self.laatste_vak = self.naam
        QApplication.instance().focusChanged.connect(self._onthoud_vak)
        for veld in PATROONVELDEN:
            knop = QPushButton(patroonnaam(veld))
            knop.setAutoDefault(False)
            knop.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            knop.clicked.connect(lambda _=False, v=veld: self._invoegen(patroonnaam(v)))
            velden.addWidget(knop)
        opmaak.addLayout(velden)

        uitleg = QLabel(tr("label_type_freely_the_data_goes"))
        uitleg.setWordWrap(True)
        opmaak.addWidget(uitleg)
        self.onbekend = QCheckBox(tr("check_only_needed_if_your_pattern"))
        self.onbekend.toggled.connect(lambda _: self.later_verversen())
        opmaak.addWidget(self.onbekend)

        self.tabel = _tabel([tr("item_now"), tr("item_becomes"), tr("item_status")], [])
        kop = self.tabel.horizontalHeader()
        kop.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        kop.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        kop.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        opmaak.addWidget(self.tabel, 1)
        self.samenvatting = QLabel()
        opmaak.addWidget(self.samenvatting)
        vak, self.uitvoeren = _knoppen(self, tr("text_rename"))
        self.uitvoeren.setAutoDefault(False)
        opmaak.addWidget(vak)

        self.wachten = QTimer(self)
        self.wachten.setSingleShot(True)
        self.wachten.timeout.connect(self.ververs)
        self.ververs()

    def _kies_doelmap(self):
        start = self.doel.currentText().strip()
        while start and not os.path.isdir(start):
            start = os.path.dirname(start)
        pad = QFileDialog.getExistingDirectory(
            self, tr("text_choose_the_folder_for_the"), start)
        if pad:
            self.doel.setCurrentText(os.path.normpath(pad))

    def _onthoud_vak(self, _oud, nieuw):
        for vak in (self.naam, self.map):
            if nieuw is vak or nieuw is vak.lineEdit():
                self.laatste_vak = vak

    def _invoegen(self, veld):
        if self.laatste_vak.isEnabled():
            self.laatste_vak.lineEdit().insert("{" + veld + "}")

    def later_verversen(self):
        """Pas rekenen als je even stopt met typen. Tot dan niet uitvoeren."""
        self.uitvoeren.setEnabled(False)
        self.wachten.start(300)

    def ververs(self):
        try:
            self.plan = plan_namen(
                self.bib, self.nummers,
                self.naam.currentText() if self.naam_aan.isChecked() else "",
                self.map.currentText() if self.map_aan.isChecked() else "",
                self.onbekend.isChecked(), self.niet_in_bestand,
                self.doel.currentText() if self.map_aan.isChecked() else "")
        except ValueError as fout:
            self.plan = []
            self.tabel.setRowCount(0)
            self.samenvatting.setText(f"⚠ {fout}")
            self.uitvoeren.setEnabled(False)
            return

        # wat al goed is, verandert niet: niet tonen (alleen tellen). Eerst wat verandert,
        # dan wat overgeslagen wordt.
        al_goed = tr("text_already_fine")
        te_tonen = ([r for r in self.plan if r["doen"]]
                    + [r for r in self.plan if not r["doen"] and r["status"] != al_goed])
        getoond = te_tonen[:MAXIMUM_VOORBEELD]
        self.tabel.setRowCount(len(getoond))
        for r, regel in enumerate(getoond):
            basis = os.path.dirname(regel["wortel"]) or regel["wortel"]
            waarden = (os.path.relpath(regel["oud"], basis),
                       os.path.relpath(regel["nieuw"], basis) if regel["doen"] else "",
                       regel["status"])
            for k, waarde in enumerate(waarden):
                cel = QTableWidgetItem(waarde)
                cel.setToolTip(waarde)
                self.tabel.setItem(r, k, cel)
        aantal = sum(r["doen"] for r in self.plan)
        tekst = tr("text_of_file_s_get_a").format(aantal, len(self.plan))
        if len(te_tonen) > MAXIMUM_VOORBEELD:
            tekst += tr("text_the_preview_shows_the_first").format(MAXIMUM_VOORBEELD)
        goed = sum(r["status"] == al_goed for r in self.plan)
        if goed:
            tekst += "\n" + tr("text_already_fine_not_shown").format(goed)
        redenen = Counter(r["status"] for r in self.plan
                          if not r["doen"] and r["status"] and r["status"] != al_goed)
        for reden, hoeveel in redenen.most_common(6):
            tekst += f"\n{hoeveel} x {reden}"
        self.samenvatting.setText(tekst)
        self.uitvoeren.setEnabled(aantal > 0)

    def accept(self):
        if self.wachten.isActive() or not any(r["doen"] for r in self.plan):
            return
        for sleutel, vak, aan in [("bestandspatroon", self.naam, self.naam_aan),
                                  ("mappatroon", self.map, self.map_aan)]:
            self.instellingen.setValue(sleutel, vak.currentText())
            self.instellingen.setValue(f"{sleutel}_aan", aan.isChecked())
        if self.map_aan.isChecked():
            self.instellingen.setValue("doelmap", self.doel.currentText().strip())
        super().accept()

    def done(self, resultaat):
        QApplication.instance().focusChanged.disconnect(self._onthoud_vak)
        super().done(resultaat)
