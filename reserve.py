"""Trésorerie des prochaines interventions, en centimes."""
from datetime import date

from PySide6.QtCore import QLocale
from PySide6.QtWidgets import (
    QDialog, QDoubleSpinBox, QFormLayout, QHeaderView, QLabel,
    QTableWidget, QTableWidgetItem, QVBoxLayout,
)


def schedule(alerts, today, initial, monthly):
    rows = []
    cost = minimum = immediate = 0
    for alert in sorted(alerts, key=lambda a: a.projected):
        due = alert.projected
        deposits = max(0, 12 * (due.year - today.year) + due.month - today.month)
        cost += alert.cents
        if deposits:
            needed = cost - initial - immediate
            minimum = max(minimum, (needed + deposits - 1) // deposits)
        else:
            immediate = max(0, cost - initial)
        rows.append((alert, initial + monthly * deposits - cost))
    return rows, immediate, minimum


def euros(value):
    return ("−" if value < 0 else "") + f"{abs(value)//100},{abs(value)%100:02} €"


class Reserve(QDialog):
    def __init__(self, alerts, parent=None):
        super().__init__(parent)
        self.alerts = alerts
        self.setWindowTitle("CarnetAuto · Budget entretien")
        self.resize(790, 520)
        layout = QVBoxLayout(self)
        heading = QLabel("Combien mettre de côté pour les prochains entretiens ?")
        heading.setObjectName("title")
        layout.addWidget(heading)
        form = QFormLayout()
        self.initial, self.monthly = QDoubleSpinBox(), QDoubleSpinBox()
        for field in (self.initial, self.monthly):
            field.setLocale(QLocale("fr_FR"))
            field.setRange(0, 9999999)
            field.setSuffix(" €")
            field.valueChanged.connect(self.refresh)
        form.addRow("Réserve actuelle", self.initial)
        form.addRow("Versement le 1er de chaque mois dès le mois prochain", self.monthly)
        layout.addLayout(form)
        self.result = QLabel()
        self.result.setObjectName("overview")
        layout.addWidget(self.result)
        self.table = QTableWidget(len(alerts), 4)
        self.table.setHorizontalHeaderLabels(["Prochaine échéance", "Opération", "Dernier coût", "Solde simulé"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.table)
        self.note = QLabel()
        self.note.setObjectName("summary")
        layout.addWidget(self.note)
        info = QLabel("Simulation temporaire avec le trajet sélectionné. Une échéance par opération, "
                      "aux derniers coûts connus. Le solde exclut le complément conseillé.")
        info.setWordWrap(True)
        layout.addWidget(info)
        self.refresh()

    def refresh(self):
        rows, immediate, minimum = schedule(self.alerts, date.today(),
                                            round(self.initial.value()*100),
                                            round(self.monthly.value()*100))
        self.result.setText(f"Complément immédiat   {euros(immediate)}   ·   Puis au moins {euros(minimum)} / mois")
        for i, (alert, balance) in enumerate(rows):
            for j, text in enumerate((alert.projected.strftime("%d/%m/%Y"), alert.title,
                                      euros(alert.cents), euros(balance))):
                self.table.setItem(i, j, QTableWidgetItem(text))
        gap = next((a for a, balance in rows if balance < 0), None)
        if not rows:
            self.note.setText("Ajoutez un entretien pour établir la projection.")
        elif gap:
            self.note.setText(f"Premier déficit prévu le {gap.projected:%d/%m/%Y}")
        else:
            self.note.setText("Toutes les échéances affichées sont couvertes.")
