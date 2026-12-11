# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. Zie LICENSE en NOTICE.txt.
"""De opkuis-assistent: loopt de acties af in de aanbevolen volgorde.

Voor wie de handleiding niet leest. De assistent doet zelf niets anders dan de gewone
acties openen, een voor een: elke actie toont dus nog altijd eerst wat ze wil doen en
vraagt jouw ok. Hoe ver je zit, wordt bewaard (data/assistent.json), zodat je later
verder kunt.
"""

import json
import logging
import os

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (QApplication, QDialog, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
                               QMessageBox, QPushButton, QVBoxLayout)

from taal import tr

# (methode in het hoofdvenster, naam van de actie, uitleg, rubriek)
STAPPEN = [
    ("albums_nakijken", "action_1_check_and_complete_albums",
     "text_assistant_explain_albums_first", "text_assistant_group_first_clean_up"),
    ("foute_info", "action_2_find_faulty_info",
     "text_assistant_explain_faulty_info", "text_assistant_group_first_clean_up"),
    ("gelijktrekken", "action_3_make_spellings_consistent",
     "text_assistant_explain_spellings_first", "text_assistant_group_first_clean_up"),
    ("herkennen_starten", "action_7_recognise_tracks_by_sound",
     "text_assistant_explain_recognise", "text_assistant_group_recognise"),
    ("herkende_nakijken", "action_8_check_recognised_tracks",
     "text_assistant_explain_check_recognised", "text_assistant_group_recognise"),
    ("albums_nakijken", "action_1_check_and_complete_albums",
     "text_assistant_explain_albums_again", "text_assistant_group_recognise"),
    ("gelijktrekken", "action_3_make_spellings_consistent",
     "text_assistant_explain_spellings_again", "text_assistant_group_recognise"),
    ("dubbels", "action_4_find_duplicate_tracks",
     "text_assistant_explain_duplicates", "text_assistant_group_recognise"),
    ("online_zoeken", "action_6_look_up_info_and",
     "text_assistant_explain_online", "text_assistant_group_online"),
    ("albums_nakijken", "action_1_check_and_complete_albums",
     "text_assistant_explain_albums_after_online", "text_assistant_group_online"),
    ("gelijktrekken", "action_3_make_spellings_consistent",
     "text_assistant_explain_spellings_after_online", "text_assistant_group_online"),
    ("dubbels", "action_4_find_duplicate_tracks",
     "text_assistant_explain_duplicates_again", "text_assistant_group_online"),
    ("schrijven", "action_9_write_to_files",
     "text_assistant_explain_write", "text_assistant_group_to_your_files"),
    ("namen_en_mappen", "action_10_names_and_folders",
     "text_assistant_explain_names", "text_assistant_group_to_your_files"),
]

TE_DOEN, HALF, GEDAAN, OVERGESLAGEN = "", "half", "gedaan", "overgeslagen"
TEKENS = {TE_DOEN: "◻", HALF: "◐", GEDAAN: "✔", OVERGESLAGEN: "⏭"}
AF = {GEDAAN, OVERGESLAGEN}


def actienaam(sleutel):
    """'1. Albums nakijken en vervolledigen ...' zonder de puntjes achteraan."""
    return tr(sleutel).rstrip(". …").rstrip()


