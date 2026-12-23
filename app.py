"""CarnetAuto · carnet local d’entretien et projection des frais."""
from datetime import date, timedelta
from pathlib import Path
import sqlite3
import sys
from PySide6.QtCore import QDate, QLocale, Qt
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDateEdit, QDialog, QDoubleSpinBox, QFormLayout,
    QHeaderView, QHBoxLayout, QLabel, QMessageBox, QPushButton, QSpinBox,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)
from garage import Garage, speed
from reserve import Reserve
from workshop import Workshop


def money(cents):
    return f"{cents // 100},{cents % 100:02} €"


def km(value):
    return f"{value:,} km".replace(",", " ")


def label(text, style=""):
    widget = QLabel(text)
    widget.setTextFormat(Qt.PlainText)
    widget.setWordWrap(True)
    widget.setObjectName(style)
    return widget


def button(text, action, style=""):
    widget = QPushButton(text)
    widget.clicked.connect(action)
    widget.setObjectName(style)
    return widget


def row(*widgets):
    layout = QHBoxLayout()
    for widget in widgets:
        layout.addWidget(widget)
    return layout


def counter(value, suffix=" km", minimum=0, maximum=9999999):
    field = QSpinBox()
    field.setRange(minimum, maximum)
    field.setSuffix(suffix)
    field.setValue(value)
    return field


def calendar(day):
    field = QDateEdit(QDate(day))
    field.setDisplayFormat("dd/MM/yyyy")
    field.setCalendarPopup(True)
    return field


def demo():
    garage = Garage()
    today = date.today()
    for days, name, interval, months, cents in [
        (480, "Liquide de frein", 40000, 24, 8900),
        (340, "Vidange moteur", 15000, 12, 14400),
        (325, "Filtre habitacle", 30000, 12, 4900),
        (220, "Permutation pneus", 10000, 12, 6500),
    ]:
        garage.log(today-timedelta(days=days), 80400-days*40, (name, interval, months, cents))
    garage.log(today, 80400)
    return garage


