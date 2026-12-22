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
