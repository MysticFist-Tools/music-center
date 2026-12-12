# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 MysticFist. Zie LICENSE en NOTICE.txt.
"""Het venster waarin je online gevonden info en hoezen nakijkt, album per album."""

import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QPixmap
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QDialog,
                               QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
                               QMessageBox, QProgressDialog, QPushButton, QSplitter,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

import aanpassen
import online
import opkuisen
from taal import tr

VELDEN = ["schijf", "nummer", "titel", "artiest", "albumartiest", "album", "jaar", "genre"]
KANTEN = (("voor", tr("tab_front")), ("achter", tr("tab_back")))
GEEL = QBrush(QColor(255, 232, 130))
ZWART = QBrush(QColor(0, 0, 0))

_werkers = ThreadPoolExecutor(max_workers=2)
_hoeshalers = ThreadPoolExecutor(max_workers=4)  # bij 'Alles automatisch'


def op_achtergrond(ouder, tekst, functie):
    """Haal iets op zonder dat het scherm vastloopt. None = je klikte op Stoppen."""
    taak = _werkers.submit(functie)
    venster = QProgressDialog(tekst, tr("text_stop"), 0, 0, ouder)
    venster.setWindowModality(Qt.WindowModality.WindowModal)
    venster.setMinimumDuration(0)
    venster.show()
    try:
        while not taak.done():
            QApplication.processEvents()
            if venster.wasCanceled():
                return None
            time.sleep(0.02)
        return taak.result()
    finally:
        venster.close()


def _tabel(koppen):
    tabel = QTableWidget(0, len(koppen))
    tabel.setHorizontalHeaderLabels(koppen)
    tabel.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    tabel.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    tabel.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    tabel.verticalHeader().setVisible(False)
    tabel.setWordWrap(False)
    return tabel


def _cel(tekst, tip=None):
    cel = QTableWidgetItem(tekst)
    cel.setToolTip(tip if tip is not None else tekst)
    return cel


def _met_tekst(knop, tekst):
    """Een vinkje of keuzerondje met een tekst ernaast die netjes afbreekt (klikken werkt)."""
    label = QLabel(tekst)
    label.setWordWrap(True)
    label.mousePressEvent = lambda _e, k=knop: k.click()
    rij = QHBoxLayout()
    rij.addWidget(knop, 0, Qt.AlignmentFlag.AlignTop)
    rij.addWidget(label, 1)
    return rij


def _vinkje(opmaak, tekst):
    vinkje = QCheckBox()
    opmaak.addLayout(_met_tekst(vinkje, tekst))
    return vinkje


