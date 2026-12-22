"""Historique d’un véhicule, projections et simulation d’un trajet supplémentaire."""
from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta
from itertools import combinations
from math import ceil
import sqlite3
from statistics import median


def plus_months(day, months):
    year, m = divmod(day.year*12 + day.month-1 + months, 12)
    return date(year, m+1, min(day.day, monthrange(year, m+1)[1]))


def speed(readings):
    """Estimateur de Theil-Sen sur 30 relevés, en km par jour."""
    pairs = combinations(sorted(readings)[-30:], 2)
    slopes = [(b-a)/(end-start).days for (start, a), (end, b) in pairs if end > start]
    return median(slopes) if slopes else None


@dataclass(frozen=True)
class Alert:
    title: str
    limit: int
    deadline: date
    baseline: date
    projected: date
    reason: str
    cents: int


def forecast(service, latest, rate, trip, extra, today):
    title, day, km, interval, months, cents = service
    stamp, reading = latest
    limit = km + interval
    deadline = plus_months(day, months)
    remaining = limit - reading
    if trip < today or extra < 0:
        raise ValueError("Le trajet doit être à venir.")
    if remaining <= 0:
        return Alert(title, limit, deadline, min(today, deadline), min(today, deadline),
                     "Seuil km atteint", cents)
    baseline, reason = deadline, "Date limite"
    if rate and rate * (deadline-stamp).days >= remaining:
        baseline = stamp + timedelta(days=ceil(remaining/rate))
        reason = "Kilométrage estimé"
    projected = baseline
    if extra and trip < baseline:
        if extra + (rate or 0)*(trip-stamp).days >= remaining:
            projected, reason = trip, "Seuil pendant le trajet"
        elif rate and rate*(baseline-stamp).days >= remaining-extra:
            projected = min(baseline, stamp+timedelta(days=ceil((remaining-extra)/rate)))
            if projected < baseline:
                reason = "Avancé par le trajet"
    return Alert(title, limit, deadline, baseline, projected, reason, cents)


class Garage:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS readings(day TEXT PRIMARY KEY, km INTEGER);
            CREATE TABLE IF NOT EXISTS services(
                title TEXT, day TEXT, km INTEGER, interval INTEGER, months INTEGER, cents INTEGER,
                PRIMARY KEY(title, day));
        """)

    def readings(self):
        return [(date.fromisoformat(d), k) for d,k in self.db.execute(
            "SELECT day,km FROM readings ORDER BY day")]

    def log(self, day, km, service=None):
        if km < 0 or day > date.today():
            raise ValueError("Date future ou compteur négatif.")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if self.db.execute("""SELECT 1 FROM readings WHERE
                (day<? AND km>?) OR (day>? AND km<?) OR (day=? AND km<>?)""",
                (day.isoformat(), km)*3).fetchone():
                raise ValueError("Compteur incohérent avec un autre relevé.")
            self.db.execute("INSERT OR IGNORE INTO readings VALUES(?,?)", (day.isoformat(), km))
            if service:
                title, interval, months, cents = service
                if not title.strip() or interval <= 0 or not 1 <= months <= 240 or cents < 0:
                    raise ValueError("Vérifiez les intervalles et le montant.")
                self.db.execute("INSERT OR REPLACE INTO services VALUES(?,?,?,?,?,?)",
                                (title.strip().capitalize(), day.isoformat(), km, interval, months, cents))

    def history(self):
        return [(title, date.fromisoformat(day), *fields) for title, day, *fields in
                self.db.execute("SELECT * FROM services ORDER BY day DESC,title")]

    def alerts(self, trip, extra):
        readings = self.readings()
        rate = speed(readings)
        latest = {}
        for service in self.history():
            latest.setdefault(service[0], service)
        results = [forecast(s, readings[-1], rate, trip, extra, date.today()) for s in latest.values()]
        return sorted(results, key=lambda a: a.projected)