class Voortgang:
    """Hoe ver de assistent staat: per stap te doen, gedaan of overgeslagen.

    ids = None: alle nummers. Anders alleen die nummers (bv. de nieuwe na het inlezen).
    """

    def __init__(self, pad):
        self.pad = pad
        self.stand = [TE_DOEN] * len(STAPPEN)
        self.huidig = 0
        self.ids = None
        try:
            with open(pad, encoding="utf-8") as bestand:
                data = json.load(bestand)
            stand = data.get("stand") or []
            if len(stand) == len(STAPPEN):
                self.stand = [s if s in TEKENS else TE_DOEN for s in stand]
            self.huidig = min(max(int(data.get("huidig", 0)), 0), len(STAPPEN) - 1)
            self.ids = data.get("ids")
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError):
            logging.exception("Voortgang van de assistent onleesbaar, opnieuw beginnen")

    @property
    def bezig(self):
        """Is er een ronde begonnen en nog niet af?"""
        return any(s != TE_DOEN for s in self.stand) and not self.klaar

    @property
    def klaar(self):
        return all(s in AF for s in self.stand)

    def begin(self, ids=None):
        self.stand = [TE_DOEN] * len(STAPPEN)
        self.huidig = 0
        self.ids = sorted(ids) if ids is not None else None
        self.bewaar()

    def zet(self, stap, stand):
        self.stand[stap] = stand
        # de eerstvolgende die nog te doen is; anders een eerdere die je oversprong
        if stand not in AF:  # half gedaan: daar ga je later mee verder
            self.huidig = stap
            self.bewaar()
            return
        volgende = ([i for i, s in enumerate(self.stand) if s not in AF and i > stap]
                    or [i for i, s in enumerate(self.stand) if s not in AF])
        self.huidig = volgende[0] if volgende else stap
        self.bewaar()

    def bewaar(self):
        try:
            os.makedirs(os.path.dirname(self.pad), exist_ok=True)
            with open(self.pad, "w", encoding="utf-8") as bestand:
                json.dump({"stand": self.stand, "huidig": self.huidig, "ids": self.ids},
                          bestand)
        except OSError:
            logging.exception("Voortgang van de assistent niet bewaard")

    def wis(self):
        try:
            os.remove(self.pad)
        except OSError:
            pass
        self.__init__(self.pad)