class OnlineVenster(QDialog):
    rustpauze = 60  # seconden wachten als de dienst het te druk heeft
    weggelaten = 0  # albums die niet in de lijst staan omdat hun hoezen er al zijn
    zelf_gedaan = 0  # albums die niet in de lijst staan omdat je ze al behandeld hebt

    def __init__(self, bib, zoeker, groepen, namen, ouder=None):
        super().__init__(ouder)
        self.bib, self.zoeker, self.groepen, self.namen = bib, zoeker, groepen, namen
        self.helemaal_af = False  # tot het laatste album bekeken is (voor de assistent)
        self.geweigerd = []  # albums waarvan de hoes niet geplaatst is (zou bij meer albums komen)
        self.laatste_weigering = ""
        self.plaats = 0
        self.treffers = []
        self.uitgave = None
        self.beelden = {}
        self.gewijzigd = False  # is er iets aangepast (gegevens of hoes)?
        self.aangepast = set()  # id's met andere gegevens
        self.nog_niet_in_map = 0  # albums waarvan de hoes nog niet bij de muziek staat
        self._gestart = False
        self.setWindowTitle(tr("title_look_up_info_and_covers"))
        self.resize(1300, 800)
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint)
        opmaak = QVBoxLayout(self)

        self.kop = QLabel()
        self.kop.setWordWrap(True)
        opmaak.addWidget(self.kop)

        rij = QHBoxLayout()
        self.artiest, self.album = QLineEdit(), QLineEdit()
        for tekst, vak in ((tr("item_artist_2"), self.artiest), (tr("item_album_2"), self.album)):
            rij.addWidget(QLabel(tekst))
            rij.addWidget(vak, 1)
            vak.returnPressed.connect(self.zoek)
        knop = QPushButton(tr("button_search"))
        knop.setAutoDefault(False)
        knop.clicked.connect(self.zoek)
        rij.addWidget(knop)
        opmaak.addLayout(rij)

        boven = QSplitter()
        self.lijst = _tabel([tr("text_artist"), "Album", tr("text_year"), tr("item_country"), tr("item_medium"), tr("item_tracks"),
                             tr("item_fits"), tr("item_notes")])
        for kolom, breedte in enumerate([160, 220, 45, 40, 90, 60, 110, 120]):
            self.lijst.setColumnWidth(kolom, breedte)
        self.lijst.horizontalHeader().setStretchLastSection(True)
        self.lijst.itemSelectionChanged.connect(self._gekozen)
        boven.addWidget(self.lijst)
        hoezen = QWidget()
        naast = QHBoxLayout(hoezen)
        self.plaatjes, self.vinkjes = {}, {}
        for kant, naam in KANTEN:
            kolom = QVBoxLayout()
            plaatje = QLabel()
            plaatje.setAlignment(Qt.AlignmentFlag.AlignCenter)
            plaatje.setFixedSize(240, 240)
            vinkje = QCheckBox()
            kolom.addWidget(QLabel(naam))
            kolom.addWidget(plaatje)
            kolom.addWidget(vinkje)
            naast.addLayout(kolom)
            self.plaatjes[kant], self.vinkjes[kant] = plaatje, vinkje
        boven.addWidget(hoezen)
        boven.setStretchFactor(0, 1)
        opmaak.addWidget(boven, 1)

        self.melding = QLabel()
        self.melding.setWordWrap(True)
        opmaak.addWidget(self.melding)
        self.sporen = _tabel([tr("item_file")] + [
            "CD" if v == "schijf" else tr("item_no") if v == "nummer" else namen[v] for v in VELDEN])
        for kolom, breedte in enumerate([280, 35, 35, 220, 160, 140, 180, 45, 100]):
            self.sporen.setColumnWidth(kolom, breedte)
        self.sporen.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        opmaak.addWidget(self.sporen, 1)

        onder = QHBoxLayout()
        # links: handmatig nakijken
        manueel = QGroupBox(tr("title_manual"))
        kolom = QVBoxLayout(manueel)
        self.zeker = _vinkje(kolom, tr("check_i_am_sure_this_is"))
        self.zeker.toggled.connect(self._zeker_veranderd)
        self.vervangen = _vinkje(kolom, tr("check_also_replace_data_that_is"))
        self.vervangen.setChecked(True)  # online is meestal juister dan wat in de bestanden staat
        self.vervangen.toggled.connect(lambda _: self._toon_sporen())
        self.schrijven = _vinkje(kolom, tr("check_after_closing_also_write_the"))
        kolom.addStretch()
        onder.addWidget(manueel, 3)
        # rechts: alles automatisch
        auto = QGroupBox(tr("title_automatic"))
        kolom = QVBoxLayout(auto)
        self.knop_alles = QPushButton(tr("button_everything_automatic_only_the_sure"))
        self.knop_alles.setAutoDefault(False)
        self.knop_alles.clicked.connect(lambda _=False: self.alles_automatisch())
        kolom.addWidget(self.knop_alles)
        self.lossen = _vinkje(kolom, tr("check_with_everything_automatic_also_look"))
        kolom.addStretch()
        onder.addWidget(auto, 2)
        opmaak.addLayout(onder)
        knoppen = QHBoxLayout()
        knoppen.addStretch()
        self.knop_neem = QPushButton(tr("button_accept_and_next"))
        overslaan = QPushButton(tr("button_skip"))
        sluiten = QPushButton(tr("button_close"))
        for knop, actie in ((self.knop_neem, self.overnemen), (overslaan, self.overslaan_album),
                            (sluiten, self.accept)):
            knop.setAutoDefault(False)
            knop.clicked.connect(lambda _=False, a=actie: a())
            knoppen.addWidget(knop)
        opmaak.addLayout(knoppen)

    def showEvent(self, gebeurtenis):
        super().showEvent(gebeurtenis)
        if not self._gestart:
            self._gestart = True
            QTimer.singleShot(0, self.toon_album)

    def reject(self):
        self.accept()  # wat al overgenomen is blijft, ook bij Esc

    # ---------- zoeken ----------

    @property
    def leden(self):
        return self.groepen[self.plaats]

    def toon_album(self):
        self.zeker.blockSignals(True)
        self.zeker.setChecked(False)  # per album opnieuw beslissen
        self.zeker.blockSignals(False)
        artiest, album = online.zoekwoorden(self.leden)
        if online.is_verzamelartiest(artiest):
            artiest = ""  # bij verschillende artiesten zoek je alleen op het album
        self.artiest.setText(artiest)
        self.album.setText(album)
        self.kop.setText(
            tr("text_b_album_of_b_track").format(self.plaats + 1, len(self.groepen), len(self.leden), os.path.dirname(self.leden[0]['pad']))
            + (tr("text_br_album_s_that_already").format(self.weggelaten)
               if self.weggelaten else "")
            + (tr("text_br_album_s_you_handled_before").format(self.zelf_gedaan)
               if self.zelf_gedaan else ""))
        self.zoek()

    def _leeg(self):
        self.uitgave, self.beelden = None, {}
        for kant, _ in KANTEN:
            self.plaatjes[kant].clear()
            self.vinkjes[kant].setText("")
            self.vinkjes[kant].setChecked(False)
            self.vinkjes[kant].setEnabled(False)
        self.knop_neem.setEnabled(False)
        self._toon_sporen()

    def _haal(self, tekst, functie):
        """Zoals op_achtergrond, met een nette melding als het misloopt."""
        try:
            return op_achtergrond(self, tekst, functie)
        except online.OnlineFout as fout:
            self.melding.setText(tr("text_failed").format(fout))
        except Exception as fout:  # een raar antwoord mag het programma niet stoppen
            logging.exception("Online zoeken mislukt")
            self.melding.setText(tr("text_unexpected_answer_0_r").format(fout))
        return None

    def zoek(self):
        album, artiest = self.album.text().strip(), self.artiest.text().strip()
        self.lijst.blockSignals(True)
        self.lijst.setRowCount(0)
        self.lijst.blockSignals(False)
        self.treffers = []
        self.melding.setText("")
        self._leeg()
        aantal = online.verwacht_aantal(self.leden)
        op_titels = False
        soepel = False
        if not album:
            # geen albumnaam (bv. in ---ONBEKEND---): zoek op welk album je nummers staan
            titels = online.zoektitels(self.leden)
            if not titels:
                self.melding.setText(tr("text_enter_an_album_name_and"))
                return
            op_titels = True
            treffers = self._haal(tr("text_searching_musicbrainz"),
                                  lambda: self.zoeker.zoek_op_nummers(artiest, titels, aantal))
        else:
            treffers = self._haal(tr("text_searching_musicbrainz"),
                                  lambda: self.zoeker.zoek(artiest, album, aantal,
                                                           online.is_verzameling(self.leden),
                                                           soepel=True))
            soepel = treffers and self.zoeker.soepel_gezocht
            if treffers is not None and not treffers:
                # ook niet met een tikfout-marge: zoek dan op de titels van je nummers
                titels = online.zoektitels(self.leden)
                if titels:
                    op_titels = True
                    treffers = self._haal(tr("text_searching_musicbrainz"),
                                          lambda: self.zoeker.zoek_op_nummers(artiest, titels, aantal))
        if treffers is None:
            return
        if not treffers:
            self.melding.setText(tr("text_nothing_found_adjust_the_artist"))
            return
        # welke uitgaven kunnen kloppen met jouw nummers? Wat klopt komt bovenaan
        gecontroleerd = self._haal(tr("text_checking_which_releases_fit"),
                                   lambda: online.beoordeel(self.zoeker, self.leden, treffers))
        if gecontroleerd is not None:
            treffers = gecontroleerd
        self.treffers = treffers
        grijs = QBrush(QColor("#888888"))
        self.lijst.blockSignals(True)
        self.lijst.setRowCount(len(treffers))
        for r, t in enumerate(treffers):
            past, slecht = self._past_tekst(t)
            tekst = {"past": past}
            for k, veld in enumerate(["artiest", "titel", "jaar", "land", "drager",
                                      "nummers", "past", "toelichting"]):
                cel = _cel(str(tekst[veld] if veld in tekst else t[veld] or ""))
                if slecht:
                    cel.setForeground(grijs)
                self.lijst.setItem(r, k, cel)
        self.lijst.blockSignals(False)
        self.lijst.selectRow(0)
        if op_titels and album:
            self.melding.setText(tr("text_album_name_not_found_searched_by_titles"))
        elif op_titels:
            self.melding.setText(tr("text_no_album_name_searched_by_titles"))
        elif soepel:
            self.melding.setText(tr("text_album_name_not_found_exactly_similar"))

    def _past_tekst(self, t):
        """(tekst voor de kolom 'Past', moet de rij grijs?)"""
        if t.get("onmogelijk"):
            return "✘ " + tr("text_too_few_tracks"), True
        if t.get("klopt") is None:
            return "", False
        verhouding = t["klopt"] / max(1, t["van"])
        teken = "✔" if verhouding >= 0.9 else "~" if verhouding >= 0.5 else "✘"
        return f"{teken} {t['klopt']}/{t['van']}", verhouding < 0.5

    def _gekozen(self):
        rij = self.lijst.currentRow()
        if not 0 <= rij < len(self.treffers):
            return
        mbid = self.treffers[rij]["id"]
        self.melding.setText("")
        self._leeg()

        def ophalen():
            uitgave = self.zoeker.uitgave_gecached(mbid)
            beelden = {}
            for kant, _ in KANTEN:
                try:
                    beelden[kant] = self.zoeker.hoes(uitgave, kant)
                except online.OnlineFout as fout:
                    logging.warning("Hoes niet opgehaald (%s, %s): %s", mbid, kant, fout)
                    beelden[kant] = None
            return uitgave, beelden

        resultaat = self._haal(tr("text_fetching_data_and_covers"), ophalen)
        if resultaat is None:
            return
        self.uitgave, self.beelden = resultaat
        for kant, _ in KANTEN:
            beeld = QPixmap()
            if self.beelden[kant]:
                beeld.loadFromData(self.beelden[kant])
            if beeld.isNull():
                self.beelden[kant] = None
                self.plaatjes[kant].setText(tr("text_not_found"))
                continue
            self.plaatjes[kant].setPixmap(beeld.scaled(
                self.plaatjes[kant].size(), Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))
            heeft_al = self.bib.zoek_hoes(self.leden[0], kant) is not None
            self.vinkjes[kant].setEnabled(True)
            self.vinkjes[kant].setText(tr("text_replace_my_current") if heeft_al else "overnemen")
            self.vinkjes[kant].setChecked(not heeft_al)
        self.knop_neem.setEnabled(True)
        self._toon_sporen()

    # ---------- voorbeeld en overnemen ----------

    def _zeker_veranderd(self, aan):
        """'Ik ben zeker': ook de hoezen meteen aanvinken, anders weer de standaardkeuze."""
        for kant, _ in KANTEN:
            if self.vinkjes[kant].isEnabled():
                heeft_al = self.bib.zoek_hoes(self.leden[0], kant) is not None
                self.vinkjes[kant].setChecked(aan or not heeft_al)
        self._toon_sporen()

    def wijzigingen(self):
        """({id: {veld: waarde}}, aantal nummers dat op de uitgave herkend is)."""
        if not self.uitgave:
            return {}, 0
        paren = online.koppel(self.leden, self.uitgave, self.zeker.isChecked())
        uit = {}
        for n in self.leden:
            if n["id"] in paren:
                nieuw = online.voorstel(n, paren[n["id"]], self.uitgave,
                                        self.vervangen.isChecked())
                if nieuw:
                    uit[n["id"]] = nieuw
        return uit, len(paren)

    def _toon_sporen(self):
        per_nummer, herkend = self.wijzigingen()
        self.sporen.setRowCount(len(self.leden))
        for r, n in enumerate(self.leden):
            naam = os.path.basename(n["pad"])
            self.sporen.setItem(r, 0, _cel(naam))
            for k, veld in enumerate(VELDEN, 1):
                oud = str(n[veld] or "")
                nieuw = per_nummer.get(n["id"], {}).get(veld)
                cel = _cel(oud if nieuw is None else str(nieuw))
                if nieuw is not None:
                    cel.setBackground(GEEL)
                    cel.setForeground(ZWART)
                    cel.setToolTip(tr("tip_was").format(oud or tr("text_empty")))
                self.sporen.setItem(r, k, cel)
        if self.uitgave:
            op_titel = len(online.koppel(self.leden, self.uitgave))
            extra = (tr("text_of_them_by_disc_and").format(herkend - op_titel)
                     if self.zeker.isChecked() and herkend > op_titel else "")
            hint = ("" if self.zeker.isChecked() or herkend == len(self.leden) else
                    tr("text_titles_like_track_1_cannot"))
            self.melding.setText(
                tr(("text_of_your_track_s_recognised")).format(herkend, len(self.leden), extra, len(self.uitgave['nummers'])) + hint)

    def overnemen(self):
        if not self.uitgave:
            return
        per_nummer, _ = self.wijzigingen()
        beelden = {kant: self.beelden[kant] for kant, _ in KANTEN
                   if self.vinkjes[kant].isChecked() and self.beelden.get(kant)}
        # per album een eigen stap om terug te draaien
        if not self._neem(aanpassen.nieuwe_actie(self.bib), self.leden, per_nummer, beelden):
            QMessageBox.warning(self, tr("title_cover"), self.laatste_weigering)
        # onthouden dat je dit album behandeld hebt, met de gegevens zoals ze nu zijn
        nu = [{**n, **per_nummer.get(n["id"], {})} for n in self.leden]
        aanpassen.onthoud_bekeken(self.bib, nu, "bekeken")
        self.volgende()

    def overslaan_album(self):
        """Overslaan: dit album komt de volgende keer niet meer in de lijst
        (zoek je het toch, dan kan dat via de rechtermuisknop op het album)."""
        aanpassen.onthoud_bekeken(self.bib, self.leden, "bekeken")
        self.volgende()

    def _neem(self, actie, leden, per_nummer, beelden):
        """Gegevens in de database, hoezen in Music Center en in de albummap."""
        if not per_nummer and not beelden:
            return True
        if per_nummer:
            opkuisen.pas_toe(self.bib, per_nummer, actie)
            self.aangepast.update(per_nummer)
        nu = [{**n, **per_nummer.get(n["id"], {})} for n in leden]
        map_ = aanpassen.eigen_albummap(self.bib, nu) if beelden else None
        gelukt = True
        for kant, beeld in beelden.items():
            try:
                bron = aanpassen.zet_hoes(self.bib, actie, nu, kant, beeld)
            except aanpassen.HoesGeweigerd as fout:
                # de gegevens zijn wel overgenomen, de hoes niet
                logging.warning("Hoes niet geplaatst (%s): %s", nu[0]["pad"], fout)
                self.laatste_weigering = str(fout)
                self.geweigerd.append(nu[0]["album"] or os.path.dirname(nu[0]["pad"]))
                gelukt = False
                continue
            if map_:
                aanpassen.bewaar_in_albummap(self.bib, actie, map_, kant, bron, True)
                aanpassen.geef_hoes_vrij(self.bib, nu, kant, map_)
        if beelden and not map_ and gelukt:
            self.nog_niet_in_map += 1
        self.gewijzigd = True
        return gelukt

    # ---------- alles in een keer ----------

    def alles_automatisch(self):
        rest = self.groepen[self.plaats:]
        vervangen = self.vervangen.isChecked()
        antwoord = QMessageBox.question(
            self, tr("title_everything_automatic"),
            tr(("msg_process_album_s_without_asking")).format(len(rest))
            + (tr("text_data_what_is_already_filled")
               if vervangen else
               tr("text_data_only_empty_fields_and"))
            + tr("msg_covers_a_cover_that_is")
            + (tr("text_single_songs_less_than_40")
               if self.lossen.isChecked() else
               tr("text_single_songs_less_than_40_2"))
            + tr("msg_order_albums_with_the_most")
            + (tr("text_after_closing_the_data_is")
               if self.schrijven.isChecked() else tr("text_your_files_themselves_get_no")))
        if antwoord != QMessageBox.StandardButton.Yes:
            return
        self.geweigerd = []
        telling, over, reden = self._werk_af(rest, vervangen)
        tekst = "\n".join(tr("text_album_s").format(aantal, wat) for wat, aantal in (
            (tr("item_just_accepted"), telling["klaar"]),
            (tr("item_succeeded_earlier"), telling["al"]),
            (tr("item_not_sure_enough_or_nothing"), telling["twijfel"]),
            (tr("item_skipped_you_only_have_single"), telling["los"]),
            (tr("item_not_looked_at_yet_stopped"), telling["niet"]),
        ) if aantal or wat == tr("item_just_accepted"))
        if self.nakijken:
            tekst += (tr(("text_track_s_deviate_title_number")).format(len(self.nakijken)) + "\n".join(self.nakijken[:8])
                      + ("\n..." if len(self.nakijken) > 8 else "")
                      + tr("text_the_whole_list_is_in"))
        if self.geweigerd:
            tekst += ("\n\n" + tr("text_covers_not_placed_several_albums").format(len(self.geweigerd))
                      + "\n".join(self.geweigerd[:8]) + ("\n..." if len(self.geweigerd) > 8 else ""))
        if reden:
            tekst += f"\n\n{reden}"
        QMessageBox.information(self, tr("title_everything_automatic"), tekst)
        if not over:
            self.helemaal_af = True
            self.accept()
            return
        self.groepen, self.plaats = over, 0
        self.toon_album()

    def _hoezen_binnen(self, actie, onderweg):
        """Neem over wat intussen binnen is (alleen hier raken we de database aan)."""
        for rij in [r for r in onderweg if r[0].done()]:
            onderweg.remove(rij)
            taak, uitgave, leden = rij
            if taak.cancelled():
                continue  # niet als bekeken onthouden: volgende ronde opnieuw
            if taak.exception() is not None:
                logging.warning("Hoes niet opgehaald (%s): %s", leden[0]["pad"], taak.exception())
                continue
            if not self._neem(actie, leden, {}, taak.result()):
                aanpassen.onthoud_bekeken(self.bib, leden, "twijfel")  # hoes geweigerd: zelf nakijken
            elif not uitgave.get("hoes_mislukt"):
                aanpassen.onthoud_bekeken(self.bib, leden, "gelukt")

    def _rest_van_de_hoezen(self, actie, onderweg, gestopt):
        if gestopt:
            for taak, _, _ in onderweg:
                taak.cancel()  # wat nog niet begonnen is hoeft niet meer
        self._hoezen_binnen(actie, onderweg)
        if not onderweg:
            return
        venster = QProgressDialog(tr("text_fetching_the_last_covers"), "", 0, 0, self)
        venster.setCancelButton(None)
        venster.setWindowModality(Qt.WindowModality.WindowModal)
        venster.setMinimumDuration(0)
        venster.setMinimumWidth(480)
        venster.show()
        while onderweg:
            QApplication.processEvents()
            time.sleep(0.02)
            self._hoezen_binnen(actie, onderweg)
        venster.close()

    def _wacht(self, venster, taak=None, seconden=0):
        """Houd het venster levend tot de taak klaar is of de tijd om is. False = gestopt."""
        einde = time.monotonic() + seconden
        while (not taak.done()) if taak else time.monotonic() < einde:
            if venster.wasCanceled():
                break
            QApplication.processEvents()
            time.sleep(0.02)
        return not venster.wasCanceled()

    def _werk_af(self, groepen, vervangen):
        """(telling, albums om zelf na te kijken, waarom gestopt)."""
        actie = aanpassen.nieuwe_actie(self.bib)  # de hele reeks is een stap terug
        groepen = sorted(groepen, key=len, reverse=True)  # echte albums eerst
        venster = QProgressDialog("", tr("text_stop"), 0, len(groepen), self)
        venster.setWindowModality(Qt.WindowModality.WindowModal)
        venster.setMinimumDuration(0)
        venster.setMinimumWidth(480)
        telling = dict.fromkeys(("klaar", "al", "twijfel", "los", "niet"), 0)
        over, mislukt_op_rij, reden = [], 0, ""
        self.nakijken = []
        onderweg = []  # (taak, uitgave, nummers) van hoezen die nog opgehaald worden
        for i, leden in enumerate(groepen):
            self._hoezen_binnen(actie, onderweg)
            while len(onderweg) >= 12 and self._wacht(venster, seconden=0.2):
                self._hoezen_binnen(actie, onderweg)  # niet te ver voorlopen
            stand = (tr("text_accepted_earlier_not_sure_single").format(telling['klaar'], telling['al'], telling['twijfel'], telling['los']))
            titel = tr("text_album_of").format(i + 1, len(groepen), online.zoekwoorden(leden)[1])
            venster.setLabelText(f"{titel}\n{stand}")
            venster.setValue(i)
            eerder = aanpassen.eerder_bekeken(self.bib, leden)
            if eerder == "gelukt":
                telling["al"] += 1
                continue
            if eerder == "twijfel" or (eerder == "los" and not self.lossen.isChecked()):
                telling[eerder] += 1
                over.append(leden)
                continue
            kanten = [k for k, _ in KANTEN if not aanpassen.heeft_hoes(self.bib, leden, k)]
            for poging in (1, 2):
                taak = _werkers.submit(online.zoek_vanzelf, self.zoeker, leden, kanten,
                                       ook_los=self.lossen.isChecked(), met_hoezen=False)
                if not self._wacht(venster, taak):
                    break
                fout = taak.exception()
                if fout is None or poging == 2:
                    break
                venster.setLabelText(tr(("label_the_service_is_busy_i")).format(titel))
                if not self._wacht(venster, seconden=self.rustpauze):
                    break
                venster.setLabelText(f"{titel}\n{stand}")
            if venster.wasCanceled():
                telling["niet"] += len(groepen) - i
                over.extend(groepen[i:])
                break
            if fout is not None:  # dit album later nog eens, de rest gaat door
                logging.warning("Online zoeken mislukt (%s): %s", leden[0]["pad"], fout)
                telling["niet"] += 1
                over.append(leden)
                mislukt_op_rij += 1
                if mislukt_op_rij >= 5:
                    reden = tr("text_stopped_five_albums_in_a").format(fout)
                    telling["niet"] += len(groepen) - i - 1
                    over.extend(groepen[i + 1:])
                    break
                continue
            mislukt_op_rij = 0
            gevonden = taak.result()
            if gevonden is None or gevonden == online.LOS:
                uitkomst = "twijfel" if gevonden is None else "los"
                aanpassen.onthoud_bekeken(self.bib, leden, uitkomst)
                telling[uitkomst] += 1
                over.append(leden)
                continue
            uitgave = gevonden[0]
            per_nummer = online.voorstellen(leden, uitgave, vervangen)
            self._noteer(uitgave, online.afwijkend(leden, uitgave))
            self._neem(actie, leden, per_nummer, {})  # gegevens meteen, hoezen volgen
            nu = [{**n, **per_nummer.get(n["id"], {})} for n in leden]
            onderweg.append((_hoeshalers.submit(online.haal_hoezen, self.zoeker, uitgave, kanten),
                             uitgave, nu))
            telling["klaar"] += 1
        gestopt = venster.wasCanceled()
        venster.close()
        self._rest_van_de_hoezen(actie, onderweg, gestopt)
        return telling, over, reden

    def _noteer(self, uitgave, nummers):
        """Afwijkende nummers bijhouden, ook in een bestandje om later na te kijken."""
        if not nummers:
            return
        self.nakijken += [os.path.basename(n["pad"]) for n in nummers]
        try:
            with open(self.bib.datamap / "na_te_kijken.txt", "a", encoding="utf-8") as f:
                f.write(f"\n{uitgave['artiest']} / {uitgave['titel']}\n")
                f.writelines(f"  {n['pad']}\n" for n in nummers)
        except OSError as fout:
            logging.warning("Lijst om na te kijken niet bewaard: %s", fout)

    def volgende(self):
        if self.plaats + 1 >= len(self.groepen):
            self.helemaal_af = True
            self.accept()
            return
        self.plaats += 1
        self.toon_album()
