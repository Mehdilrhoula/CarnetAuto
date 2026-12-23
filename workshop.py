"""Simuler le regroupement des interventions autour d'une visite."""
from datetime import date, timedelta

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QCheckBox, QDateEdit, QDialog, QHBoxLayout, QLabel, QPlainTextEdit, QSpinBox, QVBoxLayout,
)
from local_writer import Writer
from reserve import euros


def prepare(alerts, visit, horizon, include):
    if not 0 <= horizon <= 90:
        raise ValueError("Horizon incorrect.")
    required = [a for a in alerts if a.projected <= visit]
    nearby = [a for a in alerts if 0 < (a.projected-visit).days <= horizon]
    early = nearby if include else []
    selected = required + early
    return selected, sum(a.cents for a in selected), sum(a.cents for a in early), len(nearby)


class Workshop(QDialog):
    def __init__(self, alerts, visit, parent=None):
        super().__init__(parent)
        self.alerts = alerts
        self.setWindowTitle("CarnetAuto · Préparer la visite")
        self.resize(800, 640)
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 22, 26, 22)
        title = QLabel("Quelles opérations demander au garage ?")
        title.setObjectName("title")
        root.addWidget(title)
        line = QHBoxLayout()
        self.visit = QDateEdit(QDate(visit))
        self.visit.setDisplayFormat("dd/MM/yyyy")
        self.visit.setMinimumDate(QDate.currentDate())
        self.visit.setCalendarPopup(True)
        self.days = QSpinBox()
        self.days.setRange(0, 90)
        self.days.setSuffix(" jours")
        self.days.setValue(45)
        for text, widget in [("Visite envisagée", self.visit), ("Comparer les échéances sous", self.days)]:
            line.addWidget(QLabel(text))
            line.addWidget(widget)
        root.addLayout(line)
        self.include = QCheckBox()
        root.addWidget(self.include)
        self.summary = QLabel()
        self.summary.setObjectName("overview")
        root.addWidget(self.summary)
        self.list = QPlainTextEdit()
        self.list.setReadOnly(True)
        root.addWidget(self.list)
        self.warning = QLabel()
        self.warning.setWordWrap(True)
        self.warning.setObjectName("summary")
        root.addWidget(self.warning)
        self.writer = Writer()
        root.addWidget(self.writer)
        self.visit.dateChanged.connect(self.refresh)
        self.days.valueChanged.connect(self.refresh)
        self.include.toggled.connect(self.refresh)
        self.refresh()

    def refresh(self):
        visit = self.visit.date().toPython()
        selected, cost, extra, count = prepare(self.alerts, visit, self.days.value(), self.include.isChecked())
        self.include.setText(f"Inclure les opérations proches dans la demande de devis ({count})")
        self.summary.setText(f"Estimation   {euros(cost)}    ·    Dont opérations anticipées   {euros(extra)}")
        rows = []
        for alert in selected:
            delta = (alert.projected-visit).days
            status = "Jour de la visite" if not delta else (
                f"À anticiper de {delta} j" if delta > 0 else f"Échéance {abs(delta)} j avant la visite")
            rows.append(f"{alert.title}   ·   {euros(alert.cents)}\n{alert.projected:%d/%m/%Y}   —   {status}")
        self.list.setPlainText("\n\n".join(rows) or "Aucune opération sélectionnée.")
        late = any(a.projected < visit for a in selected)
        self.warning.setText("Une échéance précède la visite. Contactez le garage sans attendre."
                             if late else "Derniers coûts connus. Vérifiez le calendrier constructeur avant tout regroupement.")
        if late:
            self.writer.prepare("Demander à un garage une disponibilité plus proche et un devis détaillé.",
                                "Bonjour, avez-vous une disponibilité plus tôt pour un entretien avec devis détaillé ?")
        else:
            self.writer.prepare("Demander au garage si des opérations peuvent être regroupées et chiffrées séparément.",
                                "Bonjour, pourriez-vous étudier un regroupement et chiffrer chaque opération séparément ?")