class AssistentVenster(QDialog):
    """Klein venster naast het hoofdvenster, met de stappen onder elkaar."""

    def __init__(self, hoofd, voortgang):
        super().__init__(hoofd)
        self.hoofd = hoofd
        self.voortgang = voortgang
        self.loopt = None  # de stap die nog op de achtergrond bezig is (herkennen)
        self.setWindowTitle(tr("title_cleanup_assistant"))
        self.resize(560, 640)

        opmaak = QVBoxLayout(self)
        intro = QLabel(tr("text_assistant_intro"))
        intro.setWordWrap(True)
        opmaak.addWidget(intro)
        self.bereik = QLabel()
        opmaak.addWidget(self.bereik)

        self.lijst = QListWidget()
        self.lijst.currentRowChanged.connect(self._kies)
        opmaak.addWidget(self.lijst, 1)
        hint = QLabel(tr("text_assistant_click_a_step"))
        hint.setWordWrap(True)
        opmaak.addWidget(hint)

        self.rubriek = QLabel()
        vet = QFont(self.rubriek.font())
        vet.setBold(True)
        self.rubriek.setFont(vet)
        opmaak.addWidget(self.rubriek)
        self.uitleg = QLabel()
        self.uitleg.setWordWrap(True)
        self.uitleg.setMinimumHeight(70)
        self.uitleg.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        opmaak.addWidget(self.uitleg)

        rij = QHBoxLayout()
        self.doe = QPushButton(tr("button_assistant_do_step"))
        self.doe.setDefault(True)
        self.doe.clicked.connect(self.doe_stap)
        rij.addWidget(self.doe)
        self.sla_over = QPushButton(tr("button_assistant_skip"))
        self.sla_over.clicked.connect(self.overslaan)
        rij.addWidget(self.sla_over)
        rij.addStretch()
        self.opnieuw = QPushButton(tr("button_assistant_restart"))
        self.opnieuw.clicked.connect(self.herbegin)
        rij.addWidget(self.opnieuw)
        self.sluit = QPushButton(tr("button_assistant_close"))
        self.sluit.clicked.connect(self.close)
        rij.addWidget(self.sluit)
        opmaak.addLayout(rij)

        self.wachten = QTimer(self)
        self.wachten.setInterval(1000)
        self.wachten.timeout.connect(self._kijk_of_klaar)
        self.ververs()

    # ---------- tonen ----------

    def ververs(self):
        ids = self.voortgang.ids
        if ids is None:
            self.bereik.setText(tr("text_assistant_scope_all").format(len(self.hoofd.model.alles)))
        else:
            self.bereik.setText(tr("text_assistant_scope_new").format(len(ids)))
        self.lijst.blockSignals(True)
        self.lijst.clear()
        for i, (_methode, naam, _uitleg, _rubriek) in enumerate(STAPPEN):
            regel = QListWidgetItem(f"{TEKENS[self.voortgang.stand[i]]}  {actienaam(naam)}")
            if i == self.voortgang.huidig:
                lettertype = QFont(regel.font())
                lettertype.setBold(True)
                regel.setFont(lettertype)
            self.lijst.addItem(regel)
        self.lijst.setCurrentRow(self.voortgang.huidig)
        self.lijst.blockSignals(False)
        self._toon_uitleg()

    def _toon_uitleg(self):
        _methode, _naam, uitleg, rubriek = STAPPEN[self.voortgang.huidig]
        self.rubriek.setText(f"{tr('text_assistant_step_of').format(self.voortgang.huidig + 1, len(STAPPEN))} · {tr(rubriek)}")
        self.uitleg.setText(tr(uitleg) if self.loopt is None else tr("text_assistant_busy"))
        bezig = self.loopt is not None
        al_gedaan = self.voortgang.stand[self.voortgang.huidig] == GEDAAN
        self.doe.setText(tr("button_assistant_do_step_again") if al_gedaan
                         else tr("button_assistant_continue_step")
                         if self.voortgang.stand[self.voortgang.huidig] == HALF
                         else tr("button_assistant_do_step"))
        for knop in (self.doe, self.sla_over, self.opnieuw):
            knop.setEnabled(not bezig)
        self.lijst.setEnabled(not bezig)

    def _kies(self, rij):
        """Zelf een stap aanklikken: dan wordt dat de volgende."""
        if rij < 0 or self.loopt is not None:
            return
        self.voortgang.huidig = rij
        self.voortgang.bewaar()
        # de lijst niet opnieuw opbouwen terwijl je erin klikt: alleen de vetgedrukte verzetten
        for i in range(self.lijst.count()):
            regel = self.lijst.item(i)
            lettertype = QFont(regel.font())
            lettertype.setBold(i == rij)
            regel.setFont(lettertype)
        self._toon_uitleg()

    # ---------- doen ----------

    def doe_stap(self):
        if self.hoofd.bezig():
            QMessageBox.information(self, self.windowTitle(), tr("text_assistant_busy"))
            return
        stap = self.voortgang.huidig
        methode = STAPPEN[stap][0]
        self.hoofd.assistent_stap(methode, self.voortgang.ids)
        if self.hoofd.bezig():  # herkennen loopt op de achtergrond verder
            self.loopt = stap
            self._toon_uitleg()
            self.wachten.start()
            return
        self._stap_af(stap)

    def _kijk_of_klaar(self):
        # wachten tot het werk klaar is en de meldingen erover weggeklikt zijn
        if self.hoofd.bezig() or QApplication.activeModalWidget() is not None:
            return
        self.wachten.stop()
        stap, self.loopt = self.loopt, None
        self._stap_af(stap)

    def _stap_af(self, stap):
        """De actie meldt zelf hoe het afliep: gestopt of geannuleerd blijft half (◐),
        zodat je er later mee verder kunt. Niets te doen telt als gedaan."""
        half = self.hoofd.stap_uitkomst == "half"
        self.voortgang.zet(stap, HALF if half else GEDAAN)
        self.ververs()
        self.raise_()
        self.activateWindow()
        if self.voortgang.klaar:
            QMessageBox.information(self, self.windowTitle(), tr("msg_assistant_all_done"))
            self.voortgang.wis()
            self.close()

    def overslaan(self):
        self.voortgang.zet(self.voortgang.huidig, OVERGESLAGEN)
        if self.voortgang.klaar:
            self.voortgang.wis()
            self.close()
            return
        self.ververs()

    def herbegin(self):
        antwoord = QMessageBox.question(
            self, self.windowTitle(), tr("msg_assistant_restart_confirm"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if antwoord == QMessageBox.StandardButton.Yes:
            self.voortgang.begin(self.voortgang.ids)
            self.ververs()

    def closeEvent(self, gebeurtenis):
        # herkennen loopt gewoon verder; de stap telt dan nog niet als gedaan
        self.wachten.stop()
        if self.loopt is not None:
            self.hoofd.assistent_herkent = False
            self.loopt = None
        super().closeEvent(gebeurtenis)