class Window(QWidget):
    def __init__(self, garage, preview=False):
        super().__init__()
        self.garage = garage
        self.setWindowTitle("CarnetAuto")
        self.setStyleSheet(Path(__file__).with_name("style.qss").read_text(encoding="utf8"))
        self.resize(1170, 695)
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 24, 30, 24)
        root.setSpacing(17)
        header = row(label("CarnetAuto", "brand"), label("DÉMO   /   Véhicule fictif" if preview else "Mon véhicule"))
        header.addStretch()
        header.addWidget(button("Budget entretien", self.budget))
        header.addWidget(button("Historique", self.history))
        header.addWidget(button("+ Relevé", lambda: self.record(False)))
        header.addWidget(button("+ Entretien", lambda: self.record(True), "primary"))
        root.addLayout(header)
        self.overview = label("", "overview")
        root.addWidget(self.overview)
        root.addLayout(row(label("Un trajet prévu change-t-il mes échéances ?", "title"),
                           button("Préparer la visite", self.workshop, "visit")))
        self.trip = calendar(date.today()+timedelta(days=10))
        self.trip.setMinimumDate(QDate.currentDate())
        self.extra = counter(1300 if preview else 0)
        root.addLayout(row(label("Date du trajet"), self.trip, label("Distance en plus du rythme habituel"),
                           self.extra, button("Réinitialiser", lambda: self.extra.setValue(0))))
        self.table = QTableWidget(0, 6)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(54)
        self.table.setHorizontalHeaderLabels(["Entretien", "Seuils saisis", "Sans trajet", "Avec trajet",
                                              "Motif", "Dernier coût"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        root.addWidget(self.table)
        self.summary = label("", "summary")
        root.addWidget(self.summary)
        root.addWidget(label("Simulation indicative. Vérifiez le compteur réel et les intervalles du constructeur. "
                             "Le budget utilise le dernier coût saisi pour chaque opération, sans devis actualisé."))
        self.extra.valueChanged.connect(self.refresh)
        self.trip.dateChanged.connect(self.refresh)
        self.refresh()

    def refresh(self):
        readings = self.garage.readings()
        rate = speed(readings)
        if readings:
            day, reading = readings[-1]
            trend = f"{rate:.1f} km/jour".replace(".", ",") if rate is not None else "Second relevé nécessaire"
            message = f"{km(reading)} au {day:%d/%m/%Y}     /     {trend}     /     {len(readings)} relevé(s)"
            if (date.today()-day).days > 30:
                message += "     ·     Compteur à actualiser"
        else:
            message = "Ajoutez votre dernier entretien puis votre compteur actuel."
        self.overview.setText(message)
        alerts = self.garage.alerts(self.trip.date().toPython(), self.extra.value())
        self.table.setRowCount(len(alerts))
        for index, alert in enumerate(alerts):
            values = [alert.title, f"{km(alert.limit)}\n{alert.deadline:%d/%m/%Y}",
                      f"{alert.baseline:%d/%m/%Y}", f"{alert.projected:%d/%m/%Y}",
                      alert.reason, money(alert.cents)]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(index, column, item)
        due = [a for a in alerts if a.projected <= date.today()+timedelta(days=90)]
        advanced = sum(a.projected < a.baseline for a in alerts)
        urgent = sum(a.projected <= date.today() for a in alerts)
        self.summary.setText(f"Échus ou à prévoir sous 90 jours    {money(sum(a.cents for a in due))}"
                             f"     ·     {advanced} échéance(s) avancée(s)     ·     {urgent} à vérifier maintenant")

    def record(self, service):
        dialog = QDialog(self)
        dialog.setWindowTitle("Entretien effectué" if service else "Relevé kilométrique")
        form = QFormLayout(dialog)
        day = calendar(date.today())
        day.setMaximumDate(QDate.currentDate())
        readings = self.garage.readings()
        reading = counter(readings[-1][1] if readings else 0)
        form.addRow("Date", day)
        form.addRow("Compteur", reading)
        if service:
            title = QComboBox()
            title.setEditable(True)
            title.addItems(sorted({s[0] for s in self.garage.history()}))
            title.setCurrentIndex(-1)
            interval = counter(0)
            months = counter(0, " mois", 0, 240)
            cost = QDoubleSpinBox()
            cost.setRange(0, 999999)
            cost.setSuffix(" €")
            form.addRow("Opération", title)
            form.addRow("Intervalle constructeur", interval)
            form.addRow("Délai constructeur", months)
            form.addRow("Montant payé", cost)
        form.addRow(button("Enregistrer", dialog.accept, "primary"))
        while dialog.exec():
            try:
                entry = None
                if service:
                    entry = (title.currentText(), interval.value(), months.value(), round(cost.value()*100))
                    previous = [(s[0], s[1]) for s in self.garage.history()]
                    if (entry[0].strip().capitalize(), day.date().toPython()) in previous:
                        if QMessageBox.question(self, "Remplacer ?", "Même opération et même jour. "
                                                "Remplacer cette fiche ?") != QMessageBox.Yes:
                            continue
                self.garage.log(day.date().toPython(), reading.value(), entry)
                self.refresh()
                break
            except (ValueError, sqlite3.Error) as error:
                QMessageBox.warning(self, "Enregistrement", str(error))

    def workshop(self):
        trip = self.trip.date().toPython()
        Workshop(self.garage.alerts(trip, self.extra.value()), trip, self).exec()

    def budget(self):
        alerts = self.garage.alerts(self.trip.date().toPython(), self.extra.value())
        Reserve(alerts, self).exec()

    def history(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Relevés et entretiens")
        layout = QVBoxLayout(dialog)
        table = QTableWidget(0, 3)
        table.setHorizontalHeaderLabels(["Date", "Compteur", "Interventions"])
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        history = self.garage.history()
        for i, (day, reading) in enumerate(reversed(self.garage.readings())):
            table.insertRow(i)
            events = [f"{s[0]} · {money(s[-1])}" for s in history if s[1] == day]
            for j, text in enumerate([f"{day:%d/%m/%Y}", km(reading), ", ".join(events)]):
                table.setItem(i, j, QTableWidgetItem(text))
        table.resizeColumnsToContents()
        layout.addWidget(table)
        dialog.resize(780, 420)
        dialog.exec()


if __name__ == "__main__":
    QLocale.setDefault(QLocale("fr_FR"))
    app = QApplication(sys.argv)
    preview = "--demo" in sys.argv
    garage = demo() if preview else Garage(Path.home() / "CarnetAuto.sqlite")
    window = Window(garage, preview)
    window.show()
    app.exec()
    garage.db.close()
