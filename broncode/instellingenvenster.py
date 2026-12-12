# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. Zie LICENSE en NOTICE.txt.
"""Het instellingenvenster: kolommen, taal en updates op een plek."""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPushButton, QTabWidget, QTreeWidget,
    QTreeWidgetItem, QVBoxLayout, QWidget)

import bijwerken
import kolommen
from taal import tr

# de tekstsleutels van de keuzes voor 'hoe vaak controleren'
FREQUENTIE_TEKST = {"start": "item_every_start", "dag": "item_daily",
                    "week": "item_weekly", "maand": "item_monthly"}


class InstellingenVenster(QDialog):
    def __init__(self, ouder, rijen, talen, taalcode, auto_aan, frequentie,
                 acoustid_sleutel="", open_acoustid=None):
        """rijen: [(veld, in de lijst, als filter)] (zie kolommen.lijst_voor_venster);
        talen: {code: naam}; open_acoustid opent de aanvraagpagina van AcoustID.
        Na exec() geven de methodes hieronder de nieuwe keuze."""
        super().__init__(ouder)
        self.setWindowTitle(tr("title_settings"))
        self.resize(560, 540)
        opmaak = QVBoxLayout(self)
        self.tabbladen = QTabWidget()
        opmaak.addWidget(self.tabbladen, 1)
        self.tabbladen.addTab(self._tab_kolommen(rijen), tr("tab_columns"))
        self.tabbladen.addTab(self._tab_taal(talen, taalcode), tr("tab_language"))
        self.tabbladen.addTab(self._tab_updates(auto_aan, frequentie), tr("tab_updates"))
        self.tabbladen.addTab(self._tab_acoustid(acoustid_sleutel, open_acoustid), tr("tab_acoustid"))
        knoppen = QDialogButtonBox()
        knoppen.addButton(tr("button_save"), QDialogButtonBox.ButtonRole.AcceptRole)
        knoppen.addButton(tr("button_cancel"), QDialogButtonBox.ButtonRole.RejectRole)
        knoppen.accepted.connect(self.accept)
        knoppen.rejected.connect(self.reject)
        opmaak.addWidget(knoppen)

    # ---------- kolommen en filters ----------

    def _tab_kolommen(self, rijen):
        tab = QWidget()
        opmaak = QVBoxLayout(tab)
        uitleg = QLabel(tr("text_columns_intro"))
        uitleg.setWordWrap(True)
        opmaak.addWidget(uitleg)
        rij = QHBoxLayout()
        self.lijst = QTreeWidget()
        self.lijst.setColumnCount(2)
        self.lijst.setHeaderLabels([tr("header_in_overview"), tr("header_as_filter")])
        self.lijst.setRootIsDecorated(False)
        self.lijst.setUniformRowHeights(True)
        self.lijst.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.lijst.setDefaultDropAction(Qt.DropAction.MoveAction)
        kop = self.lijst.header()
        kop.setStretchLastSection(False)
        kop.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        kop.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.lijst.itemChanged.connect(self._item_veranderd)
        # na een sleepbeweging staan de vlaggen van de verplaatste rij weer goed
        self.lijst.model().rowsInserted.connect(lambda *_: QTimer.singleShot(0, self._vlaggen_zetten))
        rij.addWidget(self.lijst, 1)
        knoppen = QVBoxLayout()
        omhoog = QPushButton(tr("button_move_up"))
        omhoog.clicked.connect(lambda: self._verplaats(-1))
        omlaag = QPushButton(tr("button_move_down"))
        omlaag.clicked.connect(lambda: self._verplaats(1))
        standaard = QPushButton(tr("button_default_columns"))
        standaard.clicked.connect(self._standaard)
        knoppen.addWidget(omhoog)
        knoppen.addWidget(omlaag)
        knoppen.addStretch(1)
        knoppen.addWidget(standaard)
        rij.addLayout(knoppen)
        opmaak.addLayout(rij, 1)
        self._vul_lijst(rijen)
        return tab

    def _standaard(self):
        self._vul_lijst(kolommen.lijst_voor_venster(kolommen.STANDAARD, kolommen.STANDAARD_FILTERS))

    def _vul_lijst(self, rijen):
        self.lijst.blockSignals(True)
        self.lijst.clear()
        for veld, in_lijst, filter_ in rijen:
            item = QTreeWidgetItem([kolommen.naam(veld), ""])
            item.setData(0, Qt.ItemDataRole.UserRole, veld)
            item.setCheckState(0, Qt.CheckState.Checked if in_lijst else Qt.CheckState.Unchecked)
            if veld in kolommen.FILTERBAAR:   # bij bestand en grootte heeft filteren geen zin
                item.setCheckState(1, Qt.CheckState.Checked if filter_ else Qt.CheckState.Unchecked)
            self.lijst.addTopLevelItem(item)
        self.lijst.blockSignals(False)
        self._vlaggen_zetten()

    def _vlaggen_zetten(self):
        for i in range(self.lijst.topLevelItemCount()):
            item = self.lijst.topLevelItem(i)
            vlaggen = item.flags() | Qt.ItemFlag.ItemIsUserCheckable
            item.setFlags(vlaggen & ~Qt.ItemFlag.ItemIsDropEnabled)   # niet op een rij laten vallen
            if item.data(0, Qt.ItemDataRole.UserRole) == kolommen.VERPLICHT:
                item.setToolTip(0, tr("tip_column_title_required"))

    def _item_veranderd(self, item, kolom):
        """Titel blijft altijd in de lijst staan."""
        if (kolom == 0 and item.data(0, Qt.ItemDataRole.UserRole) == kolommen.VERPLICHT
                and item.checkState(0) != Qt.CheckState.Checked):
            self.lijst.blockSignals(True)
            item.setCheckState(0, Qt.CheckState.Checked)
            self.lijst.blockSignals(False)

    def _verplaats(self, stap):
        item = self.lijst.currentItem()
        if item is None:
            return
        rij = self.lijst.indexOfTopLevelItem(item)
        nieuw = rij + stap
        if not 0 <= nieuw < self.lijst.topLevelItemCount():
            return
        self.lijst.takeTopLevelItem(rij)
        self.lijst.insertTopLevelItem(nieuw, item)
        self.lijst.setCurrentItem(item)

    def rijen(self):
        """De keuze: [(veld, in de lijst, als filter)] in de volgorde van het venster."""
        uitkomst = []
        for i in range(self.lijst.topLevelItemCount()):
            item = self.lijst.topLevelItem(i)
            veld = item.data(0, Qt.ItemDataRole.UserRole)
            uitkomst.append((
                veld, item.checkState(0) == Qt.CheckState.Checked,
                veld in kolommen.FILTERBAAR and item.checkState(1) == Qt.CheckState.Checked))
        return uitkomst

    # ---------- taal ----------

    def _tab_taal(self, talen, taalcode):
        tab = QWidget()
        opmaak = QFormLayout(tab)
        self.taalkeuze = QComboBox()
        for code, naam in talen.items():
            self.taalkeuze.addItem(naam, code)
        zet = self.taalkeuze.findData(taalcode)
        self.taalkeuze.setCurrentIndex(max(zet, 0))
        opmaak.addRow(tr("text_program_language"), self.taalkeuze)
        nota = QLabel(tr("text_language_restart_note"))
        nota.setWordWrap(True)
        opmaak.addRow(nota)
        return tab

    def taalcode(self):
        return self.taalkeuze.currentData()

    # ---------- updates ----------

    def _tab_updates(self, auto_aan, frequentie):
        tab = QWidget()
        opmaak = QFormLayout(tab)
        self.auto_vak = QCheckBox(tr("check_update_automatically"))
        self.auto_vak.setChecked(bool(auto_aan))
        opmaak.addRow(self.auto_vak)
        self.frequentiekeuze = QComboBox()
        for code in bijwerken.FREQUENTIES:
            self.frequentiekeuze.addItem(tr(FREQUENTIE_TEKST[code]), code)
        zet = self.frequentiekeuze.findData(bijwerken.lees_frequentie(frequentie))
        self.frequentiekeuze.setCurrentIndex(max(zet, 0))
        opmaak.addRow(tr("text_check_how_often"), self.frequentiekeuze)
        self.auto_vak.toggled.connect(self.frequentiekeuze.setEnabled)
        self.frequentiekeuze.setEnabled(self.auto_vak.isChecked())
        nota = QLabel(tr("text_update_check_note"))
        nota.setWordWrap(True)
        opmaak.addRow(nota)
        return tab

    def auto_aan(self):
        return self.auto_vak.isChecked()

    def frequentie(self):
        return self.frequentiekeuze.currentData()

    # ---------- AcoustID ----------

    def _tab_acoustid(self, sleutel, open_acoustid):
        tab = QWidget()
        opmaak = QVBoxLayout(tab)
        uitleg = QLabel(tr("text_p_b_what_for_b"))
        uitleg.setWordWrap(True)
        uitleg.setTextFormat(Qt.TextFormat.RichText)
        opmaak.addWidget(uitleg)
        if open_acoustid:
            web = QPushButton(tr("button_open_the_acoustid_website"))
            web.clicked.connect(open_acoustid)
            opmaak.addWidget(web)
        opmaak.addWidget(QLabel(tr("label_b_application_key_b")))
        self.sleutelveld = QLineEdit(sleutel)
        self.sleutelveld.setPlaceholderText(tr("placeholder_paste_the_key_here"))
        opmaak.addWidget(self.sleutelveld)
        opmaak.addStretch(1)
        return tab

    def acoustid_sleutel(self):
        return self.sleutelveld.text().strip()
