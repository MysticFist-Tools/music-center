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
                               QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox,
                               QProgressDialog, QPushButton, QSplitter, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

import aanpassen
import online
import opkuisen
from taal import tr

VELDEN = ["schijf", "nummer", "titel", "artiest", "albumartiest", "album", "jaar", "genre"]
KANTEN = (("voor", tr("Voorkant")), ("achter", tr("Achterkant")))
GEEL = QBrush(QColor(255, 232, 130))
ZWART = QBrush(QColor(0, 0, 0))

_werkers = ThreadPoolExecutor(max_workers=2)
_hoeshalers = ThreadPoolExecutor(max_workers=4)  # bij 'Alles automatisch'


def op_achtergrond(ouder, tekst, functie):
    """Haal iets op zonder dat het scherm vastloopt. None = je klikte op Stoppen."""
    taak = _werkers.submit(functie)
    venster = QProgressDialog(tekst, tr("Stoppen"), 0, 0, ouder)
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


class OnlineVenster(QDialog):
    rustpauze = 60  # seconden wachten als de dienst het te druk heeft
    weggelaten = 0  # albums die niet in de lijst staan omdat hun hoezen er al zijn

    def __init__(self, bib, zoeker, groepen, namen, ouder=None):
        super().__init__(ouder)
        self.bib, self.zoeker, self.groepen, self.namen = bib, zoeker, groepen, namen
        self.plaats = 0
        self.treffers = []
        self.uitgave = None
        self.beelden = {}
        self.gewijzigd = False  # is er iets aangepast (gegevens of hoes)?
        self.aangepast = set()  # id's met andere gegevens
        self.nog_niet_in_map = 0  # albums waarvan de hoes nog niet bij de muziek staat
        self._gestart = False
        self.setWindowTitle(tr("Info en hoezen online zoeken"))
        self.resize(1300, 800)
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint)
        opmaak = QVBoxLayout(self)

        self.kop = QLabel()
        self.kop.setWordWrap(True)
        opmaak.addWidget(self.kop)

        rij = QHBoxLayout()
        self.artiest, self.album = QLineEdit(), QLineEdit()
        for tekst, vak in ((tr("Artiest:"), self.artiest), (tr("Album:"), self.album)):
            rij.addWidget(QLabel(tekst))
            rij.addWidget(vak, 1)
            vak.returnPressed.connect(self.zoek)
        knop = QPushButton(tr("Zoeken"))
        knop.setAutoDefault(False)
        knop.clicked.connect(self.zoek)
        rij.addWidget(knop)
        opmaak.addLayout(rij)

        boven = QSplitter()
        self.lijst = _tabel([tr("Artiest"), "Album", tr("Jaar"), tr("Land"), tr("Drager"), tr("Nummers"),
                             tr("Toelichting")])
        for kolom, breedte in enumerate([160, 220, 45, 40, 90, 60, 120]):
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
        self.sporen = _tabel([tr("Bestand")] + [
            "CD" if v == "schijf" else tr("Nr") if v == "nummer" else namen[v] for v in VELDEN])
        for kolom, breedte in enumerate([280, 35, 35, 220, 160, 140, 180, 45, 100]):
            self.sporen.setColumnWidth(kolom, breedte)
        self.sporen.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        opmaak.addWidget(self.sporen, 1)

        self.zeker = QCheckBox(
            tr("Ik ben zeker dat dit het juiste album is: koppel mijn nummers op cd- en "
            "tracknummer (ook als hun titel nu 'Track 1' of 'CD1' is) en neem ook de hoes over"))
        self.zeker.toggled.connect(self._zeker_veranderd)
        opmaak.addWidget(self.zeker)
        self.vervangen = QCheckBox(tr("Ook gegevens vervangen die al ingevuld zijn "
                                   "(anders alleen lege vakjes, en hoofdletters in titels)"))
        self.vervangen.setChecked(True)  # online is meestal juister dan wat in de bestanden staat
        self.vervangen.toggled.connect(lambda _: self._toon_sporen())
        opmaak.addWidget(self.vervangen)
        self.schrijven = QCheckBox(tr("Na het sluiten de nieuwe gegevens ook in de bestanden "
                                   "zelf schrijven"))
        opmaak.addWidget(self.schrijven)
        self.lossen = QCheckBox(tr("Bij 'Alles automatisch' ook losse liedjes opzoeken "
                                "(minder dan 40% van de cd), duurt langer"))
        opmaak.addWidget(self.lossen)
        knoppen = QHBoxLayout()
        self.knop_alles = QPushButton(tr("⚡ Alles automatisch (alleen zekere)"))
        self.knop_alles.setAutoDefault(False)
        self.knop_alles.clicked.connect(lambda _=False: self.alles_automatisch())
        knoppen.addWidget(self.knop_alles)
        knoppen.addStretch()
        self.knop_neem = QPushButton(tr("Overnemen en volgende"))
        overslaan = QPushButton(tr("Overslaan"))
        sluiten = QPushButton(tr("Sluiten"))
        for knop, actie in ((self.knop_neem, self.overnemen), (overslaan, self.volgende),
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
        self.artiest.setText(artiest)
        self.album.setText(album)
        self.kop.setText(
            tr("<b>Album {0} van {1}</b>: {2} nummer(s) in {3}").format(self.plaats + 1, len(self.groepen), len(self.leden), os.path.dirname(self.leden[0]['pad']))
            + (tr("<br>{0} album(s) die hun hoezen al hebben staan niet in de lijst.").format(self.weggelaten)
               if self.weggelaten else ""))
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
            self.melding.setText(tr("⚠ Niet gelukt: {0}").format(fout))
        except Exception as fout:  # een raar antwoord mag het programma niet stoppen
            logging.exception("Online zoeken mislukt")
            self.melding.setText(tr("⚠ Onverwacht antwoord: {0!r}").format(fout))
        return None

    def zoek(self):
        album, artiest = self.album.text().strip(), self.artiest.text().strip()
        self.lijst.blockSignals(True)
        self.lijst.setRowCount(0)
        self.lijst.blockSignals(False)
        self.treffers = []
        self.melding.setText("")
        self._leeg()
        if not album:
            self.melding.setText(tr("Vul een albumnaam in en klik op Zoeken."))
            return
        aantal = online.verwacht_aantal(self.leden)
        treffers = self._haal(tr("Zoeken bij MusicBrainz ..."),
                              lambda: self.zoeker.zoek(artiest, album, aantal))
        if treffers is None:
            return
        if not treffers:
            self.melding.setText(tr("Niets gevonden. Pas artiest of album aan (of maak Artiest "
                                 "leeg) en klik op Zoeken."))
            return
        self.treffers = treffers
        self.lijst.blockSignals(True)
        self.lijst.setRowCount(len(treffers))
        for r, t in enumerate(treffers):
            for k, veld in enumerate(["artiest", "titel", "jaar", "land", "drager",
                                      "nummers", "toelichting"]):
                self.lijst.setItem(r, k, _cel(str(t[veld] or "")))
        self.lijst.blockSignals(False)
        self.lijst.selectRow(0)

    def _gekozen(self):
        rij = self.lijst.currentRow()
        if not 0 <= rij < len(self.treffers):
            return
        mbid = self.treffers[rij]["id"]
        self.melding.setText("")
        self._leeg()

        def ophalen():
            uitgave = self.zoeker.uitgave(mbid)
            beelden = {}
            for kant, _ in KANTEN:
                try:
                    beelden[kant] = self.zoeker.hoes(uitgave, kant)
                except online.OnlineFout as fout:
                    logging.warning("Hoes niet opgehaald (%s, %s): %s", mbid, kant, fout)
                    beelden[kant] = None
            return uitgave, beelden

        resultaat = self._haal(tr("Gegevens en hoezen ophalen ..."), ophalen)
        if resultaat is None:
            return
        self.uitgave, self.beelden = resultaat
        for kant, _ in KANTEN:
            beeld = QPixmap()
            if self.beelden[kant]:
                beeld.loadFromData(self.beelden[kant])
            if beeld.isNull():
                self.beelden[kant] = None
                self.plaatjes[kant].setText(tr("niet gevonden"))
                continue
            self.plaatjes[kant].setPixmap(beeld.scaled(
                self.plaatjes[kant].size(), Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))
            heeft_al = self.bib.zoek_hoes(self.leden[0], kant) is not None
            self.vinkjes[kant].setEnabled(True)
            self.vinkjes[kant].setText(tr("vervang mijn huidige") if heeft_al else "overnemen")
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
                    cel.setToolTip(tr("was: {0}").format(oud or tr('(leeg)')))
                self.sporen.setItem(r, k, cel)
        if self.uitgave:
            op_titel = len(online.koppel(self.leden, self.uitgave))
            extra = (tr(" ({0} daarvan op cd- en tracknummer)").format(herkend - op_titel)
                     if self.zeker.isChecked() and herkend > op_titel else "")
            hint = ("" if self.zeker.isChecked() or herkend == len(self.leden) else
                    tr(" Titels als 'Track 1' kunnen niet gekoppeld worden: ben je zeker van het "
                    "album, vink dan 'Ik ben zeker' aan."))
            self.melding.setText(
                tr(("{0} van je {1} nummer(s) herkend op deze uitgave{2} (die telt er {3}). Geel "
                    "wordt aangepast; niet herkende nummers blijven zoals ze zijn.")).format(herkend, len(self.leden), extra, len(self.uitgave['nummers'])) + hint)

    def overnemen(self):
        if not self.uitgave:
            return
        per_nummer, _ = self.wijzigingen()
        beelden = {kant: self.beelden[kant] for kant, _ in KANTEN
                   if self.vinkjes[kant].isChecked() and self.beelden.get(kant)}
        # per album een eigen stap om terug te draaien
        self._neem(aanpassen.nieuwe_actie(self.bib), self.leden, per_nummer, beelden)
        self.volgende()

    def _neem(self, actie, leden, per_nummer, beelden):
        """Gegevens in de database, hoezen in Music Center en in de albummap."""
        if not per_nummer and not beelden:
            return
        if per_nummer:
            opkuisen.pas_toe(self.bib, per_nummer, actie)
            self.aangepast.update(per_nummer)
        nu = [{**n, **per_nummer.get(n["id"], {})} for n in leden]
        map_ = aanpassen.eigen_albummap(self.bib, nu) if beelden else None
        for kant, beeld in beelden.items():
            bron = aanpassen.zet_hoes(self.bib, actie, nu, kant, beeld)
            if map_:
                aanpassen.bewaar_in_albummap(self.bib, actie, map_, kant, bron, True)
        if beelden and not map_:
            self.nog_niet_in_map += 1
        self.gewijzigd = True

    # ---------- alles in een keer ----------

    def alles_automatisch(self):
        rest = self.groepen[self.plaats:]
        vervangen = self.vervangen.isChecked()
        antwoord = QMessageBox.question(
            self, tr("Alles automatisch"),
            tr(("{0} album(s) zonder verder te vragen afwerken?\n"
                "\n"
                "Alleen als de albumnaam klopt en minstens 90% van je nummers (titel, "
                "tracknummer,\n"
                "artiest). Wat afwijkt krijgt alleen de albumgegevens en komt in een lijstje.\n")).format(len(rest))
            + (tr("Gegevens: ook wat al ingevuld is wordt vervangen (ook genre en jaar).\n")
               if vervangen else
               tr("Gegevens: alleen lege vakjes, en hoofdletters in titels.\n"))
            + tr("Hoezen: een hoes die al in de map staat of die je zelf koos, blijft.\n")
            + (tr("Losse liedjes (minder dan 40% van de cd): ook opzoeken.\n")
               if self.lossen.isChecked() else
               tr("Losse liedjes (minder dan 40% van de cd, en minder dan 10): overslaan.\n"))
            + tr("Volgorde: albums met de meeste nummers eerst, losse liedjes laatst.\n"
            "Wat al eerder bekeken is, wordt overgeslagen.\n")
            + (tr("Na het sluiten worden de gegevens in de bestanden geschreven.")
               if self.schrijven.isChecked() else tr("Je bestanden zelf krijgen geen nieuwe gegevens.")))
        if antwoord != QMessageBox.StandardButton.Yes:
            return
        telling, over, reden = self._werk_af(rest, vervangen)
        tekst = "\n".join(tr("{0} album(s) {1}.").format(aantal, wat) for wat, aantal in (
            (tr("nu overgenomen"), telling["klaar"]),
            (tr("al eerder gelukt"), telling["al"]),
            (tr("niet zeker genoeg of niets gevonden"), telling["twijfel"]),
            (tr("overgeslagen: je hebt er maar losse liedjes van"), telling["los"]),
            (tr("nog niet bekeken (gestopt of fout), die komen een volgende keer"), telling["niet"]),
        ) if aantal or wat == tr("nu overgenomen"))
        if self.nakijken:
            tekst += (tr(("\n"
                "\n"
                "{0} nummer(s) wijken af; titel, nummer en artiest bleven zoals ze waren:\n")).format(len(self.nakijken)) + "\n".join(self.nakijken[:8])
                      + ("\n..." if len(self.nakijken) > 8 else "")
                      + tr("\nDe hele lijst staat in data\\na_te_kijken.txt"))
        if reden:
            tekst += f"\n\n{reden}"
        QMessageBox.information(self, tr("Alles automatisch"), tekst)
        if not over:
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
            self._neem(actie, leden, {}, taak.result())
            if not uitgave.get("hoes_mislukt"):
                aanpassen.onthoud_bekeken(self.bib, leden, "gelukt")

    def _rest_van_de_hoezen(self, actie, onderweg, gestopt):
        if gestopt:
            for taak, _, _ in onderweg:
                taak.cancel()  # wat nog niet begonnen is hoeft niet meer
        self._hoezen_binnen(actie, onderweg)
        if not onderweg:
            return
        venster = QProgressDialog(tr("Nog de laatste hoezen binnenhalen ..."), "", 0, 0, self)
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
        venster = QProgressDialog("", tr("Stoppen"), 0, len(groepen), self)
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
            stand = (tr("{0} overgenomen, {1} al eerder, {2} niet zeker, {3} los").format(telling['klaar'], telling['al'], telling['twijfel'], telling['los']))
            titel = tr("Album {0} van {1}: {2}").format(i + 1, len(groepen), online.zoekwoorden(leden)[1])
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
                venster.setLabelText(tr(("{0}\n"
                    "De dienst heeft het druk, ik wacht even ...")).format(titel))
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
                    reden = tr("Gestopt: vijf albums op rij mislukt ({0})").format(fout)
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
            self.accept()
            return
        self.plaats += 1
        self.toon_album()
