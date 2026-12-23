import unittest
from datetime import date, timedelta

from PySide6.QtWidgets import QApplication

from app import Window, demo
from garage import Garage


class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_trip_reset(self):
        window = Window(demo(), True)
        table = window.table
        def changes():
            return sum(table.item(i, 2).text() != table.item(i, 3).text()
                       for i in range(table.rowCount()))
        self.assertEqual(changes(), 2)
        window.extra.setValue(0)
        self.assertEqual(changes(), 0)
        window.close()

    def test_stale_reading(self):
        garage = Garage()
        garage.log(date.today() - timedelta(days=31), 2000)
        window = Window(garage)
        self.assertIn("à actualiser", window.overview.text())
        garage.log(date.today(), 2100)
        window.refresh()
        self.assertNotIn("à actualiser", window.overview.text())
        window.close()

    def test_reserve(self):
        from reserve import schedule
        from garage import Alert
        today = date(2026, 12, 31)

        def bill(day, cents):
            return Alert("Test", 0, day, day, day, "", cents)

        alerts = [bill(date(2027, 2, 1), 201), bill(today, 150), bill(date(2027, 1, 1), 50)]
        rows, now, monthly = schedule(alerts, today, 100, 100)
        self.assertEqual((now, monthly), (50, 126))
        self.assertEqual([x[1] for x in rows], [-50, 0, -101])
        covered = schedule(alerts, today, 100+now, monthly)[0]
        self.assertTrue(all(balance >= 0 for _, balance in covered))

    def test_budget_preview(self):
        from reserve import Reserve
        alerts = demo().alerts(date.today()+timedelta(days=10), 1300)
        dialog = Reserve(alerts)
        self.assertIn("déficit", dialog.note.text())
        dialog.initial.setValue(1000)
        self.assertIn("couvertes", dialog.note.text())
        dialog.close()

    def test_grouped_costs(self):
        from workshop import prepare
        trip = date.today() + timedelta(days=10)
        alerts = demo().alerts(trip, 1300)
        self.assertEqual(prepare(alerts, trip, 45, False)[1:], (20900, 0, 1))
        self.assertEqual(prepare(alerts, trip, 45, True)[1:], (25800, 4900, 1))
        self.assertEqual(prepare(alerts, trip, 0, True)[1:], (20900, 0, 0))

    def test_visit_warning(self):
        from workshop import Workshop
        trip = date.today() + timedelta(days=10)
        dialog = Workshop(demo().alerts(trip, 1300), trip)
        dialog.include.click()
        self.assertIn("258,00", dialog.summary.text())
        dialog.visit.setDate(dialog.visit.date().addDays(1))
        self.assertIn("sans attendre", dialog.warning.text())
        self.assertIn("plus tôt", dialog.writer.output.toPlainText())
        dialog.close()
